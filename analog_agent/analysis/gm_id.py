"""First-principles gm/Id sizing & initial-point synthesis engine (`analog-gm-id-design` skill).

Synthesizes physics-grounded initial parameter vectors directly from a ``DesignSpec``
(constraints, supply voltage, capacitive loads, and parameter bounds) using textbook
Jespers-Murmann gm/Id, EKV/square-law, and small-signal equations — without reading
``spec.reference_baseline``.
"""

from __future__ import annotations

import math
from typing import Any, Mapping

from analog_agent.bridge.pdk import snap_params, snap_value
from analog_agent.schemas import AnalysisDigest, DesignSpec, ParameterSpec


# Nominal 65nm-class BSIM4 first-principles design constants
DEFAULT_PROCESS_CONSTANTS: dict[str, float] = {
    "vth_n": 0.35,          # V
    "vth_p": 0.35,          # V
    "k_n": 260e-6,          # mu_n * Cox [A/V^2]
    "k_p": 110e-6,          # mu_p * Cox [A/V^2]
    "v_early_per_um": 5.0,  # Early voltage per um of channel length [V/um]
    "c_gg_per_um": 1.8e-15, # Total gate capacitance per um width [F/um]
    "v_t_27c": 0.02585,     # Thermal voltage kT/q at 27 C [V]
    "v_be_27c": 0.76,       # Nominal substrate PNP Vbe at 27 C [V]
}


def gm_id_to_vov(gm_over_id: float) -> float:
    """Convert target gm/Id [1/V] to effective overdrive voltage Vov = 2 / (gm/Id) [V]."""
    return 2.0 / max(gm_over_id, 2.0)


def size_w_over_l_from_gm_id(
    id_a: float,
    gm_over_id: float,
    *,
    is_pmos: bool = False,
    process: Mapping[str, float] = DEFAULT_PROCESS_CONSTANTS,
) -> float:
    """Compute required W/L from drain current and target gm/Id using I_D = 0.5*k*(W/L)*Vov^2."""
    k_val = process["k_p"] if is_pmos else process["k_n"]
    vov = gm_id_to_vov(gm_over_id)
    return max(0.5, (2.0 * max(id_a, 1e-9)) / (k_val * max(vov * vov, 1e-4)))


def estimate_channel_length_for_gain(
    target_gain_db: float,
    *,
    stages: int = 1,
    cascode_boost: bool = False,
    min_l_m: float = 65e-9,
    max_l_m: float = 2e-6,
) -> float:
    """Estimate channel length L [m] required to meet single- or multi-stage DC gain."""
    # Intrinsic gain gm*ro ~ (gm/Id) * V_E * L_um; with gm/Id ~ 14, V_E ~ 5 => ~70 * L_um per stage
    gain_lin = 10.0 ** (max(target_gain_db, 10.0) / 20.0)
    per_stage = gain_lin ** (1.0 / max(1, stages))
    if cascode_boost:
        # Cascode multiplies output impedance by ~(gm*ro)/2
        per_stage = math.sqrt(max(per_stage, 1.0)) * 1.15
    # With parallel load ro, effective stage gain ~ 35 * L_um => L_um ~ per_stage / 35
    l_est = (per_stage / 35.0) * 1e-6 * 0.45
    return min(max_l_m, max(min_l_m, l_est))


def _constraint_target(spec: DesignSpec, metric: str, default: float) -> float:
    for c in spec.constraints:
        if c.metric == metric:
            return float(c.target)
    return default


def _clamp_param(val: float, p: ParameterSpec | None) -> float:
    if p is None:
        return val
    return snap_value(val, p)


