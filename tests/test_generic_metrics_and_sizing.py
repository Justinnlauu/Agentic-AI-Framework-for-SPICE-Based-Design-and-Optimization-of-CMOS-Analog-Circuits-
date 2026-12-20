"""Offline unit tests for generalized PSF metrics, custom analyzers, Pareto detection, CDF targets, and CLI."""

from __future__ import annotations

import json
import math
import shutil
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from analog_agent.bridge.backannotate import resolve_cdf_updates_from_spec
from analog_agent.optimizer.ledger import ProjectLedger
from analog_agent.analysis.metrics import (
    analyze_generic_psf,
    compute_total_gate_area_um2,
    detect_pareto_conflicts,
    extract_all_transistor_ops,
    generate_physics_guidance,
)
from analog_agent.bridge.pdk import discover_pdk_device
from analog_agent.bridge.runner import analyze_circuit_raw, run_sensitivity_probe
from analog_agent.schemas import (
    DesignSpec,
    DeviceRoleSpec,
    IterationRecord,
    MetricExtractorSpec,
    ParameterSpec,
    PDKDeviceProfile,
    PDKProfile,
    SpecConstraint,
    SpecMargin,
)
from virtuoso_bridge.models import ExecutionStatus, VirtuosoResult


# ---------------------------------------------------------------------------
# 1. Role-Aware DC Operating-Point Auto-Discovery
# ---------------------------------------------------------------------------


def test_role_aware_dcop_autodiscovery_and_cutoff_clamp() -> None:
    op_data: dict[str, Any] = {
        "I_DUT.MN_INP.region": 2,
        "I_DUT.MN_INP.ids": 100e-6,
        "I_DUT.MN_INP.vgs": 0.55,
        "I_DUT.MN_INP.vth": 0.35,
        "I_DUT.MN_INP.vds": 0.58,
        "I_DUT.MN_INP.vdsat": 0.14,
        "I_DUT.MN_INP.gm": 1.6e-3,
        "I_DUT.MN_INP.gds": 20e-6,
        # Standby overload clamp intentionally OFF at quiescent bias
        "I_DUT.MN_CLAMP.region": 0,
        "I_DUT.MN_CLAMP.ids": 5e-12,
        "I_DUT.MN_CLAMP.vgs": 0.05,
        "I_DUT.MN_CLAMP.vth": 0.38,
        "I_DUT.MN_CLAMP.vds": 0.65,
        "I_DUT.MN_CLAMP.vdsat": 0.04,
        # Degeneration / linear switch intentionally in triode
        "I_DUT.MN_TUNE.region": 1,
        "I_DUT.MN_TUNE.ids": 50e-6,
        "I_DUT.MN_TUNE.vgs": 0.90,
        "I_DUT.MN_TUNE.vth": 0.35,
        "I_DUT.MN_TUNE.vds": 0.04,
        "I_DUT.MN_TUNE.vdsat": 0.35,
    }
    roles = [
        DeviceRoleSpec(inst="MN_INP", expected_region="saturation", min_sat_margin_v=0.08),
        DeviceRoleSpec(inst="MN_CLAMP", expected_region="cutoff"),
        DeviceRoleSpec(inst="MN_TUNE", expected_region="triode"),
    ]
    transistors, min_sat_v, diags = extract_all_transistor_ops(op_data, roles)

    assert diags == []
    assert len(transistors) == 3
    by_inst = {t.inst: t for t in transistors}
    assert by_inst["MN_INP"].role_ok is True
    assert by_inst["MN_CLAMP"].role_ok is True
    assert by_inst["MN_TUNE"].role_ok is True
    # Only saturation-role devices contribute to min_sat_margin_v (0.58 - 0.14 = 0.44 V)
    assert min_sat_v is not None and abs(min_sat_v - 0.44) < 1e-9

    # Now simulate accidental clamp turn-on at DC -> must flag violation
    op_bad = dict(op_data)
    op_bad["I_DUT.MN_CLAMP.region"] = 2
    trans_bad, _, diags_bad = extract_all_transistor_ops(op_bad, roles)
    by_bad = {t.inst: t for t in trans_bad}
    assert by_bad["MN_CLAMP"].role_ok is False
    assert any("MN_CLAMP" in msg and "expected cutoff" in msg for msg in diags_bad)


