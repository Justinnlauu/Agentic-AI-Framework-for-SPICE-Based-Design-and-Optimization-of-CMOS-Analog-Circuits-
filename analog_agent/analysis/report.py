"""Statistical analysis, Markdown/LaTeX tables, and publication-grade plots for FYP evaluation.

Computes all thesis evaluation metrics from multi-trial ``iterations.jsonl`` ledgers:
- Efficiency & Cost: Pass Rate + 95% Wilson CI, Median & IQR (iterations, runtime, tokens,
  cost, FoM), Expected Running Time (ERT), latency share (LLM vs. Spectre vs. Bridge),
  prompt token growth slope, and Mann-Whitney U / Fisher's Exact p-values.
- Physical Health & Multi-Objective Scaling: Total Active Gate Area (sum W*L), Minimum
  Saturation Margin (min(Vds - Vdsat) in mV), ±5% Sizing Sensitivity Retention Rate,
  Normalized Ratio to Reference Sizing (FoM_AI/FoM_ref, Area_AI/Area_ref), Pareto
  Hypervolume Indicator, and Dimensionality Scaling Curve (median evals vs. D).
- Agent Trajectory & Reasoning Quality: Directional Step Accuracy (%), Self-Correction
  Recovery Rate (%), and Redundant Proposal / Oscillation Rate (%).
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping, Sequence

import yaml

from analog_agent.optimizer.ledger import ProjectLedger
from analog_agent.schemas import DesignSpec, IterationRecord


# ---------------------------------------------------------------------------
# 1. Exact Stdlib Statistical Primitives (Zero External Dependencies)
# ---------------------------------------------------------------------------


def wilson_ci(successes: int, total: int, *, z: float = 1.959963984540054) -> tuple[float, float]:
    """Return 95% Wilson score confidence interval ``(lo, hi)`` for a binomial proportion."""
    if total <= 0:
        return (0.0, 0.0)
    p = successes / total
    z2 = z * z
    denom = 1.0 + z2 / total
    center = (p + z2 / (2.0 * total)) / denom
    half = (z / denom) * math.sqrt((p * (1.0 - p) + z2 / (4.0 * total)) / total)
    return (max(0.0, center - half), min(1.0, center + half))


def quantile(values: Sequence[float], q: float) -> float | None:
    """Linear-interpolated sample quantile for ``q in [0, 1]``."""
    clean = sorted(float(v) for v in values if v is not None and math.isfinite(float(v)))
    if not clean:
        return None
    if len(clean) == 1:
        return clean[0]
    pos = q * (len(clean) - 1)
    lo = int(math.floor(pos))
    hi = min(len(clean) - 1, lo + 1)
    frac = pos - lo
    return clean[lo] + frac * (clean[hi] - clean[lo])


def median_iqr(values: Sequence[float]) -> dict[str, float | None]:
    """Return median, Q25, Q75, and IQR (Q75 - Q25) for *values*."""
    q25 = quantile(values, 0.25)
    med = quantile(values, 0.50)
    q75 = quantile(values, 0.75)
    iqr = (q75 - q25) if (q25 is not None and q75 is not None) else None
    return {"median": med, "q25": q25, "q75": q75, "iqr": iqr}


def expected_running_time(eval_counts: Sequence[int], passed_flags: Sequence[bool]) -> float:
    """Compute COCO/BBOB Expected Running Time: total evals across all trials / N_passed."""
    n_pass = sum(1 for ok in passed_flags if ok)
    if n_pass == 0:
        return math.inf
    return float(sum(eval_counts)) / float(n_pass)


def ols_slope(xs: Sequence[float], ys: Sequence[float]) -> float | None:
    """Compute Ordinary Least Squares linear slope dy/dx."""
    if len(xs) < 2 or len(xs) != len(ys):
        return None
    n = len(xs)
    mx = sum(xs) / n
    my = sum(ys) / n
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    den = sum((x - mx) ** 2 for x in xs)
    if abs(den) < 1e-18:
        return 0.0
    return num / den


def mann_whitney_u_pvalue(sample_a: Sequence[float], sample_b: Sequence[float]) -> float | None:
    """Two-sided Mann-Whitney U test p-value with tie correction (normal approximation)."""
    a = [float(v) for v in sample_a if math.isfinite(float(v))]
    b = [float(v) for v in sample_b if math.isfinite(float(v))]
    n1, n2 = len(a), len(b)
    if n1 == 0 or n2 == 0:
        return None

    combined = [(v, 0) for v in a] + [(v, 1) for v in b]
    combined.sort(key=lambda t: t[0])

    ranks = [0.0] * len(combined)
    tie_counts: list[int] = []
    i = 0
    while i < len(combined):
        j = i
        while j + 1 < len(combined) and combined[j + 1][0] == combined[i][0]:
            j += 1
        avg_rank = 0.5 * (i + 1 + j + 1)
        for k in range(i, j + 1):
            ranks[k] = avg_rank
        t = j - i + 1
        if t > 1:
            tie_counts.append(t)
        i = j + 1

    r1 = sum(r for r, (_, grp) in zip(ranks, combined) if grp == 0)
    u1 = r1 - n1 * (n1 + 1) / 2.0
    u2 = n1 * n2 - u1
    u = min(u1, u2)

    n = n1 + n2
    mu = n1 * n2 / 2.0
    tie_term = sum(t * (t * t - 1) for t in tie_counts) / (n * (n - 1)) if n > 1 else 0.0
    sigma2 = (n1 * n2 / 12.0) * ((n + 1) - tie_term)
    if sigma2 <= 1e-18:
        return 1.0
    z = (abs(u - mu) - 0.5) / math.sqrt(sigma2)
    z = max(0.0, z)
    return min(1.0, max(0.0, math.erfc(z / math.sqrt(2.0))))


def fishers_exact_pvalue(pass_a: int, fail_a: int, pass_b: int, fail_b: int) -> float:
    """Exact two-sided Fisher's Exact test p-value for a 2x2 pass/fail contingency table."""
    a, b, c, d = int(pass_a), int(fail_a), int(pass_b), int(fail_b)
    r1 = a + b
    r2 = c + d
    c1 = a + c
    n = r1 + r2
    if n <= 0:
        return 1.0

    def _hypergeom_prob(k: int) -> float:
        return (math.comb(r1, k) * math.comb(r2, c1 - k)) / math.comb(n, c1)

    p_obs = _hypergeom_prob(a)
    lo = max(0, c1 - r2)
    hi = min(r1, c1)
    p_total = sum(_hypergeom_prob(k) for k in range(lo, hi + 1) if _hypergeom_prob(k) <= p_obs + 1e-12)
    return min(1.0, max(0.0, p_total))


