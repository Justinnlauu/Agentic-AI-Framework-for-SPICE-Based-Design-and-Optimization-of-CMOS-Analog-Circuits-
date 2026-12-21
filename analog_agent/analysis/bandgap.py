"""Sub-1V Banba/Brokaw bandgap voltage reference analysis & trimming engine (`analog-bandgap-reference` skill)."""

from __future__ import annotations

import math
from typing import Any, Mapping

from analog_agent.bridge.pdk import snap_params, snap_value
from analog_agent.schemas import AnalysisDigest, DesignSpec, ParameterSpec


def diagnose_bandgap(
    digest: AnalysisDigest,
    spec: DesignSpec,
    params: Mapping[str, float],
) -> dict[str, Any]:
    """Analyze Bandgap Vref accuracy, zero-TC PTAT/CTAT ratio, PSRR, and mirror headroom."""
    metrics = digest.metrics
    v_ref_tgt = float(spec.v_out_nom_v or 0.60)
    v_ref = metrics.get("v_ref_v")
    v_err_mv = metrics.get("v_ref_err_mv")
    psrr = metrics.get("psrr_db")
    p_dc = metrics.get("p_dc_w")

    r_ptat = float(params.get("r_ptat", 10e3))
    r_ctat = float(params.get("r_ctat", 80e3))
    r_out = float(params.get("r_out", 40e3))
    tc_ratio = r_ctat / max(r_ptat, 1.0)  # Ideal Banba zero-TC ratio ~ 7.5-9.5 for N=8 PNP

    # Analytical R_out trim target using exact linear scaling Vref = R_out * I_branch
    r_out_trim: float | None = None
    if v_ref is not None and v_ref > 1e-3:
        r_out_trim = r_out * (v_ref_tgt / v_ref)

    return {
        "v_ref_v": v_ref,
        "v_ref_target_v": v_ref_tgt,
        "v_ref_err_mv": v_err_mv,
        "signed_v_ref_err_mv": ((v_ref - v_ref_tgt) * 1e3) if v_ref is not None else None,
        "psrr_db": psrr,
        "p_dc_w": p_dc,
        "ptat_ctat_res_ratio": round(tc_ratio, 2),
        "tc_ratio_in_band": 6.0 <= tc_ratio <= 11.0,
        "analytical_r_out_trim_ohm": round(r_out_trim, 1) if r_out_trim is not None else None,
    }