# ---------------------------------------------------------------------------
# 2. Declarative Differential OTA AC / STB / Noise / FoM PSF Extractors
# ---------------------------------------------------------------------------


def _write_two_pole_ota_psf(raw_dir: Path, *, inverting: bool = False) -> None:
    """Write synthetic differential two-pole OTA PSF files (A0=100 V/V, fp1=1MHz, fp2=100MHz)."""
    raw_dir.mkdir(parents=True, exist_ok=True)

    (raw_dir / "dcOp.dc").write_text(
        """HEADER
"PSFversion" "1.00"
TYPE
"V" FLOAT DOUBLE
"I" FLOAT DOUBLE
VALUE
"vop" "V" 0.60
"von" "V" 0.60
"V_VDD:p" "I" -2.0e-4
END
""",
        encoding="utf-8",
    )

    (raw_dir / "dcOpInfo.info").write_text(
        """HEADER
"PSFversion" "1.00"
TYPE
"bsim_op" STRUCT(
  "region" INT BYTE
  "ids" FLOAT DOUBLE
  "vgs" FLOAT DOUBLE
  "vth" FLOAT DOUBLE
  "vds" FLOAT DOUBLE
  "vdsat" FLOAT DOUBLE
  "gm" FLOAT DOUBLE
  "gds" FLOAT DOUBLE
)
VALUE
"I_DUT.MN_INP" "bsim_op" ( 2 1.0e-4 0.52 0.34 0.48 0.15 1.5e-3 1.5e-5 )
"I_DUT.MN_INN" "bsim_op" ( 2 1.0e-4 0.52 0.34 0.48 0.15 1.5e-3 1.5e-5 )
END
""",
        encoding="utf-8",
    )

    ac_lines = [
        "HEADER",
        '"PSFversion" "1.00"',
        "TYPE",
        '"freq" FLOAT DOUBLE',
        '"V" COMPLEX DOUBLE',
        "SWEEP",
        '"freq" "freq"',
        "TRACE",
        '"vop" "V"',
        '"von" "V"',
        "VALUE",
    ]
    a0 = -100.0 if inverting else 100.0
    fp1 = 1e6
    fp2 = 100e6
    for idx in range(181):
        f = 1e3 * (10.0 ** (idx / 30.0))  # 1 kHz -> 1 GHz
        tf = a0 / (complex(1.0, f / fp1) * complex(1.0, f / fp2))
        vop = 0.5 * tf
        von = -0.5 * tf
        ac_lines.append(f'"freq" {f:.9e}')
        ac_lines.append(f'"vop" ({vop.real:.9e} {vop.imag:.9e})')
        ac_lines.append(f'"von" ({von.real:.9e} {von.imag:.9e})')
    ac_lines.append("END\n")
    (raw_dir / "ac.ac").write_text("\n".join(ac_lines), encoding="utf-8")

    # White input-referred noise density = 10 nV/sqrt(Hz) from 1 kHz to 100 MHz
    ns_lines = [
        "HEADER",
        '"PSFversion" "1.00"',
        "TYPE",
        '"freq" FLOAT DOUBLE',
        '"V" FLOAT DOUBLE',
        "SWEEP",
        '"freq" "freq"',
        "TRACE",
        '"in" "V"',
        "VALUE",
    ]
    for idx in range(101):
        f = 1e3 * (10.0 ** (idx / 20.0))  # 1 kHz -> 100 MHz
        ns_lines.append(f'"freq" {f:.9e}')
        ns_lines.append('"in" 1.0e-8')
    ns_lines.append("END\n")
    (raw_dir / "noise.noise").write_text("\n".join(ns_lines), encoding="utf-8")


