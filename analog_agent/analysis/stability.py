"""Feedback stability, Miller/cascode compensation & TIA peaking damping engine (`analog-stability-compensation` skill)."""

from __future__ import annotations

import math
from typing import Any, Mapping

from analog_agent.bridge.pdk import snap_params, snap_value
from analog_agent.schemas import AnalysisDigest, DesignSpec, ParameterSpec


def _measured_stage2_gm(digest: AnalysisDigest | None, params: Mapping[str, float]) -> float:
    """Return measured Stage-2 output transconductance gm2 (S) from Spectre dcOpInfo, or analytical fallback."""
    if digest is not None:
        for t in digest.transistors:
            if t.inst.upper().endswith(("MP_OUT", "PM_OUT")) and t.gm_s is not None and float(t.gm_s) > 1e-6:
                return float(t.gm_s)
    w_op = float(params.get("w_out_p", 24e-6))
    return 2.4e-3 * math.sqrt(max(w_op / 24e-6, 0.1))


def diagnose_stability(
    digest: AnalysisDigest,
    spec: DesignSpec,
    params: Mapping[str, float],
) -> dict[str, Any]:
    """Diagnose phase-margin, peaking, and cascode headroom stability issues."""
    metrics = digest.metrics
    pm = metrics.get("phase_margin_deg")
    gm_db = metrics.get("gain_margin_db")
    peaking = metrics.get("peaking_db")
    ugbw = metrics.get("ugbw_hz") or metrics.get("bw_3db_hz")
    sat_mv = digest.min_vds_margin_mv

    pm_target = next((c.target for c in spec.constraints if c.metric == "phase_margin_deg"), 60.0)
    peak_target = next((c.target for c in spec.constraints if c.metric == "peaking_db"), 1.5)

    issues: list[dict[str, Any]] = []
    if pm is not None and pm < pm_target:
        deficit = pm_target - pm
        issues.append(
            {
                "kind": "low_phase_margin",
                "metric": "phase_margin_deg",
                "actual": pm,
                "target": pm_target,
                "deficit": deficit,
                "cause": (
                    "Non-dominant pole fp2 or RHP zero too close to UGBW"
                    if "miller" in spec.circuit_type.lower()
                    else "Cascode/mirror parasitic pole loading phase margin"
                ),
            }
        )
    if peaking is not None and peaking > peak_target:
        issues.append(
            {
                "kind": "excessive_peaking",
                "metric": "peaking_db",
                "actual": peaking,
                "target": peak_target,
                "excess": peaking - peak_target,
                "cause": "Inductive peaking Q-factor too high (under-damped RLC response)",
            }
        )
    if gm_db is not None and gm_db < 10.0:
        issues.append(
            {
                "kind": "low_gain_margin",
                "metric": "gain_margin_db",
                "actual": gm_db,
                "target": 10.0,
                "deficit": 10.0 - gm_db,
                "cause": "Gain margin below 10 dB stability guideline",
            }
        )

    # Estimate LHP-zero pole-canceling Rz for two-stage Miller op-amp using real measured gm2
    rz_opt_est: float | None = None
    if "r_z" in params and "c_c" in params:
        c_load = float(spec.testbench_vars.get("c_load", 2.0e-12))
        c_c = max(float(params["c_c"]), 50e-15)
        gm2_est = _measured_stage2_gm(digest, params)
        rz_opt_est = (1.0 / max(gm2_est, 1e-5)) * (1.0 + c_load / c_c)

    return {
        "circuit_type": spec.circuit_type,
        "stable": len(issues) == 0,
        "phase_margin_deg": pm,
        "gain_margin_db": gm_db,
        "peaking_db": peaking,
        "ugbw_or_bw_hz": ugbw,
        "min_vds_margin_mv": sat_mv,
        "rz_opt_est_ohm": round(rz_opt_est, 1) if rz_opt_est is not None else None,
        "issues": issues,
    }


