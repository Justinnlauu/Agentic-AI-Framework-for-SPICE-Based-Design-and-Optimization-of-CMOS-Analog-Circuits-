"""Pelgrom mismatch, thermal/1f noise & area-efficiency analyzer (`analog-noise-matching` skill)."""

from __future__ import annotations

import math
from typing import Any, Mapping

from analog_agent.schemas import AnalysisDigest, DesignSpec


# Standard 65nm-class Pelgrom and noise process parameters (textbook literature values)
PELGROM_65NM: dict[str, float] = {
    "a_vth_mv_um": 3.5,     # A_Vth [mV * um]
    "a_beta_pct_um": 1.2,   # A_beta [% * um]
    "gamma_thermal": 1.0,   # Excess thermal noise factor (short-channel CMOS)
    "k_boltzmann": 1.380649e-23,
    "temp_k": 300.15,
    "kf_flicker_v2_um2": 1.5e-24,  # Flicker noise constant K_f / C_ox [V^2 * um^2]
}


def pelgrom_vth_sigma_mv(w_m: float, l_m: float, *, a_vth_mv_um: float = 3.5, m: float = 1.0) -> float:
    """Compute 1-sigma threshold voltage mismatch sigma(dVth) = A_Vth / sqrt(m * W_um * L_um) [mV]."""
    area_um2 = max(w_m * l_m * max(m, 1.0) * 1e12, 1e-6)
    return a_vth_mv_um / math.sqrt(area_um2)


def pelgrom_current_mismatch_pct(
    w_m: float,
    l_m: float,
    vov_v: float,
    *,
    a_vth_mv_um: float = 3.5,
    a_beta_pct_um: float = 1.2,
    m: float = 1.0,
) -> float:
    """Compute 1-sigma fractional drain-current mismatch (%) combining dVth and dBeta."""
    area_um2 = max(w_m * l_m * max(m, 1.0) * 1e12, 1e-6)
    sig_vth_v = (a_vth_mv_um * 1e-3) / math.sqrt(area_um2)
    sig_beta = (a_beta_pct_um / 100.0) / math.sqrt(area_um2)
    term_vth = (2.0 * sig_vth_v) / max(vov_v, 0.04)
    return 100.0 * math.sqrt(term_vth * term_vth + sig_beta * sig_beta)


def input_referred_thermal_noise_nv_rt_hz(
    gm_s: float,
    *,
    differential: bool = True,
    load_gm_ratio: float = 0.5,
    gamma: float = 1.0,
    temp_k: float = 300.15,
) -> float:
    """Estimate input-referred white noise density [nV/sqrt(Hz)] from input transconductance."""
    k_b = PELGROM_65NM["k_boltzmann"]
    mult = 8.0 if differential else 4.0
    vn2 = (mult * k_b * temp_k * gamma / max(gm_s, 1e-6)) * (1.0 + max(0.0, load_gm_ratio))
    return math.sqrt(max(vn2, 0.0)) * 1e9


def analyze_noise_and_matching(
    spec: DesignSpec,
    params: Mapping[str, float],
    digest: AnalysisDigest | None = None,
    *,
    constants: Mapping[str, float] = PELGROM_65NM,
) -> dict[str, Any]:
    """Compute quantifiable manufacturability, Pelgrom mismatch, noise floor, and area-FoM metrics."""
    a_vth = constants["a_vth_mv_um"]
    a_beta = constants["a_beta_pct_um"]

    # Identify primary matched pair / input device geometry
    w_key = next(
        (k for k in ("w_in", "w_unit", "w_n_core", "w_amp_in", "w_pmir", "w_n", "w_sf", "w_cg", "w_top") if k in params),
        None,
    )
    l_key = next(
        (k for k in ("l_in", "l_mir", "l_core", "l_n", "l_sf", "l_cg", "l_top") if k in params),
        None,
    )
    w_val = float(params[w_key]) if w_key else 10e-6
    l_val = float(params[l_key]) if l_key else 180e-9
    nf_mult = float(params.get("nf_out", 1.0)) if w_key == "w_unit" else 1.0

    # Estimate overdrive from gm/Id when available
    gm_id = (
        float(digest.metrics["est_gm_over_id"])
        if (digest is not None and digest.metrics.get("est_gm_over_id") is not None)
        else 13.0
    )
    vov = 2.0 / max(gm_id, 4.0)

    sig_vth_mv = pelgrom_vth_sigma_mv(w_val, l_val, a_vth_mv_um=a_vth, m=nf_mult)
    offset_3sigma_mv = 3.0 * sig_vth_mv
    sig_id_pct = pelgrom_current_mismatch_pct(
        w_val, l_val, vov, a_vth_mv_um=a_vth, a_beta_pct_um=a_beta, m=nf_mult
    )

    # Estimate thermal noise floor from bias current and gm/Id
    p_dc = (
        float(digest.metrics["p_dc_w"])
        if (digest is not None and digest.metrics.get("p_dc_w") is not None)
        else (spec.vdd_v * spec.i_ref_a)
    )
    i_eff = max(p_dc / max(spec.vdd_v, 0.5), 1e-6)
    is_diff = any(tok in spec.circuit_type.lower() for tok in ("diff", "miller", "ota", "bandgap"))
    gm_est = gm_id * (0.35 * i_eff if is_diff else 0.75 * i_eff)
    vn_nv = input_referred_thermal_noise_nv_rt_hz(
        gm_est,
        differential=is_diff,
        gamma=constants["gamma_thermal"],
        temp_k=constants["temp_k"],
    )

    # Area-normalized FoM efficiency
    area_um2 = digest.total_gate_area_um2 if digest is not None else None
    fom_val = None
    fom_per_area = None
    if digest is not None:
        fom_metric = spec.fom_definition.metric if spec.fom_definition else spec.objective_metric
        fom_val = digest.metrics.get(fom_metric)
        if fom_val is not None and area_um2 is not None and area_um2 > 1e-6:
            fom_per_area = fom_val / area_um2

    return {
        "matched_device_w_um": round(w_val * nf_mult * 1e6, 3),
        "matched_device_l_nm": round(l_val * 1e9, 1),
        "pelgrom_sigma_vth_mv": round(sig_vth_mv, 3),
        "worst_pelgrom_sigma_vth_mv": round(sig_vth_mv, 2),
        "est_3sigma_offset_mv": round(offset_3sigma_mv, 2),
        "pelgrom_sigma_id_pct": round(sig_id_pct, 3),
        "worst_current_mismatch_pct": round(sig_id_pct, 2),
        "est_thermal_noise_nv_rthz": round(vn_nv, 2),
        "est_input_thermal_noise_nv_rt_hz": round(vn_nv, 2),
        "total_gate_area_um2": round(area_um2, 3) if area_um2 is not None else None,
        "fom_per_area": round(fom_per_area, 3) if fom_per_area is not None else None,
    }
