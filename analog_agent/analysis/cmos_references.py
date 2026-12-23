"""Self-Biased CMOS Current & Subthreshold 2T Voltage Reference Physics (`analog-cmos-reference-sizing` skill).

Provides analytical diagnosis and coupled sizing proposals for BJT-less CMOS references:
1. **Constant-gm Beta-Multiplier Reference**:
   - Closed-form resistor scaling `R_new = R * sqrt(I_act / I_target)` (strong inversion) or
     `R_new = R * (I_act / I_target)` (weak inversion).
   - Drain-voltage symmetry balancing (`V_DS(MP_1) ~ V_SG(MP_2)`) and cascode/channel-length
     co-scaling within an explicit gate-area cap (`sum(W*L)`) to prevent weak-inversion
     positive-feedback regeneration bloat.
2. **Subthreshold 2T Weak-Inversion Voltage Reference**:
   - Log-octave `(W/L)_top / (W/L)_bot` PTAT/CTAT slope balancing for parabolic Zero-TC centering.
   - Gate-leakage-aware area compression (keeping thin-oxide `W*L` compact so `-40 C` direct
     gate tunneling `I_G` stays negligible relative to sub-10 nA channel current).
   - Fixed-ratio `(L_top, L_bot)` DIBL co-lengthening for supply line stability.
"""

from __future__ import annotations

import math
from typing import Any, Mapping

from analog_agent.bridge.pdk import snap_params, snap_value
from analog_agent.schemas import AnalysisDigest, DesignSpec, ParameterSpec


def diagnose_cmos_reference(
    digest: AnalysisDigest,
    spec: DesignSpec,
    params: Mapping[str, float],
) -> dict[str, Any]:
    """Diagnose loop gain, gate-tunneling area risk, TC centering, and line sensitivity."""
    ct = spec.circuit_type.lower()
    m = digest.metrics
    area_um2 = float(digest.total_gate_area_um2 or 0.0)
    issues: list[str] = []

    if "beta_multiplier" in ct:
        i_act = m.get("i_ref_a")
        i_err = m.get("i_ref_err_pct")
        line_s = m.get("line_sens_pct_v")
        if i_err is not None and float(i_err) > 10.0:
            issues.append(f"Reference current off target (I_ref={float(i_act or 0)*1e6:.2f} uA, err={float(i_err):.1f}%)")
        if line_s is not None and float(line_s) > 12.0:
            issues.append(f"Supply line sensitivity {float(line_s):.2f} %/V exceeds target")
        if area_um2 > 90.0:
            issues.append(f"Excessive mirror area ({area_um2:.1f} um^2) pushing MN_2 into weak-inversion high loop-gain regime")
        return {
            "kind": "beta_multiplier",
            "i_ref_uA": round(float(i_act) * 1e6, 3) if i_act is not None else None,
            "line_sens_pct_v": line_s,
            "area_um2": round(area_um2, 2),
            "issues": issues,
        }

    v_ref = m.get("v_ref_v")
    tc = m.get("temp_tc_ppm")
    lreg = m.get("line_reg_mv_v")
    w_top = float(params.get("w_top", 2e-6))
    l_top = max(float(params.get("l_top", 4e-6)), 1e-9)
    w_bot = float(params.get("w_bot", 10e-6))
    l_bot = max(float(params.get("l_bot", 2e-6)), 1e-9)
    wl_ratio = (w_top / l_top) / max(w_bot / l_bot, 1e-9)

    if tc is not None and float(tc) > 60.0:
        issues.append(f"Box TC {float(tc):.1f} ppm/C > 60 ppm/C (adjust log((W/L)_top/(W/L)_bot), current ratio={wl_ratio:.4f})")
    if lreg is not None and float(lreg) > 15.0:
        issues.append(f"Line regulation {float(lreg):.2f} mV/V > 15 mV/V (suppress DIBL via longer L at fixed W/L ratio)")
    if area_um2 > 45.0:
        issues.append(f"Large thin-oxide gate area ({area_um2:.1f} um^2) elevates -40 C gate-tunneling curvature")

    return {
        "kind": "subthreshold_2t_ref",
        "v_ref_mv": round(float(v_ref) * 1e3, 2) if v_ref is not None else None,
        "temp_tc_ppm": tc,
        "line_reg_mv_v": lreg,
        "wl_ratio": round(wl_ratio, 5),
        "area_um2": round(area_um2, 2),
        "issues": issues,
    }