def pareto_hypervolume_2d(
    points: Sequence[tuple[float, float]],
    *,
    ref_point: tuple[float, float] = (0.0, 0.0),
) -> float:
    """Exact 2D hypervolume dominated by maximization *points* above *ref_point*."""
    rx, ry = ref_point
    valid = [(x, y) for x, y in points if math.isfinite(x) and math.isfinite(y) and x > rx and y > ry]
    if not valid:
        return 0.0
    # Sort descending by x; keep strictly increasing y (non-dominated frontier)
    valid.sort(key=lambda pt: (-pt[0], -pt[1]))
    frontier: list[tuple[float, float]] = []
    max_y = ry
    for x, y in valid:
        if y > max_y:
            frontier.append((x, y))
            max_y = y

    # Compute exact area of union of rectangles [rx, x] x [ry, y]
    hv = 0.0
    prev_y = ry
    for x, y in frontier:
        hv += (x - rx) * (y - prev_y)
        prev_y = y
    return hv


# ---------------------------------------------------------------------------
# 2. Per-Trial Trajectory, Health & Efficiency Extraction
# ---------------------------------------------------------------------------


@dataclass
class TrialMetrics:
    circuit: str
    tier: str
    tunable_dim_D: int
    method: str
    trial_id: int
    converged: bool
    evals_used: int
    total_runtime_s: float
    t_llm_s: float
    t_spectre_s: float
    t_bridge_s: float
    total_tokens: int
    prompt_token_slope: float | None
    est_cost_usd: float
    best_fom: float | None
    fom_ratio_to_ref: float | None
    fom_quality_ratio: float | None
    best_area_um2: float | None
    area_ratio_to_ref: float | None
    best_min_vds_margin_mv: float | None
    retention_rate: float | None
    directional_step_accuracy_pct: float | None
    self_correction_recovery_pct: float | None
    redundant_oscillation_rate_pct: float
    svs_curve: list[float] = field(default_factory=list)


def _params_close(p1: Mapping[str, float], p2: Mapping[str, float], rel_tol: float = 1e-4) -> bool:
    if set(p1.keys()) != set(p2.keys()):
        return False
    for k, v1 in p1.items():
        v2 = p2[k]
        if abs(v1 - v2) > max(1e-12, rel_tol * max(abs(v1), abs(v2))):
            return False
    return True


def _desired_metric_direction(metric_name: str, spec: DesignSpec) -> int:
    for c in spec.constraints:
        if c.metric == metric_name:
            if c.op == ">=":
                return +1
            if c.op == "<=":
                return -1
            return 0
    if metric_name == spec.objective_metric:
        return +1 if spec.objective_sense == "max" else -1
    return 0


