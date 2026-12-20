"""Offline tests for new CMOS analog skills, physics engines, quantitative scorecards, and CLI subcommands."""

from __future__ import annotations

import json
import math
import subprocess
import sys
from pathlib import Path

import pytest

from analog_agent.analysis.bandgap import diagnose_bandgap, propose_bandgap_moves
from analog_agent.analysis.gm_id import (
    compute_gm_id_operating_summary,
    synthesize_gm_id_initial_params,
)
from analog_agent.analysis.metrics import analyze_generic_psf
from analog_agent.analysis.noise_mismatch import (
    analyze_noise_and_matching,
    input_referred_thermal_noise_nv_rt_hz,
    pelgrom_current_mismatch_pct,
    pelgrom_vth_sigma_mv,
)
from analog_agent.analysis.report import (
    cliffs_delta,
    compute_analog_bench_score,
    generate_full_report,
    load_campaign_trials,
    normalized_auc_svs,
)
from analog_agent.analysis.skill_eval import (
    audit_skill_contract,
    evaluate_all_skills,
    get_registered_cli_subcommands,
    render_skill_evaluation_markdown,
)
from analog_agent.analysis.stability import (
    diagnose_stability,
    propose_stability_compensation_moves,
)
from analog_agent.circuits.physics_models import (
    ALL_BENCHMARK_PATHS,
    REPO_ROOT,
    load_benchmark_spec,
    make_physics_evaluator,
)
from analog_agent.optimizer.campaign import run_multi_trial_campaign
from analog_agent.schemas import DesignSpec, MetricExtractorSpec, SpecConstraint


def _analog_agent_exe() -> str:
    exe = Path(sys.executable).parent / ("analog-agent.exe" if sys.platform == "win32" else "analog-agent")
    assert exe.is_file(), f"Registered console entrypoint not found: {exe}"
    return str(exe)


def test_gm_id_synthesis_zero_baseline_across_all_8_circuits() -> None:
    passed = 0
    svs_vals = []
    for tier, cname in ALL_BENCHMARK_PATHS:
        spec, bdir = load_benchmark_spec(tier, cname)
        # Strip reference_baseline to prove synthesis never reads it
        spec_no_ref = spec.model_copy(update={"reference_baseline": None, "initial_params": {}})
        params, report = synthesize_gm_id_initial_params(spec_no_ref)
        assert report["used_reference_baseline"] is False
        assert set(params.keys()) == {p.name for p in spec.parameters}
        digest = make_physics_evaluator(spec, bdir)(params, "gm_id_init")
        svs_vals.append(digest.svs)
        if digest.all_hard_passed:
            passed += 1
        op_sum = compute_gm_id_operating_summary(digest, spec)
        assert op_sum["circuit_type"] == spec.circuit_type

    assert passed / len(ALL_BENCHMARK_PATHS) >= 0.75
    assert sum(svs_vals) / len(svs_vals) < 0.05


