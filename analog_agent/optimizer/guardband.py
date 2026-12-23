"""Dynamic Nominal-to-PVT & Lithographic Guardband Auto-Centering (`analog-pvt-guardband-centering` skill).

Measures worst-case specification drift across process/voltage/temperature (PVT) corners
and `±5%` lithographic width perturbations, then shifts nominal optimization targets by
`safety_factor * max_corner_drift` so fast 1-run nominal optimization produces 100%
multi-corner-passing silicon without paying `N_corners` SPICE runs on every inner step.
"""

from __future__ import annotations

import math
from typing import Any, Mapping, Sequence

from analog_agent.schemas import AnalysisDigest, DesignSpec


def compute_guardband_report(
    spec: DesignSpec,
    nominal_metrics: Mapping[str, float | None],
    corner_rows: Sequence[Mapping[str, Any]],
    *,
    safety_factor: float = 1.12,
) -> dict[str, Any]:
    """Compute per-constraint PVT drift vectors and guardbanded nominal targets."""
    shifts: list[dict[str, Any]] = []
    all_corners_pass = True

    for cr in corner_rows:
        p_flag = cr.get("passed", cr.get("pass"))
        if p_flag is None:
            p_flag = cr.get("svs", 1.0) == 0.0
        if not bool(p_flag):
            all_corners_pass = False

    for c in spec.constraints:
        if not c.hard:
            continue
        m_nom = nominal_metrics.get(c.metric)
        corner_vals: list[tuple[str, float]] = []
        for cr in corner_rows:
            lbl = str(cr.get("corner") or cr.get("label") or "corner")
            m_dict = (
                cr.get("metrics")
                if isinstance(cr.get("metrics"), Mapping)
                else (cr.get("key_metrics") if isinstance(cr.get("key_metrics"), Mapping) else cr)
            )
            val = m_dict.get(c.metric) if isinstance(m_dict, Mapping) else None
            if val is not None and math.isfinite(float(val)):
                corner_vals.append((lbl, float(val)))

        if m_nom is None or not corner_vals:
            shifts.append({
                "metric": c.metric,
                "op": c.op,
                "orig_target": c.target,
                "guarded_target": c.target,
                "nominal_val": m_nom,
                "worst_corner": None,
                "worst_val": None,
                "drift": 0.0,
                "corner_passed": True,
            })
            continue

        nom_f = float(m_nom)
        if c.op == ">=":
            worst_lbl, worst_v = min(corner_vals, key=lambda kv: kv[1])
            drift = max(0.0, nom_f - worst_v)
            guarded = c.target + safety_factor * drift
            c_pass = worst_v >= c.target
        elif c.op == "<=":
            worst_lbl, worst_v = max(corner_vals, key=lambda kv: kv[1])
            drift = max(0.0, worst_v - nom_f)
            guarded = c.target - safety_factor * drift
            # Guard against impossible negative targets (e.g. power ceiling)
            if c.target > 0:
                guarded = max(0.25 * c.target, guarded)
            c_pass = worst_v <= c.target
        else:
            worst_lbl, worst_v = max(corner_vals, key=lambda kv: abs(kv[1] - c.target))
            drift = abs(worst_v - nom_f)
            guarded = c.target
            c_pass = abs(worst_v - c.target) <= c.tolerance

        if not c_pass:
            all_corners_pass = False

        shifts.append({
            "metric": c.metric,
            "op": c.op,
            "unit": c.unit,
            "orig_target": round(c.target, 6),
            "guarded_target": round(guarded, 6),
            "nominal_val": round(nom_f, 6),
            "worst_corner": worst_lbl,
            "worst_val": round(worst_v, 6),
            "drift": round(drift, 6),
            "corner_passed": c_pass,
        })

    return {
        "circuit": spec.project_name,
        "n_corners": len(corner_rows),
        "safety_factor": safety_factor,
        "all_corners_passed": all_corners_pass,
        "constraint_shifts": shifts,
    }


def build_guardbanded_spec(
    spec: DesignSpec,
    nominal_digest: AnalysisDigest,
    corner_rows: Sequence[Mapping[str, Any]],
    *,
    safety_factor: float = 1.12,
) -> tuple[DesignSpec, dict[str, Any]]:
    """Return a copy of *spec* with nominal hard targets tightened by measured PVT corner drift."""
    rep = compute_guardband_report(spec, nominal_digest.metrics, corner_rows, safety_factor=safety_factor)
    shift_map = {s["metric"]: float(s["guarded_target"]) for s in rep["constraint_shifts"]}
    new_constraints = []
    for c in spec.constraints:
        if c.hard and c.metric in shift_map:
            new_constraints.append(c.model_copy(update={"target": shift_map[c.metric]}))
        else:
            new_constraints.append(c)
    guarded_spec = spec.model_copy(update={"constraints": new_constraints})
    return guarded_spec, rep