def test_declarative_differential_ota_ac_noise_and_fom_extractors(tmp_path: Path) -> None:
    spec = DesignSpec(
        project_name="ota_diff",
        circuit_type="ota_5t",
        vdd_v=1.2,
        metric_extractors=[
            MetricExtractorSpec(name="gain_db", kind="ac_gain_db", signal="vop-von"),
            MetricExtractorSpec(name="bw_3db_hz", kind="ac_bw_3db_hz", signal="vop-von"),
            MetricExtractorSpec(name="ugbw_hz", kind="ac_ugbw_hz", signal="vop-von"),
            MetricExtractorSpec(name="pm_deg", kind="ac_phase_margin_deg", signal="vop-von"),
            MetricExtractorSpec(name="peaking_db", kind="ac_peaking_db", signal="vop-von"),
            MetricExtractorSpec(
                name="in_noise_vrms",
                kind="noise_integrated_rms",
                signal="in",
                options={"f_min_hz": 1e3, "f_max_hz": 100e6},
            ),
            MetricExtractorSpec(name="p_dc_w", kind="dc_power_w", signal="V_VDD:p"),
            MetricExtractorSpec(
                name="fom_mhz_per_mw",
                kind="expr",
                options={"expr": "(ugbw_hz / 1e6) / (p_dc_w * 1e3)"},
            ),
        ],
        constraints=[
            SpecConstraint(metric="gain_db", op=">=", target=38.0, unit="dB"),
            SpecConstraint(metric="ugbw_hz", op=">=", target=70e6, unit="Hz"),
            SpecConstraint(metric="pm_deg", op=">=", target=45.0, unit="deg"),
            SpecConstraint(metric="p_dc_w", op="<=", target=300e-6, unit="W"),
        ],
        objective_metric="p_dc_w",
        objective_sense="min",
    )

    for inv in (False, True):
        raw_dir = tmp_path / ("raw_inv" if inv else "raw_noninv")
        _write_two_pole_ota_psf(raw_dir, inverting=inv)
        dig = analyze_generic_psf(raw_dir, spec)

        assert dig.sim_ok is True
        assert dig.all_hard_passed is True
        assert dig.metrics["gain_db"] is not None and abs(dig.metrics["gain_db"] - 40.0) < 0.05
        assert dig.metrics["bw_3db_hz"] is not None and abs(dig.metrics["bw_3db_hz"] - 1e6) / 1e6 < 0.03
        # Exact two-pole UGBW ~ 78.615 MHz, PM ~ 52.56 deg regardless of 0 or 180 deg DC phase
        assert dig.metrics["ugbw_hz"] is not None and abs(dig.metrics["ugbw_hz"] - 78.615e6) / 78.615e6 < 0.03
        assert dig.metrics["pm_deg"] is not None and abs(dig.metrics["pm_deg"] - 52.56) < 1.0
        assert dig.metrics["peaking_db"] == 0.0
        assert dig.metrics["p_dc_w"] is not None and abs(dig.metrics["p_dc_w"] - 240e-6) < 1e-9
        # 10 nV/sqrt(Hz) * sqrt(100e6 - 1e3) ~ 100 uVrms
        assert dig.metrics["in_noise_vrms"] is not None
        assert abs(dig.metrics["in_noise_vrms"] - 100e-6) / 100e-6 < 0.02
        assert dig.metrics["fom_mhz_per_mw"] is not None
        assert abs(dig.metrics["fom_mhz_per_mw"] - (78.615 / 0.24)) < 10.0


# ---------------------------------------------------------------------------
# 3. Transient Step-Response & NRZ Eye-Opening Extractors
# ---------------------------------------------------------------------------