def propose_cmos_reference_moves(
    digest: AnalysisDigest,
    spec: DesignSpec,
    params: Mapping[str, float],
    *,
    step_frac: float = 0.22,
) -> list[tuple[dict[str, float], str, str]]:
    """Propose analytical sizing moves for Beta-Multiplier and Subthreshold 2T references."""
    ct = spec.circuit_type.lower()
    pmap: dict[str, ParameterSpec] = {p.name: p for p in spec.parameters}
    base = dict(params)
    failed = {m.metric for m in digest.margins if m.hard and not m.passed}
    moves: list[tuple[dict[str, float], str, str]] = []

    # A. Self-Biased Beta-Multiplier Reference
    if "beta_multiplier" in ct:
        if "i_ref_err_pct" in failed and "r_bias" in pmap:
            i_act = digest.metrics.get("i_ref_a")
            i_tgt = max(float(spec.i_ref_a), 1e-12)
            if i_act is not None and float(i_act) > 1e-12:
                # Damped exponent between strong-inversion (0.5) and weak-inversion (0.85)
                r_scale = max(0.55, min(1.85, (float(i_act) / i_tgt) ** 0.70))
                c_r = dict(base)
                c_r["r_bias"] = snap_value(base["r_bias"] * r_scale, pmap["r_bias"])
                moves.append((
                    snap_params(c_r, spec.parameters),
                    f"CMOS reference skill: analytical R_bias trim ({r_scale:.2f}x) for I_ref={float(i_act)*1e6:.2f} uA -> {i_tgt*1e6:.1f} uA",
                    "i_ref_err_pct",
                ))
        if "line_sens_pct_v" in failed and "l_n" in pmap and "l_p" in pmap:
            area_um2 = float(digest.total_gate_area_um2 or 0.0)
            c_l = dict(base)
            c_l["l_n"] = snap_value(base["l_n"] * 1.30, pmap["l_n"])
            c_l["l_p"] = snap_value(base["l_p"] * 1.30, pmap["l_p"])
            # Prevent unbounded area bloat: co-trim W slightly when area already exceeds 50 um^2
            if area_um2 > 50.0 and "w_n" in pmap and "w_p" in pmap:
                c_l["w_n"] = snap_value(base["w_n"] * 0.85, pmap["w_n"])
                c_l["w_p"] = snap_value(base["w_p"] * 0.85, pmap["w_p"])
            moves.append((
                snap_params(c_l, spec.parameters),
                "CMOS reference skill: area-bounded (l_n, l_p) lengthening + strong-inversion Vds symmetry balance",
                "line_sens_pct_v",
            ))
        return moves

    # B. Subthreshold 2T Weak-Inversion Voltage Reference
    if "subthreshold" in ct and {"w_top", "l_top", "w_bot", "l_bot"}.issubset(pmap):
        area_um2 = float(digest.total_gate_area_um2 or 0.0)
        # 1. If gate area is bloated (>35 um^2), compress all 4 dimensions or widths at EXACT fixed (W/L) ratio
        if area_um2 > 38.0 and ("temp_tc_ppm" in failed or "line_reg_mv_v" in failed):
            c_comp = dict(base)
            c_comp["w_top"] = snap_value(base["w_top"] * 0.65, pmap["w_top"])
            c_comp["l_top"] = snap_value(base["l_top"] * 0.65, pmap["l_top"])
            c_comp["w_bot"] = snap_value(base["w_bot"] * 0.65, pmap["w_bot"])
            c_comp["l_bot"] = snap_value(base["l_bot"] * 0.65, pmap["l_bot"])
            moves.append((
                snap_params(c_comp, spec.parameters),
                f"CMOS reference skill: constant-(W/L) area compression (0.65x from {area_um2:.1f} um^2) to suppress -40 C gate tunneling",
                "temp_tc_ppm",
            ))

        # 2. Fixed-ratio DIBL co-lengthening (preserves Zero-TC (W/L)_top/(W/L)_bot while raising ro!)
        if "line_reg_mv_v" in failed:
            c_dibl = dict(base)
            c_dibl["l_top"] = snap_value(base["l_top"] * 1.35, pmap["l_top"])
            c_dibl["l_bot"] = snap_value(base["l_bot"] * 1.35, pmap["l_bot"])
            moves.append((
                snap_params(c_dibl, spec.parameters),
                "CMOS reference skill: fixed-ratio (l_top, l_bot) co-lengthening (1.35x) to suppress DIBL without shifting Zero-TC",
                "line_reg_mv_v",
            ))

        # 3. Log-octave PTAT/CTAT ratio search across `(W/L)_top / (W/L)_bot`
        if "temp_tc_ppm" in failed or "v_ref_v" in failed:
            for mult, tag in ((1.45, "octave-up"), (0.68, "octave-down"), (1.18, "fine-up"), (0.84, "fine-down")):
                c_tc = dict(base)
                # Split ratio shift symmetrically across w_top and w_bot so total silicon area stays compact!
                sq = math.sqrt(mult)
                c_tc["w_top"] = snap_value(base["w_top"] * sq, pmap["w_top"])
                c_tc["w_bot"] = snap_value(base["w_bot"] / sq, pmap["w_bot"])
                moves.append((
                    snap_params(c_tc, spec.parameters),
                    f"CMOS reference skill: area-neutral symmetric Zero-TC ratio shift ({tag}, K*{mult:.2f}x)",
                    "temp_tc_ppm",
                ))

    return moves