def propose_stability_compensation_moves(
    digest: AnalysisDigest,
    spec: DesignSpec,
    params: Mapping[str, float],
    *,
    step_frac: float = 0.25,
) -> list[tuple[dict[str, float], str, str]]:
    """Return ordered physics-coupled candidate parameter dicts to fix stability/peaking/cascode headroom.

    Each item is ``(snapped_candidate_params, rationale, targeted_metric)``.
    """
    pmap: dict[str, ParameterSpec] = {p.name: p for p in spec.parameters}
    base = dict(params)
    moves: list[tuple[dict[str, float], str, str]] = []
    ct = spec.circuit_type.lower()

    diag = diagnose_stability(digest, spec, base)
    failed_metrics = {m.metric for m in digest.margins if m.hard and not m.passed}

    # 1. Two-Stage Miller Op-Amp: co-tune Cc & LHP-zero Rz = (1/gm2)*(1 + CL/Cc) using measured gm2
    if "miller" in ct and ("phase_margin_deg" in failed_metrics or "gain_db" in failed_metrics):
        c_load = float(spec.testbench_vars.get("c_load", 2.0e-12))
        gm2_est = _measured_stage2_gm(digest, base)
        if "phase_margin_deg" in failed_metrics and ("r_z" in pmap or "c_c" in pmap):
            cand = dict(base)
            if "c_c" in pmap and "ugbw_hz" not in failed_metrics:
                cc_target = max(base["c_c"] * (1.0 + step_frac), 0.45 * c_load)
                cand["c_c"] = snap_value(0.35 * base["c_c"] + 0.65 * cc_target, pmap["c_c"])
            cc_eff = max(float(cand.get("c_c", base.get("c_c", 1.0e-12))), 50e-15)
            rz_opt = (1.0 / max(gm2_est, 1e-5)) * (1.0 + c_load / cc_eff)
            if "r_z" in pmap:
                cand["r_z"] = snap_value(rz_opt, pmap["r_z"])
            moves.append((
                snap_params(cand, spec.parameters),
                f"Miller LHP-zero pole-cancellation skill: Cc={cc_eff*1e12:.2f} pF & Rz={rz_opt:.0f} Ohm ((1+CL/Cc)/gm2)",
                "phase_margin_deg",
            ))
        if "gain_db" in failed_metrics and "r_z" in pmap and ("l_in" in pmap or "l_load" in pmap):
            cand_gl = dict(base)
            scale_l = 1.0 + step_frac
            if "l_in" in pmap:
                cand_gl["l_in"] = snap_value(base["l_in"] * scale_l, pmap["l_in"])
            if "l_load" in pmap:
                cand_gl["l_load"] = snap_value(base["l_load"] * scale_l, pmap["l_load"])
            cc_eff = max(float(base.get("c_c", 1.0e-12)), 50e-15)
            # Lengthening l_load reduces gm2 ~ 1/sqrt(scale_l); scale LHP-zero Rz to cancel fp2 simultaneously
            gm2_new = gm2_est / math.sqrt(scale_l)
            rz_opt = (1.0 / max(gm2_new, 1e-5)) * (1.0 + c_load / cc_eff)
            cand_gl["r_z"] = snap_value(rz_opt, pmap["r_z"])
            moves.append((
                snap_params(cand_gl, spec.parameters),
                f"Miller coupled gain+LHP-zero skill: co-lengthen (l_in, l_load) x{scale_l:.2f} + track Rz={rz_opt:.0f} Ohm",
                "gain_db",
            ))
        if "phase_margin_deg" in failed_metrics and "w_out_p" in pmap and "p_dc_w" not in failed_metrics:
            cand = dict(base)
            cand["w_out_p"] = snap_value(base["w_out_p"] * (1.0 + step_frac), pmap["w_out_p"])
            moves.append((
                snap_params(cand, spec.parameters),
                "Miller stability skill: widen stage-2 MP_OUT to push non-dominant pole fp2 = gm2/(2*pi*CL) higher",
                "phase_margin_deg",
            ))

    # 2. Shunt-Feedback TIA: damp inductive peaking (lower l_pk) while preserving BW
    if "tia" in ct and "peaking_db" in failed_metrics and "l_pk" in pmap:
        cand = dict(base)
        cand["l_pk"] = snap_value(base["l_pk"] * (1.0 - min(0.40, 1.2 * step_frac)), pmap["l_pk"])
        moves.append((
            snap_params(cand, spec.parameters),
            "Stability/peaking skill: reduce peaking inductor L_pk to lower Q-factor and tame passband peaking",
            "peaking_db",
        ))
        if "r_fb" in pmap:
            cand2 = dict(cand)
            cand2["r_fb"] = snap_value(base["r_fb"] * (1.0 + 0.35 * step_frac), pmap["r_fb"])
            moves.append((
                snap_params(cand2, spec.parameters),
                "Stability/peaking skill: co-tune L_pk (-) and R_fb (+) to damp peaking while guarding ZT",
                "peaking_db",
            ))

    # 3. Cascode OTAs (Telescopic & Folded): measured-Vth adaptive cascode bias stack alignment
    if ("telescopic" in ct or "folded" in ct) and (
        "min_sat_margin_v" in failed_metrics
        or "v_swing_v" in failed_metrics
        or "phase_margin_deg" in failed_metrics
    ):
        vdd = float(spec.vdd_v)
        # Adapt to the active PDK's measured Vth from Spectre dcOpInfo when available (process-portable!),
        # falling back to nominal 0.35 V when Vth is absent (offline compact models).
        n_vths = [
            abs(t.vth_v)
            for t in digest.transistors
            if t.vth_v is not None and t.inst.upper().startswith(("MN", "NM"))
        ]
        p_vths = [
            abs(t.vth_v)
            for t in digest.transistors
            if t.vth_v is not None and t.inst.upper().startswith(("MP", "PM"))
        ]
        vth_n = (sum(n_vths) / len(n_vths)) if n_vths else 0.35
        vth_p = (sum(p_vths) / len(p_vths)) if p_vths else 0.35
        # Clamp measured Vth to physically sane CMOS range
        vth_n = max(0.18, min(0.55, vth_n))
        vth_p = max(0.18, min(0.55, vth_p))
        vov_tail = 0.08 if n_vths else 0.14
        ideal_biases = (
            {
                "v_bn": vth_n + 0.04,
                "v_bncas": min(vdd - 0.32, vth_n + 0.37 if n_vths else 0.74),
                "v_bpcas": max(0.25, vdd - (vth_p + 0.42 if p_vths else 0.75)),
                "v_bp": vdd - (vth_p + 0.16),
            }
            if "telescopic" in ct
            else {
                "v_bn": vth_n + vov_tail,
                "v_bpfold": vdd - (vth_p + 0.17),
                "v_bpcas": max(0.25, vdd - (vth_p + 0.47 if p_vths else 0.80)),
                "v_bncas": min(vdd - 0.48, vth_n + 0.24 if n_vths else 0.63),
            }
        )
        # Coupled move pulling all cascode bias voltages 65% toward measured-Vth headroom centers
        cand = dict(base)
        changed = False
        for bname, target_v in ideal_biases.items():
            if bname in pmap:
                new_v = snap_value(0.35 * base[bname] + 0.65 * target_v, pmap[bname])
                if abs(new_v - base[bname]) > 1e-6:
                    cand[bname] = new_v
                    changed = True
        if changed:
            tgt = (
                "min_sat_margin_v"
                if "min_sat_margin_v" in failed_metrics
                else ("v_swing_v" if "v_swing_v" in failed_metrics else "phase_margin_deg")
            )
            moves.append((
                snap_params(cand, spec.parameters),
                f"Cascode stability/headroom skill: measured-Vth (Vtn={vth_n:.2f}V, Vtp={vth_p:.2f}V) bias stack centering",
                tgt,
            ))

    return moves
