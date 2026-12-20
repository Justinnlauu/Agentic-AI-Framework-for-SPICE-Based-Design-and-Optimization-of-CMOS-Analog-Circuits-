"""Head-to-head baseline runners and ablation configurations under identical simulation budgets.

Implements:
1. ``random``: Uniform bounded grid-snapped random search.
2. ``bayesian``: Standard Bayesian Optimization (zero-dependency RBF Gaussian Process + Expected Improvement).
3. ``naive_llm``: Naive zero-shot LLM prompting without physics diagnostics or ledger memory.
4. Ablation runners on ``PhysicsGuidedOptimizer``:
   - ``ablation_no_physics`` (disables first-principles gm/Id physics diagnostics)
   - ``ablation_no_memory`` (disables ledger trial-history duplicate guard)

All strategies obey identical evaluation budgets (``max_evals``), emit the unified 17-field
``IterationRecord`` telemetry schema, stop upon nominal signoff (no PVT corners), and run the
2-run ±5% post-signoff width sensitivity check when converged.
"""

from __future__ import annotations

import math
import random
import time
from typing import Any, Callable, Mapping, Sequence

from analog_agent.bridge.pdk import snap_params
from analog_agent.optimizer.ledger import ProjectLedger, estimate_llm_cost_usd
from analog_agent.optimizer.physics_agent import DigestEvaluator, PhysicsGuidedOptimizer
from analog_agent.optimizer.signoff import (
    is_nominal_signoff_met,
    run_nominal_signoff_sensitivity,
)
from analog_agent.schemas import (
    AnalysisDigest,
    DesignSpec,
    IterationRecord,
    NominalSignoffResult,
    ParameterSpec,
)

# Signature for pluggable zero-shot LLM proposer: (spec, iter_idx, rng) -> (params_dict, rationale, token_stats)
NaiveLLMProposer = Callable[
    [DesignSpec, int, random.Random],
    tuple[dict[str, float], str, dict[str, Any]],
]


def _sample_uniform_params(spec: DesignSpec, rng: random.Random) -> dict[str, float]:
    raw: dict[str, float] = {}
    for p in spec.parameters:
        if p.kind == "int":
            raw[p.name] = float(rng.randint(int(math.ceil(p.min_val)), int(math.floor(p.max_val))))
        else:
            # Use log-uniform for wide positive geometric/passive spans (>= 10x), else uniform
            if p.min_val > 0 and p.max_val / p.min_val >= 10.0:
                log_lo = math.log(p.min_val)
                log_hi = math.log(p.max_val)
                raw[p.name] = math.exp(rng.uniform(log_lo, log_hi))
            else:
                raw[p.name] = rng.uniform(p.min_val, p.max_val)
    return snap_params(raw, spec.parameters)


def _params_to_unit(params: Mapping[str, float], param_specs: Sequence[ParameterSpec]) -> list[float]:
    vec: list[float] = []
    for p in param_specs:
        span = max(p.max_val - p.min_val, 1e-18)
        vec.append(min(1.0, max(0.0, (float(params[p.name]) - p.min_val) / span)))
    return vec


def _unit_to_params(u: Sequence[float], param_specs: Sequence[ParameterSpec]) -> dict[str, float]:
    raw: dict[str, float] = {}
    for val, p in zip(u, param_specs):
        clipped = min(1.0, max(0.0, float(val)))
        raw[p.name] = p.min_val + clipped * (p.max_val - p.min_val)
    return snap_params(raw, list(param_specs))


# ---------------------------------------------------------------------------
# Pure-Python RBF Gaussian Process + Expected Improvement (zero external deps)
# ---------------------------------------------------------------------------


def _norm_pdf(z: float) -> float:
    return math.exp(-0.5 * z * z) / math.sqrt(2.0 * math.pi)


def _norm_cdf(z: float) -> float:
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def _rbf_kernel(x1: Sequence[float], x2: Sequence[float], lengthscale: float) -> float:
    sq = sum((a - b) ** 2 for a, b in zip(x1, x2))
    return math.exp(-0.5 * sq / max(lengthscale * lengthscale, 1e-9))


def _cholesky(mat: list[list[float]]) -> list[list[float]]:
    n = len(mat)
    L = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1):
            s = sum(L[i][k] * L[j][k] for k in range(j))
            if i == j:
                val = mat[i][i] - s
                L[i][j] = math.sqrt(max(val, 1e-12))
            else:
                L[i][j] = (mat[i][j] - s) / max(L[j][j], 1e-12)
    return L