def analyze_trial_trajectory(records: Sequence[IterationRecord], spec: DesignSpec) -> dict[str, float | None]:
    """Compute Agent Trajectory & Reasoning Quality metrics on non-signoff iterations."""
    opt_recs = [r for r in records if r.phase != "signoff"]
    if len(opt_recs) < 2:
        return {
            "directional_step_accuracy_pct": None,
            "self_correction_recovery_pct": None,
            "redundant_oscillation_rate_pct": 0.0,
        }

    # 1. Directional Step Accuracy (%)
    dir_checks = 0
    dir_hits = 0
    for prev, cur in zip(opt_recs[:-1], opt_recs[1:]):
        tgt = cur.targeted_metric
        if not tgt or not prev.valid_sim or not cur.valid_sim:
            continue
        v_prev = prev.metrics.get(tgt)
        v_cur = cur.metrics.get(tgt)
        if v_prev is None or v_cur is None:
            continue
        desired = _desired_metric_direction(tgt, spec)
        if desired == 0:
            # Equality constraint: check distance to target decreased
            tgt_val = next((c.target for c in spec.constraints if c.metric == tgt), None)
            if tgt_val is None:
                continue
            dir_checks += 1
            if abs(v_cur - tgt_val) <= abs(v_prev - tgt_val) + 1e-12:
                dir_hits += 1
        else:
            dir_checks += 1
            if (v_cur - v_prev) * desired >= -1e-12:
                dir_hits += 1

    # 2. Self-Correction Recovery Rate (%)
    regressed_events = 0
    recovered_events = 0
    for i in range(1, len(opt_recs) - 1):
        prev, cur, nxt = opt_recs[i - 1], opt_recs[i], opt_recs[i + 1]
        prev_svs = prev.svs if prev.svs is not None else 1e6
        cur_svs = cur.svs if cur.svs is not None else 1e6
        nxt_svs = nxt.svs if nxt.svs is not None else 1e6
        is_failure_or_regression = (not cur.valid_sim) or (cur_svs > prev_svs + 1e-12)
        if is_failure_or_regression:
            regressed_events += 1
            if nxt.valid_sim and ((not cur.valid_sim) or (nxt_svs < cur_svs - 1e-12)):
                recovered_events += 1

    # 3. Redundant Proposal / Oscillation Rate (%)
    redundant_or_osc = 0
    seen_params: list[dict[str, float]] = [dict(opt_recs[0].params)]
    for i in range(1, len(opt_recs)):
        cur_p = opt_recs[i].params
        is_dup = any(_params_close(cur_p, old_p) for old_p in seen_params)
        is_osc = False
        if not is_dup and i >= 2:
            # Oscillation: single-parameter step immediately reverses sign back toward i-2
            p_prev2 = opt_recs[i - 2].params
            p_prev1 = opt_recs[i - 1].params
            changed1 = [k for k in cur_p if abs(p_prev1.get(k, 0.0) - p_prev2.get(k, 0.0)) > 1e-12]
            changed2 = [k for k in cur_p if abs(cur_p[k] - p_prev1.get(k, 0.0)) > 1e-12]
            if len(changed1) == 1 and changed1 == changed2:
                k = changed1[0]
                d1 = p_prev1[k] - p_prev2[k]
                d2 = cur_p[k] - p_prev1[k]
                if d1 * d2 < 0:
                    is_osc = True
        if is_dup or is_osc:
            redundant_or_osc += 1
        seen_params.append(dict(cur_p))

    return {
        "directional_step_accuracy_pct": (100.0 * dir_hits / dir_checks) if dir_checks > 0 else None,
        "self_correction_recovery_pct": (100.0 * recovered_events / regressed_events) if regressed_events > 0 else None,
        "redundant_oscillation_rate_pct": 100.0 * redundant_or_osc / (len(opt_recs) - 1),
    }


def extract_trial_metrics(
    trial_dir: str | Path,
    *,
    method: str,
    trial_id: int = 1,
    spec: DesignSpec | None = None,
) -> TrialMetrics:
    """Load one trial directory (spec.yaml + iterations.jsonl + optional nominal_signoff.json)."""
    ledger = ProjectLedger(trial_dir)
    loaded_spec = spec or ledger.load_spec()
    records = ledger.load_records()
    opt_recs = [r for r in records if r.phase != "signoff"]

    best = ledger.get_best_record()
    # Consider only non-signoff best for optimization convergence
    opt_valid = [r for r in opt_recs if r.sim_ok and r.digest is not None]
    best_opt = min(opt_valid, key=ProjectLedger._rank_key) if opt_valid else best
    converged = bool(best_opt is not None and best_opt.passed_all_specs)

    t_llm = sum(r.t_llm_s for r in opt_recs)
    t_spec = sum(r.t_spectre_s for r in opt_recs)
    t_bridge = sum(r.t_bridge_s for r in opt_recs)
    total_runtime = t_llm + t_spec + t_bridge
    total_tokens = sum(r.prompt_tokens + r.completion_tokens for r in opt_recs)
    total_cost = sum(r.est_cost_usd for r in opt_recs)

    prompt_xs = [float(r.iter or r.iter_id) for r in opt_recs if r.prompt_tokens > 0]
    prompt_ys = [float(r.prompt_tokens) for r in opt_recs if r.prompt_tokens > 0]
    prompt_slope = ols_slope(prompt_xs, prompt_ys)

    fom_metric = (
        loaded_spec.fom_definition.metric
        if loaded_spec.fom_definition is not None
        else loaded_spec.objective_metric
    )
    fom_sense = (
        loaded_spec.fom_definition.sense
        if loaded_spec.fom_definition is not None
        else loaded_spec.objective_sense
    )
    best_fom = best_opt.metrics.get(fom_metric) if best_opt else None
    best_area = best_opt.total_gate_area_um2 if best_opt else None
    best_vds = best_opt.min_vds_margin_mv if best_opt else None

    fom_ratio: float | None = None
    fom_quality: float | None = None
    area_ratio: float | None = None
    ref = loaded_spec.reference_baseline
    if ref is not None:
        if best_fom is not None and abs(ref.fom_ref) > 1e-18:
            fom_ratio = best_fom / ref.fom_ref
            fom_quality = fom_ratio if fom_sense == "max" else (ref.fom_ref / max(best_fom, 1e-18))
        if best_area is not None and ref.area_ref_um2 > 1e-18:
            area_ratio = best_area / ref.area_ref_um2

    retention_rate: float | None = None
    sig_path = Path(trial_dir) / "preview" / "data" / "nominal_signoff.json"
    if sig_path.is_file():
        try:
            sig_data = json.loads(sig_path.read_text(encoding="utf-8"))
            if "retention_rate" in sig_data and sig_data["retention_rate"] is not None:
                retention_rate = float(sig_data["retention_rate"])
        except Exception:
            pass

    traj = analyze_trial_trajectory(records, loaded_spec)

    # Best-so-far SVS curve over optimization iterations
    svs_curve: list[float] = []
    cur_best_svs = math.inf
    for r in opt_recs:
        val = float(r.svs) if (r.svs is not None and math.isfinite(r.svs)) else 1e3
        cur_best_svs = min(cur_best_svs, val)
        svs_curve.append(cur_best_svs)

    return TrialMetrics(
        circuit=loaded_spec.project_name,
        tier=loaded_spec.tier or "tier1",
        tunable_dim_D=int(loaded_spec.tunable_dim_d or len(loaded_spec.parameters)),
        method=method,
        trial_id=trial_id,
        converged=converged,
        evals_used=len(opt_recs),
        total_runtime_s=total_runtime,
        t_llm_s=t_llm,
        t_spectre_s=t_spec,
        t_bridge_s=t_bridge,
        total_tokens=total_tokens,
        prompt_token_slope=prompt_slope,
        est_cost_usd=total_cost,
        best_fom=best_fom,
        fom_ratio_to_ref=fom_ratio,
        fom_quality_ratio=fom_quality,
        best_area_um2=best_area,
        area_ratio_to_ref=area_ratio,
        best_min_vds_margin_mv=best_vds,
        retention_rate=retention_rate,
        directional_step_accuracy_pct=traj["directional_step_accuracy_pct"],
        self_correction_recovery_pct=traj["self_correction_recovery_pct"],
        redundant_oscillation_rate_pct=float(traj["redundant_oscillation_rate_pct"] or 0.0),
        svs_curve=svs_curve,
    )


