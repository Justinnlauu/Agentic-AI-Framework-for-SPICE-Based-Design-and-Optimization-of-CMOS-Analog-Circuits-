"""Offline unit tests for P5.2 statistical analysis, Markdown/LaTeX tables, and publication plots."""

from __future__ import annotations

import json
import math
from pathlib import Path

import pytest

from analog_agent.analysis.report import (
    analyze_trial_trajectory,
    expected_running_time,
    fishers_exact_pvalue,
    generate_full_report,
    load_campaign_trials,
    mann_whitney_u_pvalue,
    median_iqr,
    ols_slope,
    pareto_hypervolume_2d,
    wilson_ci,
)
from analog_agent.optimizer.campaign import run_multi_trial_campaign
from analog_agent.schemas import AnalysisDigest, IterationRecord
from tests._mock_circuits import REPO_ROOT, load_benchmark_spec, make_physics_evaluator


def test_statistical_primitives_accuracy() -> None:
    # Wilson 95% CI for 8/10 passes
    lo, hi = wilson_ci(8, 10)
    assert 0.45 < lo < 0.55 and 0.90 < hi < 0.98

    # Median & IQR
    stats = median_iqr([1.0, 2.0, 3.0, 4.0, 5.0])
    assert stats["median"] == pytest.approx(3.0)
    assert stats["iqr"] == pytest.approx(2.0)

    # Expected Running Time
    assert expected_running_time([10, 20, 30], [True, False, True]) == pytest.approx(30.0)
    assert math.isinf(expected_running_time([10, 20], [False, False]))

    # OLS prompt token slope
    assert ols_slope([1.0, 2.0, 3.0, 4.0], [1000.0, 1120.0, 1240.0, 1360.0]) == pytest.approx(120.0)

    # Mann-Whitney U clearly separates distinct distributions
    p_mw = mann_whitney_u_pvalue([1.0, 2.0, 3.0, 2.5, 1.5], [20.0, 22.0, 25.0, 21.0, 24.0])
    assert p_mw is not None and p_mw < 0.02

    # Fisher's Exact test: 10/10 vs 1/10 must be highly significant
    p_fe = fishers_exact_pvalue(10, 0, 1, 9)
    assert p_fe < 0.001

    # 2D Pareto Hypervolume: {(2, 1), (1, 3)} above (0, 0) => area = 1*3 + (2-1)*1 = 4.0
    hv = pareto_hypervolume_2d([(2.0, 1.0), (1.0, 3.0), (0.5, 0.5)], ref_point=(0.0, 0.0))
    assert hv == pytest.approx(4.0)


def test_agent_trajectory_metrics_accuracy_recovery_and_oscillation() -> None:
    spec, _ = load_benchmark_spec("tier1", "common_source")

    def _rec(iter_id: int, w_in: float, gain: float, svs: float, ok: bool = True) -> IterationRecord:
        p = dict(spec.initial_params)
        p["w_in"] = w_in
        dig = AnalysisDigest(
            circuit_type=spec.circuit_type,
            sim_ok=ok,
            metrics={"gain_db": gain},
            all_hard_passed=(svs == 0.0 and ok),
            svs=svs,
            total_violation=svs,
            scalar_score=svs,
        )
        return IterationRecord(
            iter_id=iter_id,
            phase="physics",
            params=p,
            targeted_metric="gain_db",
            sim_ok=ok,
            digest=dig,
        )

    # Trajectory:
    # 1 -> 2: gain improves (15 -> 18), SVS drops (0.5 -> 0.2) => directional hit
    # 2 -> 3: sim fails / regresses => directional skipped, triggers regression event
    # 3 -> 4: recovers (gain 21, SVS 0.0) => self-correction recovery hit
    # 4 -> 5: repeats iter 2 params => redundant proposal hit
    recs = [
        _rec(1, 6e-6, 15.0, 0.5, ok=True),
        _rec(2, 8e-6, 18.0, 0.2, ok=True),
        _rec(3, 10e-6, 14.0, 0.8, ok=False),
        _rec(4, 12e-6, 21.0, 0.0, ok=True),
        _rec(5, 8e-6, 18.0, 0.2, ok=True),
    ]
    traj = analyze_trial_trajectory(recs, spec)
    # Valid consecutive directional pairs: (1->2: 15->18 hit), (4->5: 21->18 miss) => 50%
    assert traj["directional_step_accuracy_pct"] == pytest.approx(50.0)
    # Regressed event at iter 3 recovered at iter 4 => 100%
    assert traj["self_correction_recovery_pct"] == pytest.approx(100.0)
    # 1 redundant proposal out of 4 transitions => 25%
    assert traj["redundant_oscillation_rate_pct"] == pytest.approx(25.0)


def test_full_campaign_statistical_report_tables_and_plots(tmp_path: Path) -> None:
    bench_dirs = [
        REPO_ROOT / "benchmarks" / "tier1" / "current_mirror",
        REPO_ROOT / "benchmarks" / "tier1" / "common_source",
        REPO_ROOT / "benchmarks" / "tier2" / "miller_opamp",
    ]

    def _factory(spec, bench_dir, _trial_dir):
        return make_physics_evaluator(spec, bench_dir)

    campaign = run_multi_trial_campaign(
        bench_dirs,
        tmp_path / "camp",
        _factory,
        methods=("physics_guided", "random", "bayesian", "naive_llm"),
        n_trials=3,
        max_evals=15,
        base_seed=50,
    )

    trials = load_campaign_trials(campaign["summary_path"])
    assert len(trials) == 36  # 3 circuits x 4 methods x 3 trials

    out = generate_full_report(trials, tmp_path / "report_out", reference_method="physics_guided")
    rep = out["report"]

    # Check all required sections & metrics exist
    assert set(rep["methods"]) == {"bayesian", "naive_llm", "physics_guided", "random"}
    pg = rep["method_summaries"]["physics_guided"]
    assert 0.0 <= pg["pass_rate"] <= 1.0
    assert len(pg["wilson_ci_95"]) == 2
    assert set(pg["latency_share"].keys()) == {"llm", "spectre", "bridge"}
    assert pg["prompt_token_growth_slope"] is not None
    assert pg["gate_area_um2"]["median"] is not None
    assert pg["min_vds_margin_mv"]["median"] is not None
    assert pg["pareto_hypervolume"] >= 0.0
    assert len(rep["pairwise_significance"]) == 3
    assert len(rep["dimensionality_scaling"]["physics_guided"]) == 3  # D = 4, 5, 10

    # Check exported files (JSON, Markdown, LaTeX, Plots)
    json_path = Path(out["json_path"])
    md_path = Path(out["markdown_path"])
    tex_path = Path(out["latex_path"])
    assert json_path.is_file() and json.loads(json_path.read_text(encoding="utf-8"))["methods"]
    md_text = md_path.read_text(encoding="utf-8")
    assert "Efficiency & Cost" in md_text
    assert "Physical Circuit Health" in md_text
    assert "Agent Trajectory & Reasoning Quality" in md_text
    assert "Fisher's Exact" in md_text
    tex_text = tex_path.read_text(encoding="utf-8")
    assert r"\toprule" in tex_text and r"\bottomrule" in tex_text

    assert len(out["plots"]) >= 2
    for plot_file in out["plots"].values():
        p = Path(plot_file)
        assert p.is_file() and p.stat().st_size > 200