def _solve_lower(L: list[list[float]], b: Sequence[float]) -> list[float]:
    n = len(L)
    x = [0.0] * n
    for i in range(n):
        s = sum(L[i][k] * x[k] for k in range(i))
        x[i] = (b[i] - s) / max(L[i][i], 1e-12)
    return x


def _solve_upper_from_lower(L: list[list[float]], b: Sequence[float]) -> list[float]:
    n = len(L)
    x = [0.0] * n
    for i in range(n - 1, -1, -1):
        s = sum(L[k][i] * x[k] for k in range(i + 1, n))
        x[i] = (b[i] - s) / max(L[i][i], 1e-12)
    return x


class _SimpleGP:
    """Compact RBF Gaussian Process surrogate for minimization via Expected Improvement."""

    def __init__(self, X: list[list[float]], y: list[float], *, lengthscale: float = 0.35, noise: float = 1e-4) -> None:
        self.X = X
        self.lengthscale = lengthscale
        n = len(y)
        self.y_mean = sum(y) / max(1, n)
        var = sum((v - self.y_mean) ** 2 for v in y) / max(1, n)
        self.y_std = max(math.sqrt(var), 1e-6)
        y_norm = [(v - self.y_mean) / self.y_std for v in y]

        K = [[_rbf_kernel(X[i], X[j], lengthscale) + (noise if i == j else 0.0) for j in range(n)] for i in range(n)]
        self.L = _cholesky(K)
        z = _solve_lower(self.L, y_norm)
        self.alpha = _solve_upper_from_lower(self.L, z)
        self.y_best_norm = min(y_norm)

    def expected_improvement(self, x_cand: Sequence[float], xi: float = 0.01) -> float:
        k_vec = [_rbf_kernel(x_cand, xi_pt, self.lengthscale) for xi_pt in self.X]
        mu = sum(k * a for k, a in zip(k_vec, self.alpha))
        v = _solve_lower(self.L, k_vec)
        sigma2 = max(1e-12, 1.0 - sum(vi * vi for vi in v))
        sigma = math.sqrt(sigma2)
        imp = self.y_best_norm - mu - xi
        z = imp / sigma
        return max(0.0, imp * _norm_cdf(z) + sigma * _norm_pdf(z))


def _log_iteration(
    ledger: ProjectLedger,
    spec: DesignSpec,
    eval_fn: DigestEvaluator,
    params: dict[str, float],
    *,
    phase: str,
    rationale: str,
    targeted_metric: str,
    parent: IterationRecord | None,
    t_llm_s: float = 0.0,
    prompt_tokens: int = 0,
    completion_tokens: int = 0,
    cached_tokens: int = 0,
) -> IterationRecord:
    iter_id = ledger.next_iter_id()
    t0 = time.perf_counter()
    digest = eval_fn(params, rationale)
    elapsed = time.perf_counter() - t0
    t_spectre = float(digest.t_spectre_s) if digest.t_spectre_s is not None else round(elapsed, 6)
    t_bridge = float(digest.t_bridge_s) if digest.t_bridge_s is not None else 0.0
    cost = estimate_llm_cost_usd(prompt_tokens, completion_tokens, cached_tokens)
    rec = IterationRecord(
        iter_id=iter_id,
        parent_iter_id=parent.iter_id if parent else None,
        phase=phase,  # type: ignore[arg-type]
        params=params,
        tunable_dim_D=spec.tunable_dim_d,
        param_diff=ledger.compute_param_diff(parent.params if parent else None, params),
        rationale=rationale,
        targeted_metric=targeted_metric,
        sim_ok=bool(digest.sim_ok),
        sim_errors=[] if digest.sim_ok else list(digest.diagnostics[:3]),
        digest=digest,
        t_llm_s=round(t_llm_s, 6),
        t_spectre_s=t_spectre,
        t_bridge_s=t_bridge,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        cached_tokens=cached_tokens,
        est_cost_usd=cost,
    )
    return ledger.append_record(rec)