# ---------------------------------------------------------------------------
# 3. Campaign Aggregation, Pairwise Significance & Scaling Curves
# ---------------------------------------------------------------------------


def aggregate_method_summary(trials: Sequence[TrialMetrics]) -> dict[str, Any]:
    """Compute all Efficiency/Cost, Physical Health, Multi-Objective, and Trajectory summaries."""
    n = len(trials)
    n_pass = sum(1 for t in trials if t.converged)
    pass_rate = (n_pass / n) if n > 0 else 0.0
    ci_lo, ci_hi = wilson_ci(n_pass, n)

    evals_list = [t.evals_used for t in trials]
    ert = expected_running_time(evals_list, [t.converged for t in trials])

    tot_llm = sum(t.t_llm_s for t in trials)
    tot_spec = sum(t.t_spectre_s for t in trials)
    tot_bridge = sum(t.t_bridge_s for t in trials)
    tot_time = tot_llm + tot_spec + tot_bridge
    latency_share = {
        "llm": (tot_llm / tot_time) if tot_time > 1e-12 else 0.0,
        "spectre": (tot_spec / tot_time) if tot_time > 1e-12 else 0.0,
        "bridge": (tot_bridge / tot_time) if tot_time > 1e-12 else 0.0,
    }

    # 2D Pareto Hypervolume over (fom_quality_ratio, area_efficiency = 1 / area_ratio)
    hv_points: list[tuple[float, float]] = []
    for t in trials:
        if t.converged and t.fom_quality_ratio is not None and t.area_ratio_to_ref is not None and t.area_ratio_to_ref > 0:
            hv_points.append((t.fom_quality_ratio, 1.0 / t.area_ratio_to_ref))
    hv = pareto_hypervolume_2d(hv_points, ref_point=(0.0, 0.0))

    ret_vals = [t.retention_rate for t in trials if t.converged and t.retention_rate is not None]
    dir_vals = [t.directional_step_accuracy_pct for t in trials if t.directional_step_accuracy_pct is not None]
    rec_vals = [t.self_correction_recovery_pct for t in trials if t.self_correction_recovery_pct is not None]
    osc_vals = [t.redundant_oscillation_rate_pct for t in trials]
    slope_vals = [t.prompt_token_slope for t in trials if t.prompt_token_slope is not None]

    return {
        "n_trials": n,
        "n_passed": n_pass,
        "pass_rate": pass_rate,
        "wilson_ci_95": [ci_lo, ci_hi],
        "ert": ert if math.isfinite(ert) else None,
        "iterations": median_iqr([float(x) for x in evals_list]),
        "runtime_s": median_iqr([t.total_runtime_s for t in trials]),
        "tokens": median_iqr([float(t.total_tokens) for t in trials]),
        "cost_usd": median_iqr([t.est_cost_usd for t in trials]),
        "fom": median_iqr([t.best_fom for t in trials if t.best_fom is not None]),
        "latency_share": latency_share,
        "prompt_token_growth_slope": median_iqr(slope_vals)["median"],
        "gate_area_um2": median_iqr([t.best_area_um2 for t in trials if t.best_area_um2 is not None]),
        "min_vds_margin_mv": median_iqr([t.best_min_vds_margin_mv for t in trials if t.best_min_vds_margin_mv is not None]),
        "sizing_sensitivity_retention_rate": (sum(ret_vals) / len(ret_vals)) if ret_vals else None,
        "fom_ratio_to_ref": median_iqr([t.fom_ratio_to_ref for t in trials if t.fom_ratio_to_ref is not None]),
        "area_ratio_to_ref": median_iqr([t.area_ratio_to_ref for t in trials if t.area_ratio_to_ref is not None]),
        "pareto_hypervolume": hv,
        "directional_step_accuracy_pct": median_iqr(dir_vals)["median"],
        "self_correction_recovery_pct": median_iqr(rec_vals)["median"],
        "redundant_oscillation_rate_pct": median_iqr(osc_vals)["median"],
    }


