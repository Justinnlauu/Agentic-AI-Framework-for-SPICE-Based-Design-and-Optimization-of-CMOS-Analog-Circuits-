"""Offline unit tests for multi-trial closed-loop campaigns across Tier 2 & Tier 3 circuits (P4.2)."""

from __future__ import annotations

import json
from pathlib import Path

from analog_agent.optimizer.campaign import run_multi_trial_campaign
from analog_agent.optimizer.ledger import TELEMETRY_KEYS, ProjectLedger
from tests._mock_circuits import REPO_ROOT, make_physics_evaluator


def test_multi_trial_campaign_runs_5_trials_across_tier2_and_tier3(tmp_path: Path) -> None:
    bench_dirs = [
        REPO_ROOT / "benchmarks" / "tier2" / "miller_opamp",
        REPO_ROOT / "benchmarks" / "tier2" / "telescopic_ota",
        REPO_ROOT / "benchmarks" / "tier2" / "folded_cascode_ota",
        REPO_ROOT / "benchmarks" / "tier3" / "bandgap_ref",
        REPO_ROOT / "benchmarks" / "tier3" / "shunt_feedback_tia",
    ]

    def _factory(spec, bench_dir, _trial_dir):
        return make_physics_evaluator(spec, bench_dir)

    summary = run_multi_trial_campaign(
        bench_dirs,
        tmp_path / "campaign_t2_t3",
        _factory,
        methods=("physics_guided",),
        n_trials=5,
        max_evals=40,
        base_seed=200,
        start_jitter_frac=0.20,
    )

    assert len(summary["circuits"]) == 5
    assert len(summary["trials"]) == 25  # 5 circuits x 5 independent trials
    assert Path(summary["summary_path"]).is_file()

    # Check tunable dimensions D span Tier 2 & Tier 3 (8, 9, 10, 11, 12)
    dims = {t["tunable_dim_D"] for t in summary["trials"]}
    assert dims == {8, 9, 10, 11, 12}

    # Verify every trial wrote a valid 17-field telemetry JSONL ledger
    for entry in summary["trials"]:
        ledger_path = Path(entry["ledger_path"])
        assert ledger_path.is_file()
        ledger = ProjectLedger(Path(entry["trial_dir"]))
        rows = ledger.export_telemetry_rows()
        assert len(rows) >= 1
        assert all(set(r.keys()) == set(TELEMETRY_KEYS) for r in rows)
        assert entry["evals_used"] <= 40

    # Verify consolidated summary JSON reloads cleanly and most trials converged
    reloaded = json.loads(Path(summary["summary_path"]).read_text(encoding="utf-8"))
    pass_rate = sum(1 for t in reloaded["trials"] if t["converged"]) / len(reloaded["trials"])
    assert pass_rate >= 0.80
