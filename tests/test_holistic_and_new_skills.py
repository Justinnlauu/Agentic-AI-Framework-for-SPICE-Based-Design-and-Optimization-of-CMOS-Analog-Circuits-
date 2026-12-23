"""Unit and contract tests for the 3 new analog design skills & engines:
- `analog-holistic-ppa-headroom` (`holistic_health.py` + `analog-agent health-audit`)
- `analog-cmos-reference-sizing` (`cmos_references.py`)
- `analog-pvt-guardband-centering` (`guardband.py` + `analog-agent guardband-check`)
"""

from __future__ import annotations

import json
from pathlib import Path

import yaml

from analog_agent.analysis.cmos_references import (
    diagnose_cmos_reference,
    propose_cmos_reference_moves,
)
from analog_agent.analysis.holistic_health import (
    evaluate_holistic_health,
    propose_holistic_drawback_polish_moves,
)
from analog_agent.analysis.skill_eval import (
    audit_skill_contract,
    get_registered_cli_subcommands,
)
from analog_agent.bridge.suite_builders import (
    build_beta_multiplier_modular_plan,
    build_c11_subthreshold_2t_ref,
)
from analog_agent.cli import main as cli_main
from analog_agent.optimizer.guardband import (
    build_guardbanded_spec,
    compute_guardband_report,
)
from analog_agent.optimizer.ledger import ProjectLedger
from analog_agent.schemas import (
    AnalysisDigest,
    DesignSpec,
    IterationRecord,
    SpecMargin,
    PDKDeviceProfile,
    PDKProfile,
    TransistorOP,
)


def _load_suite_spec(rel: str) -> DesignSpec:
    repo = Path(__file__).resolve().parents[1]
    raw = yaml.safe_load((repo / "benchmarks" / "progressive_suite" / rel / "spec.yaml").read_text(encoding="utf-8"))
    return DesignSpec.model_validate(raw)


def test_three_creative_skills_pass_contract_audit_100() -> None:
    """All 3 newly added skills must score >= 95/100 on static/CLI contract audit."""
    repo = Path(__file__).resolve().parents[1]
    cli_cmds = get_registered_cli_subcommands()
    assert "health-audit" in cli_cmds
    assert "guardband-check" in cli_cmds

    for sname in (
        "analog-holistic-ppa-headroom",
        "analog-cmos-reference-sizing",
        "analog-pvt-guardband-centering",
    ):
        audit = audit_skill_contract(repo / "skills" / sname, valid_cli_cmds=cli_cmds)
        assert audit["frontmatter_ok"] is True, audit
        assert audit["broken_links"] == [], audit
        assert audit["invalid_cli_cmds"] == [], audit
        assert audit["contract_score"] >= 95.0, audit


def test_holistic_health_detects_drawbacks_and_proposes_targeted_polish() -> None:
    """Holistic health engine must flag cliff-edge headroom, area bloat, and bound hits, and reward clean designs."""
    spec = _load_suite_spec("03_amplifier_topologies/09_telescopic_cascode")
    params_brittle = dict(spec.initial_params)
    params_brittle["l_pload"] = 1.98e-6  # slammed near 2.0u upper bound

    brittle_dig = AnalysisDigest(
        circuit_type=spec.circuit_type,
        sim_ok=True,
        all_hard_passed=True,
        svs=0.0,
        min_vds_margin_mv=40.4,  # only +0.4 mV above 40 mV floor!
        total_gate_area_um2=220.0,  # bloated > 5x ref area!
        metrics={"gain_db": 55.2, "ugbw_hz": 85e6, "phase_margin_deg": 68.0, "p_dc_w": 4.3e-4, "v_swing_v": 0.5},
        margins=[
            SpecMargin(metric="gain_db", op=">=", actual=55.2, target=55.0, margin=0.2, passed=True, hard=True),
            SpecMargin(metric="min_sat_margin_v", op=">=", actual=0.0404, target=0.04, margin=0.0004, passed=True, hard=True),
        ],
        transistors=[
            TransistorOP(inst="MP_LD1", region=2, vds_v=-0.22, vdsat_v=-0.1796, sat_margin_v=0.0404, id_a=-100e-6, gm_s=1e-3),
            TransistorOP(inst="MN_TAIL", region=2, vds_v=0.20, vdsat_v=0.11, sat_margin_v=0.090, id_a=200e-6, gm_s=2e-3),
        ],
    )
    h_bad = evaluate_holistic_health(spec, params_brittle, brittle_dig, signoff={"retention_rate": 0.5})
    assert h_bad["dhs_score"] < 72.0
    assert any("headroom" in d.lower() for d in h_bad["drawbacks"])
    assert any("area bloat" in d.lower() for d in h_bad["drawbacks"])
    assert len(h_bad["slammed_bounds"]) >= 1

    moves = propose_holistic_drawback_polish_moves(brittle_dig, spec, params_brittle)
    assert len(moves) >= 2
    assert any("v_bpcas" in rat for _c, rat, _t in moves)
    assert any("area compression" in rat.lower() for _c, rat, _t in moves)

    # Clean, well-centered, generous-headroom design must score Grade A / A+ (>= 88)
    clean_dig = brittle_dig.model_copy(
        update={
            "min_vds_margin_mv": 92.0,
            "total_gate_area_um2": 34.0,
            "metrics": {"gain_db": 60.5, "ugbw_hz": 120e6, "phase_margin_deg": 78.0, "p_dc_w": 1.65e-4, "v_swing_v": 0.95},
            "margins": [
                SpecMargin(metric="gain_db", op=">=", actual=60.5, target=55.0, margin=5.5, passed=True, hard=True),
                SpecMargin(metric="min_sat_margin_v", op=">=", actual=0.092, target=0.04, margin=0.052, passed=True, hard=True),
            ],
        }
    )
    h_good = evaluate_holistic_health(spec, dict(spec.initial_params), clean_dig, signoff={"retention_rate": 1.0})
    assert h_good["dhs_score"] >= 88.0
    assert h_good["grade"] in ("A", "A+")
    assert h_good["drawbacks"] == []