def compute_campaign_report(
    trials: Sequence[TrialMetrics],
    *,
    reference_method: str = "physics_guided",
) -> dict[str, Any]:
    """Build full multi-method statistical report, pairwise p-values, and D-scaling curve."""
    methods = sorted({t.method for t in trials})
    by_method: dict[str, list[TrialMetrics]] = {m: [t for t in trials if t.method == m] for m in methods}
    method_summaries = {m: aggregate_method_summary(ts) for m, ts in by_method.items()}

    # Pairwise significance vs. reference_method
    pairwise: list[dict[str, Any]] = []
    if reference_method in by_method:
        ref_trials = by_method[reference_method]
        ref_pass = sum(1 for t in ref_trials if t.converged)
        ref_fail = len(ref_trials) - ref_pass
        ref_evals = [float(t.evals_used) for t in ref_trials]
        ref_costs = [t.est_cost_usd for t in ref_trials]
        for other in methods:
            if other == reference_method:
                continue
            oth_trials = by_method[other]
            oth_pass = sum(1 for t in oth_trials if t.converged)
            oth_fail = len(oth_trials) - oth_pass
            pairwise.append(
                {
                    "method_a": reference_method,
                    "method_b": other,
                    "fisher_exact_pass_p": fishers_exact_pvalue(ref_pass, ref_fail, oth_pass, oth_fail),
                    "mann_whitney_evals_p": mann_whitney_u_pvalue(ref_evals, [float(t.evals_used) for t in oth_trials]),
                    "mann_whitney_cost_p": mann_whitney_u_pvalue(ref_costs, [t.est_cost_usd for t in oth_trials]),
                }
            )

    # Dimensionality Scaling Curve: median simulations vs tunable dimension D per method
    dims = sorted({t.tunable_dim_D for t in trials})
    dim_scaling: dict[str, list[dict[str, Any]]] = {}
    for m in methods:
        pts: list[dict[str, Any]] = []
        for d in dims:
            sub = [t for t in by_method[m] if t.tunable_dim_D == d]
            if not sub:
                continue
            stats = median_iqr([float(t.evals_used) for t in sub])
            pts.append(
                {
                    "tunable_dim_D": d,
                    "n_trials": len(sub),
                    "pass_rate": sum(1 for t in sub if t.converged) / len(sub),
                    "median_evals": stats["median"],
                    "iqr_evals": stats["iqr"],
                }
            )
        dim_scaling[m] = pts

    return {
        "methods": methods,
        "method_summaries": method_summaries,
        "pairwise_significance": pairwise,
        "dimensionality_scaling": dim_scaling,
    }


def load_campaign_trials(campaign_summary_path: str | Path) -> list[TrialMetrics]:
    """Load all ``TrialMetrics`` referenced by a ``campaign_summary.json`` file."""
    data = json.loads(Path(campaign_summary_path).read_text(encoding="utf-8"))
    out: list[TrialMetrics] = []
    for item in data.get("trials", []):
        out.append(
            extract_trial_metrics(
                item["trial_dir"],
                method=str(item["method"]),
                trial_id=int(item.get("trial_id", 1)),
            )
        )
    return out


# ---------------------------------------------------------------------------
# 4. Markdown & LaTeX Table Exporters
# ---------------------------------------------------------------------------


def _fmt_num(val: float | None, fmt: str = ".2f", suffix: str = "") -> str:
    if val is None or not math.isfinite(val):
        return "-"
    return f"{val:{fmt}}{suffix}"


def _fmt_med_iqr(stats: Mapping[str, float | None], fmt: str = ".2f") -> str:
    med = stats.get("median")
    iqr = stats.get("iqr")
    if med is None:
        return "-"
    if iqr is None:
        return f"{med:{fmt}}"
    return f"{med:{fmt}} ({iqr:{fmt}})"


