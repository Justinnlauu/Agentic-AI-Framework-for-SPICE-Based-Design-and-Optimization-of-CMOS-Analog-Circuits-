"""Holistic PPA, Voltage-Headroom Cushion, Silicon Area & Bound-Centering Engine (`analog-holistic-ppa-headroom` skill).

Quantifies and actively optimizes away hidden "brittle silicon" drawbacks that survive naive
hard-constraint (`SVS == 0`) optimization:
1. Cliff-edge MOSFET saturation headroom (`Vds - Vdsat` barely above threshold).
2. Silicon active gate-area bloat (`sum(W * L)` inflating parasitic `Cgs/Cgd` and die area).
3. Quiescent power waste relative to bandwidth/transconductance efficiency (`FoM`).
4. Parameter bound slamming (`NEAR LOWER` / `NEAR UPPER` search-space pinning or ultra-short-L matching traps).
5. Fragile post-signoff `±5%` lithographic width-perturbation retention and razor-thin spec cushions.
"""

from __future__ import annotations

import math
from typing import Any, Mapping

from analog_agent.bridge.pdk import format_eng, snap_params, snap_value
from analog_agent.schemas import AnalysisDigest, DesignSpec, ParameterSpec


def default_area_budget_um2(spec: DesignSpec) -> float:
    """Return a realistic 65nm-class active gate-area budget (um^2) for *spec*."""
    ct = spec.circuit_type.lower()
    if any(k in ct for k in ("diode", "common_source", "source_follower", "common_gate")):
        topo_budget = 12.0
    elif "cascode" in ct and "mirror" in ct:
        topo_budget = 18.0
    elif "mirror" in ct or "diff_pair" in ct:
        topo_budget = 20.0
    elif "subthreshold" in ct:
        topo_budget = 35.0
    elif "beta_multiplier" in ct or "bandgap" in ct:
        topo_budget = 60.0
    elif "tia" in ct:
        topo_budget = 18.0
    else:
        # Multi-stage / cascode op-amps (7-11 MOSFETs with long-L ro >= 60 dB & CL=2pF requirements)
        topo_budget = 88.0
    if spec.reference_baseline and spec.reference_baseline.area_ref_um2:
        return max(float(spec.reference_baseline.area_ref_um2) * 1.35, topo_budget)
    return topo_budget


def required_sat_floor_mv(spec: DesignSpec) -> float:
    """Return the spec's required minimum saturation margin in mV."""
    for c in spec.constraints:
        if c.metric == "min_sat_margin_v":
            return float(c.target) * 1e3
    if spec.device_roles:
        return min(float(r.min_sat_margin_v) for r in spec.device_roles) * 1e3
    return 45.0