def test_transient_step_and_prbs_eye_extractors(tmp_path: Path) -> None:
    step_dir = tmp_path / "step.raw"
    step_dir.mkdir(parents=True, exist_ok=True)
    lines = [
        "HEADER",
        '"PSFversion" "1.00"',
        "TYPE",
        '"time" FLOAT DOUBLE',
        '"V" FLOAT DOUBLE',
        "SWEEP",
        '"time" "time"',
        "TRACE",
        '"vout" "V"',
        "VALUE",
    ]
    # Underdamped second-order step from 0 V -> 1.0 V (zeta=0.5 => ~16.3% overshoot)
    wn = 2.0 * math.pi * 100e6
    zeta = 0.5
    wd = wn * math.sqrt(1.0 - zeta**2)
    for k in range(401):
        t = k * 0.1e-9  # 0 -> 40 ns
        env = math.exp(-zeta * wn * t) / math.sqrt(1.0 - zeta**2)
        phi = math.acos(zeta)
        v = 1.0 - env * math.sin(wd * t + phi)
        lines.append(f'"time" {t:.9e}')
        lines.append(f'"vout" {v:.9e}')
    lines.append("END\n")
    (step_dir / "tran.tran.tran").write_text("\n".join(lines), encoding="utf-8")

    step_spec = DesignSpec(
        project_name="step_test",
        circuit_type="opamp_buf",
        metric_extractors=[
            MetricExtractorSpec(name="vpp_v", kind="tran_pp", signal="vout"),
            MetricExtractorSpec(name="overshoot_pct", kind="tran_overshoot_pct", signal="vout"),
            MetricExtractorSpec(name="sr_v_s", kind="tran_slew_rate_v_per_s", signal="vout"),
            MetricExtractorSpec(
                name="t_settle_s", kind="tran_settling_time_s", signal="vout", options={"tol_pct": 2.0}
            ),
        ],
    )
    step_dig = analyze_generic_psf(step_dir, step_spec)
    assert step_dig.metrics["overshoot_pct"] is not None
    assert abs(step_dig.metrics["overshoot_pct"] - 16.3) < 1.0
    assert step_dig.metrics["vpp_v"] is not None and abs(step_dig.metrics["vpp_v"] - 1.163) < 0.02
    assert step_dig.metrics["sr_v_s"] is not None and step_dig.metrics["sr_v_s"] > 1e8
    assert step_dig.metrics["t_settle_s"] is not None and 5e-9 < step_dig.metrics["t_settle_s"] < 20e-9

    # NRZ eye diagram at 10 Gb/s (UI = 100 ps), levels 0.1 V / 0.9 V, tau = 12 ps
    eye_dir = tmp_path / "eye.raw"
    eye_dir.mkdir(parents=True, exist_ok=True)
    bits = [0, 1, 0, 1, 1, 0, 0, 1, 0, 1, 1, 1, 0, 0, 1, 0]
    ui_s = 100e-12
    tau = 12e-12
    eye_lines = [
        "HEADER",
        '"PSFversion" "1.00"',
        "TYPE",
        '"time" FLOAT DOUBLE',
        '"V" FLOAT DOUBLE',
        "SWEEP",
        '"time" "time"',
        "TRACE",
        '"vod" "V"',
        "VALUE",
    ]
    v_cur = 0.1
    dt = ui_s / 40.0
    t_cur = 0.0
    for b in bits:
        v_tgt = 0.9 if b else 0.1
        for _ in range(40):
            v_cur = v_tgt + (v_cur - v_tgt) * math.exp(-dt / tau)
            eye_lines.append(f'"time" {t_cur:.9e}')
            eye_lines.append(f'"vod" {v_cur:.9e}')
            t_cur += dt
    eye_lines.append("END\n")
    (eye_dir / "tran.tran.tran").write_text("\n".join(eye_lines), encoding="utf-8")

    eye_spec = DesignSpec(
        project_name="la_eye",
        circuit_type="limiting_amp",
        metric_extractors=[
            MetricExtractorSpec(
                name="eye_h_v",
                kind="tran_eye_height_v",
                signal="vod",
                options={"ui_s": ui_s, "t_start_s": 2 * ui_s},
            ),
            MetricExtractorSpec(
                name="eye_w_s",
                kind="tran_eye_width_s",
                signal="vod",
                options={"ui_s": ui_s, "t_start_s": 2 * ui_s},
            ),
        ],
    )
    eye_dig = analyze_generic_psf(eye_dir, eye_spec)
    assert eye_dig.metrics["eye_h_v"] is not None and 0.72 < eye_dig.metrics["eye_h_v"] <= 0.80
    assert eye_dig.metrics["eye_w_s"] is not None and 60e-12 < eye_dig.metrics["eye_w_s"] < 100e-12


# ---------------------------------------------------------------------------
# 4. Custom measure.py Analyzer, Pareto Conflict Detection & Dynamic Ledger
# ---------------------------------------------------------------------------


