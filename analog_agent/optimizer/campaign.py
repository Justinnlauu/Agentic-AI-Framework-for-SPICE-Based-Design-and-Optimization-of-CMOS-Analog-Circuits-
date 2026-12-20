"""Reproducible multi-trial campaign runner across Tier 1–3 benchmarks and tunable dimensions D."""

from __future__ import annotations

import json
import os
import random
import shutil
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

import yaml

from analog_agent.bridge.pdk import snap_params
from analog_agent.optimizer.baselines import run_strategy
from analog_agent.optimizer.ledger import ProjectLedger
from analog_agent.optimizer.physics_agent import DigestEvaluator
from analog_agent.schemas import DesignSpec

EvaluatorFactory = Callable[[DesignSpec, Path, Path], DigestEvaluator]


def load_benchmark_specs(benchmark_dirs: Sequence[str | Path]) -> list[tuple[DesignSpec, Path]]:
    """Load and validate ``spec.yaml`` from each benchmark directory."""
    loaded: list[tuple[DesignSpec, Path]] = []
    for raw_dir in benchmark_dirs:
        bdir = Path(raw_dir)
        spec_path = bdir / "spec.yaml"
        if not spec_path.is_file():
            raise FileNotFoundError(f"Benchmark spec not found: {spec_path}")
        raw = yaml.safe_load(spec_path.read_text(encoding="utf-8"))
        loaded.append((DesignSpec.model_validate(raw), bdir))
    return loaded


def _jitter_start_params(
    spec: DesignSpec,
    rng: random.Random,
    jitter_frac: float = 0.25,
) -> dict[str, float]:
    """Perturb nominal initial parameters slightly per trial to ensure independent trial trajectories."""
    raw: dict[str, float] = {}
    for p in spec.parameters:
        base = spec.initial_params.get(p.name, 0.5 * (p.min_val + p.max_val))
        if p.kind == "int":
            step = rng.choice((-1, 0, 1))
            raw[p.name] = float(base + step)
        else:
            factor = 1.0 + rng.uniform(-jitter_frac, jitter_frac)
            raw[p.name] = base * factor
    return snap_params(raw, spec.parameters)


def _safe_rmtree(path: Path) -> None:
    """Remove a trial directory safely, handling Windows MAX_PATH (260-char) nested raw dirs."""
    if not path.exists():
        return
    try:
        shutil.rmtree(path)
    except OSError:
        if os.name == "nt":
            ext_path = f"\\\\?\\{path.resolve()}"
            shutil.rmtree(ext_path, ignore_errors=True)
        else:
            shutil.rmtree(path, ignore_errors=True)


def run_multi_trial_campaign(
    benchmark_dirs: Sequence[str | Path],
    output_dir: str | Path,
    evaluator_factory: EvaluatorFactory,
    *,
    methods: Sequence[str] = ("physics_guided",),
    n_trials: int = 5,
    max_evals: int = 35,
    base_seed: int = 100,
    start_jitter_frac: float = 0.25,
    stop_on_nominal_signoff: bool = True,
    run_post_signoff_sensitivity: bool = True,
) -> dict[str, Any]:
    """Execute *n_trials* independent closed-loop trials per circuit and strategy.

    Stores per-trial ledgers in:
    ``<output_dir>/<circuit_name>/<method>/trial_<k:02d>/iterations.jsonl``
    and writes a consolidated ``campaign_summary.json`` at ``<output_dir>``.
    """
    out_root = Path(output_dir)
    out_root.mkdir(parents=True, exist_ok=True)

    specs = load_benchmark_specs(benchmark_dirs)
    trial_entries: list[dict[str, Any]] = []

    for spec, bench_dir in specs:
        circuit_key = spec.project_name
        # Pre-generate shared per-trial starting points so all methods face identical initial conditions
        trial_starts: list[dict[str, float]] = []
        for t_idx in range(n_trials):
            t_rng = random.Random(base_seed + t_idx * 97 + len(circuit_key))
            trial_starts.append(_jitter_start_params(spec, t_rng, jitter_frac=start_jitter_frac))

        for method in methods:
            for t_idx in range(n_trials):
                trial_dir = out_root / circuit_key / method / f"trial_{t_idx + 1:02d}"
                if trial_dir.exists():
                    _safe_rmtree(trial_dir)
                ledger = ProjectLedger(trial_dir)
                eval_fn = evaluator_factory(spec, bench_dir, trial_dir)
                seed = base_seed + t_idx * 31
                res = run_strategy(
                    method,
                    spec,
                    ledger,
                    eval_fn,
                    max_evals=max_evals,
                    seed=seed,
                    start_params=trial_starts[t_idx],
                    stop_on_nominal_signoff=stop_on_nominal_signoff,
                    run_post_signoff_sensitivity=run_post_signoff_sensitivity,
                )
                trial_entries.append(
                    {
                        "circuit": circuit_key,
                        "tier": spec.tier,
                        "tunable_dim_D": spec.tunable_dim_d,
                        "method": method,
                        "trial_id": t_idx + 1,
                        "seed": seed,
                        "trial_dir": str(trial_dir),
                        "ledger_path": str(ledger.ledger_path),
                        "spec_path": str(ledger.spec_path),
                        "converged": res["converged"],
                        "evals_used": res["evals_used"],
                        "best_svs": res["best_svs"],
                        "retention_rate": (res.get("signoff") or {}).get("retention_rate"),
                    }
                )

    summary = {
        "n_trials": n_trials,
        "max_evals": max_evals,
        "methods": list(methods),
        "circuits": [s.project_name for s, _ in specs],
        "trials": trial_entries,
    }
    summary_path = out_root / "campaign_summary.json"
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    summary["summary_path"] = str(summary_path)
    return summary
