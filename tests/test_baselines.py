"""Offline unit tests for baseline runners (random, Bayesian, naive LLM) and ablation toggles (P5.1)."""

from __future__ import annotations

from pathlib import Path

import pytest

from analog_agent.optimizer.baselines import STRATEGY_NAMES, run_strategy
from analog_agent.optimizer.ledger import TELEMETRY_KEYS, ProjectLedger
from tests._mock_circuits import load_benchmark_spec, make_physics_evaluator


@pytest.mark.parametrize("method", STRATEGY_NAMES)
def test_all_baselines_and_ablations_obey_budget_and_log_telemetry(tmp_path: Path, method: str) -> None:
    spec, bench_dir = load_benchmark_spec("tier1", "common_source")
    eval_fn = make_physics_evaluator(spec, bench_dir)

    # Deliberately start outside specs so every strategy must spend budget searching
    start = dict(spec.initial_params)
    start["l_in"] = 85e-9
    start["v_bp"] = 0.42

    budget = 12
    ledger = ProjectLedger(tmp_path / f"strat_{method}")
    res = run_strategy(
        method,
        spec,
        ledger,
        eval_fn,
        max_evals=budget,
        seed=42,
        start_params=start,
        stop_on_nominal_signoff=True,
        run_post_signoff_sensitivity=True,
    )

    assert res["method"] == method
    assert 1 <= res["evals_used"] <= budget

    rows = ledger.export_telemetry_rows()
    non_signoff = [r for r in ledger.load_records() if r.phase != "signoff"]
    signoff_runs = [r for r in ledger.load_records() if r.phase == "signoff"]

    assert len(non_signoff) == res["evals_used"]
    assert len(non_signoff) <= budget
    # Post-signoff sensitivity runs exactly 2 times if converged, 0 if not
    assert len(signoff_runs) == (2 if res["converged"] else 0)
    assert all(set(r.keys()) == set(TELEMETRY_KEYS) for r in rows)
    assert all(r["tunable_dim_D"] == spec.tunable_dim_d for r in rows)

    if method in ("random", "bayesian"):
        assert all(r["prompt_tokens"] == 0 and r["est_cost_usd"] == 0.0 for r in rows)
    if method == "naive_llm":
        assert any(r["prompt_tokens"] > 0 and r["cached_tokens"] == 0 for r in rows)


def test_unknown_strategy_raises_value_error(tmp_path: Path) -> None:
    spec, bench_dir = load_benchmark_spec("tier1", "current_mirror")
    eval_fn = make_physics_evaluator(spec, bench_dir)
    ledger = ProjectLedger(tmp_path / "bad_strat")
    with pytest.raises(ValueError, match="Unknown optimization strategy"):
        run_strategy("nonexistent_method", spec, ledger, eval_fn)