def render_markdown_tables(report: Mapping[str, Any]) -> str:
    """Export Efficiency/Cost, Physical Health, Trajectory, Significance, and D-Scaling Markdown tables."""
    summaries: Mapping[str, dict[str, Any]] = report["method_summaries"]
    lines: list[str] = ["# Analog-Agent Statistical Evaluation Report", ""]

    # Table 1: Efficiency & Cost
    lines.extend([
        "## 1. Efficiency & Cost",
        "| Method | Pass Rate (95% Wilson CI) | ERT | Iter Med (IQR) | Runtime s Med (IQR) | Tokens Med (IQR) | Cost $ Med (IQR) | Latency Share (LLM/Spec/Br) | Prompt Slope |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ])
    for m, s in summaries.items():
        lo, hi = s["wilson_ci_95"]
        pr = f"{s['pass_rate']*100:.1f}% [{lo*100:.1f}%, {hi*100:.1f}%]"
        ls = s["latency_share"]
        lshare = f"{ls['llm']*100:.0f}%/{ls['spectre']*100:.0f}%/{ls['bridge']*100:.0f}%"
        lines.append(
            f"| {m} | {pr} | {_fmt_num(s['ert'], '.1f')} | {_fmt_med_iqr(s['iterations'], '.1f')} | "
            f"{_fmt_med_iqr(s['runtime_s'], '.3f')} | {_fmt_med_iqr(s['tokens'], '.0f')} | "
            f"{_fmt_med_iqr(s['cost_usd'], '.4f')} | {lshare} | {_fmt_num(s['prompt_token_growth_slope'], '.1f')} |"
        )

    # Table 2: Physical Health & Multi-Objective Scaling
    lines.extend([
        "",
        "## 2. Physical Circuit Health & Multi-Objective Scaling",
        "| Method | Gate Area um^2 Med (IQR) | Min Vds Margin mV Med (IQR) | ±5% Retention | FoM_AI/FoM_ref Med (IQR) | Area_AI/Area_ref Med (IQR) | Pareto HV |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ])
    for m, s in summaries.items():
        ret = f"{s['sizing_sensitivity_retention_rate']*100:.1f}%" if s["sizing_sensitivity_retention_rate"] is not None else "-"
        lines.append(
            f"| {m} | {_fmt_med_iqr(s['gate_area_um2'], '.2f')} | {_fmt_med_iqr(s['min_vds_margin_mv'], '.1f')} | "
            f"{ret} | {_fmt_med_iqr(s['fom_ratio_to_ref'], '.2f')} | {_fmt_med_iqr(s['area_ratio_to_ref'], '.2f')} | "
            f"{_fmt_num(s['pareto_hypervolume'], '.3f')} |"
        )

    # Table 3: Agent Trajectory & Reasoning Quality
    lines.extend([
        "",
        "## 3. Agent Trajectory & Reasoning Quality",
        "| Method | Directional Step Accuracy (%) | Self-Correction Recovery (%) | Redundant / Oscillation Rate (%) |",
        "|---|---:|---:|---:|",
    ])
    for m, s in summaries.items():
        lines.append(
            f"| {m} | {_fmt_num(s['directional_step_accuracy_pct'], '.1f', '%')} | "
            f"{_fmt_num(s['self_correction_recovery_pct'], '.1f', '%')} | "
            f"{_fmt_num(s['redundant_oscillation_rate_pct'], '.1f', '%')} |"
        )

    # Table 4: Statistical Significance
    pairwise = report.get("pairwise_significance") or []
    if pairwise:
        lines.extend([
            "",
            "## 4. Statistical Significance Tests",
            "| Comparison | Fisher's Exact p (Pass Rate) | Mann-Whitney U p (Evals) | Mann-Whitney U p (Cost) |",
            "|---|---:|---:|---:|",
        ])
        for row in pairwise:
            lines.append(
                f"| {row['method_a']} vs. {row['method_b']} | "
                f"{_fmt_num(row['fisher_exact_pass_p'], '.4f')} | "
                f"{_fmt_num(row['mann_whitney_evals_p'], '.4f')} | "
                f"{_fmt_num(row['mann_whitney_cost_p'], '.4f')} |"
            )

    return "\n".join(lines) + "\n"


def _tex_escape(text: str) -> str:
    return text.replace("_", r"\_").replace("%", r"\%").replace("$", r"\$")


def render_latex_tables(report: Mapping[str, Any]) -> str:
    """Export publication-ready LaTeX ``booktabs`` tables for thesis inclusion."""
    summaries: Mapping[str, dict[str, Any]] = report["method_summaries"]
    lines: list[str] = [
        "% Auto-generated by analog_agent.analysis.report",
        r"\begin{table}[t]",
        r"\centering",
        r"\caption{Nominal Spec Convergence Efficiency, Physical Health, and Reasoning Quality}",
        r"\begin{tabular}{lccccccc}",
        r"\toprule",
        r"Method & Pass Rate (95\% CI) & ERT & Area ($\mu\text{m}^2$) & $\min \Delta V_{DS}$ (mV) & $\pm 5\%$ Ret. & HV & Dir. Acc. \\",
        r"\midrule",
    ]
    for m, s in summaries.items():
        lo, hi = s["wilson_ci_95"]
        pr = f"{s['pass_rate']*100:.1f}\\% [{lo*100:.0f},{hi*100:.0f}]"
        ret = f"{s['sizing_sensitivity_retention_rate']*100:.1f}\\%" if s["sizing_sensitivity_retention_rate"] is not None else "--"
        dir_acc = f"{s['directional_step_accuracy_pct']:.1f}\\%" if s["directional_step_accuracy_pct"] is not None else "--"
        lines.append(
            f"{_tex_escape(m)} & {pr} & {_fmt_num(s['ert'], '.1f')} & "
            f"{_fmt_num(s['gate_area_um2']['median'], '.2f')} & "
            f"{_fmt_num(s['min_vds_margin_mv']['median'], '.1f')} & "
            f"{ret} & {_fmt_num(s['pareto_hypervolume'], '.3f')} & {dir_acc} \\\\"
        )
    lines.extend([
        r"\bottomrule",
        r"\end{tabular}",
        r"\end{table}",
        "",
    ])
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# 5. Publication-Grade Plots (Matplotlib primary + clean SVG fallback)
# ---------------------------------------------------------------------------


def _write_svg_line_chart(
    out_path: Path,
    title: str,
    x_label: str,
    y_label: str,
    series: Mapping[str, list[tuple[float, float]]],
) -> Path:
    """Clean standalone publication SVG fallback when Matplotlib is not installed."""
    w, h = 680, 400
    pad_l, pad_r, pad_t, pad_b = 70, 150, 45, 55
    pw, ph = w - pad_l - pad_r, h - pad_t - pad_b
    all_pts = [pt for pts in series.values() for pt in pts]
    xs = [p[0] for p in all_pts] or [0.0, 1.0]
    ys = [p[1] for p in all_pts] or [0.0, 1.0]
    xmin, xmax = min(xs), max(xs)
    ymin, ymax = min(0.0, min(ys)), max(ys)
    if xmax <= xmin:
        xmax = xmin + 1.0
    if ymax <= ymin:
        ymax = ymin + 1.0

    def _sx(x: float) -> float:
        return pad_l + (x - xmin) / (xmax - xmin) * pw

    def _sy(y: float) -> float:
        return pad_t + ph - (y - ymin) / (ymax - ymin) * ph

    colors = ["#1f77b4", "#d62728", "#2ca02c", "#ff7f0e", "#9467bd", "#8c564b"]
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        f'<text x="{w/2:.1f}" y="26" text-anchor="middle" font-family="sans-serif" font-size="15" font-weight="bold">{title}</text>',
        f'<line x1="{pad_l}" y1="{pad_t+ph}" x2="{pad_l+pw}" y2="{pad_t+ph}" stroke="#222" stroke-width="1.5"/>',
        f'<line x1="{pad_l}" y1="{pad_t}" x2="{pad_l}" y2="{pad_t+ph}" stroke="#222" stroke-width="1.5"/>',
        f'<text x="{pad_l+pw/2:.1f}" y="{h-14}" text-anchor="middle" font-family="sans-serif" font-size="12">{x_label}</text>',
        f'<text x="18" y="{pad_t+ph/2:.1f}" text-anchor="middle" font-family="sans-serif" font-size="12" transform="rotate(-90 18 {pad_t+ph/2:.1f})">{y_label}</text>',
    ]
    for idx, (label, pts) in enumerate(series.items()):
        col = colors[idx % len(colors)]
        if pts:
            coords = " ".join(f"{_sx(x):.1f},{_sy(y):.1f}" for x, y in pts)
            svg.append(f'<polyline fill="none" stroke="{col}" stroke-width="2.2" points="{coords}"/>')
            for x, y in pts:
                svg.append(f'<circle cx="{_sx(x):.1f}" cy="{_sy(y):.1f}" r="3.5" fill="{col}"/>')
        ly = pad_t + 18 + idx * 20
        svg.append(f'<line x1="{pad_l+pw+14}" y1="{ly-4}" x2="{pad_l+pw+32}" y2="{ly-4}" stroke="{col}" stroke-width="2.5"/>')
        svg.append(f'<text x="{pad_l+pw+38}" y="{ly}" font-family="sans-serif" font-size="11">{label}</text>')
    svg.append("</svg>")
    out_path.write_text("\n".join(svg), encoding="utf-8")
    return out_path


def export_plots(
    trials: Sequence[TrialMetrics],
    report: Mapping[str, Any],
    output_dir: str | Path,
) -> dict[str, Path]:
    """Generate publication-grade plots (Matplotlib PNG when available, clean SVG fallback)."""
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    generated: dict[str, Path] = {}

    # Prepare data series
    methods = report["methods"]
    conv_series: dict[str, list[tuple[float, float]]] = {}
    for m in methods:
        curves = [t.svs_curve for t in trials if t.method == m and t.svs_curve]
        if not curves:
            continue
        max_len = max(len(c) for c in curves)
        pts: list[tuple[float, float]] = []
        for step in range(max_len):
            vals = [c[min(step, len(c) - 1)] for c in curves]
            med = quantile(vals, 0.50)
            if med is not None:
                pts.append((float(step + 1), med))
        conv_series[m] = pts

    dim_series: dict[str, list[tuple[float, float]]] = {}
    for m, rows in report["dimensionality_scaling"].items():
        pts = [
            (float(r["tunable_dim_D"]), float(r["median_evals"]))
            for r in rows
            if r.get("median_evals") is not None
        ]
        if pts:
            dim_series[m] = pts

    try:
        import matplotlib  # type: ignore[import-not-found]

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt  # type: ignore[import-not-found]

        # 1. Convergence Curves
        fig, ax = plt.subplots(figsize=(6.5, 4.0), dpi=180)
        for m, pts in conv_series.items():
            ax.plot([p[0] for p in pts], [p[1] for p in pts], marker="o", markersize=3, label=m)
        ax.set_title("Nominal Convergence (Median Best SVS vs. Iteration)")
        ax.set_xlabel("Spectre Evaluation Iteration")
        ax.set_ylabel("Normalized Spec Violation Score (SVS)")
        ax.grid(True, alpha=0.3)
        ax.legend(fontsize=8)
        p_conv = out_dir / "convergence_curves.png"
        fig.tight_layout()
        fig.savefig(p_conv)
        plt.close(fig)
        generated["convergence_curves"] = p_conv

        # 2. Dimensionality Scaling Curve
        fig, ax = plt.subplots(figsize=(6.5, 4.0), dpi=180)
        for m, pts in dim_series.items():
            ax.plot([p[0] for p in pts], [p[1] for p in pts], marker="s", label=m)
        ax.set_title("Dimensionality Scaling (Median Simulations vs. Tunable Dim D)")
        ax.set_xlabel("Tunable Parameter Count (D)")
        ax.set_ylabel("Median Simulations")
        ax.grid(True, alpha=0.3)
        ax.legend(fontsize=8)
        p_dim = out_dir / "dimensionality_scaling.png"
        fig.tight_layout()
        fig.savefig(p_dim)
        plt.close(fig)
        generated["dimensionality_scaling"] = p_dim

        # 3. Latency Share Breakdown
        fig, ax = plt.subplots(figsize=(6.5, 4.0), dpi=180)
        m_names = list(report["method_summaries"].keys())
        llm_sh = [report["method_summaries"][m]["latency_share"]["llm"] * 100.0 for m in m_names]
        spec_sh = [report["method_summaries"][m]["latency_share"]["spectre"] * 100.0 for m in m_names]
        br_sh = [report["method_summaries"][m]["latency_share"]["bridge"] * 100.0 for m in m_names]
        xs = list(range(len(m_names)))
        ax.bar(xs, llm_sh, label="LLM")
        ax.bar(xs, spec_sh, bottom=llm_sh, label="Spectre")
        ax.bar(xs, br_sh, bottom=[a + b for a, b in zip(llm_sh, spec_sh)], label="Bridge")
        ax.set_xticks(xs)
        ax.set_xticklabels(m_names, rotation=20, ha="right", fontsize=8)
        ax.set_ylabel("Wall-Clock Share (%)")
        ax.set_title("Closed-Loop Latency Breakdown")
        ax.legend(fontsize=8)
        p_lat = out_dir / "latency_breakdown.png"
        fig.tight_layout()
        fig.savefig(p_lat)
        plt.close(fig)
        generated["latency_breakdown"] = p_lat

        # 4. Normalized FoM vs Area Pareto Scatter
        fig, ax = plt.subplots(figsize=(6.5, 4.0), dpi=180)
        for m in methods:
            pts = [
                (t.area_ratio_to_ref, t.fom_quality_ratio)
                for t in trials
                if t.method == m and t.converged and t.area_ratio_to_ref and t.fom_quality_ratio
            ]
            if pts:
                ax.scatter([p[0] for p in pts], [p[1] for p in pts], label=m, alpha=0.8)
        ax.axvline(1.0, color="gray", linestyle="--", linewidth=1)
        ax.axhline(1.0, color="gray", linestyle="--", linewidth=1)
        ax.set_xlabel("Area_AI / Area_ref (lower is smaller)")
        ax.set_ylabel("Normalized FoM Quality vs. Reference (higher is better)")
        ax.set_title("Normalized Multi-Objective Trade-Off vs. Reference Sizing")
        ax.grid(True, alpha=0.3)
        ax.legend(fontsize=8)
        p_par = out_dir / "pareto_frontier.png"
        fig.tight_layout()
        fig.savefig(p_par)
        plt.close(fig)
        generated["pareto_frontier"] = p_par
    except ImportError:
        generated["convergence_curves"] = _write_svg_line_chart(
            out_dir / "convergence_curves.svg",
            "Nominal Convergence (Median Best SVS vs. Iteration)",
            "Spectre Evaluation Iteration",
            "Normalized SVS",
            conv_series,
        )
        generated["dimensionality_scaling"] = _write_svg_line_chart(
            out_dir / "dimensionality_scaling.svg",
            "Dimensionality Scaling (Median Simulations vs. Tunable Dim D)",
            "Tunable Parameter Count (D)",
            "Median Simulations",
            dim_series,
        )

    return generated


def generate_full_report(
    trials: Sequence[TrialMetrics],
    output_dir: str | Path,
    *,
    reference_method: str = "physics_guided",
) -> dict[str, Any]:
    """Compute statistical report and export JSON, Markdown, LaTeX, and plots into *output_dir*."""
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    report = compute_campaign_report(trials, reference_method=reference_method)

    json_path = out_dir / "report.json"
    md_path = out_dir / "summary.md"
    tex_path = out_dir / "summary.tex"

    json_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    md_path.write_text(render_markdown_tables(report), encoding="utf-8")
    tex_path.write_text(render_latex_tables(report), encoding="utf-8")
    plots = export_plots(trials, report, out_dir / "plots")

    return {
        "report": report,
        "json_path": str(json_path),
        "markdown_path": str(md_path),
        "latex_path": str(tex_path),
        "plots": {k: str(v) for k, v in plots.items()},
    }