class _FakeRCTradeoffPoolSim:
    """Fake SpectrePool simulator modeling a strict RC Gain-vs-Bandwidth Pareto wall."""

    def run_parallel(self, tasks: list[tuple[Path, dict[str, Any]]], max_workers: int = 4) -> list[Any]:
        import re

        results: list[Any] = []
        for deck_path, _ in tasks:
            text = deck_path.read_text(encoding="utf-8")
            m_r = re.search(r"r_load=([0-9.eE+-]+[a-zA-Z]?)", text)
            from analog_agent.bridge.pdk import parse_eng

            r_load = parse_eng(m_r.group(1)) if m_r else 2e3
            out_raw = deck_path.parent / "raw"
            out_raw.mkdir(parents=True, exist_ok=True)
            # Store synthetic summary consumed by custom measure.py
            gm = 4.0e-3
            c_load = 200e-15
            gain_db = 20.0 * math.log10(gm * r_load)
            bw_hz = 1.0 / (2.0 * math.pi * r_load * c_load)
            (out_raw / "summary.json").write_text(
                json.dumps({"gain_db": gain_db, "bw_3db_hz": bw_hz, "p_dc_w": 1.2e-3}),
                encoding="utf-8",
            )
            results.append(SimpleNamespace(ok=True, errors=[], metadata={"output_dir": str(out_raw)}))
        return results


def test_custom_measure_py_pareto_conflict_and_dynamic_ledger(tmp_path: Path) -> None:
    proj = tmp_path / "rc_amp_proj"
    ledger = ProjectLedger(proj)
    ledger.ensure_dirs()

    # Custom project-local measure.py plugin
    (proj / "measure.py").write_text(
        """import json
from pathlib import Path

def analyze(raw_dir: Path, spec):
    data = json.loads((raw_dir / "summary.json").read_text(encoding="utf-8"))
    return {"metrics": data, "diagnostics": ["custom measure.py active"]}
""",
        encoding="utf-8",
    )

    run_rel = "netlist/runs/run_base.scs"
    (proj / run_rel).write_text(
        "simulator lang=spectre\nparameters r_load=2k\n",
        encoding="utf-8",
    )

    spec = DesignSpec(
        project_name="rc_amp_proj",
        circuit_type="cs_resistive_amp",
        run_netlist=run_rel,
        parameters=[
            ParameterSpec(name="r_load", min_val=500.0, max_val=20e3, grid=10.0, unit="Ohm", cdf_targets=["R_LOAD:r"]),
        ],
        # Impossible simultaneous targets for fixed gm=4mS, C=200fF (GBW=3.18 GHz, but 26dB*500MHz requires ~10 GHz)
        constraints=[
            SpecConstraint(metric="gain_db", op=">=", target=26.0, hard=True, unit="dB"),
            SpecConstraint(metric="bw_3db_hz", op=">=", target=500e6, hard=True, unit="Hz"),
        ],
        objective_metric="p_dc_w",
        objective_sense="min",
        initial_params={"r_load": 2e3},
    )
    ledger.save_spec(spec)

    probe = run_sensitivity_probe(
        _FakeRCTradeoffPoolSim(),
        proj / run_rel,
        spec,
        spec.initial_params,
        proj / "runs" / "sens_001",
        project_dir=proj,
    )
    assert len(probe["pareto_conflicts"]) == 1
    assert "Pareto wall" in probe["pareto_conflicts"][0]
    assert "r_load" in probe["pareto_conflicts"][0]
    assert "custom measure.py active" in probe["baseline_digest"]["diagnostics"]

    # Verify that adding an orthogonal knob (gm_boost improving gain WITHOUT hurting bw) clears the Pareto wall
    no_wall = detect_pareto_conflicts(
        [
            *probe["rows"],
            {
                "param": "w_in",
                "rel_delta_param": 0.15,
                "elasticities": {"gain_db": 0.85, "bw_3db_hz": 0.0},
                "metric_deltas": {"gain_db": 2.1, "bw_3db_hz": 0.0},
            },
        ],
        [SpecMargin.model_validate(m) for m in probe["baseline_digest"]["margins"]],
    )
    assert no_wall == []

    # Verify dynamic Markdown history table renders circuit-specific columns & units
    raw_dir = proj / "runs" / "sens_001" / "00___baseline__" / "raw"
    dig = analyze_circuit_raw(raw_dir, spec, sim_ok=True, project_dir=proj)
    ledger.append_record(
        IterationRecord(
            iter_id=1,
            phase="smoke",
            params={"r_load": 2e3},
            rationale="Initial RC baseline",
            sim_ok=True,
            digest=dig,
        )
    )
    table = ledger.format_history_table()
    assert "| gain_db | bw_3db_hz | p_dc_w |" in table
    assert "18.06dB" in table
    assert "ratio_error_pct" not in table