def _finalize_signoff(
    ledger: ProjectLedger,
    spec: DesignSpec,
    eval_fn: DigestEvaluator,
    best_rec: IterationRecord,
    *,
    run_post_signoff_sensitivity: bool,
) -> NominalSignoffResult | None:
    if not run_post_signoff_sensitivity or best_rec.digest is None:
        return None

    def _s_eval(pert_params: dict[str, float], label: str) -> AnalysisDigest:
        srec = _log_iteration(
            ledger,
            spec,
            eval_fn,
            pert_params,
            phase="signoff",
            rationale=label,
            targeted_metric="nominal_signoff_retention",
            parent=best_rec,
        )
        return srec.digest or AnalysisDigest(circuit_type=spec.circuit_type, sim_ok=False)

    res = run_nominal_signoff_sensitivity(_s_eval, spec, best_rec.params, best_rec.digest, pct=5.0)
    ledger.save_nominal_signoff(res)
    return res


def run_random_search(
    spec: DesignSpec,
    ledger: ProjectLedger,
    eval_fn: DigestEvaluator,
    *,
    max_evals: int = 30,
    seed: int = 42,
    start_params: Mapping[str, float] | None = None,
    stop_on_nominal_signoff: bool = True,
    run_post_signoff_sensitivity: bool = True,
) -> dict[str, Any]:
    """Uniform random search baseline under an identical simulation budget."""
    ledger.save_spec(spec)
    rng = random.Random(seed)
    best_rec: IterationRecord | None = None
    evals_used = 0

    for idx in range(max_evals):
        if idx == 0 and start_params is not None:
            cand = snap_params(start_params, spec.parameters)
        else:
            cand = _sample_uniform_params(spec, rng)
        rec = _log_iteration(
            ledger,
            spec,
            eval_fn,
            cand,
            phase="optimizer",
            rationale=f"Random search sample #{idx + 1}",
            targeted_metric=spec.objective_metric,
            parent=best_rec,
        )
        evals_used += 1
        if best_rec is None or rec.is_best:
            best_rec = rec
        if stop_on_nominal_signoff and best_rec.digest and is_nominal_signoff_met(best_rec.digest, spec):
            break

    assert best_rec is not None
    signoff = _finalize_signoff(
        ledger, spec, eval_fn, best_rec, run_post_signoff_sensitivity=run_post_signoff_sensitivity
    )
    converged = bool(best_rec.digest and is_nominal_signoff_met(best_rec.digest, spec))
    return {
        "method": "random",
        "converged": converged,
        "evals_used": evals_used,
        "best_iter_id": best_rec.iter_id,
        "best_svs": best_rec.svs,
        "best_params": dict(best_rec.params),
        "signoff": signoff.model_dump(mode="json") if signoff else None,
    }