def evaluate_holistic_health(
    spec: DesignSpec,
    params: Mapping[str, float],
    digest: AnalysisDigest | None,
    *,
    signoff: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Compute the 5-axis Design Health Score (`DHS`, 0-100) and detect concrete analog drawbacks."""
    if digest is None or not digest.sim_ok:
        return {
            "dhs_score": 0.0,
            "grade": "F",
            "headroom_score": 0.0,
            "area_compactness_score": 0.0,
            "power_fom_score": 0.0,
            "bound_centering_score": 0.0,
            "robustness_retention_score": 0.0,
            "area_um2": None,
            "area_budget_um2": round(default_area_budget_um2(spec), 2),
            "min_vds_margin_mv": None,
            "sat_floor_mv": round(required_sat_floor_mv(spec), 1),
            "slammed_bounds": [],
            "drawbacks": ["Simulation failed or missing AnalysisDigest"],
        }

    drawbacks: list[str] = []
    sat_floor = required_sat_floor_mv(spec)
    min_vds = float(digest.min_vds_margin_mv) if digest.min_vds_margin_mv is not None else sat_floor

    # 1. Voltage Headroom Cushion Score (0-100, weight 25%)
    cushion_mv = min_vds - sat_floor
    if cushion_mv < 0:
        headroom_score = max(0.0, 45.0 + 1.2 * cushion_mv)
        drawbacks.append(
            f"Saturation violation: worst Vds-Vdsat = {min_vds:.1f} mV < {sat_floor:.1f} mV floor"
        )
    else:
        # +0 mV cushion -> 58 pts; +35 mV cushion -> 88 pts; >= +55 mV cushion -> 100 pts
        headroom_score = min(100.0, 58.0 + 42.0 * min(1.0, cushion_mv / 45.0))
        if cushion_mv < 20.0:
            drawbacks.append(
                f"Tight voltage headroom cushion: worst Vds-Vdsat = {min_vds:.1f} mV "
                f"(only +{cushion_mv:.1f} mV above {sat_floor:.0f} mV floor)"
            )

    # 2. Active Silicon Area Compactness Score (0-100, weight 25%)
    area_budget = default_area_budget_um2(spec)
    area_um2 = float(digest.total_gate_area_um2) if digest.total_gate_area_um2 is not None else area_budget
    area_ratio = area_um2 / max(area_budget, 1.0)
    if area_ratio <= 1.0:
        area_score = min(100.0, 88.0 + 12.0 * (1.0 - 0.5 * area_ratio))
    else:
        # Smooth inverse decay: 2x budget -> 62 pts; 5x budget -> 30 pts; 12x budget -> 12 pts
        area_score = max(8.0, 88.0 / (area_ratio ** 0.72))
        if area_ratio > 1.35:
            drawbacks.append(
                f"Active gate area bloat: {area_um2:.1f} um^2 vs. {area_budget:.1f} um^2 target budget ({area_ratio:.2f}x)"
            )

    # 3. Power & FoM Efficiency Score (0-100, weight 20%)
    p_c = next((c for c in spec.constraints if c.metric == "p_dc_w"), None)
    p_act = digest.metrics.get("p_dc_w")
    if p_c is not None and p_act is not None and p_c.target > 0:
        p_ratio = float(p_act) / float(p_c.target)
        if p_ratio > 1.0:
            power_score = max(10.0, 60.0 - 120.0 * (p_ratio - 1.0))
            drawbacks.append(f"Power budget exceeded: {float(p_act)*1e6:.1f} uW > {p_c.target*1e6:.1f} uW")
        else:
            # Reward >= 15% power cushion under ceiling
            power_score = min(100.0, 74.0 + 26.0 * min(1.0, (1.0 - p_ratio) / 0.30))
            if p_ratio > 0.94:
                drawbacks.append(f"Razor-thin power headroom ({p_ratio*100:.1f}% of ceiling)")
    else:
        power_score = 88.0

    # 4. Parameter Bound-Centering Score (0-100, weight 15%)
    slammed_bounds: list[str] = []
    for p in spec.parameters:
        if p.name not in params or p.max_val <= p.min_val:
            continue
        val = float(params[p.name])
        rel = (val - p.min_val) / (p.max_val - p.min_val)
        # Integer finger counts at minimum reasonable matching fingers (nf >= 2) are acceptable if >= 2
        if p.kind == "int" and val >= 2.0 and rel <= 0.04:
            continue
        if rel <= 0.035:
            slammed_bounds.append(f"{p.name} (NEAR LOWER: {format_eng(val)})")
        elif rel >= 0.965:
            slammed_bounds.append(f"{p.name} (NEAR UPPER: {format_eng(val)})")
    bound_score = max(25.0, 100.0 - 18.0 * len(slammed_bounds))
    if slammed_bounds:
        drawbacks.append(f"Parameters pinned near search bounds: {', '.join(slammed_bounds)}")

    # 5. Hard-Spec Compliance & +/-5% Width Sensitivity Retention Score (0-100, weight 15%)
    hard_margins = [m for m in digest.margins if m.hard]
    if not digest.all_hard_passed:
        rob_score = max(0.0, 45.0 - 25.0 * min(1.8, float(digest.svs)))
        failed_names = [m.metric for m in hard_margins if not m.passed]
        drawbacks.append(f"Unmet hard specifications (SVS={digest.svs:.4f}): {', '.join(failed_names)}")
    else:
        # Check worst relative spec margin cushion
        rel_cushions = [
            abs(float(m.margin)) / max(abs(float(m.target)), 1e-12)
            for m in hard_margins
            if m.margin is not None
        ]
        min_rel_cush = min(rel_cushions) if rel_cushions else 0.10
        cush_pts = min(50.0, 22.0 + 28.0 * min(1.0, min_rel_cush / 0.25))
        ret_rate = 1.0
        if signoff and signoff.get("retention_rate") is not None:
            ret_rate = float(signoff["retention_rate"])
            if ret_rate < 1.0:
                drawbacks.append(f"Fragile +/-5% width sensitivity retention ({ret_rate*100:.0f}% < 100%)")
        rob_score = min(100.0, cush_pts + 50.0 * ret_rate)

    dhs = (
        0.25 * headroom_score
        + 0.25 * area_score
        + 0.20 * power_score
        + 0.15 * bound_score
        + 0.15 * rob_score
    )
    if not digest.all_hard_passed:
        # Cap DHS below 68 whenever any hard spec is still failing
        dhs = min(dhs, 65.0)

    dhs_r = round(dhs, 1)
    grade = (
        "A+" if dhs_r >= 92.0
        else ("A" if dhs_r >= 85.0 else ("B" if dhs_r >= 75.0 else ("C" if dhs_r >= 60.0 else "D")))
    )
    return {
        "dhs_score": dhs_r,
        "grade": grade,
        "headroom_score": round(headroom_score, 1),
        "area_compactness_score": round(area_score, 1),
        "power_fom_score": round(power_score, 1),
        "bound_centering_score": round(bound_score, 1),
        "robustness_retention_score": round(rob_score, 1),
        "area_um2": round(area_um2, 2),
        "area_budget_um2": round(area_budget, 2),
        "min_vds_margin_mv": round(min_vds, 1),
        "sat_floor_mv": round(sat_floor, 1),
        "slammed_bounds": slammed_bounds,
        "drawbacks": drawbacks,
    }


def holistic_utility_tiebreaker(
    spec: DesignSpec,
    params: Mapping[str, float],
    digest: AnalysisDigest,
) -> float:
    """Lower-is-better composite drawback penalty for ranking two feasible (`SVS == 0`) designs."""
    h = evaluate_holistic_health(spec, params, digest)
    # Combine negative DHS (0..100) with gentle normalized objective preference
    obj_val = digest.metrics.get(spec.objective_metric)
    obj_bonus = 0.0
    if obj_val is not None and math.isfinite(float(obj_val)):
        # Small tie-break bonus so FoM improvements also count alongside headroom/area health
        sign = 1.0 if spec.objective_sense == "min" else -1.0
        obj_bonus = sign * 1e-4 * float(obj_val)
    return -float(h["dhs_score"]) + obj_bonus


def propose_holistic_drawback_polish_moves(
    digest: AnalysisDigest,
    spec: DesignSpec,
    params: Mapping[str, float],
    *,
    step_frac: float = 0.16,
) -> list[tuple[dict[str, float], str, str]]:
    """Propose targeted drawback-remediation moves once `SVS == 0` (headroom, area, bounds, power)."""
    pmap: dict[str, ParameterSpec] = {p.name: p for p in spec.parameters}
    base = dict(params)
    moves: list[tuple[dict[str, float], str, str]] = []
    sat_floor_mv = required_sat_floor_mv(spec)
    min_vds_mv = float(digest.min_vds_margin_mv) if digest.min_vds_margin_mv is not None else 100.0
    sf = max(0.08, min(step_frac, 0.22))

    # 1. Voltage Headroom Cushion Polish: lift worst-case MOSFET Vds - Vdsat to >= sat_floor + 35 mV
    if min_vds_mv < sat_floor_mv + 35.0 and digest.transistors:
        worst_t = min(
            (t for t in digest.transistors if t.sat_margin_v is not None),
            key=lambda t: float(t.sat_margin_v),  # type: ignore[arg-type]
            default=None,
        )
        if worst_t is not None:
            inst = worst_t.inst.split(".")[-1].upper()
            if "TAIL" in inst:
                if "v_bn" in pmap:
                    c1 = dict(base)
                    c1["v_bn"] = snap_value(base["v_bn"] - 0.020, pmap["v_bn"])
                    moves.append((snap_params(c1, spec.parameters), f"Holistic headroom polish: lower v_bn (-20 mV) to expand {inst} Vds-Vdsat ({min_vds_mv:.1f} mV)", "min_sat_margin_v"))
                if "w_tail" in pmap:
                    c2 = dict(base)
                    c2["w_tail"] = snap_value(base["w_tail"] * (1.0 + sf), pmap["w_tail"])
                    moves.append((snap_params(c2, spec.parameters), f"Holistic headroom polish: widen w_tail to lower {inst} Vdsat", "min_sat_margin_v"))
            elif "MP_LD" in inst and "v_bpcas" in pmap:
                c1 = dict(base)
                c1["v_bpcas"] = snap_value(base["v_bpcas"] - 0.025, pmap["v_bpcas"])
                moves.append((snap_params(c1, spec.parameters), f"Holistic headroom polish: lower v_bpcas (-25 mV) to give {inst} more Vsd cushion", "min_sat_margin_v"))
            elif "MP_CAS" in inst and "v_bpcas" in pmap:
                c1 = dict(base)
                c1["v_bpcas"] = snap_value(base["v_bpcas"] + 0.020, pmap["v_bpcas"])
                moves.append((snap_params(c1, spec.parameters), f"Holistic headroom polish: raise v_bpcas (+20 mV) to expand {inst} Vsd cushion", "min_sat_margin_v"))
            elif "MP_FOLD" in inst and "v_bpcas" in pmap:
                c1 = dict(base)
                c1["v_bpcas"] = snap_value(base["v_bpcas"] - 0.030, pmap["v_bpcas"])
                moves.append((snap_params(c1, spec.parameters), f"Holistic headroom polish: lower v_bpcas (-30 mV) to relieve {inst} headroom", "min_sat_margin_v"))
            elif "MN_CS" in inst and "v_bncas" in pmap:
                c1 = dict(base)
                c1["v_bncas"] = snap_value(base["v_bncas"] - 0.025, pmap["v_bncas"])
                moves.append((snap_params(c1, spec.parameters), f"Holistic headroom polish: lower v_bncas (-25 mV) to rebalance {inst}/MN_MIR headroom", "min_sat_margin_v"))
            elif "CAS" in inst and "v_cas" in pmap:
                c1 = dict(base)
                c1["v_cas"] = snap_value(base["v_cas"] - 0.025, pmap["v_cas"])
                moves.append((snap_params(c1, spec.parameters), f"Holistic headroom polish: adjust v_cas (-25 mV) to rebalance cascode mirror headroom", "min_sat_margin_v"))
            elif "v_bn" in pmap:
                c1 = dict(base)
                c1["v_bn"] = snap_value(base["v_bn"] - 0.015, pmap["v_bn"])
                moves.append((snap_params(c1, spec.parameters), f"Holistic headroom polish: trim v_bn (-15 mV) to widen saturation margin ({min_vds_mv:.1f} mV)", "min_sat_margin_v"))

    # 2. Bound De-Slamming Polish: relax parameters pinned against search bounds back into safe interior
    for p in spec.parameters:
        if p.kind == "int" or p.max_val <= p.min_val or p.name not in base:
            continue
        val = float(base[p.name])
        span = p.max_val - p.min_val
        rel = (val - p.min_val) / span
        if rel <= 0.035:
            c_b = dict(base)
            c_b[p.name] = snap_value(p.min_val + 0.08 * span, p)
            moves.append((snap_params(c_b, spec.parameters), f"Holistic bound polish: pull {p.name} away from lower bound into safe interior", spec.objective_metric))
        elif rel >= 0.965:
            c_b = dict(base)
            c_b[p.name] = snap_value(p.max_val - 0.08 * span, p)
            moves.append((snap_params(c_b, spec.parameters), f"Holistic bound polish: pull {p.name} away from upper bound into safe interior", spec.objective_metric))

    # 3. Active Gate-Area Compression Move: co-scale transistor widths down proportionally (preserving matching ratios)
    area_um2 = float(digest.total_gate_area_um2 or 0.0)
    area_budget = default_area_budget_um2(spec)
    w_knobs = [p.name for p in spec.parameters if p.unit == "m" and p.name.lower().startswith("w_")]
    if w_knobs and area_um2 > 0.75 * area_budget:
        scale = 0.84 if area_um2 > area_budget else 0.90
        c_a = dict(base)
        for wk in w_knobs:
            c_a[wk] = snap_value(base[wk] * scale, pmap[wk])
        if c_a != base:
            moves.append((
                snap_params(c_a, spec.parameters),
                f"Holistic area compression: co-scale widths by {scale:.2f}x to reduce active gate area ({area_um2:.1f} um^2) & parasitic Cgs",
                spec.objective_metric,
            ))

    return moves