def test_stability_gain_margin_extractor_and_compensation_moves(tmp_path: Path) -> None:
    # Build synthetic 3-pole AC PSF fixture with known DC gain = 40 dB and known phase crossing at -180 deg
    # H(jw) = 100 / (1 + j f/1e4)^3 -> at f = sqrt(3)*1e4 Hz, phase = -180 deg, |H| = 100 / 8 = 12.5 => GM = -21.9 dB
    # Use H(jw) = 4 / (1 + j f/1e6)^3 -> at f = sqrt(3)*1e6, |H| = 4/8 = 0.5 => GM = +6.02 dB
    freqs = [10.0 ** (3.0 + i * 0.05) for i in range(101)]
    lines = [
        "HEADER",
        '"PSFversion" "1.00"',
        "TYPE",
        '"freq" FLOAT DOUBLE PROP( "units" "Hz" )',
        '"vout" COMPLEX DOUBLE PROP( "units" "V" )',
        "SWEEP",
        '"freq" "freq"',
        "TRACE",
        '"vout" "vout"',
        "VALUE",
    ]
    for f in freqs:
        s = 1j * (f / 1e6)
        h = 4.0 / ((1.0 + s) ** 3)
        lines.append(f'"freq" {f:.8e}')
        lines.append(f'"vout" ({h.real:.8e} {h.imag:.8e})')
    lines.append("END")
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    (raw_dir / "ac.ac").write_text("\n".join(lines) + "\n", encoding="utf-8")

    spec = DesignSpec(
        project_name="stab_unit",
        circuit_type="miller_opamp_2stage",
        metric_extractors=[
            MetricExtractorSpec(name="gain_db", kind="ac_gain_db", signal="vout"),
            MetricExtractorSpec(name="ugbw_hz", kind="ac_ugbw_hz", signal="vout"),
            MetricExtractorSpec(name="phase_margin_deg", kind="ac_phase_margin_deg", signal="vout"),
            MetricExtractorSpec(name="gain_margin_db", kind="ac_gain_margin_db", signal="vout"),
            MetricExtractorSpec(name="f_peak_hz", kind="ac_f_peak_hz", signal="vout"),
        ],
        constraints=[SpecConstraint(metric="gain_margin_db", op=">=", target=5.0)],
    )
    digest = analyze_generic_psf(raw_dir, spec, sim_ok=True)
    assert digest.metrics["gain_margin_db"] == pytest.approx(6.02, abs=0.4)
    assert digest.metrics["f_peak_hz"] is not None

    # Test stability compensation advisor on Miller op-amp with degraded Rz / Cc
    m_spec, m_bdir = load_benchmark_spec("tier2", "miller_opamp")
    bad_p = dict(m_spec.initial_params)
    bad_p["c_c"] = 0.25e-12
    bad_p["r_z"] = 6000.0
    bad_d = make_physics_evaluator(m_spec, m_bdir)(bad_p, "bad_pm")
    diag = diagnose_stability(bad_d, m_spec, bad_p)
    assert diag["stable"] is False
    moves = propose_stability_compensation_moves(bad_d, m_spec, bad_p)
    assert len(moves) >= 1
    new_d = make_physics_evaluator(m_spec, m_bdir)(moves[0][0], "fixed_pm")
    assert new_d.metrics["phase_margin_deg"] > bad_d.metrics["phase_margin_deg"]


def test_bandgap_analytical_trim_and_power_coscaling() -> None:
    spec, bdir = load_benchmark_spec("tier3", "bandgap_ref")
    ev = make_physics_evaluator(spec, bdir)

    # Deliberately mistuned R_out -> Vref far off 0.60 V
    bad_p = dict(spec.initial_params)
    bad_p["r_out"] = 22000.0
    bad_d = ev(bad_p, "bad_bgr")
    assert bad_d.metrics["v_ref_err_mv"] > 100.0

    diag = diagnose_bandgap(bad_d, spec, bad_p)
    assert diag["analytical_r_out_trim_ohm"] is not None
    moves = propose_bandgap_moves(bad_d, spec, bad_p)
    assert moves and moves[0][2] == "v_ref_err_mv"

    # Analytical trim must nail Vref within 2 mV in a single step
    trimmed_d = ev(moves[0][0], "trimmed_bgr")
    assert trimmed_d.metrics["v_ref_err_mv"] < 2.0


def test_noise_mismatch_pelgrom_equations() -> None:
    # W=10u, L=0.25u -> Area = 2.5 um^2 -> sigma_Vth = 3.5 / sqrt(2.5) = 2.2136 mV
    assert pelgrom_vth_sigma_mv(10e-6, 250e-9, a_vth_mv_um=3.5) == pytest.approx(3.5 / math.sqrt(2.5), rel=1e-4)
    sig_id = pelgrom_current_mismatch_pct(10e-6, 250e-9, 0.20)
    assert 1.5 < sig_id < 3.5
    vn = input_referred_thermal_noise_nv_rt_hz(1.5e-3, differential=True, load_gm_ratio=0.5)
    assert 3.0 < vn < 10.0

    spec, bdir = load_benchmark_spec("tier1", "diff_pair")
    d = make_physics_evaluator(spec, bdir)(spec.initial_params, "nm")
    nm = analyze_noise_and_matching(spec, spec.initial_params, d)
    assert nm["est_3sigma_offset_mv"] > 0.0
    assert nm["est_thermal_noise_nv_rthz"] > 0.0
    assert nm["fom_per_area"] > 0.0