def run_bayesian_optimization(
    spec: DesignSpec,
    ledger: ProjectLedger,
    eval_fn: DigestEvaluator,
    *,
    max_evals: int = 30,
    n_init: int | None = None,
    n_candidates: int = 64,
    seed: int = 42,
    start_params: Mapping[str, float] | None = None,
    stop_on_nominal_signoff: bool = True,
    run_post_signoff_sensitivity: bool = True,
) -> dict[str, Any]:
    """Standard Bayesian Optimization baseline (RBF GP + Expected Improvement)."""
    ledger.save_spec(spec)
    rng = random.Random(seed)
    init_budget = n_init if n_init is not None else min(max(4, len(spec.parameters)), max(2, max_evals // 3))

    X_obs: list[list[float]] = []
    y_obs: list[float] = []
    best_rec: IterationRecord | None = None
    evals_used = 0

    for idx in range(max_evals):
        if idx == 0 and start_params is not None:
            cand = snap_params(start_params, spec.parameters)
            rationale = "BO initial point"
        elif idx < init_budget or len(X_obs) < 2:
            cand = _sample_uniform_params(spec, rng)
            rationale = f"BO Sobol/random init #{idx + 1}"
        else:
            gp = _SimpleGP(X_obs, y_obs)
            best_ei = -1.0
            best_u: list[float] | None = None
            best_obs_u = _params_to_unit(best_rec.params, spec.parameters) if best_rec else None
            for c_idx in range(n_candidates):
                if best_obs_u is not None and c_idx < n_candidates // 2:
                    # Local trust-region candidates around incumbent
                    u = [min(1.0, max(0.0, v + rng.gauss(0.0, 0.15))) for v in best_obs_u]
                else:
                    u = [rng.random() for _ in spec.parameters]
                ei = gp.expected_improvement(u)
                if ei > best_ei:
                    best_ei = ei
                    best_u = u
            cand = _unit_to_params(best_u or [rng.random() for _ in spec.parameters], spec.parameters)
            rationale = f"BO GP-EI acquisition step #{idx + 1} (EI={best_ei:.4g})"

        rec = _log_iteration(
            ledger,
            spec,
            eval_fn,
            cand,
            phase="optimizer",
            rationale=rationale,
            targeted_metric=spec.objective_metric,
            parent=best_rec,
        )
        evals_used += 1
        X_obs.append(_params_to_unit(cand, spec.parameters))
        score = float(rec.digest.scalar_score) if (rec.sim_ok and rec.digest) else 1e6
        y_obs.append(score)

        if best_rec is None or rec.is_best:
            best_rec = rec
        if stop_on_nominal_signoff and best_rec.digest and is_nominal_signoff_met(best_rec.digest, spec):
            break

    assert best_rec is not None
    signoff = _finalize_signoff(
        ledger, spec, eval_fn, best_rec, run_post_signoff_sensitivity=run_post_signoff_sensitivity
    )
    converged = bool(best_rec.digest and is_nominal_signoff_met(best_rec.digest, spec))
    return {
        "method": "bayesian",
        "converged": converged,
        "evals_used": evals_used,
        "best_iter_id": best_rec.iter_id,
        "best_svs": best_rec.svs,
        "best_params": dict(best_rec.params),
        "signoff": signoff.model_dump(mode="json") if signoff else None,
    }


def _default_naive_llm_proposer(
    spec: DesignSpec,
    iter_idx: int,
    rng: random.Random,
) -> tuple[dict[str, float], str, dict[str, Any]]:
    """Stateless zero-shot LLM mock proposer (no physics diagnostics, no ledger memory)."""
    # Zero-shot guesses clustered loosely around midpoint/initial without memory or physics feedback
    raw: dict[str, float] = {}
    for p in spec.parameters:
        base = spec.initial_params.get(p.name, 0.5 * (p.min_val + p.max_val))
        if p.kind == "int":
            raw[p.name] = float(max(p.min_val, min(p.max_val, round(base + rng.randint(-2, 2)))))
        else:
            factor = rng.uniform(0.4, 2.2)
            raw[p.name] = base * factor
    snapped = snap_params(raw, spec.parameters)
    tokens = {
        "t_llm_s": 0.02,
        "prompt_tokens": 900,
        "completion_tokens": 160,
        "cached_tokens": 0,
    }
    return snapped, f"Naive zero-shot LLM guess #{iter_idx + 1} (no physics diagnostics, no memory)", tokens


def run_naive_llm_baseline(
    spec: DesignSpec,
    ledger: ProjectLedger,
    eval_fn: DigestEvaluator,
    *,
    max_evals: int = 30,
    seed: int = 42,
    start_params: Mapping[str, float] | None = None,
    proposer: NaiveLLMProposer | None = None,
    stop_on_nominal_signoff: bool = True,
    run_post_signoff_sensitivity: bool = True,
) -> dict[str, Any]:
    """Naive zero-shot LLM baseline (without physics diagnostics or ledger memory)."""
    ledger.save_spec(spec)
    rng = random.Random(seed)
    prop_fn = proposer or _default_naive_llm_proposer
    best_rec: IterationRecord | None = None
    evals_used = 0

    for idx in range(max_evals):
        t0 = time.perf_counter()
        if idx == 0 and start_params is not None:
            cand = snap_params(start_params, spec.parameters)
            rationale = "Naive zero-shot LLM initial point"
            tok = {"t_llm_s": time.perf_counter() - t0, "prompt_tokens": 900, "completion_tokens": 120, "cached_tokens": 0}
        else:
            cand, rationale, tok = prop_fn(spec, idx, rng)
            cand = snap_params(cand, spec.parameters)
        rec = _log_iteration(
            ledger,
            spec,
            eval_fn,
            cand,
            phase="physics",
            rationale=rationale,
            targeted_metric=spec.objective_metric,
            parent=best_rec,
            t_llm_s=float(tok.get("t_llm_s", time.perf_counter() - t0)),
            prompt_tokens=int(tok.get("prompt_tokens", 900)),
            completion_tokens=int(tok.get("completion_tokens", 160)),
            cached_tokens=int(tok.get("cached_tokens", 0)),
        )
        evals_used += 1
        if best_rec is None or rec.is_best:
            best_rec = rec
        if stop_on_nominal_signoff and best_rec.digest and is_nominal_signoff_met(best_rec.digest, spec):
            break

    assert best_rec is not None
    signoff = _finalize_signoff(
        ledger, spec, eval_fn, best_rec, run_post_signoff_sensitivity=run_post_signoff_sensitivity
    )
    converged = bool(best_rec.digest and is_nominal_signoff_met(best_rec.digest, spec))
    return {
        "method": "naive_llm",
        "converged": converged,
        "evals_used": evals_used,
        "best_iter_id": best_rec.iter_id,
        "best_svs": best_rec.svs,
        "best_params": dict(best_rec.params),
        "signoff": signoff.model_dump(mode="json") if signoff else None,
    }


STRATEGY_NAMES: tuple[str, ...] = (
    "skill_guided",
    "physics_guided",
    "random",
    "bayesian",
    "naive_llm",
    "ablation_no_physics",
    "ablation_no_memory",
    "ablation_no_stability",
    "ablation_no_bandgap",
    "ablation_no_matching",
    "ablation_no_secant",
)


def run_strategy(
    method: str,
    spec: DesignSpec,
    ledger: ProjectLedger,
    eval_fn: DigestEvaluator,
    *,
    max_evals: int = 30,
    seed: int = 42,
    start_params: Mapping[str, float] | None = None,
    stop_on_nominal_signoff: bool = True,
    run_post_signoff_sensitivity: bool = True,
    naive_llm_proposer: NaiveLLMProposer | None = None,
) -> dict[str, Any]:
    """Dispatch any baseline, ablation, physics-guided, or full skill-guided strategy under an identical budget."""
    if method == "random":
        return run_random_search(
            spec,
            ledger,
            eval_fn,
            max_evals=max_evals,
            seed=seed,
            start_params=start_params,
            stop_on_nominal_signoff=stop_on_nominal_signoff,
            run_post_signoff_sensitivity=run_post_signoff_sensitivity,
        )
    if method == "bayesian":
        return run_bayesian_optimization(
            spec,
            ledger,
            eval_fn,
            max_evals=max_evals,
            seed=seed,
            start_params=start_params,
            stop_on_nominal_signoff=stop_on_nominal_signoff,
            run_post_signoff_sensitivity=run_post_signoff_sensitivity,
        )
    if method == "naive_llm":
        return run_naive_llm_baseline(
            spec,
            ledger,
            eval_fn,
            max_evals=max_evals,
            seed=seed,
            start_params=start_params,
            proposer=naive_llm_proposer,
            stop_on_nominal_signoff=stop_on_nominal_signoff,
            run_post_signoff_sensitivity=run_post_signoff_sensitivity,
        )
    if method in (
        "skill_guided",
        "physics_guided",
        "ablation_no_physics",
        "ablation_no_memory",
        "ablation_no_stability",
        "ablation_no_bandgap",
        "ablation_no_matching",
        "ablation_no_secant",
    ):
        opt = PhysicsGuidedOptimizer(
            spec,
            ledger,
            use_physics_diagnostics=(method != "ablation_no_physics"),
            use_ledger_memory=(method != "ablation_no_memory"),
            use_stability_skill=(method not in ("ablation_no_physics", "ablation_no_stability")),
            use_bandgap_skill=(method not in ("ablation_no_physics", "ablation_no_bandgap")),
            use_matching_skill=(method not in ("ablation_no_physics", "ablation_no_matching")),
            use_secant_sensitivity=(method not in ("ablation_no_physics", "ablation_no_secant")),
            use_gm_id_init=(method == "skill_guided"),
            fom_polish_steps=(2 if method == "skill_guided" else 0),
            stop_on_nominal_signoff=stop_on_nominal_signoff,
            run_post_signoff_sensitivity=run_post_signoff_sensitivity,
            seed=seed,
        )
        out = opt.run(eval_fn, max_evals=max_evals, start_params=start_params)
        out["method"] = method
        return out
    raise ValueError(f"Unknown optimization strategy {method!r}; choose from {STRATEGY_NAMES}")