# ---------------------------------------------------------------------------
# 5. Generic cdf_targets Resolution (SilTerra + TSMC Multi-Flavor MOS + Passives)
# ---------------------------------------------------------------------------


class _FakeSilterraClient:
    class symbol:
        @staticmethod
        def read_ports(lib: str, cell: str, view: str = "symbol") -> dict[str, Any]:
            return {"termOrder": ["D", "G", "S", "B"], "terms": []}

    def execute_skill(self, skill_code: str, timeout: float = 30.0) -> VirtuosoResult:
        return VirtuosoResult(
            status=ExecutionStatus.SUCCESS,
            output=(
                '(("model" "Model Name" "nil" "nm_hpl") '
                '("fingerWidth" "Finger Width" t "2u") '
                '("totalWidth" "Total Width" t "2u") '
                '("fingerLength" "Finger Length" t "130n") '
                '("numFinger" "Number of Fingers" t "1") '
                '("m" "Multiplier" t "1"))'
            ),
        )


def test_generic_cdf_targets_multi_flavor_mos_and_passives() -> None:
    sil_dev = discover_pdk_device(_FakeSilterraClient(), "silterraC13", "nm_hpl")
    assert sil_dev.shorthand_map["wf"] == "fingerWidth"
    assert sil_dev.shorthand_map["w"] == "totalWidth"
    assert sil_dev.shorthand_map["l"] == "fingerLength"
    assert sil_dev.shorthand_map["nf"] == "numFinger"
    assert sil_dev.width_is_per_finger is False

    tsmc_pmos = PDKDeviceProfile(
        lib="tsmcN65",
        cell="pch",
        shorthand_map={"w": "w", "wf": "wf", "l": "l", "nf": "fingers", "m": "m"},
        width_is_per_finger=True,
    )
    pdk = PDKProfile(
        pdk_name="hybrid_test",
        lib="silterraC13",
        nmos=sil_dev,
        pmos=tsmc_pmos,
        devices={"nm_hpl": sil_dev, "pch": tsmc_pmos},
    )

    spec = DesignSpec(
        project_name="tia_hybrid",
        circuit_type="tia_siso",
        parameters=[
            ParameterSpec(
                name="wf_in",
                min_val=0.5e-6,
                max_val=20e-6,
                cdf_targets=["MN1@nm_hpl:wf", "MP_LOAD:wf"],
            ),
            ParameterSpec(
                name="nf_in",
                min_val=1,
                max_val=32,
                kind="int",
                cdf_targets=["MN1@nm_hpl:nf", "MP_LOAD:nf"],
            ),
            ParameterSpec(
                name="l_in",
                min_val=130e-9,
                max_val=1e-6,
                cdf_targets=["MN1@nm_hpl:l"],
            ),
            ParameterSpec(
                name="r_fb",
                min_val=200.0,
                max_val=20e3,
                cdf_targets=["R_FB:r"],
            ),
            ParameterSpec(
                name="l_pk",
                min_val=0.1e-9,
                max_val=10e-9,
                cdf_targets=["L_PK:l"],
            ),
        ],
    )

    updates = resolve_cdf_updates_from_spec(
        spec,
        pdk,
        {"wf_in": 2.5e-6, "nf_in": 8, "l_in": 130e-9, "r_fb": 1.8e3, "l_pk": 1.5e-9},
    )
    assert updates["MN1"] == {"fingerWidth": "2.5u", "numFinger": "8", "fingerLength": "130n"}
    # On TSMC-style width_is_per_finger=True, logical :wf maps safely to per-finger 'w' (not total-width 'wf')
    assert updates["MP_LOAD"] == {"w": "2.5u", "fingers": "8"}
    assert updates["R_FB"] == {"r": "1.8k"}
    assert updates["L_PK"] == {"l": "1.5n"}