def synthesize_gm_id_initial_params(
    spec: DesignSpec,
    *,
    process: Mapping[str, float] = DEFAULT_PROCESS_CONSTANTS,
) -> tuple[dict[str, float], dict[str, Any]]:
    """Synthesize a first-principles gm/Id initial parameter vector solely from ``spec``.

    Never inspects ``spec.reference_baseline`` or ``spec.initial_params``.
    Returns ``(snapped_params, synthesis_report)``.
    """
    pmap = {p.name: p for p in spec.parameters}
    vdd = float(spec.vdd_v)
    vth_n = process["vth_n"]
    vth_p = process["vth_p"]
    c_load = float(spec.testbench_vars.get("c_load", 1.0e-12))
    c_pd = float(spec.testbench_vars.get("c_pd", 150e-15))
    ct = spec.circuit_type.lower()

    raw: dict[str, float] = {}
    notes: list[str] = []
    gm_id_targets: dict[str, float] = {}

    # Seed defaults to geometric/linear midpoints for any unrecognized knobs
    for p in spec.parameters:
        if p.kind == "int":
            raw[p.name] = float(max(int(math.ceil(p.min_val)), min(int(math.floor(p.max_val)), 2)))
        elif p.min_val > 0 and p.max_val / p.min_val >= 10.0:
            raw[p.name] = math.sqrt(p.min_val * p.max_val)
        else:
            raw[p.name] = 0.5 * (p.min_val + p.max_val)

    if "mirror" in ct:
        r_out_tgt = _constraint_target(spec, "r_out_dc_ohm", 120e3)
        v_min_tgt = _constraint_target(spec, "v_out_min_v", 0.30)
        # 1. Exact integer finger matching for target_ratio
        nf_ref = 2.0
        nf_out = max(1.0, round(nf_ref * spec.target_ratio))
        if "nf_ref" in pmap:
            raw["nf_ref"] = _clamp_param(nf_ref, pmap["nf_ref"])
        if "nf_out" in pmap:
            raw["nf_out"] = _clamp_param(nf_out, pmap["nf_out"])
        # 2. Length from ro = V_E * L_um / I_D >= 1.35 * r_out_tgt
        i_out = max(spec.i_ref_a * spec.target_ratio, 1e-6)
        l_mir = max(200e-9, (1.35 * r_out_tgt * i_out / process["v_early_per_um"]) * 1e-6)
        if "l_mir" in pmap:
            raw["l_mir"] = _clamp_param(l_mir, pmap["l_mir"])
        # 3. Width from compliance headroom Vov <= v_min_tgt - 0.12V => gm/Id = 2/Vov
        vov_max = max(0.10, v_min_tgt - 0.12)
        gm_id_mir = min(18.0, 2.0 / vov_max)
        gm_id_targets["mirror"] = round(gm_id_mir, 2)
        wl_tot = size_w_over_l_from_gm_id(i_out, gm_id_mir, is_pmos=(spec.polarity == "pmos"), process=process)
        w_unit = (wl_tot * raw.get("l_mir", 200e-9)) / max(raw.get("nf_out", 2.0), 1.0)
        if "w_unit" in pmap:
            raw["w_unit"] = _clamp_param(max(2.0e-6, w_unit), pmap["w_unit"])
        notes.append(
            f"Current mirror gm/Id={gm_id_mir:.1f} V^-1 (Vov~{vov_max*1e3:.0f} mV), "
            f"matched nf_out/nf_ref={raw.get('nf_out', 2):.0f}/{raw.get('nf_ref', 2):.0f}, "
            f"L={raw.get('l_mir', 200e-9)*1e9:.0f} nm for Rout >= {r_out_tgt/1e3:.0f} kOhm."
        )

    elif "common_source" in ct:
        gain_tgt = _constraint_target(spec, "gain_db", 20.0)
        ugbw_tgt = _constraint_target(spec, "ugbw_hz", 50e6)
        p_max = _constraint_target(spec, "p_dc_w", 250e-6)
        id_bud = 0.50 * p_max / max(vdd, 0.5)
        gm_req = 2.0 * math.pi * (1.6 * ugbw_tgt) * (c_load * 1.25)
        gm_id_in = min(18.0, max(10.0, gm_req / max(id_bud, 1e-6)))
        gm_id_targets["input"] = round(gm_id_in, 2)
        l_in = estimate_channel_length_for_gain(gain_tgt + 4.0, stages=1, min_l_m=160e-9, max_l_m=400e-9)
        l_ld = max(180e-9, l_in)
        wl_n = size_w_over_l_from_gm_id(id_bud, gm_id_in, is_pmos=False, process=process)
        wl_p = size_w_over_l_from_gm_id(id_bud, 10.0, is_pmos=True, process=process)
        vov_p = gm_id_to_vov(10.0)
        if "l_in" in pmap:
            raw["l_in"] = _clamp_param(l_in, pmap["l_in"])
        if "l_load" in pmap:
            raw["l_load"] = _clamp_param(l_ld, pmap["l_load"])
        if "w_in" in pmap:
            raw["w_in"] = _clamp_param(wl_n * raw["l_in"], pmap["w_in"])
        if "w_load" in pmap:
            raw["w_load"] = _clamp_param(max(2.0 * raw.get("w_in", 8e-6), wl_p * raw["l_load"]), pmap["w_load"])
        if "v_bp" in pmap:
            raw["v_bp"] = _clamp_param(vdd - vth_p - vov_p, pmap["v_bp"])
        notes.append(
            f"CS amp gm/Id_in={gm_id_in:.1f} V^-1, Id={id_bud*1e6:.0f} uA (50% Pmax), "
            f"Vbp={raw.get('v_bp', 0.65):.3f} V to center Vout~VDD/2."
        )

    elif "diff_pair" in ct:
        gain_tgt = _constraint_target(spec, "gain_db", 28.0)
        ugbw_tgt = _constraint_target(spec, "ugbw_hz", 60e6)
        p_max = _constraint_target(spec, "p_dc_w", 300e-6)
        i_tail = 0.55 * p_max / max(vdd, 0.5)
        gm_req = 2.0 * math.pi * (1.5 * ugbw_tgt) * (c_load * 1.15)
        gm_id_in = min(18.0, max(12.0, gm_req / max(0.5 * i_tail, 1e-6)))
        gm_id_targets["input_pair"] = round(gm_id_in, 2)
        l_in = estimate_channel_length_for_gain(gain_tgt + 4.0, stages=1, min_l_m=180e-9, max_l_m=350e-9)
        l_ld = max(250e-9, l_in * 1.35)
        wl_in = size_w_over_l_from_gm_id(0.5 * i_tail, gm_id_in, is_pmos=False, process=process)
        wl_ld = size_w_over_l_from_gm_id(0.5 * i_tail, 10.0, is_pmos=True, process=process)
        wl_tl = size_w_over_l_from_gm_id(i_tail, 10.0, is_pmos=False, process=process)
        for k, val in (
            ("l_in", l_in),
            ("l_load", l_ld),
            ("l_tail", l_ld),
            ("w_in", wl_in * l_in),
            ("w_load", wl_ld * l_ld),
            ("w_tail", wl_tl * l_ld),
            ("v_bn", vth_n + gm_id_to_vov(10.0)),
        ):
            if k in pmap:
                raw[k] = _clamp_param(val, pmap[k])
        notes.append(
            f"5T Diff-Pair Itail={i_tail*1e6:.0f} uA, gm/Id_in={gm_id_in:.1f} V^-1, "
            f"L_load={raw.get('l_load', 250e-9)*1e9:.0f} nm for gain & noise suppression."
        )

    elif "miller" in ct:
        gain_tgt = _constraint_target(spec, "gain_db", 60.0)
        ugbw_tgt = _constraint_target(spec, "ugbw_hz", 50e6)
        p_max = _constraint_target(spec, "p_dc_w", 600e-6)
        i_tot = 0.60 * p_max / max(vdd, 0.5)
        i_stg1 = 0.40 * i_tot
        i_stg2 = 0.60 * i_tot
        c_c = max(0.45 * c_load, 0.5e-12)
        gm1_req = 2.0 * math.pi * (1.5 * ugbw_tgt) * c_c
        gm_id_1 = min(18.0, max(12.0, gm1_req / max(0.5 * i_stg1, 1e-6)))
        gm2_req = 2.6 * 2.0 * math.pi * (1.5 * ugbw_tgt) * c_load
        gm_id_2 = min(15.0, max(10.0, gm2_req / max(i_stg2, 1e-6)))
        gm_id_targets["stage1_in"] = round(gm_id_1, 2)
        gm_id_targets["stage2_out"] = round(gm_id_2, 2)
        r_z = (1.0 / max(gm2_req, 5e-4)) * (1.0 + c_load / max(c_c, 1e-15))
        l_in = estimate_channel_length_for_gain(gain_tgt + 6.0, stages=2, min_l_m=180e-9, max_l_m=300e-9)
        l_ld = max(250e-9, l_in * 1.35)
        for k, val in (
            ("l_in", l_in),
            ("l_load", l_ld),
            ("w_in", size_w_over_l_from_gm_id(0.5 * i_stg1, gm_id_1, is_pmos=False, process=process) * l_in),
            ("w_load", size_w_over_l_from_gm_id(0.5 * i_stg1, 10.0, is_pmos=True, process=process) * l_ld),
            ("w_tail", size_w_over_l_from_gm_id(i_stg1, 10.0, is_pmos=False, process=process) * l_ld),
            ("w_out_p", size_w_over_l_from_gm_id(i_stg2, gm_id_2, is_pmos=True, process=process) * l_in),
            ("w_out_n", size_w_over_l_from_gm_id(i_stg2, 10.0, is_pmos=False, process=process) * l_ld),
            ("c_c", c_c),
            ("r_z", r_z),
            ("v_bn", vth_n + gm_id_to_vov(10.0)),
        ):
            if k in pmap:
                raw[k] = _clamp_param(val, pmap[k])
        notes.append(
            f"2-Stage Miller: Cc={raw.get('c_c', c_c)*1e12:.2f} pF, Rz={raw.get('r_z', r_z):.0f} Ohm "
            f"(RHP zero cancellation), gm/Id1={gm_id_1:.1f}, gm/Id2={gm_id_2:.1f}."
        )

    elif "telescopic" in ct:
        gain_tgt = _constraint_target(spec, "gain_db", 55.0)
        ugbw_tgt = _constraint_target(spec, "ugbw_hz", 80e6)
        p_max = _constraint_target(spec, "p_dc_w", 450e-6)
        i_tail = 0.58 * p_max / max(vdd, 0.5)
        gm_req = 2.0 * math.pi * (1.35 * ugbw_tgt) * (c_load * 1.12)
        gm_id_in = min(18.0, max(12.0, gm_req / max(0.5 * i_tail, 1e-6)))
        gm_id_targets["input_pair"] = round(gm_id_in, 2)
        l_in = estimate_channel_length_for_gain(gain_tgt + 5.0, stages=1, cascode_boost=True, min_l_m=180e-9, max_l_m=300e-9)
        l_pl = max(250e-9, l_in * 1.35)
        vov_tail = 0.17
        vov_in = gm_id_to_vov(gm_id_in)
        vov_cas = 0.14
        vov_p = 0.17
        # Telescopic 5-device stack headroom budget across VDD
        v_bn = vth_n + vov_tail
        v_bncas = vov_tail + vov_in + vth_n + vov_cas * 0.9
        v_bp = vdd - (vth_p + vov_p)
        v_bpcas = vdd - (vov_p + vth_p + vov_cas * 1.6)
        w_in = size_w_over_l_from_gm_id(0.5 * i_tail, gm_id_in, is_pmos=False, process=process) * l_in
        w_pl = size_w_over_l_from_gm_id(0.5 * i_tail, 11.0, is_pmos=True, process=process) * l_pl
        for k, val in (
            ("l_in", l_in),
            ("l_pload", l_pl),
            ("w_in", w_in),
            ("w_ncas", w_in),
            ("w_pload", w_pl),
            ("w_pcas", w_pl),
            ("w_tail", size_w_over_l_from_gm_id(i_tail, 11.0, is_pmos=False, process=process) * l_pl),
            ("v_bn", v_bn),
            ("v_bncas", v_bncas),
            ("v_bpcas", v_bpcas),
            ("v_bp", v_bp),
        ):
            if k in pmap:
                raw[k] = _clamp_param(val, pmap[k])
        notes.append(
            f"Telescopic Cascode OTA: 5-stack headroom biases Vbn={raw.get('v_bn', v_bn):.3f}V, "
            f"Vbncas={raw.get('v_bncas', v_bncas):.3f}V, Vbpcas={raw.get('v_bpcas', v_bpcas):.3f}V, "
            f"Vbp={raw.get('v_bp', v_bp):.3f}V."
        )

    elif "folded" in ct:
        gain_tgt = _constraint_target(spec, "gain_db", 58.0)
        ugbw_tgt = _constraint_target(spec, "ugbw_hz", 60e6)
        p_max = _constraint_target(spec, "p_dc_w", 650e-6)
        i_tot = 0.65 * p_max / max(vdd, 0.5)
        i_tail = 0.50 * i_tot
        i_branch = 0.25 * i_tot
        gm_req = 2.0 * math.pi * (1.4 * ugbw_tgt) * c_load
        gm_id_in = min(18.0, max(12.0, gm_req / max(0.5 * i_tail, 1e-6)))
        gm_id_targets["input_pair"] = round(gm_id_in, 2)
        l_in = estimate_channel_length_for_gain(gain_tgt + 5.0, stages=1, cascode_boost=True, min_l_m=180e-9, max_l_m=300e-9)
        l_mir = max(250e-9, l_in * 1.35)
        vov_tail = 0.17
        vov_p = 0.20
        v_bn = vth_n + vov_tail
        v_bpfold = vdd - (vth_p + vov_p)
        v_bpcas = vdd - (vov_p + vth_p + 0.25)
        v_bncas = vov_tail + vth_n + 0.16
        w_in = size_w_over_l_from_gm_id(0.5 * i_tail, gm_id_in, is_pmos=False, process=process) * l_in
        w_pf = size_w_over_l_from_gm_id(i_branch * 2.0, 10.0, is_pmos=True, process=process) * l_mir
        w_nm = size_w_over_l_from_gm_id(i_branch, 11.0, is_pmos=False, process=process) * l_mir
        for k, val in (
            ("l_in", l_in),
            ("l_mir", l_mir),
            ("w_in", w_in),
            ("w_tail", size_w_over_l_from_gm_id(i_tail, 11.0, is_pmos=False, process=process) * l_mir),
            ("w_pfold", w_pf),
            ("w_pcas", w_pf * 0.8),
            ("w_ncas", w_nm),
            ("w_nmir", w_nm),
            ("v_bn", v_bn),
            ("v_bpfold", v_bpfold),
            ("v_bpcas", v_bpcas),
            ("v_bncas", v_bncas),
        ):
            if k in pmap:
                raw[k] = _clamp_param(val, pmap[k])
        notes.append(
            f"Folded Cascode OTA: wide-swing biases Vbn={raw.get('v_bn', v_bn):.3f}V, "
            f"Vbpfold={raw.get('v_bpfold', v_bpfold):.3f}V, Vbpcas={raw.get('v_bpcas', v_bpcas):.3f}V, "
            f"Vbncas={raw.get('v_bncas', v_bncas):.3f}V."
        )

    elif "bandgap" in ct:
        p_max = _constraint_target(spec, "p_dc_w", 150e-6)
        v_ref_tgt = float(spec.v_out_nom_v or 0.60)
        # Banba sub-1V BGR: 3 matched branches + error amp <= 50% power ceiling
        i_tot = 0.45 * p_max / max(vdd, 0.5)
        i_branch = 0.25 * i_tot
        # Zero-TC current split: d(V_T*ln(8))/dT ~ +0.18 mV/K, dVbe/dT ~ -1.6 mV/K => R_ctat/R_ptat ~ 8.5
        dvbe = process["v_t_27c"] * math.log(8.0)  # ~0.0537 V
        vbe = process["v_be_27c"]
        # Solve i_branch = dvbe/r_ptat + vbe/(8.5*r_ptat) => r_ptat = (dvbe + vbe/8.5)/i_branch
        r_ptat = (dvbe + vbe / 8.5) / max(i_branch, 1e-6)
        r_ctat = 8.5 * r_ptat
        i_actual = dvbe / max(r_ptat, 100.0) + vbe / max(r_ctat, 500.0)
        r_out = v_ref_tgt / max(i_actual, 1e-6)
        for k, val in (
            ("r_ptat", r_ptat),
            ("r_ctat", r_ctat),
            ("r_out", r_out),
            ("l_mir", 400e-9),
            ("w_pmir", 10e-6),
            ("w_amp_in", 8e-6),
            ("w_amp_ld", 8e-6),
            ("v_bn", vth_n + 0.15),
        ):
            if k in pmap:
                raw[k] = _clamp_param(val, pmap[k])
        gm_id_targets["bgr_mirror"] = 12.0
        notes.append(
            f"Banba sub-1V BGR: zero-TC ratio R_ctat/R_ptat=8.5 "
            f"(Rptat={raw.get('r_ptat', r_ptat)/1e3:.1f}k, Rctat={raw.get('r_ctat', r_ctat)/1e3:.1f}k, "
            f"Rout={raw.get('r_out', r_out)/1e3:.1f}k for Vref={v_ref_tgt:.2f}V)."
        )

    elif "tia" in ct:
        zt_db_tgt = _constraint_target(spec, "zt_db_ohm", 58.0)
        bw_tgt = _constraint_target(spec, "bw_3db_hz", 5e9)
        p_max = _constraint_target(spec, "p_dc_w", 6e-3)
        zt_ohm_tgt = 10.0 ** (zt_db_tgt / 20.0)
        # Closed-loop ZT = R_fb * A/(1+A) -> choose R_fb ~ 1.45 * ZT_target
        r_fb = zt_ohm_tgt * 1.45
        # Minimum L for max fT; input capacitance matched to ~0.4 * C_pd
        l_core = max(65e-9, pmap["l_core"].min_val if "l_core" in pmap else 65e-9)
        w_tot_core = (0.4 * c_pd) / max(process["c_gg_per_um"] * 1e6, 1e-12)
        w_n_core = max(12e-6, 0.40 * w_tot_core)
        w_p_core = max(18e-6, 0.60 * w_tot_core)
        # Maximally flat inductive peaking L_pk ~ 0.35 * R_fb * C_tot / (2*pi*bw) heuristic
        l_pk = min(2.0e-9, max(0.8e-9, 0.4 / (2.0 * math.pi * max(bw_tgt, 1e8)) * 120.0))
        for k, val in (
            ("l_core", l_core),
            ("w_n_core", w_n_core),
            ("w_p_core", w_p_core),
            ("r_fb", r_fb),
            ("l_pk", l_pk),
            ("w_buf", 20e-6),
            ("w_bsink", 16e-6),
            ("l_buf", 100e-9),
            ("v_bbuf", vth_n + 0.20),
        ):
            if k in pmap:
                raw[k] = _clamp_param(val, pmap[k])
        gm_id_targets["tia_core"] = 12.5
        notes.append(
            f"Shunt-Feedback TIA: min L={raw.get('l_core', l_core)*1e9:.0f} nm for max fT, "
            f"R_fb={raw.get('r_fb', r_fb):.0f} Ohm, L_pk={raw.get('l_pk', l_pk)*1e9:.2f} nH."
        )

    snapped = snap_params(raw, spec.parameters)
    return snapped, {
        "circuit_type": spec.circuit_type,
        "gm_id_targets": gm_id_targets,
        "notes": notes,
        "used_reference_baseline": False,
    }


def compute_gm_id_operating_summary(digest: AnalysisDigest, spec: DesignSpec) -> dict[str, Any]:
    """Summarize operating-point gm/Id health and inversion regime from an AnalysisDigest."""
    gm_ids = [t.gm_over_id for t in digest.transistors if t.gm_over_id is not None]
    if not gm_ids and digest.metrics.get("est_gm_over_id") is not None:
        gm_ids = [float(digest.metrics["est_gm_over_id"])]  # type: ignore[arg-type]

    avg_gm_id = (sum(gm_ids) / len(gm_ids)) if gm_ids else None
    regime = "unknown"
    if avg_gm_id is not None:
        if avg_gm_id > 18.0:
            regime = "weak_inversion"
        elif avg_gm_id >= 10.0:
            regime = "moderate_inversion"
        else:
            regime = "strong_inversion"

    return {
        "circuit_type": spec.circuit_type,
        "avg_gm_over_id": round(avg_gm_id, 2) if avg_gm_id is not None else None,
        "inversion_regime": regime,
        "min_vds_margin_mv": digest.min_vds_margin_mv,
        "total_gate_area_um2": digest.total_gate_area_um2,
    }
