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
