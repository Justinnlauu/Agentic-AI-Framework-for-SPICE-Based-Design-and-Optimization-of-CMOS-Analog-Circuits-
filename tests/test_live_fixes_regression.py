"""Offline regression tests covering all 5 production bugs discovered during live
Cadence Virtuoso IC6.1.8 (commercial 130 nm PAS PDK) + Spectre 23.1 verification.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from virtuoso_bridge.models import ExecutionStatus, VirtuosoResult

from analog_agent.analysis.metrics import (
    _discover_mos_prefixes,
    extract_all_transistor_ops,
)
from analog_agent.bridge.backannotate import (
    _check_readback_consistency,
    _needs_pas_cdf_refresh,
    sync_params_to_schematic,
)
from analog_agent.bridge.runner import evaluate_point
from analog_agent.circuits.current_mirror import (
    analyze_current_mirror,
    build_current_mirror_schematic,
    default_current_mirror_spec,
)
from analog_agent.schemas import DeviceRoleSpec, PDKDeviceProfile, PDKProfile


def test_subcircuit_wrapped_foundry_mos_op_extraction() -> None:
    """Foundry macro-models (e.g. SilTerra `.mint`, TSMC `.m1`) wrap core BSIM devices
    one hierarchy level beneath the schematic instance name.
    """
    op_data: dict[str, Any] = {
        # Subcircuit-wrapped commercial PDK MOS instances
        "I_MIRROR.M_REF.mint:region": 2.0,
        "I_MIRROR.M_REF.mint:vds": 0.461,
        "I_MIRROR.M_REF.mint:vdsat": 0.106,
        "I_MIRROR.M_REF.mint:vgs": 0.461,
        "I_MIRROR.M_REF.mint:vth": 0.312,
        "I_MIRROR.M_REF.mint:ids": 50.0e-6,
        "I_MIRROR.M_REF.mint:gm": 650.4e-6,
        "I_MIRROR.M_REF.mint:gds": 10.07e-6,
        "I_MIRROR.M_OUT.mint:region": 2.0,
        "I_MIRROR.M_OUT.mint:vds": 0.600,
        "I_MIRROR.M_OUT.mint:vdsat": 0.106,
        "I_MIRROR.M_OUT.mint:vgs": 0.461,
        "I_MIRROR.M_OUT.mint:vth": 0.312,
        "I_MIRROR.M_OUT.mint:ids": 51.2e-6,
        "I_MIRROR.M_OUT.mint:gm": 664.9e-6,
        "I_MIRROR.M_OUT.mint:gds": 8.54e-6,
        # Secondary parasitic device inside M_REF subckt (must not steal match from core mint)
        "I_MIRROR.M_REF.d_sub:region": 0.0,
        "I_MIRROR.M_REF.d_sub:ic": 1e-12,
    }
    roles = [
        DeviceRoleSpec(inst="M_REF", expected_region="saturation", min_sat_margin_v=0.05),
        DeviceRoleSpec(inst="M_OUT", expected_region="saturation", min_sat_margin_v=0.05),
    ]
    ops, min_sat, diags = extract_all_transistor_ops(op_data, roles)
    assert len(ops) == 2
    assert {t.inst for t in ops} == {"M_REF", "M_OUT"}
    assert all(t.region == 2 and t.role_ok is True for t in ops)
    assert min_sat is not None and abs(min_sat - 0.355) < 1e-3
    assert diags == []

    # Verify M_REF does not falsely match M_REF2
    op_alias = {"I_DUT.M_REF2.m1:region": 2.0, "I_DUT.M_REF2.m1:vds": 0.5, "I_DUT.M_REF2.m1:vdsat": 0.1}
    ops2, _, _ = extract_all_transistor_ops(op_alias, [DeviceRoleSpec(inst="M_REF")])
    m_ref = next(t for t in ops2 if t.inst == "M_REF")
    assert m_ref.region is None


def test_bjt_region_keys_excluded_from_mos_discovery() -> None:
    """PNP/NPN BJTs emit `:region` in Spectre dcOpInfo and must not be treated as MOSFETs."""
    op_data = {
        "I_DUT.MN_A1:region": 2.0,
        "I_DUT.MN_A1:vds": 0.45,
        "I_DUT.MN_A1:vdsat": 0.12,
        "I_DUT.Q_1:region": 1.0,
        "I_DUT.Q_1:vbe": 0.68,
        "I_DUT.Q_1:ic": 10e-6,
        "I_DUT.Q_N:region": 1.0,
        "I_DUT.Q_N:vbe": 0.62,
        "I_DUT.Q_N:vce": 0.70,
    }
    discovered = _discover_mos_prefixes(op_data)
    assert discovered == ["I_DUT.MN_A1"]


def test_analyze_current_mirror_parses_subckt_wrapped_psf(tmp_path: Path) -> None:
    """analyze_current_mirror must cleanly parse subckt-wrapped PDK MOS keys via extract_all_transistor_ops."""
    raw_dir = tmp_path / "run.raw"
    raw_dir.mkdir(parents=True)
    (raw_dir / "dcOp.dc").write_text(
        'HEADER\n"PSFversion" "1.00"\nTYPE\n"V" FLOAT DOUBLE\n"I" FLOAT DOUBLE\nVALUE\n'
        '"iref_node" 0.461\n"out_node" 0.600\n"V_OUT:p" -5.02e-5\n"I_REF:p" 5.0e-5\nEND\n',
        encoding="utf-8",
    )
    (raw_dir / "dcOpInfo.info").write_text(
        'HEADER\n"PSFversion" "1.00"\nTYPE\n"V" FLOAT DOUBLE\nVALUE\n'
        '"I_MIRROR.M_REF.mint:region" 2.0\n"I_MIRROR.M_REF.mint:vds" 0.461\n"I_MIRROR.M_REF.mint:vdsat" 0.106\n'
        '"I_MIRROR.M_REF.mint:ids" 5.0e-5\n"I_MIRROR.M_REF.mint:gm" 6.5e-4\n"I_MIRROR.M_REF.mint:gds" 1.0e-5\n'
        '"I_MIRROR.M_OUT.mint:region" 2.0\n"I_MIRROR.M_OUT.mint:vds" 0.600\n"I_MIRROR.M_OUT.mint:vdsat" 0.106\n'
        '"I_MIRROR.M_OUT.mint:ids" 5.02e-5\n"I_MIRROR.M_OUT.mint:gm" 6.6e-4\n"I_MIRROR.M_OUT.mint:gds" 8.5e-6\n'
        'END\n',
        encoding="utf-8",
    )
    spec = default_current_mirror_spec("cm_subckt", vdd_v=1.2, i_ref_a=50e-6)
    dig = analyze_current_mirror(raw_dir, spec, sim_ok=True)
    assert dig.metrics["min_sat_margin_v"] is not None
    assert abs(dig.metrics["min_sat_margin_v"] - 0.355) < 1e-3
    assert len(dig.transistors) == 2
    assert all(t.region == 2 for t in dig.transistors)


def test_pas_cdf_refresh_and_stale_total_width_detection() -> None:
    """PAS PDKs must run PasCdfFormInit on iCDF and catch stale totalWidth != fingerWidth * numFinger."""
    pas_dev = PDKDeviceProfile(
        lib="foundry130",
        cell="nm_hp",
        terminals=["B", "D", "G", "S"],
        editable_cdf={
            "fingerWidth": "Finger Width",
            "fingerLength": "Finger Length",
            "numFinger": "Number of Fingers",
            "m": "Multiplier",
        },
        readonly_cdf=["totalWidth", "pasUpdateParamList", "as", "ad", "ps", "pd"],
        shorthand_map={"w": "totalWidth", "wf": "fingerWidth", "l": "fingerLength", "nf": "numFinger", "m": "m"},
        width_is_per_finger=False,
        model_name="nm_hp",
    )
    pdk = PDKProfile(pdk_name="foundry130", lib="foundry130", nmos=pas_dev, devices={"nm_hp": pas_dev})
    spec = default_current_mirror_spec("cm_pas")

    assert _needs_pas_cdf_refresh("M_REF", spec, pdk, {"fingerWidth": "1u", "numFinger": "2"}) is True

    # Stale readback must be flagged!
    mismatches, derived = _check_readback_consistency(
        {"M_REF": {"fingerWidth": "1u", "fingerLength": "230n", "numFinger": "2"}},
        {"M_REF": {"fingerWidth": "1u", "fingerLength": "230n", "numFinger": "2", "totalWidth": "4u"}},
    )
    assert len(derived) == 1
    assert "totalWidth" in derived[0]

    # Consistent readback must pass cleanly!
    mismatches_ok, derived_ok = _check_readback_consistency(
        {"M_REF": {"fingerWidth": "1u", "fingerLength": "230n", "numFinger": "2"}},
        {"M_REF": {"fingerWidth": "1u", "fingerLength": "230n", "numFinger": "2", "totalWidth": "2u"}},
    )
    assert mismatches_ok == []
    assert derived_ok == []

    # Verify sync_params_to_schematic invokes PasCdfFormInit on PAS PDK and fails check_ok if stale
    class _FakePasClient:
        def __init__(self, total_width_rb: str) -> None:
            self.skills: list[str] = []
            self._tw = total_width_rb
            self.schematic = SimpleNamespace(
                check_and_save=lambda lib, cell: SimpleNamespace(ok=True, status="saved", check_error_count=0, check_warning_count=0),
                read=lambda lib, cell, include_param_evidence=False: {
                    "instances": [
                        {"name": "M_REF", "params": {"fingerWidth": "1u", "fingerLength": "230n", "numFinger": "2", "totalWidth": self._tw}},
                        {"name": "M_OUT", "params": {"fingerWidth": "1u", "fingerLength": "230n", "numFinger": "2", "totalWidth": self._tw}},
                    ]
                },
            )

        def open_window(self, lib: str, cell: str, view: str = "schematic") -> VirtuosoResult:
            return VirtuosoResult(status=ExecutionStatus.SUCCESS, output="t")

        def execute_skill(self, code: str, timeout: float = 30.0) -> VirtuosoResult:
            self.skills.append(code)
            return VirtuosoResult(status=ExecutionStatus.SUCCESS, output="t")

    c_good = _FakePasClient("2u")
    res_good = sync_params_to_schematic(
        c_good, "workLib", "cm_pas", spec, pdk,
        {"w_unit": 1e-6, "l_mir": 230e-9, "nf_ref": 2, "nf_out": 2},
    )
    assert res_good["check_ok"] is True
    assert res_good["pas_refreshed"] == ["M_REF", "M_OUT"]
    assert res_good["readback_mismatches"] == []
    assert any("PasCdfFormInit" in sk for sk in c_good.skills)

    c_stale = _FakePasClient("4u")
    res_stale = sync_params_to_schematic(
        c_stale, "workLib", "cm_pas", spec, pdk,
        {"w_unit": 1e-6, "l_mir": 230e-9, "nf_ref": 2, "nf_out": 2},
    )
    assert res_stale["check_ok"] is False
    assert len(res_stale["readback_mismatches"]) == 2


def test_build_current_mirror_schematic_uses_topology_builder() -> None:
    """Both 2T and Cascode schematic builders must emit TopologySchematicBuilder SKILL with PasCdfFormInit."""
    pas_dev = PDKDeviceProfile(
        lib="foundry130",
        cell="nm_hp",
        terminals=["B", "D", "G", "S"],
        editable_cdf={
            "fingerWidth": "Finger Width",
            "fingerLength": "Finger Length",
            "numFinger": "Number of Fingers",
        },
        readonly_cdf=["totalWidth", "pasUpdateParamList"],
        shorthand_map={"w": "totalWidth", "wf": "fingerWidth", "l": "fingerLength", "nf": "numFinger", "m": "m"},
        width_is_per_finger=False,
        model_name="nm_hp",
    )
    pdk = PDKProfile(pdk_name="foundry130", lib="foundry130", nmos=pas_dev, devices={"nm_hp": pas_dev})

    loaded_scripts: list[str] = []

    class _FakeClient:
        schematic = SimpleNamespace(
            check_and_save=lambda lib, cell: SimpleNamespace(ok=True, status="saved", check_error_count=0, check_warning_count=0)
        )

        def execute_skill(self, code: str) -> VirtuosoResult:
            return VirtuosoResult(status=ExecutionStatus.SUCCESS, output="nil")

        def load_il(self, path: str) -> VirtuosoResult:
            loaded_scripts.append(Path(path).read_text(encoding="utf-8"))
            return VirtuosoResult(status=ExecutionStatus.SUCCESS, output="t")

    for ctype in ("current_mirror_2t", "current_mirror_cascode"):
        spec = default_current_mirror_spec(f"test_{ctype}", circuit_type=ctype)
        out = build_current_mirror_schematic(_FakeClient(), "workLib", f"cell_{ctype}", spec, pdk, spec.initial_params, replace=True)
        assert out["check_ok"] is True
        assert out["errors"] == 0

    assert len(loaded_scripts) == 2
    assert "PasCdfFormInit" in loaded_scripts[0]
    assert "vbTopoWireTerms" in loaded_scripts[0]
    assert "M_CAS_REF" in loaded_scripts[1] and "M_CAS_OUT" in loaded_scripts[1]


def test_evaluate_point_retries_transient_windows_file_lock(tmp_path: Path) -> None:
    """evaluate_point must retry once on transient PermissionError (Windows WinError 5/32)."""
    deck = tmp_path / "run_base.scs"
    deck.write_text("simulator lang=spectre\nparameters w_unit=2u l_mir=200n nf_ref=2 nf_out=2\n", encoding="utf-8")
    spec = default_current_mirror_spec("cm_retry")

    calls = {"n": 0}

    class _FlakySim:
        def __init__(self) -> None:
            self.work_dir = tmp_path / "raw"

        def run_simulation(self, *_args: Any, **_kwargs: Any) -> Any:
            calls["n"] += 1
            if calls["n"] == 1:
                raise PermissionError("[WinError 5] Access is denied")
            return SimpleNamespace(ok=False, raw_dir=self.work_dir, errors=["mock_stop"], metadata={})

    sim_res, _dig, _sha, _dk = evaluate_point(
        _FlakySim(), deck, spec, spec.initial_params, tmp_path / "run1"
    )
    assert calls["n"] == 2
    assert sim_res.ok is False


def test_all_eight_benchmark_decks_pass_gate_2a_netlist_lint() -> None:
    """All 8 Tier 1-3 benchmark DUT and TB netlists must pass Gate 2A lint with zero errors."""
    repo_root = Path(__file__).resolve().parents[1]
    checker = repo_root / "skills" / "netlist" / "scripts" / "check_spectre_netlist.py"
    assert checker.is_file()

    bench_dirs = sorted((repo_root / "benchmarks").glob("tier*/*/spec.yaml"))
    assert len(bench_dirs) == 8

    for spec_path in bench_dirs:
        bdir = spec_path.parent
        for sub, mode in (("dut", "dut"), ("tb", "tb")):
            for scs in sorted((bdir / "netlist" / sub).glob("*.scs")):
                proc = subprocess.run(
                    [sys.executable, str(checker), str(scs), "--mode", mode, "--format", "json"],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                parsed = json.loads(proc.stdout) if proc.stdout.strip().startswith(("[", "{")) else []
                issues = parsed if isinstance(parsed, list) else parsed.get("issues", [])
                errors = [i for i in issues if isinstance(i, dict) and i.get("severity") == "error"]
                assert errors == [], f"Gate 2A lint errors in {scs}: {errors}"


def test_nda_safe_model_overlay_replaces_placeholders_without_mutating_source(tmp_path: Path) -> None:
    """render_run_deck with model_includes + model_aliases must strip placeholder models and
    alias devices strictly inside out_dir without altering source benchmark files.
    """
    from analog_agent.bridge.runner import load_model_overlay, render_run_deck

    src_dir = tmp_path / "bench"
    (src_dir / "netlist" / "dut").mkdir(parents=True)
    (src_dir / "netlist" / "runs").mkdir(parents=True)
    dut = src_dir / "netlist" / "dut" / "bg.scs"
    dut.write_text("subckt bg (vref vss)\n  Q_1 (vss vss vref) pnp_sub m=1\nends bg\n", encoding="utf-8")
    run_tpl = src_dir / "netlist" / "runs" / "run_base.scs"
    run_tpl.write_text(
        'simulator lang=spectre\nparameters w_unit=2u\n'
        'model nch bsim4 type=n\nmodel pch bsim4 type=p\nmodel pnp_sub bjt type=pnp\n'
        'include "../dut/bg.scs"\n',
        encoding="utf-8",
    )
    overlay = tmp_path / "overlay.yaml"
    overlay.write_text(
        'model_includes:\n'
        '  - \'include "/pdk/generic65/models.scs" section=tt\'\n'
        'model_aliases:\n'
        '  pnp_sub: pnp2\n',
        encoding="utf-8",
    )
    inc, aliases = load_model_overlay(overlay)
    spec = default_current_mirror_spec("cm_ov")
    out_dir = tmp_path / "out"
    deck, staged, _sha = render_run_deck(
        run_tpl, spec.initial_params, spec.parameters, out_dir, model_includes=inc, model_aliases=aliases
    )
    rendered = deck.read_text(encoding="utf-8")
    assert 'include "/pdk/generic65/models.scs" section=tt' in rendered
    assert "model nch bsim4" not in rendered
    assert "model pnp_sub bjt" not in rendered
    assert "pnp2" in (out_dir / "bg.scs").read_text(encoding="utf-8")
    # Source DUT must remain untouched
    assert "pnp_sub" in dut.read_text(encoding="utf-8")


def test_weak_inversion_saturation_and_spec_aligned_sat_margin() -> None:
    """Conducting weak-inversion saturation (region=3) with adequate Vds-Vdsat must pass saturation checks,
    and default_min_sat_margin_v=0.04 must honor 40 mV cascode specs without false Priority-1 errors.
    """
    from analog_agent.analysis.metrics import build_structured_diagnostics

    op_data = {
        "I_DUT.MN_INP:region": 3.0,
        "I_DUT.MN_INP:ids": 20e-6,
        "I_DUT.MN_INP:vds": 0.35,
        "I_DUT.MN_INP:vdsat": 0.11,
        "I_DUT.MP_CAS1:region": 2.0,
        "I_DUT.MP_CAS1:ids": 20e-6,
        "I_DUT.MP_CAS1:vds": -0.245,
        "I_DUT.MP_CAS1:vdsat": -0.200,
    }
    ops, min_sat, diags = extract_all_transistor_ops(op_data, default_min_sat_margin_v=0.04)
    assert len(ops) == 2
    assert all(t.role_ok is True for t in ops)
    assert min_sat is not None and abs(min_sat - 0.045) < 1e-3
    assert diags == []
    sdiags = build_structured_diagnostics(ops, [], default_min_sat_margin_v=0.04)
    assert sdiags == []

    # Cutoff (region=0) or triode (region=1) must still fail
    op_bad = {"I_DUT.MN_INP:region": 1.0, "I_DUT.MN_INP:ids": 20e-6, "I_DUT.MN_INP:vds": 0.05, "I_DUT.MN_INP:vdsat": 0.12}
    ops_bad, _, diags_bad = extract_all_transistor_ops(op_bad, default_min_sat_margin_v=0.04)
    assert ops_bad[0].role_ok is False
    assert len(diags_bad) == 1


def test_current_mirror_v_out_min_linear_interpolation(tmp_path: Path) -> None:
    """v_out_min_v must linearly interpolate between coarse dcSweep grid points."""
    raw_dir = tmp_path / "run.raw"
    raw_dir.mkdir(parents=True)
    (raw_dir / "dcOp.dc").write_text(
        'HEADER\n"PSFversion" "1.00"\nTYPE\n"V" FLOAT DOUBLE\n"I" FLOAT DOUBLE\nVALUE\n'
        '"V_OUT:p" -5.0e-5\n"I_REF:p" 5.0e-5\nEND\n',
        encoding="utf-8",
    )
    # 50 mV coarse sweep: at 0.25V err=4%, at 0.30V err=0% -> 2% crossing must interpolate to exactly 0.275V!
    (raw_dir / "dcSweep.dc").write_text(
        'HEADER\n"PSFversion" "1.00"\nTYPE\n"V" FLOAT DOUBLE\n"I" FLOAT DOUBLE\n'
        'SWEEP\n"v_out_bias" "V"\nTRACE\n"V_OUT:p" "I"\nVALUE\n'
        '"v_out_bias" 0.20\n"V_OUT:p" -4.5e-5\n'
        '"v_out_bias" 0.25\n"V_OUT:p" -4.8e-5\n'
        '"v_out_bias" 0.30\n"V_OUT:p" -5.0e-5\n'
        '"v_out_bias" 0.60\n"V_OUT:p" -5.0e-5\nEND\n',
        encoding="utf-8",
    )
    # default compliance_tol_pct=5.0%: 0.20V (err=10%) -> 0.25V (err=4%), 5% crossing = 0.20 + (5/6)*0.05 = 0.241667V
    spec = default_current_mirror_spec("cm_interp", vdd_v=1.2, i_ref_a=50e-6)
    dig = analyze_current_mirror(raw_dir, spec, sim_ok=True)
    assert dig.metrics["v_out_min_v"] is not None
    assert abs(dig.metrics["v_out_min_v"] - (0.20 + (5.0 / 6.0) * 0.05)) < 1e-4


def test_ledger_rank_key_prioritizes_l1_svs_before_l2_total_violation() -> None:
    """ProjectLedger._rank_key must prefer lower L1 SVS even if L2 total_violation is slightly higher."""
    from analog_agent.optimizer.ledger import ProjectLedger
    from analog_agent.schemas import AnalysisDigest, IterationRecord

    r_two_fails = IterationRecord(
        iter_id=1,
        params={"x": 1.0},
        sim_ok=True,
        digest=AnalysisDigest(circuit_type="test", sim_ok=True, all_hard_passed=False, svs=0.0608, total_violation=0.0045, scalar_score=4.5),
    )
    r_one_fail = IterationRecord(
        iter_id=2,
        params={"x": 2.0},
        sim_ok=True,
        digest=AnalysisDigest(circuit_type="test", sim_ok=True, all_hard_passed=False, svs=0.0492, total_violation=0.0048, scalar_score=4.8),
    )
    assert ProjectLedger._rank_key(r_one_fail) < ProjectLedger._rank_key(r_two_fails)


def test_stability_cascode_centering_adapts_to_measured_vth() -> None:
    """propose_stability_compensation_moves must adapt cascode bias targets to measured PDK vth_v."""
    from analog_agent.analysis.stability import propose_stability_compensation_moves
    from analog_agent.schemas import AnalysisDigest, DesignSpec, SpecMargin, TransistorOP
    import yaml

    repo_root = Path(__file__).resolve().parents[1]
    spec = DesignSpec.model_validate(
        yaml.safe_load((repo_root / "benchmarks/tier2/telescopic_ota/spec.yaml").read_text(encoding="utf-8"))
    )
    dig = AnalysisDigest(
        circuit_type=spec.circuit_type,
        sim_ok=True,
        all_hard_passed=False,
        svs=0.5,
        transistors=[
            TransistorOP(inst="MN_TAIL", region=2, vth_v=0.28, vds_v=0.14, vdsat_v=0.12, sat_margin_v=0.02),
            TransistorOP(inst="MP_LD1", region=2, vth_v=-0.30, vds_v=-0.20, vdsat_v=-0.15, sat_margin_v=0.05),
        ],
        margins=[SpecMargin(metric="min_sat_margin_v", op=">=", actual=0.02, target=0.04, normalized_violation=0.5, passed=False, hard=True)],
    )
    moves = propose_stability_compensation_moves(dig, spec, dict(spec.initial_params))
    assert moves, "Expected measured-Vth cascode centering move"
    cand, rationale, target = moves[0]
    assert target == "min_sat_margin_v"
    assert "Vtn=0.28V" in rationale
    assert cand["v_bn"] < spec.initial_params["v_bn"]