def test_cmos_reference_sizing_moves_preserve_compact_area() -> None:
    """CMOS reference skill must propose analytical R_bias trim & area-neutral Zero-TC log-ratio moves."""
    bm_spec = _load_suite_spec("02_biasing_circuits/07_beta_multiplier")
    bm_dig = AnalysisDigest(
        circuit_type=bm_spec.circuit_type,
        sim_ok=True,
        all_hard_passed=False,
        svs=1.8,
        total_gate_area_um2=65.0,
        min_vds_margin_mv=90.0,
        metrics={"i_ref_a": 27e-6, "i_ref_err_pct": 35.0, "line_sens_pct_v": 15.0, "p_dc_w": 110e-6},
        margins=[
            SpecMargin(metric="i_ref_err_pct", op="<=", actual=35.0, target=10.0, margin=-25.0, passed=False, hard=True),
            SpecMargin(metric="line_sens_pct_v", op="<=", actual=15.0, target=12.0, margin=-3.0, passed=False, hard=True),
        ],
    )
    diag_bm = diagnose_cmos_reference(bm_dig, bm_spec, bm_spec.initial_params)
    assert diag_bm["kind"] == "beta_multiplier" and len(diag_bm["issues"]) >= 2
    bm_moves = propose_cmos_reference_moves(bm_dig, bm_spec, bm_spec.initial_params)
    assert any(c["r_bias"] > bm_spec.initial_params["r_bias"] for c, _r, t in bm_moves if t == "i_ref_err_pct")

    ref_spec = _load_suite_spec("04_final_benchmark/11_subthreshold_2t_ref")
    ref_dig = AnalysisDigest(
        circuit_type=ref_spec.circuit_type,
        sim_ok=True,
        all_hard_passed=False,
        svs=2.4,
        total_gate_area_um2=55.0,
        min_vds_margin_mv=250.0,
        metrics={"v_ref_v": 0.31, "temp_tc_ppm": 180.0, "line_reg_mv_v": 18.0, "p_dc_w": 1.2e-9},
        margins=[
            SpecMargin(metric="temp_tc_ppm", op="<=", actual=180.0, target=60.0, margin=-120.0, passed=False, hard=True),
            SpecMargin(metric="line_reg_mv_v", op="<=", actual=18.0, target=15.0, margin=-3.0, passed=False, hard=True),
        ],
    )
    ref_moves = propose_cmos_reference_moves(ref_dig, ref_spec, ref_spec.initial_params)
    assert len(ref_moves) >= 5
    # DIBL move must scale l_top and l_bot by identical ratio so (W/L)_top/(W/L)_bot is preserved
    dibl_cand = next(c for c, _r, t in ref_moves if t == "line_reg_mv_v")
    orig_ratio = (ref_spec.initial_params["w_top"] / ref_spec.initial_params["l_top"]) / (
        ref_spec.initial_params["w_bot"] / ref_spec.initial_params["l_bot"]
    )
    new_ratio = (dibl_cand["w_top"] / dibl_cand["l_top"]) / (dibl_cand["w_bot"] / dibl_cand["l_bot"])
    assert abs(new_ratio - orig_ratio) / orig_ratio < 0.02


