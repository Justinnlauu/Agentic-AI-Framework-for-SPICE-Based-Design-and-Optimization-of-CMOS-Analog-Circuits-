"""Physics-faithful compact CMOS circuit evaluators for offline Tier 1–3 benchmarking.

Used by:
- ``analog-agent campaign --evaluator physics``
- ``analog-agent baseline --evaluator physics``
- ``analog-agent eval-skills``
- Offline unit & integration tests (``tests/_mock_circuits.py`` re-exports these helpers).

Note: Compact analytical BSIM4-calibrated models provide deterministic, fast, zero-license
reproducible evaluation for algorithm, skill, and ablation development; final silicon signoff
must always be verified against real Cadence Spectre + foundry PDK hardware.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Callable

import yaml

from analog_agent.analysis.metrics import (
    build_structured_diagnostics,
    compute_svs,
    compute_total_gate_area_um2,
    evaluate_constraints,
)
from analog_agent.schemas import AnalysisDigest, DesignSpec, TransistorOP


REPO_ROOT = Path(__file__).resolve().parents[2]

ALL_BENCHMARK_PATHS: tuple[tuple[str, str], ...] = (
    ("tier1", "current_mirror"),
    ("tier1", "common_source"),
    ("tier1", "diff_pair"),
    ("tier2", "miller_opamp"),
    ("tier2", "telescopic_ota"),
    ("tier2", "folded_cascode_ota"),
    ("tier3", "bandgap_ref"),
    ("tier3", "shunt_feedback_tia"),
)


def list_all_benchmark_dirs(repo_root: Path | None = None) -> list[Path]:
    """Return sorted Paths to all 8 standardized Tier 1–3 benchmark directories."""
    root = repo_root or REPO_ROOT
    return [root / "benchmarks" / tier / name for tier, name in ALL_BENCHMARK_PATHS]


def load_benchmark_spec(tier: str, circuit: str, repo_root: Path | None = None) -> tuple[DesignSpec, Path]:
    """Load and validate ``spec.yaml`` for a named benchmark tier/circuit."""
    root = repo_root or REPO_ROOT
    bench_dir = root / "benchmarks" / tier / circuit
    raw = yaml.safe_load((bench_dir / "spec.yaml").read_text(encoding="utf-8"))
    return DesignSpec.model_validate(raw), bench_dir


def make_physics_evaluator(
    spec: DesignSpec, bench_dir: Path
) -> Callable[[dict[str, float], str], AnalysisDigest]:
    """Return a deterministic compact-physics DigestEvaluator for any Tier 1–3 benchmark."""

    def _eval(params: dict[str, float], _label: str = "") -> AnalysisDigest:
        area_um2 = compute_total_gate_area_um2([], spec, params=params, project_dir=bench_dir)
        ct = spec.circuit_type

        if ct == "current_mirror_2t":
            w = max(params["w_unit"], 1e-9)
            l = max(params["l_mir"], 1e-9)
            nf_r = max(params["nf_ref"], 1.0)
            nf_o = max(params["nf_out"], 1.0)
            ratio = (nf_o / nf_r) * (1.0 + 0.012 * (200e-9 / l))
            ratio_err = abs(ratio - spec.target_ratio) / spec.target_ratio * 100.0
            r_out = 160e3 * (l / 200e-9) ** 1.15 * (2e-6 / w) ** 0.15
            v_ov = 0.18 * math.sqrt((2e-6 * 2.0) / (w * nf_o)) * math.sqrt(l / 200e-9)
            v_out_min = min(1.0, max(0.08, v_ov + 0.08))
            p_dc = spec.vdd_v * spec.i_ref_a * (1.0 + ratio)
            sat_margin_v = max(-0.05, spec.v_out_nom_v - v_out_min - 0.12)
            gm_over_id = 2.0 / max(v_ov, 0.04)
            metrics: dict[str, float | None] = {
                "ratio_error_pct": ratio_err,
                "r_out_dc_ohm": r_out,
                "v_out_min_v": v_out_min,
                "p_dc_w": p_dc,
                "min_sat_margin_v": sat_margin_v,
                "min_vds_margin_mv": sat_margin_v * 1e3,
                "total_gate_area_um2": area_um2,
                "est_gm_over_id": gm_over_id,
            }
        elif ct == "common_source_amp":
            w_in = max(params["w_in"], 1e-9)
            l_in = max(params["l_in"], 1e-9)
            w_ld = max(params["w_load"], 1e-9)
            l_ld = max(params["l_load"], 1e-9)
            v_bp = params["v_bp"]
            vov_p = max(0.03, 1.2 - v_bp - 0.35)
            id_a = 120e-6 * (vov_p / 0.20) ** 1.6 * (w_ld / 16e-6) * (180e-9 / l_ld)
            p_dc = spec.vdd_v * id_a
            gm = 1.2e-3 * math.sqrt((id_a / 120e-6) * (w_in / 8e-6) * (180e-9 / l_in))
            ro_eff = 13.5e3 * (120e-6 / max(id_a, 1e-6)) * math.sqrt((l_in / 180e-9) * (l_ld / 180e-9))
            gain_db = 20.0 * math.log10(max(gm * ro_eff, 1e-3))
            c_tot = 500e-15 + 150e-15 * ((w_in + w_ld) / 24e-6)
            ugbw_hz = gm / (2.0 * math.pi * c_tot)
            v_out_dc = min(
                1.15, max(0.05, 0.60 + 0.55 * (0.65 - v_bp) + 0.15 * math.log(max(w_ld / (2.0 * w_in), 0.1)))
            )
            v_swing = min(v_out_dc, 1.2 - v_out_dc) * 2.0
            vdsat_n = 0.14 * math.sqrt((id_a / 120e-6) * (8e-6 / w_in) * (l_in / 180e-9))
            sat_margin_v = min(v_out_dc - vdsat_n, (1.2 - v_out_dc) - vov_p)
            fom = (ugbw_hz / 1e6) / max(p_dc * 1e3, 1e-6)
            metrics = {
                "gain_db": gain_db,
                "ugbw_hz": ugbw_hz,
                "p_dc_w": p_dc,
                "v_out_dc_v": v_out_dc,
                "v_swing_v": v_swing,
                "min_sat_margin_v": sat_margin_v,
                "min_vds_margin_mv": sat_margin_v * 1e3,
                "total_gate_area_um2": area_um2,
                "fom_gbw_per_mw": fom,
                "est_gm_over_id": gm / max(id_a, 1e-9),
            }
        elif ct == "diff_pair_5t":
            w_in = max(params["w_in"], 1e-9)
            l_in = max(params["l_in"], 1e-9)
            w_ld = max(params["w_load"], 1e-9)
            l_ld = max(params["l_load"], 1e-9)
            w_tl = max(params["w_tail"], 1e-9)
            l_tl = max(params["l_tail"], 1e-9)
            v_bn = params["v_bn"]
            vov_t = max(0.03, v_bn - 0.35)
            i_tail = 160e-6 * (vov_t / 0.20) ** 1.5 * (w_tl / 12e-6) * (250e-9 / l_tl)
            p_dc = spec.vdd_v * i_tail
            gm = 1.0e-3 * math.sqrt((i_tail / 160e-6) * (w_in / 10e-6) * (180e-9 / l_in))
            ro_eff = 40e3 * (160e-6 / max(i_tail, 1e-6)) * math.sqrt((l_in / 180e-9) * (l_ld / 250e-9))
            gain_db = 20.0 * math.log10(max(gm * ro_eff, 1e-3))
            c_tot = 1.0e-12 + 0.15e-12 * ((w_in + w_ld) / 18e-6)
            ugbw_hz = gm / (2.0 * math.pi * c_tot)
            pm_deg = max(35.0, min(88.0, 78.0 - 8.0 * (l_ld / 250e-9) * (w_ld / 8e-6) * 0.5))
            v_out_dc = min(1.1, max(0.1, 0.62 - 0.25 * (v_bn - 0.55)))
            v_swing = min(v_out_dc, 1.2 - v_out_dc) * 2.0
            sat_margin_v = min(0.14 - 0.2 * abs(v_bn - 0.55), 0.12 * math.sqrt(w_in / 10e-6))
            fom = (ugbw_hz / 1e6) / max(p_dc * 1e3, 1e-6)
            metrics = {
                "gain_db": gain_db,
                "ugbw_hz": ugbw_hz,
                "phase_margin_deg": pm_deg,
                "p_dc_w": p_dc,
                "v_out_dc_v": v_out_dc,
                "v_swing_v": v_swing,
                "min_sat_margin_v": sat_margin_v,
                "min_vds_margin_mv": sat_margin_v * 1e3,
                "total_gate_area_um2": area_um2,
                "fom_gbw_per_mw": fom,
                "est_gm_over_id": gm / max(0.5 * i_tail, 1e-9),
            }
        elif ct == "miller_opamp_2stage":
            w_in, l_in = params["w_in"], params["l_in"]
            w_ld, l_ld = params["w_load"], params["l_load"]
            w_tl, w_op, w_on = params["w_tail"], params["w_out_p"], params["w_out_n"]
            c_c, r_z, v_bn = params["c_c"], params["r_z"], params["v_bn"]
            vov_t = max(0.03, v_bn - 0.35)
            i_stg1 = 140e-6 * (vov_t / 0.20) ** 1.5 * (w_tl / 14e-6)
            i_stg2 = 210e-6 * (vov_t / 0.20) ** 1.5 * (w_on / 18e-6)
            p_dc = spec.vdd_v * (i_stg1 + i_stg2)
            gm1 = 1.1e-3 * math.sqrt((i_stg1 / 140e-6) * (w_in / 12e-6) * (180e-9 / l_in))
            gm2 = 2.4e-3 * math.sqrt((i_stg2 / 210e-6) * (w_op / 24e-6))
            a1 = 42.0 * math.sqrt((l_in / 180e-9) * (l_ld / 250e-9)) * (140e-6 / max(i_stg1, 1e-6)) ** 0.4
            a2 = 58.0 * (210e-6 / max(i_stg2, 1e-6)) ** 0.35 * math.sqrt(w_op / 24e-6)
            gain_db = 20.0 * math.log10(max(a1 * a2, 1.0))
            ugbw_hz = gm1 / (2.0 * math.pi * max(c_c, 50e-15))
            fp2 = gm2 / (2.0 * math.pi * 2.0e-12)
            rz_bonus = max(-10.0, 12.0 * (1.0 - abs(r_z - 1500.0) / 3000.0))
            pm_deg = max(20.0, min(88.0, math.degrees(math.atan(fp2 / max(ugbw_hz, 1.0))) + rz_bonus))
            v_swing = min(1.0, max(0.3, 0.85 - 0.3 * abs(v_bn - 0.55)))
            sat_margin_v = min(0.11 - 0.22 * abs(v_bn - 0.55), 0.09 * math.sqrt(min(w_op, w_on) / 18e-6))
            fom = (ugbw_hz / 1e6) / max(p_dc * 1e3, 1e-6)
            metrics = {
                "gain_db": gain_db,
                "ugbw_hz": ugbw_hz,
                "phase_margin_deg": pm_deg,
                "p_dc_w": p_dc,
                "v_swing_v": v_swing,
                "min_sat_margin_v": sat_margin_v,
                "min_vds_margin_mv": sat_margin_v * 1e3,
                "total_gate_area_um2": area_um2,
                "fom_gbw_per_mw": fom,
                "est_gm_over_id": gm1 / max(0.5 * i_stg1, 1e-9),
            }
        elif ct == "telescopic_cascode_ota":
            w_in, l_in = params["w_in"], params["l_in"]
            w_nc, w_pl, l_pl = params["w_ncas"], params["w_pload"], params["l_pload"]
            w_tl, v_bn = params["w_tail"], params["v_bn"]
            v_bnc, v_bpc, v_bp = params["v_bncas"], params["v_bpcas"], params["v_bp"]
            i_tail = 250e-6 * (max(0.03, v_bn - 0.32) / 0.20) ** 1.5 * (w_tl / 18e-6)
            p_dc = spec.vdd_v * i_tail
            gm = 1.6e-3 * math.sqrt((i_tail / 250e-6) * (w_in / 16e-6) * (180e-9 / l_in))
            gain_db = 60.0 + 14.0 * math.log10(max((l_in / 180e-9) * (l_pl / 250e-9), 0.1)) - 6.0 * abs(v_bnc - 0.78)
            ugbw_hz = gm / (2.0 * math.pi * (1.5e-12 + 0.15e-12 * (w_nc / 16e-6)))
            pm_deg = max(35.0, min(88.0, 74.0 - 5.0 * (w_pl / 14e-6) * 0.4))
            bias_pen = abs(v_bnc - 0.78) + abs(v_bpc - 0.45) + abs(v_bp - 0.68)
            v_swing = max(0.15, 0.44 - 0.35 * bias_pen)
            sat_margin_v = max(-0.04, 0.08 - 0.18 * bias_pen - 0.12 * abs(v_bn - 0.52))
            fom = (ugbw_hz / 1e6) / max(p_dc * 1e3, 1e-6)
            metrics = {
                "gain_db": gain_db,
                "ugbw_hz": ugbw_hz,
                "phase_margin_deg": pm_deg,
                "p_dc_w": p_dc,
                "v_swing_v": v_swing,
                "min_sat_margin_v": sat_margin_v,
                "min_vds_margin_mv": sat_margin_v * 1e3,
                "total_gate_area_um2": area_um2,
                "fom_gbw_per_mw": fom,
                "est_gm_over_id": gm / max(0.5 * i_tail, 1e-9),
            }
        elif ct == "folded_cascode_ota":
            w_in, l_in = params["w_in"], params["l_in"]
            w_tl, w_pf, l_mir = params["w_tail"], params["w_pfold"], params["l_mir"]
            v_bn, v_bpf = params["v_bn"], params["v_bpfold"]
            v_bpc, v_bnc = params["v_bpcas"], params["v_bncas"]
            i_tot = 400e-6 * (max(0.03, v_bn - 0.32) / 0.20) ** 1.2 * (0.5 * w_tl / 16e-6 + 0.5 * w_pf / 20e-6)
            p_dc = spec.vdd_v * i_tot
            gm = 1.5e-3 * math.sqrt((i_tot / 400e-6) * (w_in / 14e-6) * (180e-9 / l_in))
            gain_db = 64.0 + 12.0 * math.log10(max((l_in / 180e-9) * (l_mir / 250e-9), 0.1))
            ugbw_hz = gm / (2.0 * math.pi * 2.0e-12)
            pm_deg = max(35.0, min(88.0, 68.0 - 4.0 * abs(v_bpf - 0.65) * 10.0))
            bias_pen = abs(v_bpf - 0.65) + abs(v_bpc - 0.40) + abs(v_bnc - 0.68)
            v_swing = max(0.2, 0.66 - 0.35 * bias_pen)
            sat_margin_v = max(-0.04, 0.08 - 0.16 * bias_pen - 0.12 * abs(v_bn - 0.52))
            fom = (ugbw_hz / 1e6) / max(p_dc * 1e3, 1e-6)
            metrics = {
                "gain_db": gain_db,
                "ugbw_hz": ugbw_hz,
                "phase_margin_deg": pm_deg,
                "p_dc_w": p_dc,
                "v_swing_v": v_swing,
                "min_sat_margin_v": sat_margin_v,
                "min_vds_margin_mv": sat_margin_v * 1e3,
                "total_gate_area_um2": area_um2,
                "fom_gbw_per_mw": fom,
                "est_gm_over_id": gm / max(0.25 * i_tot, 1e-9),
            }
        elif ct == "bandgap_reference":
            r_ptat, r_ctat, r_out = params["r_ptat"], params["r_ctat"], params["r_out"]
            l_mir, w_pmir, v_bn = params["l_mir"], params["w_pmir"], params["v_bn"]
            i_branch = 0.054 / max(r_ptat, 100.0) + 0.768 / max(r_ctat, 500.0)
            v_ref = r_out * i_branch
            v_ref_err_mv = abs(v_ref - 0.60) * 1e3
            i_amp = 15e-6 * (max(0.03, v_bn - 0.30) / 0.20) ** 1.4
            p_dc = spec.vdd_v * (3.0 * i_branch + i_amp)
            psrr_db = 48.0 + 10.0 * math.log10(max(l_mir / 400e-9, 0.1))
            sat_margin_v = max(-0.04, 0.09 * math.sqrt(w_pmir / 10e-6) - 0.15 * abs(v_bn - 0.50))
            metrics = {
                "v_ref_v": v_ref,
                "v_ref_err_mv": v_ref_err_mv,
                "psrr_db": psrr_db,
                "p_dc_w": p_dc,
                "min_sat_margin_v": sat_margin_v,
                "min_vds_margin_mv": sat_margin_v * 1e3,
                "total_gate_area_um2": area_um2,
                "fom_bgr_power_uw": p_dc * 1e6,
            }
        else:  # shunt_feedback_tia
            w_n, w_p, l_c = params["w_n_core"], params["w_p_core"], params["l_core"]
            r_fb, l_pk = params["r_fb"], params["l_pk"]
            w_buf, w_bs, v_bb = params["w_buf"], params["w_bsink"], params["v_bbuf"]
            i_core = 2.0e-3 * ((w_n / 24e-6 + w_p / 36e-6) * 0.5) * (65e-9 / max(l_c, 40e-9))
            i_buf = 1.3e-3 * (max(0.03, v_bb - 0.35) / 0.20) ** 1.4 * (w_bs / 16e-6)
            p_dc = spec.vdd_v * (i_core + i_buf)
            gm_c = 25e-3 * math.sqrt((i_core / 2.0e-3) * (w_n / 24e-6) * (65e-9 / max(l_c, 40e-9)))
            a_v = max(2.0, gm_c * 350.0)
            zt_ohm = r_fb * a_v / (1.0 + a_v)
            zt_db = 20.0 * math.log10(max(zt_ohm, 1.0))
            c_in = 150e-15 + 60e-15 * ((w_n + w_p) / 60e-6)
            bw_base = (1.0 + a_v) / (2.0 * math.pi * r_fb * c_in)
            pk_factor = 1.0 + 0.35 * min(2.0, l_pk / 1.5e-9)
            bw_hz = bw_base * pk_factor
            peaking_db = max(0.0, 0.8 * (l_pk / 1.5e-9) ** 1.3 - 0.2 * (r_fb / 1200.0))
            sat_margin_v = max(-0.04, 0.09 - 0.18 * abs(v_bb - 0.55) - 0.04 * abs(w_buf / 20e-6 - 1.0))
            fom = (zt_ohm * (bw_hz / 1e9)) / max(p_dc * 1e3, 1e-6)
            metrics = {
                "zt_db_ohm": zt_db,
                "bw_3db_hz": bw_hz,
                "peaking_db": peaking_db,
                "p_dc_w": p_dc,
                "min_sat_margin_v": sat_margin_v,
                "min_vds_margin_mv": sat_margin_v * 1e3,
                "total_gate_area_um2": area_um2,
                "fom_tia_gbw_per_mw": fom,
                "est_gm_over_id": gm_c / max(i_core, 1e-9),
            }

        sat_v = float(metrics.get("min_sat_margin_v") or 0.08)
        region = 2 if sat_v >= 0.0 else 1
        transistors = [
            TransistorOP(
                inst=r.inst,
                region=region,
                region_name="saturation" if region == 2 else "triode",
                expected_region=r.expected_region,
                role_ok=(region == 2 and sat_v >= (r.min_sat_margin_v or 0.05)),
                vds_v=0.45 if region == 2 else 0.10,
                vdsat_v=0.45 - sat_v if region == 2 else 0.10 - sat_v,
                sat_margin_v=sat_v,
            )
            for r in spec.device_roles
        ]

        margins, all_hard_passed, total_violation, scalar_score = evaluate_constraints(metrics, spec)
        svs = compute_svs(margins)
        structured = build_structured_diagnostics(transistors, margins, spec.device_roles, sim_ok=True)
        return AnalysisDigest(
            circuit_type=spec.circuit_type,
            sim_ok=True,
            transistors=transistors,
            metrics=metrics,
            margins=margins,
            all_hard_passed=all_hard_passed,
            svs=svs,
            total_violation=total_violation,
            total_gate_area_um2=area_um2,
            min_vds_margin_mv=sat_v * 1e3,
            scalar_score=scalar_score,
            diagnostics=[d.message for d in structured],
            structured_diagnostics=structured,
            t_spectre_s=0.05,
            t_bridge_s=0.01,
        )

    return _eval
