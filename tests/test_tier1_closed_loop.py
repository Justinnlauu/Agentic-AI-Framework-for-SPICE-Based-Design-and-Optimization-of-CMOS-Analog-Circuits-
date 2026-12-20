"""Offline end-to-end closed-loop validation across all Tier 1 circuits (P3.3)."""

from __future__ import annotations

from pathlib import Path

import pytest

from analog_agent.optimizer.ledger import TELEMETRY_KEYS, ProjectLedger
from analog_agent.optimizer.physics_agent import PhysicsGuidedOptimizer
from tests._mock_circuits import load_benchmark_spec, make_physics_evaluator


TIER1_CIRCUITS = ["current_mirror", "common_source", "diff_pair"]


def _perturbed_failing_start(spec) -> dict[str, float]:
    """Create a deliberately non-passing starting point so closed-loop convergence must work."""
    p = dict(spec.initial_params)
    if spec.circuit_type == "current_mirror_2t":
        p["l_mir"] = 100e-9  # too short -> r_out fails
        p["w_unit"] = 800e-9  # too narrow -> compliance fails
    elif spec.circuit_type == "common_source_amp":
        p["v_bp"] = 0.42  # too much current -> power & swing fail
        p["l_in"] = 90e-9  # too short -> gain fails
    elif spec.circuit_type == "diff_pair_5t":
        p["v_bn"] = 0.72  # too much tail current -> power & sat margin fail
        p["l_in"] = 90e-9  # gain fails
    return p


@pytest.mark.parametrize("circuit", TIER1_CIRCUITS)
def test_tier1_closed_loop_converges_with_telemetry_and_sensitivity(tmp_path: Path, circuit: str) -> None:
    spec, bench_dir = load_benchmark_spec("tier1", circuit)
    eval_fn = make_physics_evaluator(spec, bench_dir)
    start = _perturbed_failing_start(spec)

    # Confirm start point actually violates specs before optimization
    start_dig = eval_fn(start, "precheck")
    assert start_dig.all_hard_passed is False
    assert start_dig.svs > 0.0

    ledger = ProjectLedger(tmp_path / f"tier1_{circuit}")
    opt = PhysicsGuidedOptimizer(
        spec,
        ledger,
        use_physics_diagnostics=True,
        use_ledger_memory=True,
        stop_on_nominal_signoff=True,
        run_post_signoff_sensitivity=True,
        seed=7,
    )
    summary = opt.run(eval_fn, max_evals=40, start_params=start)

    assert summary["converged"] is True
    assert summary["best_svs"] == 0.0
    assert summary["signoff"] is not None
    assert summary["signoff"]["converged"] is True
    assert summary["signoff"]["nominal_only"] is True
    assert 0.0 <= summary["signoff"]["retention_rate"] <= 1.0

    rows = ledger.export_telemetry_rows()
    assert len(rows) >= 3  # at least 1 opt step + 2 post-signoff ±5% sensitivity runs
    assert all(set(r.keys()) == set(TELEMETRY_KEYS) for r in rows)
    valid_rate = sum(1 for r in rows if r["valid_sim"]) / len(rows)
    assert valid_rate >= 0.80


def test_tier1_suite_pass_rate_meets_80_percent_target(tmp_path: Path) -> None:
    passed = 0
    for circuit in TIER1_CIRCUITS:
        spec, bench_dir = load_benchmark_spec("tier1", circuit)
        eval_fn = make_physics_evaluator(spec, bench_dir)
        ledger = ProjectLedger(tmp_path / f"suite_{circuit}")
        opt = PhysicsGuidedOptimizer(spec, ledger, seed=11)
        res = opt.run(eval_fn, max_evals=40, start_params=_perturbed_failing_start(spec))
        if res["converged"]:
            passed += 1
    assert passed / len(TIER1_CIRCUITS) >= 0.80