def propose_bandgap_moves(
    digest: AnalysisDigest,
    spec: DesignSpec,
    params: Mapping[str, float],
    *,
    step_frac: float = 0.25,
) -> list[tuple[dict[str, float], str, str]]:
    """Return ordered analytical bandgap trimming & PSRR/headroom moves.

    Uses exact closed-form scaling ``R_out_new = R_out * (Vref_target / Vref_actual)``
    plus simultaneous power scaling (scaling ``R_ptat, R_ctat, R_out`` proportionally
    preserves ``Vref`` while cutting ``P_DC``!).
    """
    if "bandgap" not in spec.circuit_type.lower():
        return []

    pmap: dict[str, ParameterSpec] = {p.name: p for p in spec.parameters}
    base = dict(params)
    diag = diagnose_bandgap(digest, spec, base)
    failed = {m.metric for m in digest.margins if m.hard and not m.passed}
    moves: list[tuple[dict[str, float], str, str]] = []

    # 1. Exact analytical Vref trimming via R_out (1-step convergence for Vref accuracy!)
    if "v_ref_err_mv" in failed and diag["analytical_r_out_trim_ohm"] is not None and "r_out" in pmap:
        r_trim = float(diag["analytical_r_out_trim_ohm"])
        cand = dict(base)
        cand["r_out"] = snap_value(r_trim, pmap["r_out"])
        if abs(cand["r_out"] - base["r_out"]) > 1e-6:
            moves.append((
                snap_params(cand, spec.parameters),
                f"Bandgap skill: analytical R_out trim ({base['r_out']:.0f} -> {cand['r_out']:.0f} Ohm) for Vref={diag['v_ref_target_v']:.2f} V",
                "v_ref_err_mv",
            ))

    # 2. Power ceiling violation -> cut error-amp tail bias v_bn first (dominant power consumer on 65nm!),
    #    then co-scale (R_ptat, R_ctat, R_out) UP together only while resistors have headroom.
    if "p_dc_w" in failed:
        if "v_bn" in pmap and base["v_bn"] > pmap["v_bn"].min_val + 0.02:
            cand_vb = dict(base)
            cand_vb["v_bn"] = snap_value(base["v_bn"] - 0.045, pmap["v_bn"])
            if abs(cand_vb["v_bn"] - base["v_bn"]) > 1e-6:
                moves.append((
                    snap_params(cand_vb, spec.parameters),
                    f"Bandgap skill: lower error-amp tail bias v_bn ({base['v_bn']:.3f} -> {cand_vb['v_bn']:.3f} V) to cut tail power & boost EA loop gain",
                    "p_dc_w",
                ))
        if all(k in pmap for k in ("r_ptat", "r_ctat", "r_out")):
            has_headroom = all(base[k] < 0.85 * pmap[k].max_val for k in ("r_ptat", "r_ctat", "r_out"))
            if has_headroom:
                p_tgt = next((c.target for c in spec.constraints if c.metric == "p_dc_w"), 150e-6)
                p_act = float(diag["p_dc_w"] or p_tgt * 1.5)
                scale = min(1.8, max(1.15, (p_act / max(p_tgt, 1e-9)) * 1.05))
                # Cap scale so ratio stays intact and no resistor saturates max_val
                max_safe_scale = min(pmap[k].max_val / max(base[k], 1.0) for k in ("r_ptat", "r_ctat", "r_out"))
                scale = min(scale, max_safe_scale * 0.95)
                if scale > 1.08:
                    cand = dict(base)
                    cand["r_ptat"] = snap_value(base["r_ptat"] * scale, pmap["r_ptat"])
                    cand["r_ctat"] = snap_value(base["r_ctat"] * scale, pmap["r_ctat"])
                    r_out_base = float(diag["analytical_r_out_trim_ohm"] or base["r_out"])
                    cand["r_out"] = snap_value(r_out_base * scale, pmap["r_out"])
                    moves.append((
                        snap_params(cand, spec.parameters),
                        f"Bandgap skill: co-scale (R_ptat, R_ctat, R_out) by {scale:.2f}x to cut P_dc at constant Vref",
                        "p_dc_w",
                    ))

    # 3. PSRR below target -> smoothly lengthen PMOS mirror l_mir and widen error-amp input w_amp_in
    if "psrr_db" in failed:
        psrr_tgt = next((c.target for c in spec.constraints if c.metric == "psrr_db"), 40.0)
        psrr_act = float(diag["psrr_db"] or 35.0)
        if "l_mir" in pmap and base["l_mir"] < 0.92 * pmap["l_mir"].max_val:
            l_scale = min(1.75, max(1.25, 10.0 ** ((psrr_tgt - psrr_act + 1.0) / 18.0)))
            cand = dict(base)
            cand["l_mir"] = snap_value(base["l_mir"] * l_scale, pmap["l_mir"])
            if abs(cand["l_mir"] - base["l_mir"]) > 1e-12:
                moves.append((
                    snap_params(cand, spec.parameters),
                    f"Bandgap skill: lengthen mirror l_mir by {l_scale:.2f}x to raise output ro and PSRR >= {psrr_tgt:.0f} dB",
                    "psrr_db",
                ))
        if "w_amp_in" in pmap and base["w_amp_in"] < 0.85 * pmap["w_amp_in"].max_val:
            cand_w = dict(base)
            cand_w["w_amp_in"] = snap_value(base["w_amp_in"] * 1.4, pmap["w_amp_in"])
            if abs(cand_w["w_amp_in"] - base["w_amp_in"]) > 1e-12:
                moves.append((
                    snap_params(cand_w, spec.parameters),
                    f"Bandgap skill: widen EA input w_amp_in to boost error-amp loop gain & PSRR >= {psrr_tgt:.0f} dB",
                    "psrr_db",
                ))

    # 4. Saturation margin violation -> center error-amp v_bn (~0.50 V) & widen w_pmir
    if "min_sat_margin_v" in failed:
        cand = dict(base)
        changed = False
        if "v_bn" in pmap:
            new_vbn = snap_value(0.3 * base["v_bn"] + 0.7 * 0.50, pmap["v_bn"])
            if abs(new_vbn - base["v_bn"]) > 1e-6:
                cand["v_bn"] = new_vbn
                changed = True
        if "w_pmir" in pmap:
            new_w = snap_value(max(base["w_pmir"] * (1.0 + step_frac), 10e-6), pmap["w_pmir"])
            if abs(new_w - base["w_pmir"]) > 1e-9:
                cand["w_pmir"] = new_w
                changed = True
        if changed:
            moves.append((
                snap_params(cand, spec.parameters),
                "Bandgap skill: re-center error-amp v_bn (~0.50V) and widen w_pmir to restore saturation headroom",
                "min_sat_margin_v",
            ))

    return moves