def test_pvt_guardband_centering_and_cli_commands(tmp_path: Path, capsys) -> None:
    """Guardband engine and `health-audit` / `guardband-check` CLI subcommands must work end-to-end."""
    repo = Path(__file__).resolve().parents[1]
    spec = DesignSpec.model_validate(
        yaml.safe_load((repo / "benchmarks" / "tier2" / "miller_opamp" / "spec.yaml").read_text(encoding="utf-8"))
    )
    nom_dig = AnalysisDigest(
        circuit_type=spec.circuit_type,
        sim_ok=True,
        all_hard_passed=True,
        svs=0.0,
        min_vds_margin_mv=82.0,
        total_gate_area_um2=48.0,
        metrics={"gain_db": 60.2, "ugbw_hz": 78e6, "phase_margin_deg": 61.0, "p_dc_w": 260e-6, "v_swing_v": 0.95},
        margins=[
            SpecMargin(metric="gain_db", op=">=", actual=60.2, target=60.0, margin=0.2, passed=True, hard=True),
            SpecMargin(metric="phase_margin_deg", op=">=", actual=61.0, target=60.0, margin=1.0, passed=True, hard=True),
        ],
    )
    corners = [
        {"circuit": "miller_opamp", "corner": "tt_aps", "gain_db": 60.2, "phase_margin_deg": 61.0, "p_dc_w": 260e-6, "passed": True},
        {"circuit": "miller_opamp", "corner": "ss_85C", "gain_db": 58.4, "phase_margin_deg": 55.5, "p_dc_w": 210e-6, "passed": False},
        {"circuit": "miller_opamp", "corner": "ff_m40C", "gain_db": 61.1, "phase_margin_deg": 67.2, "p_dc_w": 310e-6, "passed": True},
    ]
    g_spec, rep = build_guardbanded_spec(spec, nom_dig, corners, safety_factor=1.15)
    assert rep["all_corners_passed"] is False
    g_gain = next(c.target for c in g_spec.constraints if c.metric == "gain_db")
    g_pm = next(c.target for c in g_spec.constraints if c.metric == "phase_margin_deg")
    assert g_gain > 61.8  # 60.0 + 1.15 * (60.2 - 58.4) = 62.07 dB
    assert g_pm > 66.0    # 60.0 + 1.15 * (61.0 - 55.5) = 66.325 deg

    # Exercise CLI `health-audit` and `guardband-check`
    proj = tmp_path / "miller_proj"
    ledger = ProjectLedger(proj)
    ledger.save_spec(spec)
    ledger.append_record(
        IterationRecord(
            iter_id=1,
            phase="smoke",
            params=dict(spec.initial_params),
            tunable_dim_D=spec.tunable_dim_d,
            rationale="init",
            targeted_metric="gain_db",
            sim_ok=True,
            digest=nom_dig,
        )
    )
    cj = tmp_path / "corners.json"
    cj.write_text(json.dumps(corners), encoding="utf-8")
    emitted = tmp_path / "guarded_spec.yaml"

    assert cli_main(["health-audit", str(proj)]) == 0
    out_health = json.loads(capsys.readouterr().out)
    assert out_health["dhs_score"] >= 80.0

    assert cli_main(["guardband-check", str(proj), "--corners-json", str(cj), "--emit-spec", str(emitted)]) == 0
    out_gb = json.loads(capsys.readouterr().out)
    assert emitted.is_file()
    assert out_gb["all_corners_passed"] is False


def test_modular_beta_multiplier_and_seok_2t_builders_emit_clean_skill() -> None:
    """3-module Beta-Multiplier and Seok grounded-gate 2T reference builders must emit clean Virtuoso SKILL."""
    dev_n = PDKDeviceProfile(lib="pdk65", cell="nch", shorthand_map={"w": "w", "l": "l", "nf": "fingers", "m": "m"}, width_is_per_finger=True)
    dev_p = PDKDeviceProfile(lib="pdk65", cell="pch", shorthand_map={"w": "w", "l": "l", "nf": "fingers", "m": "m"}, width_is_per_finger=True)
    pdk = PDKProfile(pdk_name="pdk65", lib="pdk65", nmos=dev_n, pmos=dev_p)

    bm_plan = build_beta_multiplier_modular_plan({})
    assert len(bm_plan.blocks) == 3
    for blk in bm_plan.blocks:
        assert blk.build_leaf_fn is not None
        sk = blk.build_leaf_fn("analog_suite_10", blk.cell_name, pdk, {}).emit_skill()
        assert "dbOpenCellViewByType" in sk and blk.cell_name in sk

    sk_2t = build_c11_subthreshold_2t_ref("analog_suite_10", "c11_subthreshold_2t_ref", pdk, {}).emit_skill()
    assert "M_TOP" in sk_2t and "M_BOT" in sk_2t and "VREF" in sk_2t