# ---------------------------------------------------------------------------
# 6. Registered Console Entrypoint (`analog-agent`) Subprocess Test
# ---------------------------------------------------------------------------


def test_cli_init_and_verify_custom_circuit_subprocess(tmp_path: Path) -> None:
    exe = shutil.which("analog-agent") or str(Path(sys.executable).with_name("analog-agent.exe"))
    if not Path(exe).exists():
        exe = str(Path(sys.executable).with_name("analog-agent"))
    assert Path(exe).exists(), f"Registered console script analog-agent not found near {sys.executable}"

    proj_dir = tmp_path / "ota_5t_cli_demo"
    init_proc = subprocess.run(
        [exe, "init-project", str(proj_dir), "--circuit", "ota_5t", "--vdd", "1.2"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert init_proc.returncode == 0, init_proc.stderr
    init_payload = json.loads(init_proc.stdout)
    assert init_payload["ok"] is True
    assert init_payload["circuit_type"] == "ota_5t"

    verify_proc = subprocess.run(
        [exe, "verify", str(proj_dir), "--skip-sim"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert verify_proc.returncode == 0, verify_proc.stderr
    verify_payload = json.loads(verify_proc.stdout)
    assert verify_payload["ok"] is True


# ---------------------------------------------------------------------------
# 7. Physical Health Metrics (Total Active Gate Area, Min Vds Margin mV, SVS, Structured Diagnostics)
# ---------------------------------------------------------------------------


def test_physical_health_metrics_svs_and_structured_diagnostics(tmp_path: Path) -> None:
    raw_dir = tmp_path / "health.raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    (raw_dir / "dcOp.dc").write_text(
        """HEADER
"PSFversion" "1.00"
TYPE
"V" FLOAT DOUBLE
"I" FLOAT DOUBLE
VALUE
"vout" "V" 0.60
"V_VDD:p" "I" -1.0e-4
END
""",
        encoding="utf-8",
    )
    # MN_IN in triode (region=1, vds=0.10 < vdsat=0.18 => sat_margin=-80mV), MP_LOAD in sat (margin=200mV)
    (raw_dir / "dcOpInfo.info").write_text(
        """HEADER
"PSFversion" "1.00"
TYPE
"bsim_op" STRUCT(
  "region" INT BYTE
  "ids" FLOAT DOUBLE
  "vgs" FLOAT DOUBLE
  "vth" FLOAT DOUBLE
  "vds" FLOAT DOUBLE
  "vdsat" FLOAT DOUBLE
  "gm" FLOAT DOUBLE
  "gds" FLOAT DOUBLE
  "weff" FLOAT DOUBLE
  "leff" FLOAT DOUBLE
)
VALUE
"I_DUT.MN_IN" "bsim_op" ( 1 1.0e-4 0.55 0.35 0.10 0.18 1.2e-3 2.0e-4 8.0e-6 1.8e-7 )
"I_DUT.MP_LOAD" "bsim_op" ( 2 1.0e-4 -0.55 -0.35 -0.40 -0.20 1.0e-3 1.0e-5 1.6e-5 1.8e-7 )
END
""",
        encoding="utf-8",
    )

    spec = DesignSpec(
        project_name="health_check",
        circuit_type="common_source_amp",
        vdd_v=1.2,
        device_roles=[
            DeviceRoleSpec(inst="MN_IN", expected_region="saturation", min_sat_margin_v=0.05),
            DeviceRoleSpec(inst="MP_LOAD", expected_region="saturation", min_sat_margin_v=0.05),
        ],
        metric_extractors=[
            MetricExtractorSpec(name="p_dc_w", kind="dc_power_w", signal="V_VDD:p"),
            MetricExtractorSpec(name="v_out_dc_v", kind="dc_scalar", signal="vout"),
            MetricExtractorSpec(
                name="v_swing_v",
                kind="expr",
                options={"formula": "min(v_out_dc_v, 1.2 - v_out_dc_v) * 2.0"},
            ),
        ],
        constraints=[
            SpecConstraint(metric="p_dc_w", op="<=", target=1.5e-4, hard=True, unit="W"),
            SpecConstraint(metric="v_swing_v", op=">=", target=0.5, hard=True, unit="V"),
            SpecConstraint(metric="min_sat_margin_v", op=">=", target=0.05, hard=True, unit="V"),
        ],
        objective_metric="p_dc_w",
        objective_sense="min",
    )
    dig = analyze_generic_psf(raw_dir, spec)
    assert dig.sim_ok is True
    assert dig.all_hard_passed is False
    # Total active gate area = (8u*180n + 16u*180n) = 4.32 um^2
    assert dig.total_gate_area_um2 is not None and abs(dig.total_gate_area_um2 - 4.32) < 1e-6
    assert dig.metrics["total_gate_area_um2"] == dig.total_gate_area_um2
    # Min saturation margin = min(-80 mV, +200 mV) = -80 mV
    assert dig.min_vds_margin_mv is not None and abs(dig.min_vds_margin_mv - (-80.0)) < 1e-6
    assert dig.svs > 0.0
    # Structured diagnostics pinpoint both MN_IN leaving saturation AND min_sat_margin_v spec failure
    assert any(d.kind == "transistor_region" and d.target == "MN_IN" for d in dig.structured_diagnostics)
    assert any(d.kind == "spec_violation" and d.target == "min_sat_margin_v" for d in dig.structured_diagnostics)


def test_total_gate_area_matches_reference_baseline_across_all_benchmarks() -> None:
    import yaml

    repo_root = Path(__file__).resolve().parents[1]
    for spec_path in sorted((repo_root / "benchmarks").glob("tier*/*/spec.yaml")):
        raw = yaml.safe_load(spec_path.read_text(encoding="utf-8"))
        spec = DesignSpec.model_validate(raw)
        assert spec.reference_baseline is not None
        computed = compute_total_gate_area_um2(
            [], spec, params=spec.reference_baseline.params, project_dir=spec_path.parent
        )
        assert computed is not None
        assert abs(computed - spec.reference_baseline.area_ref_um2) < 1e-4, (
            f"{spec.project_name}: computed {computed} != ref {spec.reference_baseline.area_ref_um2}"
        )


def test_physics_guidance_pareto_and_duplicate_proposal_memory(tmp_path: Path) -> None:
    from tests._mock_circuits import load_benchmark_spec, make_physics_evaluator

    spec, bench_dir = load_benchmark_spec("tier1", "common_source")
    eval_fn = make_physics_evaluator(spec, bench_dir)
    bad_params = dict(spec.initial_params)
    bad_params["l_in"] = 80e-9
    bad_params["v_bp"] = 0.40
    dig = eval_fn(bad_params, "bad_point")

    # Provide synthetic opposing sensitivity row to confirm Pareto guidance integration
    sens_rows = [
        {
            "param": "l_in",
            "rel_delta_param": 0.15,
            "elasticities": {"gain_db": 0.9, "p_dc_w": 0.8, "ugbw_hz": -0.9},
            "metric_deltas": {"gain_db": 2.0, "p_dc_w": 1e-4, "ugbw_hz": -20e6},
        }
    ]
    guidance = generate_physics_guidance(dig, spec, sensitivity_rows=sens_rows)
    assert guidance["primary_target"] != ""
    assert len(guidance["recommendations"]) >= 1
    assert any("gm" in r["physics_rule"].lower() or "vdsat" in r["physics_rule"].lower() for r in guidance["recommendations"])

    # Verify ledger duplicate-proposal memory guard catches identical candidates
    ledger = ProjectLedger(tmp_path / "mem_proj")
    ledger.save_spec(spec)
    ledger.append_record(
        IterationRecord(iter_id=1, phase="physics", params=bad_params, sim_ok=True, digest=dig)
    )
    is_dup, prior_id = ledger.is_redundant_proposal(bad_params)
    assert is_dup is True and prior_id == 1

    fresh = dict(bad_params)
    fresh["l_in"] = 200e-9
    is_dup_fresh, _ = ledger.is_redundant_proposal(fresh)
    assert is_dup_fresh is False
    assert "Total iterations: 1" in ledger.summarize_trial_memory()