def test_quant_reporting_analog_bench_score_cliffs_delta_and_per_circuit(tmp_path: Path) -> None:
    delta, mag = cliffs_delta([2.0, 2.0, 3.0, 3.0], [18.0, 20.0, 22.0, 25.0])
    assert delta == pytest.approx(-1.0)
    assert mag == "large"

    auc_fast = normalized_auc_svs([0.8, 0.0], budget=10)
    auc_slow = normalized_auc_svs([0.8, 0.6, 0.5, 0.4, 0.3], budget=10)
    assert auc_fast is not None and auc_slow is not None and auc_fast < auc_slow

    benches = [
        REPO_ROOT / "benchmarks" / "tier1" / "current_mirror",
        REPO_ROOT / "benchmarks" / "tier2" / "miller_opamp",
        REPO_ROOT / "benchmarks" / "tier3" / "bandgap_ref",
    ]
    camp = run_multi_trial_campaign(
        benches,
        tmp_path / "camp",
        lambda s, bd, _td: make_physics_evaluator(s, bd),
        methods=("physics_guided", "random"),
        n_trials=3,
        max_evals=15,
        base_seed=77,
        start_jitter_frac=0.50,
    )
    trials = load_campaign_trials(camp["summary_path"])
    out = generate_full_report(trials, tmp_path / "rep", reference_method="physics_guided")
    rep = out["report"]

    pg = rep["method_summaries"]["physics_guided"]
    rnd = rep["method_summaries"]["random"]
    assert pg["analog_bench_score"]["total_score"] > rnd["analog_bench_score"]["total_score"]
    assert set(rep["per_tier_summary"].keys()) == {"tier1", "tier2", "tier3"}
    assert len(rep["per_circuit_summary"]) == 3
    assert rep["pairwise_significance"][0]["cliffs_delta_evals"] is not None
    assert "per_circuit_scorecard" in out["plots"]
    assert "AnalogBenchScore" in Path(out["markdown_path"]).read_text(encoding="utf-8")


def test_all_analog_skills_pass_contract_audit_and_circuit_impact() -> None:
    valid_cmds = get_registered_cli_subcommands()
    skill_dirs = sorted(p for p in (REPO_ROOT / "skills").iterdir() if p.is_dir() and p.name.startswith("analog-"))
    assert len(skill_dirs) >= 11

    for sdir in skill_dirs:
        audit = audit_skill_contract(sdir, valid_cli_cmds=valid_cmds)
        assert audit["frontmatter_ok"] is True, f"{sdir.name}: {audit['issues']}"
        assert audit["broken_links"] == [], f"{sdir.name}: broken links {audit['broken_links']}"
        assert audit["invalid_cli_cmds"] == [], f"{sdir.name}: invalid CLI cmds {audit['invalid_cli_cmds']}"
        assert audit["contract_score"] >= 90.0, f"{sdir.name}: low contract score {audit}"

    eval_rep = evaluate_all_skills(n_trials=3, max_evals=20, base_seed=100)
    assert eval_rep["n_skills"] == len(skill_dirs)
    assert eval_rep["mean_contract_score"] >= 95.0
    assert eval_rep["mean_overall_score"] >= 85.0
    md = render_skill_evaluation_markdown(eval_rep)
    assert "analog-gm-id-design" in md
    assert "analog-stability-compensation" in md
    assert "analog-bandgap-reference" in md
    assert "analog-noise-matching" in md
    assert "analog-campaign-benchmark" in md


def test_cli_registered_entrypoint_new_commands(tmp_path: Path) -> None:
    exe = _analog_agent_exe()

    # 1. synthesize-init --verify-physics
    proc = subprocess.run(
        [exe, "synthesize-init", str(REPO_ROOT / "benchmarks" / "tier2" / "miller_opamp"), "--verify-physics"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    data = json.loads(proc.stdout)
    assert data["ok"] is True
    assert data["physics_check"]["all_hard_passed"] is True

    # 2. campaign --evaluator physics + analyze-campaign
    camp_dir = tmp_path / "cli_camp"
    proc2 = subprocess.run(
        [
            exe,
            "campaign",
            str(camp_dir),
            "--benchmarks",
            str(REPO_ROOT / "benchmarks" / "tier1" / "common_source"),
            str(REPO_ROOT / "benchmarks" / "tier3" / "bandgap_ref"),
            "--methods",
            "physics_guided,random",
            "--evaluator",
            "physics",
            "--n-trials",
            "2",
            "--max-evals",
            "12",
            "--jitter",
            "0.45",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc2.returncode == 0, proc2.stderr
    camp_json = json.loads(proc2.stdout)
    assert len(camp_json["trials"]) == 8

    rep_dir = tmp_path / "cli_rep"
    proc3 = subprocess.run(
        [exe, "analyze-campaign", camp_json["summary_path"], str(rep_dir)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc3.returncode == 0, proc3.stderr
    rep_json = json.loads(proc3.stdout)
    assert rep_json["ok"] is True
    assert Path(rep_json["markdown_path"]).is_file()
