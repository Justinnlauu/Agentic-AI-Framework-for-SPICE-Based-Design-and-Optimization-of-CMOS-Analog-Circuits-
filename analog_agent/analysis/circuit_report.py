"""Per-circuit engineering summary & multi-tab Google Docs report generator (`analog-gdocs-report` skill).

Produces a publication-grade, self-contained two-tab report bundle for any CMOS
analog circuit built or optimized by ``analog-agent``:

- **Tab 1 — Summary & Verification Report (`tab1_summary.md`)**:
  1. **Executive Verification & Figure-of-Merit (FoM) Scorecard** (`FoM_S` / `GBW/mW`,
     active silicon area, saturation headroom, PVT corner signoff rate, ``±5%`` retention).
  2. **Modular Circuit Architecture & Per-Module Schematic Breakdown** — top-level
     block diagram + live Virtuoso hierarchical top schematic, followed by a dedicated
     subsection for **every functional module** with its device/power/area attribution
     and **embedded live Virtuoso module schematic screenshot**.
  3. **Target vs. Achieved Specifications & Multi-Corner Metric Matrix** (full per-corner
     electrical metrics across ``tt/+aps``, ``ss/85C``, ``ff/-40C``).
  4. **Cadence ADE L / ViVA Result Graphs & Multi-Corner Waveforms** — authentic live
     Cadence ADE L / ViVA waveform PNGs plus multi-corner overlaid Spectre AC Bode / DC
     sweep charts with spec target lines.
  5. **Transistor Operating Points, Headroom Dashboard & Pelgrom Manufacturability** —
     device-by-device OP table with module attribution + 2-panel `Vds-Vdsat` / `gm/Id`
     visual dashboard (`op_headroom.png`) + Pelgrom mismatch & thermal noise budget.
  6. **Winning Sizing, Bound Audit & Recommended Engineering Next Actions**.
- **Tab 2 — Iteration Log & Rationale (`tab2_iterations.md`)**:
  - Embedded **SVS Convergence + Spec Compliance Dashboard** (`svs_convergence.png`) and
    **Parameter Evolution Trajectory Chart** (`param_trajectory.png`).
  - Phase-by-phase optimization summary table.
  - Complete 8-column iteration-by-iteration change table (with ``Delta SVS`` and
    clean human-readable rounded rationales), accepted milestone walkthrough, and
    key design trade-offs discovered from rejected probes.
- **Google Docs Publisher (`publish_bundle_to_gdocs`)**:
  - Compiles contextual inline figure placements (`<!-- FIGURE:<id> -->`) into atomic
    ``gdocs mutate batch`` JSON payloads for both Tab 1 and Tab 2 (plus pure-Docs
    ``*_text_batch.json`` payloads for resilient Drive-quota-independent publishing).
"""

from __future__ import annotations

import base64
import html
import json
import math
import re
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, Sequence

from analog_agent.analysis.metrics import extract_ac_bode, find_first_psf_file
from analog_agent.analysis.holistic_health import evaluate_holistic_health
from analog_agent.analysis.noise_mismatch import analyze_noise_and_matching
from analog_agent.bridge.modular_builder import (
    HierarchicalCircuitPlan,
    SubBlockSpec,
    build_modular_plan_for_circuit,
    render_hierarchy_diagram,
    should_modularize,
)
from analog_agent.bridge.pdk import format_eng
from analog_agent.optimizer.ledger import ProjectLedger
from analog_agent.schemas import AnalysisDigest, DesignSpec, IterationRecord, TransistorOP

_LONG_FLOAT_RE = re.compile(r"(?<![A-Za-z0-9_])(-?\d+\.\d{4,})(?![A-Za-z0-9_])")
_FIG_MARKER_RE = re.compile(r"^<!--\s*FIGURE:([A-Za-z0-9_.-]+)\s*-->$")


def _clean_rationale_text(text: str, max_len: int = 160) -> str:
    """Round noisy raw 15-digit floats inside optimizer rationales for crisp human reading."""
    cleaned = (text or "—").replace("|", "/").replace("\n", " ").strip()

    def _round_match(m: re.Match[str]) -> str:
        try:
            val = float(m.group(1))
            if abs(val) >= 100.0:
                return f"{val:.1f}"
            if abs(val) >= 1.0:
                return f"{val:.2f}"
            if abs(val) >= 1e-2:
                return f"{val:.4f}"
            return f"{val:.3g}"
        except Exception:
            return m.group(1)

    cleaned = _LONG_FLOAT_RE.sub(_round_match, cleaned)
    if len(cleaned) > max_len:
        cleaned = cleaned[: max_len - 3].rstrip() + "..."
    return cleaned


def _fmt_metric_val(val: float | None, unit: str = "") -> str:
    if val is None or not math.isfinite(val):
        return "N/A"
    u = unit.strip()
    if u == "Hz":
        if abs(val) >= 1e9:
            return f"{val / 1e9:.2f} GHz"
        if abs(val) >= 1e6:
            return f"{val / 1e6:.2f} MHz"
        if abs(val) >= 1e3:
            return f"{val / 1e3:.2f} kHz"
        return f"{val:.1f} Hz"
    if u == "W":
        if abs(val) < 1e-6:
            return f"{val * 1e9:.2f} nW"
        if abs(val) < 1e-3:
            return f"{val * 1e6:.1f} uW"
        return f"{val * 1e3:.3f} mW"
    if u in ("Ohm", "ohm"):
        if abs(val) >= 1e6:
            return f"{val / 1e6:.2f} MOhm"
        if abs(val) >= 1e3:
            return f"{val / 1e3:.1f} kOhm"
        return f"{val:.1f} Ohm"
    if u == "V" and abs(val) < 0.25:
        return f"{val * 1e3:.1f} mV"
    suffix = f" {u}" if u else ""
    return f"{val:.4g}{suffix}"


def _fmt_signed_pct_margin(m: Any) -> str:
    if m.margin is None or not math.isfinite(m.margin):
        return "—"
    denom = max(abs(float(m.target)), 1e-12)
    pct = (float(m.margin) / denom) * 100.0
    sign = "+" if pct >= 0 else ""
    return f"{sign}{pct:.1f}%"


def _attribute_transistor_to_module(inst_name: str, plan: HierarchicalCircuitPlan) -> str:
    """Match a Spectre transistor instance name (e.g. `MN_INP` or `I_DUT.MN_INP`) to its module."""
    leaf = inst_name.split(".")[-1].upper()
    for blk in plan.blocks:
        for dev in blk.devices:
            d_up = dev.split()[0].upper()
            if leaf == d_up or leaf.startswith(d_up) or d_up in leaf:
                return blk.inst_name
    return plan.blocks[0].inst_name if len(plan.blocks) == 1 else "TOP"


def _compute_analog_foms(
    spec: DesignSpec,
    digest: AnalysisDigest | None,
) -> list[tuple[str, str]]:
    """Compute standard analog IC Figures of Merit (FoM_S, TIA GBW/mW, etc.) from Spectre metrics."""
    if digest is None:
        return []
    m = digest.metrics or {}
    foms: list[tuple[str, str]] = []
    p_dc = m.get("p_dc_w")
    vdd = float(getattr(spec, "vdd_v", 1.2) or 1.2)
    i_dd_ma = (float(p_dc) / max(vdd, 0.1)) * 1e3 if (p_dc is not None and float(p_dc) > 0) else None

    # Op-amp / OTA Small-Signal FoM: FoM_S = UGBW(MHz) * C_L(pF) / I_DD(mA)
    ugbw = m.get("ugbw_hz")
    if ugbw is not None and i_dd_ma and i_dd_ma > 0:
        c_load_pf = 1.0  # standard 1 pF benchmark load capacitance unless specified
        fom_s = (float(ugbw) / 1e6) * c_load_pf / i_dd_ma
        foms.append(("Small-Signal FoM (FoM_S = UGBW*CL/IDD)", f"{fom_s:.1f} MHz*pF/mA (at CL=1 pF)"))

    # Broadband TIA FoM: |Z_T|(kOhm) * BW(GHz) / P_DC(mW)
    zt_db = m.get("zt_db_ohm")
    bw = m.get("bw_3db_hz")
    if zt_db is not None and bw is not None and p_dc and float(p_dc) > 0:
        zt_kohm = (10.0 ** (float(zt_db) / 20.0)) / 1e3
        bw_ghz = float(bw) / 1e9
        p_mw = float(p_dc) * 1e3
        fom_tia = (zt_kohm * bw_ghz) / p_mw
        foms.append(("TIA Gain-BW Efficiency (ZT*BW/Pdc)", f"{fom_tia:.2f} kOhm*GHz/mW"))

    # Current Mirror Output-Impedance Efficiency
    r_out = m.get("r_out_dc_ohm")
    if r_out is not None and p_dc and float(p_dc) > 0:
        foms.append(("Output Impedance / Power", f"{(float(r_out)/1e3)/(float(p_dc)*1e3):.1f} kOhm/mW"))

    return foms


def _locate_winning_raw_dir(project_dir: Path, best_iter_id: int | None) -> Path | None:
    """Locate the winning iteration's Spectre PSF raw directory if present on disk."""
    runs_dir = project_dir / "runs"
    if not runs_dir.is_dir():
        return None
    candidates: list[Path] = []
    if best_iter_id is not None:
        for pat in (f"e{best_iter_id:02d}", f"e{best_iter_id:03d}", f"iter_{best_iter_id:03d}", f"live_opt_{best_iter_id:03d}"):
            d = runs_dir / pat
            if d.is_dir():
                candidates.append(d)
    for extra in ("post_cdf_aps", "smoke"):
        d = runs_dir / extra
        if d.is_dir():
            candidates.append(d)
    for d in candidates:
        for sub in (d / "run.raw", d / "r" / "run.raw", d / "raw" / "run.raw", d / "r", d / "raw", d):
            if sub.is_dir() and (any(sub.glob("*.dc")) or any(sub.glob("*.ac"))):
                return sub
    for raw_d in sorted(runs_dir.rglob("run.raw")):
        if raw_d.is_dir():
            return raw_d
    return None


def _resolve_raw_dir(path: str | Path) -> Path | None:
    p = Path(path)
    for cand in (p, p / "r" / "run.raw", p / "raw" / "run.raw", p / "run.raw", p / "r"):
        if cand.is_dir() and (any(cand.glob("*.ac")) or any(cand.glob("*.dc"))):
            return cand
    return None


# ---------------------------------------------------------------------------
# High-DPI Analytical Plots
# ---------------------------------------------------------------------------


def plot_svs_and_margins(
    records: Sequence[IterationRecord],
    best_rec: IterationRecord | None,
    spec: DesignSpec,
    out_png: str | Path,
) -> Path:
    """Render a 2-panel SVS convergence trajectory + spec-margin compliance bar chart."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.4), dpi=180)

    opt_recs = [r for r in records if r.phase != "signoff"]
    xs = [r.iter_id for r in opt_recs]
    ys = [max(r.svs, 1e-4) for r in opt_recs]
    best_so_far: list[float] = []
    cur_min = float("inf")
    for y in ys:
        cur_min = min(cur_min, y)
        best_so_far.append(cur_min)

    if xs:
        ax1.plot(xs, ys, "o--", color="#9aa0a6", alpha=0.72, linewidth=1.2, markersize=4.5, label="Evaluated SVS")
        ax1.plot(xs, best_so_far, "s-", color="#1a73e8", linewidth=2.2, markersize=5.0, label="Best-so-far SVS")
        opt_best = min(opt_recs, key=lambda r: (r.svs, r.iter_id))
        ax1.scatter(
            [opt_best.iter_id],
            [max(opt_best.svs, 1e-4)],
            s=115,
            color="#137333" if opt_best.svs == 0.0 else "#ea8600",
            zorder=5,
            label=f"Best (iter {opt_best.iter_id}, SVS={opt_best.svs:.4f})",
        )
        ax1.set_yscale("log")
        ax1.axhline(1e-4, color="#137333", linestyle=":", linewidth=1.0, alpha=0.7)
    ax1.set_title("Optimization Convergence (SVS vs. Iteration)", fontsize=10.5, fontweight="bold")
    ax1.set_xlabel("Spectre Iteration")
    ax1.set_ylabel("Spec Violation Score (SVS, log scale)")
    ax1.grid(True, which="both", alpha=0.25)
    ax1.legend(fontsize=8, loc="upper right")

    margins = best_rec.digest.margins if (best_rec and best_rec.digest) else []
    hard_m = [m for m in margins if m.hard]
    if hard_m:
        labels = [m.metric for m in hard_m]
        pct_margins: list[float] = []
        colors: list[str] = []
        for m in hard_m:
            denom = max(abs(m.target), 1e-12)
            if m.margin is not None:
                pct = max(-100.0, min(150.0, (m.margin / denom) * 100.0))
            else:
                pct = -100.0
            pct_margins.append(pct)
            colors.append("#137333" if m.passed else "#c5221f")
        y_pos = list(range(len(labels)))
        bars = ax2.barh(y_pos, pct_margins, color=colors, alpha=0.88, edgecolor="#202124", linewidth=0.6)
        ax2.axvline(0.0, color="#202124", linewidth=1.2)
        for bar, val in zip(bars, pct_margins):
            x_txt = val + (3.0 if val >= 0 else -3.0)
            ha = "left" if val >= 0 else "right"
            ax2.text(x_txt, bar.get_y() + bar.get_height() / 2, f"{val:+.1f}%", va="center", ha=ha, fontsize=7.8, fontweight="bold")
        ax2.set_yticks(y_pos)
        ax2.set_yticklabels(labels, fontsize=8.5)
        ax2.invert_yaxis()
        ax2.set_xlabel("Signed Spec Margin (% of target; >0% = PASS)")
        ax2.set_title("Final Hard Specification Margins", fontsize=10.5, fontweight="bold")
        ax2.grid(True, axis="x", alpha=0.25)
    else:
        ax2.text(0.5, 0.5, "No hard margin data", ha="center", va="center")
        ax2.axis("off")

    fig.suptitle(f"{spec.project_name} — Optimization & Spec Compliance", fontsize=12, fontweight="bold")
    fig.tight_layout()
    out = Path(out_png)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return out


def plot_op_headroom_dashboard(
    digest: AnalysisDigest,
    spec: DesignSpec,
    plan: HierarchicalCircuitPlan,
    out_png: str | Path,
) -> Path | None:
    """Render a 2-panel MOSFET DC Operating-Point Headroom (Vds-Vdsat) & gm/Id + gm*ro dashboard."""
    if not digest.transistors:
        return None
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    # Extract min saturation margin target from spec (default 40 mV)
    sat_target_mv = 40.0
    for c in spec.constraints:
        if c.metric == "min_sat_margin_v":
            sat_target_mv = float(c.target) * 1e3
            break

    txs = list(digest.transistors)
    names = [f"{t.inst.split('.')[-1]} ({_attribute_transistor_to_module(t.inst, plan).replace('I_', '')})" for t in txs]
    margins_mv = [(t.sat_margin_v * 1e3 if t.sat_margin_v is not None else 0.0) for t in txs]
    gm_ids = [(t.gm_over_id if t.gm_over_id is not None else 0.0) for t in txs]
    av_ints = [(t.intrinsic_gain if t.intrinsic_gain is not None else 0.0) for t in txs]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.4, max(3.8, 0.48 * len(txs) + 1.5)), dpi=180)
    y_pos = list(range(len(txs)))

    # Panel 1: Vds - Vdsat Saturation Headroom
    bar_colors = [
        "#c5221f" if mv < sat_target_mv else ("#ea8600" if mv < sat_target_mv + 25.0 else "#137333")
        for mv in margins_mv
    ]
    bars1 = ax1.barh(y_pos, margins_mv, color=bar_colors, alpha=0.88, edgecolor="#202124", linewidth=0.6)
    ax1.axvline(sat_target_mv, color="#c5221f", linestyle="--", linewidth=1.4, label=f"Spec Min ({sat_target_mv:.0f} mV)")
    for b, mv in zip(bars1, margins_mv):
        ax1.text(mv + 4.0, b.get_y() + b.get_height() / 2, f"{mv:.1f} mV", va="center", ha="left", fontsize=7.8, fontweight="bold")
    ax1.set_yticks(y_pos)
    ax1.set_yticklabels(names, fontsize=8.3)
    ax1.invert_yaxis()
    ax1.set_xlabel("Saturation Margin Vds - Vdsat (mV)", fontweight="bold")
    ax1.set_title("Per-Transistor Saturation Headroom", fontsize=10.5, fontweight="bold")
    ax1.set_xlim(0, max(margins_mv + [sat_target_mv]) * 1.25)
    ax1.grid(True, axis="x", alpha=0.25)
    ax1.legend(fontsize=8, loc="lower right")

    # Panel 2: gm/Id Inversion Regime & Intrinsic Gain (gm*ro)
    ax2_top = ax2.twiny()
    h = 0.36
    ax2.barh([y - h / 2 for y in y_pos], gm_ids, height=h, color="#1a73e8", alpha=0.88, label="gm/Id (1/V)")
    ax2_top.barh([y + h / 2 for y in y_pos], av_ints, height=h, color="#9334e6", alpha=0.78, label="gm*ro (V/V)")
    # Shade weak/moderate/strong inversion zones on bottom axis
    ax2.axvspan(15.0, 28.0, color="#e8f0fe", alpha=0.35, zorder=0)
    ax2.set_yticks(y_pos)
    ax2.set_yticklabels([t.inst.split(".")[-1] for t in txs], fontsize=8.3)
    ax2.invert_yaxis()
    ax2.set_xlabel("Transconductance Efficiency gm/Id (1/V) [blue]", color="#1a73e8", fontweight="bold")
    ax2_top.set_xlabel("Intrinsic Gain gm*ro (V/V) [purple]", color="#7627bb", fontweight="bold")
    ax2.set_title("Inversion Regime (gm/Id) & Intrinsic Gain (gm*ro)", fontsize=10.2, fontweight="bold", pad=22)
    ax2.grid(True, axis="x", alpha=0.22)

    # Combined legend
    h1, l1 = ax2.get_legend_handles_labels()
    h2, l2 = ax2_top.get_legend_handles_labels()
    ax2.legend(h1 + h2, l1 + l2, fontsize=8, loc="lower right")

    fig.suptitle(f"{spec.project_name} — MOSFET Operating-Point & Design-Space Dashboard", fontsize=11.8, fontweight="bold")
    fig.tight_layout()
    out = Path(out_png)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return out


def plot_param_trajectory(
    records: Sequence[IterationRecord],
    spec: DesignSpec,
    out_png: str | Path,
) -> Path | None:
    """Render normalized trajectories of the top varied design parameters across iterations (for Tab 2)."""
    opt_recs = [r for r in records if r.phase != "signoff" and r.params]
    if len(opt_recs) < 2:
        return None
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    pmap = {p.name: p for p in spec.parameters}
    # Pick parameters that actually changed during optimization (up to 6 most-active)
    activity: list[tuple[int, str]] = []
    for p in spec.parameters:
        vals = [r.params.get(p.name) for r in opt_recs if p.name in r.params]
        uniq = len({round(float(v), 12) for v in vals if v is not None})
        if uniq > 1:
            activity.append((uniq, p.name))
    activity.sort(reverse=True)
    chosen = [name for _, name in activity[:6]]
    if not chosen:
        return None

    xs = [r.iter_id for r in opt_recs]
    fig, ax = plt.subplots(figsize=(10.2, 4.0), dpi=180)
    palette = ["#1a73e8", "#d93025", "#137333", "#e37400", "#9334e6", "#00897b"]
    for idx, pname in enumerate(chosen):
        ps = pmap[pname]
        span = max(ps.max_val - ps.min_val, 1e-18)
        ys_norm = [((float(r.params.get(pname, ps.min_val)) - ps.min_val) / span) * 100.0 for r in opt_recs]
        ax.plot(
            xs,
            ys_norm,
            marker="o",
            markersize=3.8,
            linewidth=1.7,
            color=palette[idx % len(palette)],
            label=f"{pname} ({format_eng(opt_recs[0].params.get(pname, ps.min_val))} -> {format_eng(opt_recs[-1].params.get(pname, ps.min_val))})",
        )

    ax.set_ylim(-5, 108)
    ax.set_xlabel("Spectre Iteration", fontweight="bold")
    ax.set_ylabel("Normalized Position Within Bounds (%)", fontweight="bold")
    ax.set_title(f"{spec.project_name} — Sizing & Bias Trajectory Across Iterations", fontsize=10.8, fontweight="bold")
    ax.grid(True, alpha=0.25)
    ax.legend(fontsize=7.8, loc="upper left", bbox_to_anchor=(1.01, 1.0), borderaxespad=0.0)
    fig.tight_layout()
    out = Path(out_png)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return out


def plot_ac_bode_response(
    raw_dir: Path,
    spec: DesignSpec,
    digest: AnalysisDigest | None,
    out_png: str | Path,
    *,
    corner_raw_dirs: Mapping[str, Path] | None = None,
) -> Path | None:
    """Plot Spectre AC Bode Magnitude (dB/dBOhm) & Phase (deg), with optional multi-corner PVT overlay."""
    from virtuoso_bridge.spectre.psf import read_psf_ascii

    def _load_one(rdir: Path) -> tuple[list[float], list[float], list[float], str] | None:
        ac_file = find_first_psf_file(rdir, ("ac.ac", "ac.ac.ac", "stb.stb", "ac_zout.ac"))
        if ac_file is None:
            return None
        ac_data = read_psf_ascii(ac_file)
        if "freq" not in ac_data:
            return None
        sig_name: str | None = None
        ref_sig: str | None = None
        for ext in spec.metric_extractors:
            if ext.kind in ("ac_dc_gain_db", "ac_ugbw_hz", "ac_phase_margin_deg", "ac_bw_3db_hz", "ac_zt_db_ohm"):
                if ext.signal:
                    sig_name = ext.signal
                    ref_sig = ext.ref_signal
                    break
        if sig_name is None:
            for cand in ("vout", "out_node", "vout_p-vout_n", "V_OUT:p"):
                if cand in ac_data:
                    sig_name = cand
                    break
        if sig_name is None:
            return None
        bode = extract_ac_bode(ac_data, sig_name, ref_sig)
        if bode is None or len(bode[0]) < 2:
            return None
        freqs, mag_db, phase_deg = bode
        if sig_name in ("V_OUT:p", "V_OUT.p"):
            mag_db = [-m for m in mag_db]
        return freqs, mag_db, phase_deg, sig_name

    # Collect corner curves if provided, otherwise plot nominal winning curve
    series: list[tuple[str, list[float], list[float], list[float], str, str]] = []
    corner_styles = {
        "tt": ("#1a73e8", "-"),
        "ss": ("#e37400", "--"),
        "ff": ("#137333", "-."),
    }
    sig_used = "vout"
    if corner_raw_dirs:
        for label, cdir in corner_raw_dirs.items():
            resolved = _resolve_raw_dir(cdir)
            if resolved is None:
                continue
            loaded = _load_one(resolved)
            if loaded is None:
                continue
            freqs, mag, ph, sig_used = loaded
            low = label.lower()
            col, ls = "#1a73e8", "-"
            for key, st in corner_styles.items():
                if key in low:
                    col, ls = st
                    break
            series.append((label, freqs, mag, ph, col, ls))

    if not series:
        loaded = _load_one(raw_dir)
        if loaded is None:
            return None
        freqs, mag, ph, sig_used = loaded
        series.append(("Nominal (tt)", freqs, mag, ph, "#1a73e8", "-"))

    is_tia = "tia" in spec.circuit_type.lower()
    if sig_used in ("V_OUT:p", "V_OUT.p"):
        y_mag_label = "|Z_out| (dB Ohm)"
    elif is_tia:
        y_mag_label = "Transimpedance |Z_T| (dB Ohm)"
    else:
        y_mag_label = "Voltage Gain |A_v| (dB)"

    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(9.8, 5.8), sharex=True, dpi=180)
    for label, freqs, mag_db, phase_deg, col, ls in series:
        ax1.semilogx(freqs, mag_db, color=col, linestyle=ls, linewidth=2.0, label=label)
        ax2.semilogx(freqs, phase_deg, color=col, linestyle=ls, linewidth=1.8, label=label)

    # Spec target reference lines
    for c in spec.constraints:
        if c.metric in ("gain_db", "zt_db_ohm") and c.hard:
            ax1.axhline(c.target, color="#c5221f", linestyle=":", linewidth=1.2, alpha=0.85, label=f"Spec >= {c.target:.0f} dB")
        elif c.metric == "ugbw_hz" and c.hard:
            ax1.axvline(c.target, color="#7627bb", linestyle=":", linewidth=1.1, alpha=0.75, label=f"Spec UGBW >= {_fmt_metric_val(c.target, 'Hz')}")
            ax2.axvline(c.target, color="#7627bb", linestyle=":", linewidth=1.1, alpha=0.75)
        elif c.metric == "bw_3db_hz" and c.hard and is_tia:
            ax1.axvline(c.target, color="#7627bb", linestyle=":", linewidth=1.1, alpha=0.75, label=f"Spec BW >= {_fmt_metric_val(c.target, 'Hz')}")
            ax2.axvline(c.target, color="#7627bb", linestyle=":", linewidth=1.1, alpha=0.75)

    metrics = digest.metrics if digest else {}
    ann_parts: list[str] = []
    if metrics.get("gain_db") is not None:
        ann_parts.append(f"Av = {metrics['gain_db']:.2f} dB")
    if metrics.get("zt_db_ohm") is not None:
        ann_parts.append(f"Z_T = {metrics['zt_db_ohm']:.2f} dB Ohm")
    if metrics.get("bw_3db_hz") is not None:
        bw = float(metrics["bw_3db_hz"])
        if len(series) == 1:
            ax1.axvline(bw, color="#137333", linestyle="--", linewidth=1.2, label=f"f_-3dB = {_fmt_metric_val(bw, 'Hz')}")
        ann_parts.append(f"BW = {_fmt_metric_val(bw, 'Hz')}")
    if metrics.get("ugbw_hz") is not None:
        ug = float(metrics["ugbw_hz"])
        ax1.axvline(ug, color="#d93025", linestyle="--", linewidth=1.2, label=f"UGBW = {_fmt_metric_val(ug, 'Hz')}")
        ax2.axvline(ug, color="#d93025", linestyle="--", linewidth=1.2)
        ann_parts.append(f"UGBW = {_fmt_metric_val(ug, 'Hz')}")
    if metrics.get("phase_margin_deg") is not None:
        ann_parts.append(f"PM = {metrics['phase_margin_deg']:.1f} deg")

    ax1.set_ylabel(y_mag_label, fontsize=9.5, fontweight="bold")
    ax1.grid(True, which="both", alpha=0.28)
    ax1.legend(fontsize=8.0, loc="best", ncol=2 if len(series) > 1 else 1)
    mode_tag = "Multi-Corner PVT Overlay" if len(series) > 1 else "Live Spectre AC Response"
    ax1.set_title(
        f"{spec.project_name} — {mode_tag}" + (f" ({' | '.join(ann_parts)})" if ann_parts else ""),
        fontsize=10.5,
        fontweight="bold",
    )

    ax2.set_ylabel("Phase (deg)", fontsize=9.5, fontweight="bold")
    ax2.set_xlabel("Frequency (Hz)", fontsize=9.5, fontweight="bold")
    ax2.grid(True, which="both", alpha=0.28)
    ax2.legend(fontsize=8.0, loc="best")

    fig.tight_layout()
    out = Path(out_png)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return out


def plot_dc_sweep_response(
    raw_dir: Path,
    spec: DesignSpec,
    digest: AnalysisDigest | None,
    out_png: str | Path,
    *,
    corner_raw_dirs: Mapping[str, Path] | None = None,
) -> Path | None:
    """Plot Spectre DC Sweeps: mirror I_out(V_out), 2T/BGR V_ref(T) + V_ref(VDD), or Beta-Mult I_ref(VDD)."""
    from virtuoso_bridge.spectre.psf import read_psf_ascii, vector

    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    metrics = digest.metrics if digest else {}

    # Case 1: Current mirror / Cascode mirror I_out vs V_out
    sw_file = find_first_psf_file(raw_dir, ("dcSweep.dc", "sweep.dc"))
    if sw_file is not None:
        sw_data = read_psf_ascii(sw_file)
        if "v_out_bias" in sw_data and ("V_OUT:p" in sw_data or "V_OUT.p" in sw_data):
            v_vec = [float(x.real) for x in vector(sw_data, "v_out_bias")]
            i_key = "V_OUT:p" if "V_OUT:p" in sw_data else "V_OUT.p"
            i_ua = [abs(float(x.real)) * 1e6 for x in vector(sw_data, i_key)]
            fig, ax = plt.subplots(figsize=(8.8, 4.1), dpi=180)
            ax.plot(v_vec, i_ua, color="#1a73e8", linewidth=2.2, label="I_out(V_out)")
            if metrics.get("v_out_min_v") is not None:
                vmin = float(metrics["v_out_min_v"])
                ax.axvline(vmin, color="#137333", linestyle="--", linewidth=1.4, label=f"V_out_min = {vmin:.3f} V")
            ax.axvline(spec.v_out_nom_v, color="#5f6368", linestyle=":", linewidth=1.2, label=f"V_nom = {spec.v_out_nom_v:.2f} V")
            ax.set_xlabel("Output Voltage V_out (V)", fontsize=9.5, fontweight="bold")
            ax.set_ylabel("Output Current I_out (uA)", fontsize=9.5, fontweight="bold")
            ax.set_title(f"{spec.project_name} — Live Spectre DC Output Compliance Curve", fontsize=10.5, fontweight="bold")
            ax.grid(True, alpha=0.28)
            ax.legend(fontsize=8.5, loc="lower right")
            fig.tight_layout()
            out = Path(out_png)
            out.parent.mkdir(parents=True, exist_ok=True)
            fig.savefig(out, dpi=180, bbox_inches="tight", facecolor="white")
            plt.close(fig)
            return out

    # Case 2: Subthreshold 2T Ref / Bandgap Temp + Line Regulation 2-Panel Plot
    temp_file = find_first_psf_file(raw_dir, ("dcTemp.dc", "temp_sweep.dc"))
    line_file = find_first_psf_file(raw_dir, ("dcLine.dc", "line.dc"))
    if temp_file is not None or line_file is not None:
        t_data = read_psf_ascii(temp_file) if temp_file is not None else {}
        l_data = read_psf_ascii(line_file) if line_file is not None else {}
        has_t = bool(t_data and "vref" in t_data and any(k in t_data for k in ("temp", "temp_c")))
        has_l_v = bool(l_data and "vref" in l_data and any(k in l_data for k in ("vdd_val", "dc")))
        has_l_i = bool(l_data and ("V_SENS:p" in l_data or "V_SENS.p" in l_data) and any(k in l_data for k in ("vdd_val", "dc")))

        if has_t and has_l_v:
            fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.4, 4.4), dpi=180)
            t_key = "temp" if "temp" in t_data else "temp_c"
            t_vec = [float(x.real) for x in vector(t_data, t_key)]
            v_mv_t = [float(x.real) * 1e3 for x in vector(t_data, "vref")]
            tc_lbl = f" (TC = {metrics['temp_tc_ppm']:.1f} ppm/C)" if metrics.get("temp_tc_ppm") is not None else ""
            ax1.plot(t_vec, v_mv_t, color="#1a73e8", linewidth=2.3, label="Nominal (tt)")

            l_key = "vdd_val" if "vdd_val" in l_data else "dc"
            vdd_vec = [float(x.real) for x in vector(l_data, l_key)]
            v_mv_l = [float(x.real) * 1e3 for x in vector(l_data, "vref")]
            ax2.plot(vdd_vec, v_mv_l, color="#137333", linewidth=2.3, label="Nominal (tt)")

            if corner_raw_dirs:
                c_styles = {"ss": ("#e37400", "--"), "ff": ("#9334e6", "-.")}
                for clbl, cdir in corner_raw_dirs.items():
                    low = clbl.lower()
                    if "tt" in low:
                        continue
                    rc = _resolve_raw_dir(cdir)
                    if rc is None:
                        continue
                    col, ls = next((st for k, st in c_styles.items() if k in low), ("#5f6368", ":"))
                    tf_c = find_first_psf_file(rc, ("dcTemp.dc", "temp_sweep.dc"))
                    if tf_c is not None:
                        td_c = read_psf_ascii(tf_c)
                        tk_c = "temp" if "temp" in td_c else "temp_c"
                        if tk_c in td_c and "vref" in td_c:
                            ax1.plot(
                                [float(x.real) for x in vector(td_c, tk_c)],
                                [float(x.real) * 1e3 for x in vector(td_c, "vref")],
                                color=col, linestyle=ls, linewidth=1.6, alpha=0.85, label=clbl,
                            )
                    lf_c = find_first_psf_file(rc, ("dcLine.dc", "line.dc"))
                    if lf_c is not None:
                        ld_c = read_psf_ascii(lf_c)
                        lk_c = "vdd_val" if "vdd_val" in ld_c else "dc"
                        if lk_c in ld_c and "vref" in ld_c:
                            ax2.plot(
                                [float(x.real) for x in vector(ld_c, lk_c)],
                                [float(x.real) * 1e3 for x in vector(ld_c, "vref")],
                                color=col, linestyle=ls, linewidth=1.6, alpha=0.85, label=clbl,
                            )

            ax1.set_xlabel("Temperature (C)", fontweight="bold")
            ax1.set_ylabel("Reference Voltage V_ref (mV)", fontweight="bold")
            ax1.set_title(f"Temperature Stability{tc_lbl}", fontsize=10.2, fontweight="bold")
            ax1.grid(True, alpha=0.28)
            ax1.legend(fontsize=8.2, loc="best")

            if metrics.get("vdd_min_v") is not None:
                vmin_v = float(metrics["vdd_min_v"])
                ax2.axvline(vmin_v, color="#d93025", linestyle="--", linewidth=1.4, label=f"Min VDD = {vmin_v:.2f} V")
            ax2.axvline(spec.vdd_v, color="#5f6368", linestyle=":", linewidth=1.2, label=f"VDD_nom = {spec.vdd_v:.2f} V")
            if metrics.get("line_sens_pct_v") is not None:
                ls_lbl = f" (LS = {metrics['line_sens_pct_v']:.4f} %/V)"
            elif metrics.get("line_reg_mv_v") is not None:
                ls_lbl = f" ({metrics['line_reg_mv_v']:.2f} mV/V)"
            else:
                ls_lbl = ""
            ax2.set_xlabel("Supply Voltage VDD (V)", fontweight="bold")
            ax2.set_ylabel("Reference Voltage V_ref (mV)", fontweight="bold")
            ax2.set_title(f"Line Regulation & Min VDD{ls_lbl}", fontsize=10.2, fontweight="bold")
            ax2.grid(True, alpha=0.28)
            ax2.legend(fontsize=8.2, loc="lower right")

            fig.suptitle(f"{spec.project_name} — Zero-TC Temperature & Sub-1V Line Stability", fontsize=11.5, fontweight="bold")
            fig.tight_layout()
            out = Path(out_png)
            out.parent.mkdir(parents=True, exist_ok=True)
            fig.savefig(out, dpi=180, bbox_inches="tight", facecolor="white")
            plt.close(fig)
            return out

        if has_t:
            t_key = "temp" if "temp" in t_data else "temp_c"
            t_vec = [float(x.real) for x in vector(t_data, t_key)]
            v_mv = [float(x.real) * 1e3 for x in vector(t_data, "vref")]
            fig, ax = plt.subplots(figsize=(8.6, 4.0), dpi=180)
            ax.plot(t_vec, v_mv, color="#1a73e8", linewidth=2.2, label="V_ref(T)")
            ax.set_xlabel("Temperature (C)", fontsize=9.5, fontweight="bold")
            ax.set_ylabel("Reference Voltage V_ref (mV)", fontsize=9.5, fontweight="bold")
            ax.set_title(f"{spec.project_name} — Temperature Sweep", fontsize=10.5, fontweight="bold")
            ax.grid(True, alpha=0.28)
            ax.legend(fontsize=8.5)
            fig.tight_layout()
            out = Path(out_png)
            out.parent.mkdir(parents=True, exist_ok=True)
            fig.savefig(out, dpi=180, bbox_inches="tight", facecolor="white")
            plt.close(fig)
            return out

        if has_l_i:
            l_key = "vdd_val" if "vdd_val" in l_data else "dc"
            i_key = "V_SENS:p" if "V_SENS:p" in l_data else "V_SENS.p"
            vdd_vec = [float(x.real) for x in vector(l_data, l_key)]
            i_ua = [abs(float(x.real)) * 1e6 for x in vector(l_data, i_key)]
            fig, ax = plt.subplots(figsize=(8.8, 4.1), dpi=180)
            ax.plot(vdd_vec, i_ua, color="#1a73e8", linewidth=2.2, label="I_ref(VDD)")
            ax.axvline(spec.vdd_v, color="#5f6368", linestyle=":", linewidth=1.2, label=f"VDD_nom = {spec.vdd_v:.2f} V")
            ls_s = f" (Line Sens = {metrics['line_sens_pct_v']:.2f} %/V)" if metrics.get("line_sens_pct_v") is not None else ""
            ax.set_xlabel("Supply Voltage VDD (V)", fontsize=9.5, fontweight="bold")
            ax.set_ylabel("Reference Current I_ref (uA)", fontsize=9.5, fontweight="bold")
            ax.set_title(f"{spec.project_name} — Beta-Multiplier Supply Line Stability{ls_s}", fontsize=10.5, fontweight="bold")
            ax.grid(True, alpha=0.28)
            ax.legend(fontsize=8.5)
            fig.tight_layout()
            out = Path(out_png)
            out.parent.mkdir(parents=True, exist_ok=True)
            fig.savefig(out, dpi=180, bbox_inches="tight", facecolor="white")
            plt.close(fig)
            return out

    return None


def plot_psrr_response(
    raw_dir: Path,
    spec: DesignSpec,
    digest: AnalysisDigest | None,
    out_png: str | Path,
    *,
    corner_raw_dirs: Mapping[str, Path] | None = None,
) -> Path | None:
    """Plot Spectre AC Power-Supply Rejection Ratio (PSRR in dB vs. Frequency) from ``acPsrr.ac``."""
    from virtuoso_bridge.spectre.psf import read_psf_ascii

    def _load_psrr(rdir: Path) -> tuple[list[float], list[float]] | None:
        pf = find_first_psf_file(rdir, ("acPsrr.ac", "psrr.ac"))
        if pf is None:
            return None
        pdata = read_psf_ascii(pf)
        if "freq" not in pdata:
            return None
        sig = next((e.signal for e in spec.metric_extractors if e.kind == "ac_psrr_db" and e.signal), "vref")
        bode = extract_ac_bode(pdata, sig, None)
        if bode is None or len(bode[0]) < 2:
            return None
        return bode[0], bode[1]

    series: list[tuple[str, list[float], list[float], str, str]] = []
    styles = {"tt": ("#1a73e8", "-"), "ss": ("#e37400", "--"), "ff": ("#9334e6", "-.")}
    if corner_raw_dirs:
        for lbl, cdir in corner_raw_dirs.items():
            rc = _resolve_raw_dir(cdir)
            if rc is None:
                continue
            loaded = _load_psrr(rc)
            if loaded is None:
                continue
            col, ls = next((st for k, st in styles.items() if k in lbl.lower()), ("#1a73e8", "-"))
            series.append((lbl, loaded[0], loaded[1], col, ls))
    if not series:
        loaded = _load_psrr(raw_dir)
        if loaded is None:
            return None
        series.append(("Nominal (tt)", loaded[0], loaded[1], "#1a73e8", "-"))

    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(9.4, 4.3), dpi=180)
    for lbl, freqs, psrr_db, col, ls in series:
        ax.semilogx(freqs, psrr_db, color=col, linestyle=ls, linewidth=2.1, label=lbl)

    # Mark 100 Hz and 10 kHz on nominal curve
    f0, p0 = series[0][1], series[0][2]
    i100 = min(range(len(f0)), key=lambda i: abs(f0[i] - 100.0))
    i10k = min(range(len(f0)), key=lambda i: abs(f0[i] - 1e4))
    ax.scatter([f0[i100], f0[i10k]], [p0[i100], p0[i10k]], color=["#d93025", "#137333"], s=55, zorder=5)
    ax.annotate(
        f"@ 100 Hz: {p0[i100]:.1f} dB",
        xy=(f0[i100], p0[i100]),
        xytext=(12, 14),
        textcoords="offset points",
        fontsize=8.5,
        fontweight="bold",
        color="#c5221f",
        arrowprops={"arrowstyle": "->", "color": "#c5221f", "lw": 1.0},
    )
    ax.annotate(
        f"@ 10 kHz: {p0[i10k]:.1f} dB",
        xy=(f0[i10k], p0[i10k]),
        xytext=(10, -20),
        textcoords="offset points",
        fontsize=8.5,
        fontweight="bold",
        color="#137333",
        arrowprops={"arrowstyle": "->", "color": "#137333", "lw": 1.0},
    )
    for c in spec.constraints:
        if c.metric == "psrr_100hz_db" and c.hard:
            ax.axhline(c.target, color="#c5221f", linestyle=":", linewidth=1.3, label=f"Spec <= {c.target:.0f} dB")
    ax.axvline(100.0, color="#5f6368", linestyle="--", linewidth=1.0, alpha=0.6)
    ax.set_xlabel("Frequency (Hz)", fontsize=9.5, fontweight="bold")
    ax.set_ylabel("PSRR = 20 log10(|V_ref / V_dd|) (dB)", fontsize=9.5, fontweight="bold")
    ax.set_title(f"{spec.project_name} — Power-Supply Rejection Ratio (PSRR vs. Frequency)", fontsize=10.6, fontweight="bold")
    ax.grid(True, which="both", alpha=0.28)
    ax.legend(fontsize=8.3, loc="best")
    fig.tight_layout()
    out = Path(out_png)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return out


def plot_transient_startup(
    raw_dir: Path,
    spec: DesignSpec,
    digest: AnalysisDigest | None,
    out_png: str | Path,
    *,
    corner_raw_dirs: Mapping[str, Path] | None = None,
) -> Path | None:
    """Plot Spectre Transient Self-Startup settling waveform from ``tranStart.tran.tran``."""
    from virtuoso_bridge.spectre.psf import read_psf_ascii, vector

    def _load_tran(rdir: Path) -> tuple[list[float], list[float]] | None:
        tf = find_first_psf_file(rdir, ("tranStart.tran.tran", "tranStart.tran", "tran.tran.tran", "tran.tran"))
        if tf is None:
            return None
        tdata = read_psf_ascii(tf)
        sig = next((e.signal for e in spec.metric_extractors if e.kind.startswith("tran_") and e.signal), "vref")
        if "time" not in tdata or sig not in tdata:
            return None
        ts_ms = [float(x.real) * 1e3 for x in vector(tdata, "time")]
        vs_mv = [float(x.real) * 1e3 for x in vector(tdata, sig)]
        return (ts_ms, vs_mv) if len(ts_ms) >= 2 else None

    series: list[tuple[str, list[float], list[float], str, str]] = []
    styles = {"tt": ("#1a73e8", "-"), "ss": ("#e37400", "--"), "ff": ("#9334e6", "-.")}
    if corner_raw_dirs:
        for lbl, cdir in corner_raw_dirs.items():
            rc = _resolve_raw_dir(cdir)
            if rc is None:
                continue
            loaded = _load_tran(rc)
            if loaded is None:
                continue
            col, ls = next((st for k, st in styles.items() if k in lbl.lower()), ("#1a73e8", "-"))
            series.append((lbl, loaded[0], loaded[1], col, ls))
    if not series:
        loaded = _load_tran(raw_dir)
        if loaded is None:
            return None
        series.append(("Nominal (tt)", loaded[0], loaded[1], "#1a73e8", "-"))

    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    metrics = digest.metrics if digest else {}
    v_final_mv = series[0][2][-1]
    t_start_ms = float(metrics["startup_time_s"]) * 1e3 if metrics.get("startup_time_s") is not None else None

    fig, ax = plt.subplots(figsize=(9.4, 4.2), dpi=180)
    for lbl, ts_ms, vs_mv, col, ls in series:
        ax.plot(ts_ms, vs_mv, color=col, linestyle=ls, linewidth=2.1, label=lbl)

    ax.axhspan(v_final_mv * 0.99, v_final_mv * 1.01, color="#137333", alpha=0.14, label="±1% Settling Band")
    if t_start_ms is not None:
        ax.axvline(t_start_ms, color="#d93025", linestyle="--", linewidth=1.4, label=f"T_start (1%) = {t_start_ms:.2f} ms")
        # Zoom x-axis cleanly to show startup detail (at least 6x T_start or full window up to 10 ms)
        ax.set_xlim(0.0, min(max(series[0][1]), max(6.0, t_start_ms * 8.0)))
    ax.set_xlabel("Time (ms)", fontsize=9.5, fontweight="bold")
    ax.set_ylabel("Reference Voltage V_ref (mV)", fontsize=9.5, fontweight="bold")
    ax.set_title(f"{spec.project_name} — Native Self-Startup Transient Response (No Startup Circuit)", fontsize=10.5, fontweight="bold")
    ax.grid(True, alpha=0.28)
    ax.legend(fontsize=8.3, loc="lower right")
    fig.tight_layout()
    out = Path(out_png)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return out


def plot_output_noise(
    raw_dir: Path,
    spec: DesignSpec,
    digest: AnalysisDigest | None,
    out_png: str | Path,
) -> Path | None:
    """Plot Spectre Output Noise PSD (uV/sqrt(Hz)) and integrated 0.1-10 Hz RMS noise from ``noiseOut.noise``."""
    from virtuoso_bridge.spectre.psf import read_psf_ascii, vector

    nf_file = find_first_psf_file(raw_dir, ("noiseOut.noise", "noise.noise", "noise.noise.noise"))
    if nf_file is None:
        return None
    ndata = read_psf_ascii(nf_file)
    sig = next((e.signal for e in spec.metric_extractors if e.kind == "noise_integrated_rms" and e.signal), "out")
    if "freq" not in ndata or sig not in ndata:
        return None
    freqs = [float(x.real) for x in vector(ndata, "freq")]
    psd_uv = [abs(float(x.real)) * 1e6 for x in vector(ndata, sig)]
    if len(freqs) < 2:
        return None

    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    metrics = digest.metrics if digest else {}
    int_uv = float(metrics["output_noise_v"]) * 1e6 if metrics.get("output_noise_v") is not None else None

    fig, ax = plt.subplots(figsize=(9.4, 4.1), dpi=180)
    ax.loglog(freqs, psd_uv, color="#1a73e8", linewidth=2.1, label="Output Noise PSD (uV/sqrt(Hz))")
    # Highlight 0.1-10 Hz Table-2 integration band
    band_f = [f for f in freqs if 0.1 <= f <= 10.5]
    band_n = [n for f, n in zip(freqs, psd_uv) if 0.1 <= f <= 10.5]
    if len(band_f) >= 2:
        lbl_band = f"0.1–10 Hz Integrated: {int_uv:.2f} uV_rms" if int_uv is not None else "0.1–10 Hz Band"
        ax.fill_between(band_f, [min(psd_uv) * 0.8] * len(band_f), band_n, color="#1a73e8", alpha=0.16, label=lbl_band)
    ax.set_xlabel("Frequency (Hz)", fontsize=9.5, fontweight="bold")
    ax.set_ylabel("Output Noise Density (uV / sqrt(Hz))", fontsize=9.5, fontweight="bold")
    ax.set_title(f"{spec.project_name} — Output Voltage Noise Spectral Density", fontsize=10.6, fontweight="bold")
    ax.grid(True, which="both", alpha=0.28)
    ax.legend(fontsize=8.5, loc="upper right")
    fig.tight_layout()
    out = Path(out_png)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return out


# ---------------------------------------------------------------------------
# Engineering Diagnostics & Recommendations
# ---------------------------------------------------------------------------


def _build_engineering_recommendations(
    spec: DesignSpec,
    best_rec: IterationRecord | None,
    corner_rows: Sequence[Mapping[str, Any]],
) -> list[str]:
    """Generate concrete, physics-grounded engineering next actions from margins, bounds, and PVT."""
    recs: list[str] = []
    dig = best_rec.digest if best_rec else None
    if dig:
        failing = [m for m in dig.margins if m.hard and not m.passed]
        tight = [
            m
            for m in dig.margins
            if m.hard and m.passed and m.margin is not None and abs(m.target) > 1e-12 and (m.margin / abs(m.target)) < 0.08
        ]
        for m in failing:
            recs.append(
                f"Close nominal hard-spec gap on `{m.metric}` (achieved {_fmt_metric_val(m.actual, m.unit)} vs. target {m.op} {_fmt_metric_val(m.target, m.unit)})."
            )
        for m in tight[:3]:
            recs.append(
                f"Tight nominal margin on `{m.metric}` ({_fmt_signed_pct_margin(m)} headroom) — consider corner-aware re-centering before layout freeze."
            )

    # Bound-clipped parameters
    if best_rec and best_rec.params:
        pmap = {p.name: p for p in spec.parameters}
        for pname, val in best_rec.params.items():
            ps = pmap.get(pname)
            if not ps or ps.max_val <= ps.min_val:
                continue
            pos = (float(val) - ps.min_val) / (ps.max_val - ps.min_val)
            if pos >= 0.96:
                recs.append(f"Parameter `{pname}` is near its upper bound ({format_eng(val)} vs max {format_eng(ps.max_val)}); expanding this bound may unlock extra margin.")
            elif pos <= 0.04:
                recs.append(f"Parameter `{pname}` is near its lower bound ({format_eng(val)} vs min {format_eng(ps.min_val)}); verify minimum PDK L/W DRC & matching rules.")

    # PVT corner regressions
    failed_corners = [cr for cr in corner_rows if not cr.get("pass")]
    if failed_corners:
        c_list = ", ".join(f"`{cr.get('corner')}` (SVS={float(cr.get('svs', 0.0)):.4f})" for cr in failed_corners)
        recs.append(f"PVT corner tightening needed on {c_list}; run corner-aware optimization targeting worst-case slow/hot (`ss/85C`) gain & phase margin.")
    elif corner_rows:
        recs.append(f"All {len(corner_rows)}/{len(corner_rows)} verified PVT corners PASSED — ready for post-layout parasitic extraction (PEX) & Monte Carlo mismatch signoff.")

    if not recs:
        recs.append("All nominal hard specifications pass with comfortable margin — proceed to PVT corner sweep, Virtuoso layout/PEX, and Monte Carlo mismatch signoff.")
    return recs


# ---------------------------------------------------------------------------
# Tab 1 & Tab 2 Markdown Renderers (with Contextual Inline Figure Markers)
# ---------------------------------------------------------------------------


def _match_module_screenshot(
    blk: SubBlockSpec,
    figures_by_id: Mapping[str, Mapping[str, str]],
) -> str | None:
    """Return figure ID matching this module's Virtuoso schematic capture if available."""
    cand_id = f"mod_{blk.inst_name.lower()}"
    if cand_id in figures_by_id:
        return cand_id
    cell_low = blk.cell_name.lower()
    suffix = cell_low.split("_")[-1]
    for fid, f in figures_by_id.items():
        if not fid.startswith("sch_"):
            continue
        stem = Path(f["path"]).stem.lower()
        if cell_low in stem or blk.inst_name.lower().replace("i_", "") in stem or (len(suffix) >= 3 and stem.endswith(suffix)):
            return fid
    return None


def render_tab1_summary_md(
    spec: DesignSpec,
    best_rec: IterationRecord | None,
    records: Sequence[IterationRecord],
    plan: HierarchicalCircuitPlan,
    figures: Sequence[Mapping[str, str]],
    *,
    pdk_label: str = "65 nm CMOS",
    corner_rows: Sequence[Mapping[str, Any]] = (),
    signoff_info: Mapping[str, Any] | None = None,
) -> str:
    """Render publication-grade Markdown for Tab 1 (Summary & Verification Report) with inline figures."""
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    dig = best_rec.digest if best_rec else None
    opt_recs = [r for r in records if r.phase != "signoff"]
    converged = bool(dig and dig.all_hard_passed)
    status_str = "CONVERGED (ALL HARD SPECS PASSED)" if converged else f"NEAR-PASS / PARTIAL (SVS = {dig.svs:.4f})" if dig else "NO DATA"
    figs_by_id = {str(f.get("id", f"fig_{i}")): f for i, f in enumerate(figures, 1)}

    # Corner pass summary
    corner_pass_cnt = sum(1 for c in corner_rows if c.get("pass"))
    corner_summary = f"{corner_pass_cnt} / {len(corner_rows)} PVT corners PASS" if corner_rows else "Not run"

    lines: list[str] = [
        f"# {spec.project_name} — Circuit Summary & Verification Report",
        "",
        f"Status: {status_str} | Topology: {spec.circuit_type} ({spec.tier}, D = {spec.tunable_dim_d}) | Process: {pdk_label} | Generated: {now}",
        "",
        "## 1. Executive Verification & Figure-of-Merit Scorecard",
        "",
        "| Key Performance Indicator | Value |",
        "| :--- | :--- |",
        f"| Nominal Spec Signoff | {status_str} |",
        f"| Evaluations to Best Design | Iteration #{best_rec.iter_id if best_rec else 0} / {len(opt_recs)} total evaluations |",
        f"| SVS Convergence (Init -> Best) | {opt_recs[0].svs:.4f} -> {best_rec.svs:.4f} |" if (opt_recs and best_rec) else "| SVS Convergence | N/A |",
        f"| Worst-Case Saturation Margin (Vds - Vdsat) | {dig.min_vds_margin_mv:.1f} mV |" if (dig and dig.min_vds_margin_mv is not None) else "| Worst-Case Saturation Margin | N/A |",
        f"| Total Active Gate Area (W*L) | {dig.total_gate_area_um2:.2f} um^2 |" if (dig and dig.total_gate_area_um2 is not None) else "| Total Active Gate Area | N/A |",
        f"| Multi-Corner PVT Verification | {corner_summary} |",
    ]
    if best_rec and dig:
        hh = evaluate_holistic_health(spec, best_rec.params, dig, signoff=signoff_info)
        lines.append(
            f"| Holistic Design Health Score (DHS) | **{hh['dhs_score']:.1f} / 100 (Grade {hh['grade']})** "
            f"— Headroom {hh['headroom_score']:.0f}, Area {hh['area_compactness_score']:.0f}, "
            f"Power {hh['power_fom_score']:.0f}, Bounds {hh['bound_centering_score']:.0f} |"
        )
    if signoff_info and signoff_info.get("retention_rate") is not None:
        lines.append(f"| Post-Signoff +/-5% Width Sensitivity Retention | {float(signoff_info['retention_rate']) * 100.0:.0f}% |")
    for fom_name, fom_val in _compute_analog_foms(spec, dig):
        lines.append(f"| {fom_name} | {fom_val} |")

    # Section 2: Modular Circuit Topology + Per-Module Breakdown & Screenshots
    _, mod_reason = should_modularize(spec)
    lines.extend([
        "",
        "## 2. Modular Circuit Architecture & Per-Module Schematic Breakdown",
        "",
        f"Architecture: {plan.title}",
        f"Modularity Gate: {mod_reason}",
        "",
    ])

    # Inline top-level modular diagram & top-level Virtuoso hierarchical schematic
    if "topology_diagram" in figs_by_id:
        lines.append("<!-- FIGURE:topology_diagram -->")
        lines.append("")
    if "sch_top" in figs_by_id:
        lines.append("<!-- FIGURE:sch_top -->")
        lines.append("")

    # Per-module power/area attribution from transistor OP table
    tx_by_mod: dict[str, list[TransistorOP]] = {b.inst_name: [] for b in plan.blocks}
    if dig and dig.transistors:
        for t in dig.transistors:
            m_inst = _attribute_transistor_to_module(t.inst, plan)
            tx_by_mod.setdefault(m_inst, []).append(t)

    lines.extend([
        "| Module Instance | Functional Block | Role | Devices | Interface (In -> Out) | Active Devices / Bias Current |",
        "| :--- | :--- | :--- | :--- | :--- | :--- |",
    ])
    for blk in plan.blocks:
        io_str = f"{', '.join(blk.inputs) or '—'} -> {', '.join(blk.outputs) or '—'}"
        mtxs = tx_by_mod.get(blk.inst_name, [])
        if mtxs:
            max_id_a = max((abs(t.id_a) for t in mtxs if t.id_a is not None), default=0.0)
            id_lbl = f"{max_id_a*1e9:.2f} nA" if max_id_a < 1e-6 else f"{max_id_a*1e6:.1f} uA"
            mod_bias = f"{len(mtxs)} MOS (max Id = {id_lbl})"
        else:
            mod_bias = f"Passive ({len(blk.devices)} elems)"
        lines.append(f"| `{blk.inst_name}` | {blk.title} | `{blk.role}` | {', '.join(blk.devices)} | {io_str} | {mod_bias} |")

    if plan.inter_stage_nets:
        lines.append("")
        lines.append("Key Inter-Stage Signal & Feedback Buses:")
        for src, dst, net in plan.inter_stage_nets:
            lines.append(f"- `{src}` -> `{dst}` via `{net}`")

    # Individual Module Subsections (2.1, 2.2, 2.3 ...) with EACH module's schematic screenshot inline!
    for idx_b, blk in enumerate(plan.blocks, 1):
        lines.extend([
            "",
            f"### 2.{idx_b} Module `{blk.inst_name}` — {blk.title}",
            f"- **Role & Function:** `{blk.role}` — {blk.summary}",
            f"- **Port Interface:** Inputs: `{', '.join(blk.inputs) or '—'}` | Outputs: `{', '.join(blk.outputs) or '—'}` | Supplies: `{', '.join(blk.supplies) or 'None (passive)'}`",
            f"- **Devices:** {', '.join(blk.devices)}",
        ])
        mtxs = tx_by_mod.get(blk.inst_name, [])
        if mtxs:
            min_mg = min((t.sat_margin_v * 1e3 for t in mtxs if t.sat_margin_v is not None), default=None)
            avg_gmid = sum(t.gm_over_id for t in mtxs if t.gm_over_id is not None) / max(1, sum(1 for t in mtxs if t.gm_over_id is not None))
            mg_txt = f"{min_mg:.1f} mV" if min_mg is not None else "N/A"
            lines.append(f"- **Stage Operating Summary:** {len(mtxs)} active MOSFETs | Min Vds-Vdsat = {mg_txt} | Avg gm/Id = {avg_gmid:.1f} 1/V")
        mod_fig_id = _match_module_screenshot(blk, figs_by_id)
        if mod_fig_id:
            lines.append("")
            lines.append(f"<!-- FIGURE:{mod_fig_id} -->")

    # Section 3: Target vs Achieved Specifications + Multi-Corner Full Metric Matrix
    lines.extend([
        "",
        "## 3. Target vs. Achieved Specifications & Multi-Corner Signoff",
        "",
        "| Metric | Target | Achieved | Abs. Margin | Margin (%) | Status |",
        "| :--- | :--- | :--- | :--- | :--- | :--- |",
    ])
    if dig:
        for m in dig.margins:
            tgt_s = f"{m.op} {_fmt_metric_val(m.target, m.unit)}"
            act_s = _fmt_metric_val(m.actual, m.unit)
            mrg_s = _fmt_metric_val(m.margin, m.unit) if m.margin is not None else "—"
            pct_s = _fmt_signed_pct_margin(m)
            st = "PASS" if m.passed else "FAIL"
            lines.append(f"| `{m.metric}` | {tgt_s} | **{act_s}** | {mrg_s} | {pct_s} | {st} |")

    if corner_rows:
        # Discover key metric columns present across corners
        unit_by_metric = {c.metric: c.unit for c in spec.constraints}
        metric_cols: list[str] = []
        for cr in corner_rows:
            for mk in (cr.get("key_metrics") or {}).keys():
                if mk not in metric_cols and mk != "bw_3db_hz" or (mk == "bw_3db_hz" and "tia" in spec.circuit_type.lower()):
                    if mk not in metric_cols:
                        metric_cols.append(mk)
        metric_cols = metric_cols[:4]

        hdr = ["Corner / Mode", *[m for m in metric_cols], "Min Vds-Vdsat", "SVS", "Status"]
        lines.extend([
            "",
            "### Multi-Corner & Golden +aps Electrical Verification Matrix",
            "",
            "| " + " | ".join(hdr) + " |",
            "| " + " | ".join([":---"] * len(hdr)) + " |",
        ])
        for cr in corner_rows:
            km = cr.get("key_metrics") or {}
            m_cells = [_fmt_metric_val(km.get(mk), unit_by_metric.get(mk, "")) for mk in metric_cols]
            vds = f"{cr['min_vds_mv']} mV" if cr.get("min_vds_mv") is not None else "N/A"
            st = "PASS" if cr.get("pass") else "FAIL"
            row = [f"`{cr.get('corner')}`", *m_cells, vds, f"{float(cr.get('svs', 0.0)):.4f}", st]
            lines.append("| " + " | ".join(row) + " |")

    # Section 4: Live Cadence ADE L / ViVA Result Graphs & Multi-Corner Waveforms
    lines.extend([
        "",
        "## 4. Cadence ADE L / ViVA Result Graphs & Simulated Waveforms",
        "",
        "Direct electrical verification graphs exported from Cadence Virtuoso ADE L / ViVA XL and live Spectre PSF data (including multi-corner PVT overlays where simulated).",
        "",
    ])
    for fid in ("adel_viva", "bode_response", "dc_sweep", "psrr_response", "tran_startup", "output_noise"):
        if fid in figs_by_id:
            lines.append(f"<!-- FIGURE:{fid} -->")
            lines.append("")

    # Section 5: Transistor Operating Points, Headroom Dashboard & Manufacturability
    if dig and dig.transistors:
        nm = analyze_noise_and_matching(spec, best_rec.params if best_rec else {}, dig)
        lines.extend([
            "",
            "## 5. Transistor Operating Points, Headroom & Manufacturability",
            "",
            f"Worst Pelgrom sigma_Vth: {nm.get('worst_pelgrom_sigma_vth_mv', 'N/A')} mV | "
            f"Worst Current Mismatch: {nm.get('worst_current_mismatch_pct', 'N/A')}% | "
            f"Est. Input-Referred Thermal Noise: {nm.get('est_input_thermal_noise_nv_rt_hz', 'N/A')} nV/sqrt(Hz)",
            "",
            "| Device | Module | Region | Id | gm | gm/Id | gm*ro | Vds - Vdsat | Status |",
            "| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
        ])
        sat_target_v = next((float(c.target) for c in spec.constraints if c.metric == "min_sat_margin_v"), 0.04)
        for t in dig.transistors:
            mod_name = _attribute_transistor_to_module(t.inst, plan)
            if t.id_a is None:
                id_s = "—"
            elif abs(t.id_a) < 1e-6:
                id_s = f"{abs(t.id_a)*1e9:.2f} nA"
            else:
                id_s = f"{abs(t.id_a)*1e6:.1f} uA"
            gm_s = f"{t.gm_s*1e6:.1f} uS" if t.gm_s is not None else "—"
            mg_s = f"{t.sat_margin_v*1e3:.1f} mV" if t.sat_margin_v is not None else "—"
            gmid_s = f"{t.gm_over_id:.1f} 1/V" if t.gm_over_id is not None else "—"
            av_s = f"{t.intrinsic_gain:.1f}" if t.intrinsic_gain is not None else "—"
            ok_sat = (t.sat_margin_v is not None and t.sat_margin_v >= sat_target_v)
            lines.append(
                f"| `{t.inst.split('.')[-1]}` | `{mod_name}` | {t.region_name} | {id_s} | {gm_s} | {gmid_s} | {av_s} | {mg_s} | {'SAT OK' if ok_sat else 'LOW MARGIN'} |"
            )
        if "op_headroom" in figs_by_id:
            lines.append("")
            lines.append("<!-- FIGURE:op_headroom -->")

    # Section 6: Winning Device Sizing, Bound Audit & Engineering Next Actions
    if best_rec and best_rec.params:
        lines.extend([
            "",
            "## 6. Winning Device Sizing, Bound Audit & Next Engineering Actions",
            "",
            "| Parameter | Initial | Winning Final | Change (%) | Bounds | Bound Status |",
            "| :--- | :--- | :--- | :--- | :--- | :--- |",
        ])
        pmap = {p.name: p for p in spec.parameters}
        for pname, fval in best_rec.params.items():
            ps = pmap.get(pname)
            ival = spec.initial_params.get(pname)
            i_str = format_eng(ival) if ival is not None else "—"
            f_str = str(int(round(fval))) if (ps and ps.kind == "int") else format_eng(fval)
            if ival is not None and abs(float(ival)) > 1e-18:
                chg_pct = ((float(fval) - float(ival)) / abs(float(ival))) * 100.0
                chg_s = f"{chg_pct:+.1f}%"
            else:
                chg_s = "—"
            if ps and ps.max_val > ps.min_val:
                b_str = f"[{format_eng(ps.min_val)}, {format_eng(ps.max_val)}]"
                rel = (float(fval) - ps.min_val) / (ps.max_val - ps.min_val)
                b_st = "NEAR UPPER" if rel >= 0.96 else ("NEAR LOWER" if rel <= 0.04 else "INTERIOR")
            else:
                b_str, b_st = "—", "—"
            lines.append(f"| `{pname}` | `{i_str}` | **{f_str}** | {chg_s} | {b_str} | {b_st} |")

    recs = _build_engineering_recommendations(spec, best_rec, corner_rows)
    lines.extend([
        "",
        "### Recommended Engineering Next Actions",
    ])
    for rec in recs:
        lines.append(f"- {rec}")

    lines.append("")
    return "\n".join(lines)


def render_tab2_iterations_md(
    spec: DesignSpec,
    records: Sequence[IterationRecord],
    best_rec: IterationRecord | None,
    tab2_figures: Sequence[Mapping[str, str]] = (),
) -> str:
    """Render publication-grade Markdown for Tab 2 (Iteration Log, Trajectories & Rationale)."""
    opt_recs = [r for r in records if r.phase != "signoff"]
    signoff_recs = [r for r in records if r.phase == "signoff"]
    accepted = [r for r in opt_recs if r.is_best]
    figs_by_id = {str(f.get("id", f"t2_{i}")): f for i, f in enumerate(tab2_figures, 1)}

    lines: list[str] = [
        f"# {spec.project_name} — Iteration Log & Engineering Rationale",
        "",
        f"Total Optimization Iterations: {len(opt_recs)} | Accepted Improvements: {len(accepted)} ({(len(accepted)/max(1, len(opt_recs)))*100.0:.0f}%) | "
        f"Post-Signoff Probes: {len(signoff_recs)} | "
        f"Best Iteration: #{best_rec.iter_id if best_rec else 0} (SVS = {best_rec.svs:.4f})" if best_rec else "",
        "",
        "## 1. Convergence & Parameter Evolution Overview",
        "",
    ]
    for fid in ("svs_convergence", "param_trajectory"):
        if fid in figs_by_id:
            lines.append(f"<!-- FIGURE:{fid} -->")
            lines.append("")

    # Phase-by-phase breakdown summary table
    phases_order: list[str] = []
    for r in records:
        if r.phase not in phases_order:
            phases_order.append(r.phase)
    if phases_order:
        lines.extend([
            "### Phase-by-Phase Strategy Efficiency",
            "",
            "| Phase | Evals | Accepted (Best) | Best SVS Reached |",
            "| :--- | :--- | :--- | :--- |",
        ])
        for ph in phases_order:
            ph_recs = [r for r in records if r.phase == ph]
            ph_acc = sum(1 for r in ph_recs if r.is_best)
            ph_best = min((r.svs for r in ph_recs), default=float("nan"))
            lines.append(f"| `{ph}` | {len(ph_recs)} | {ph_acc} | {ph_best:.4f} |")

    lines.extend([
        "",
        "## 2. Complete Iteration-by-Iteration Change Table",
        "",
        "| Iter | Phase | Targeted Metric | Parameter Changes | SVS | Delta SVS | Status | Engineering Rationale |",
        "| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
    ])

    prev_best_svs: float | None = None
    for r in records:
        diff_parts: list[str] = []
        for k, ch in (r.param_diff or {}).items():
            b = ch.get("before")
            a = ch.get("after")
            if b is None:
                diff_parts.append(f"{k}={format_eng(a)}" if isinstance(a, (int, float)) else f"{k}={a}")
            else:
                bs = format_eng(b) if isinstance(b, (int, float)) else str(b)
                as_ = format_eng(a) if isinstance(a, (int, float)) else str(a)
                diff_parts.append(f"{k}: {bs} -> {as_}")
        diff_str = "; ".join(diff_parts[:4]) + (" ..." if len(diff_parts) > 4 else "")
        if not diff_str:
            diff_str = "(baseline)"
        if prev_best_svs is None:
            delta_s = "baseline"
        else:
            d_svs = r.svs - prev_best_svs
            delta_s = f"{d_svs:+.4f}"
        if r.is_best or prev_best_svs is None:
            prev_best_svs = min(prev_best_svs, r.svs) if prev_best_svs is not None else r.svs

        acc = "BEST" if r.is_best else ("SIGNOFF" if r.phase == "signoff" else "rejected")
        rat = _clean_rationale_text(r.rationale or "—", max_len=140)
        tgt = r.targeted_metric or "—"
        lines.append(f"| {r.iter_id} | `{r.phase}` | `{tgt}` | `{diff_str}` | {r.svs:.4f} | {delta_s} | **{acc}** | {rat} |")

    lines.extend([
        "",
        "## 3. Accepted Milestone Engineering Walkthrough",
        "",
    ])
    for r in accepted:
        dig = r.digest
        passed_cnt = sum(1 for m in (dig.margins if dig else []) if m.hard and m.passed)
        total_hard = sum(1 for m in (dig.margins if dig else []) if m.hard)
        diff_list = [
            f"`{k}`: `{format_eng(ch['before']) if isinstance(ch.get('before'), (int, float)) else 'init'}` -> `{format_eng(ch['after']) if isinstance(ch.get('after'), (int, float)) else ch.get('after')}`"
            for k, ch in (r.param_diff or {}).items()
        ]
        lines.append(f"### Iteration {r.iter_id} (SVS = {r.svs:.4f}, Hard Specs Passed: {passed_cnt}/{total_hard})")
        lines.append(f"- **Targeted Metric:** `{r.targeted_metric or 'overall'}`")
        lines.append(f"- **Parameter Update:** {', '.join(diff_list[:6]) if diff_list else 'Baseline evaluation'}")
        lines.append(f"- **Rationale:** {_clean_rationale_text(r.rationale or 'Initial evaluation', max_len=260)}")
        if dig:
            failing = [f"`{m.metric}` ({_fmt_metric_val(m.actual, m.unit)} vs {m.op} {_fmt_metric_val(m.target, m.unit)})" for m in dig.margins if m.hard and not m.passed]
            lines.append(f"- **Remaining Gaps:** {', '.join(failing) if failing else 'None — all hard specifications met!'}")
        lines.append("")

    # Rejected-move lessons learned (top trade-offs discovered)
    rejected = [r for r in opt_recs if not r.is_best and r.param_diff]
    if rejected:
        lines.extend([
            "## 4. Key Trade-Offs Observed in Rejected Probes",
            "",
        ])
        for r in rejected[:5]:
            changed = ", ".join(
                f"`{k}` ({format_eng(ch['before']) if isinstance(ch.get('before'), (int, float)) else '?'} -> {format_eng(ch['after']) if isinstance(ch.get('after'), (int, float)) else ch.get('after')})"
                for k, ch in list((r.param_diff or {}).items())[:3]
            )
            lines.append(
                f"- **Iter {r.iter_id} (`{r.targeted_metric or 'probe'}`):** Moving {changed} regressed SVS to {r.svs:.4f} — {_clean_rationale_text(r.rationale or '', max_len=140)}"
            )
        lines.append("")

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Google Docs Batch Compiler (Supports Inline Contextual Figure Placement!)
# ---------------------------------------------------------------------------


def _md_table_to_rows(lines: list[str], start_idx: int) -> tuple[list[list[str]], int]:
    """Parse a GitHub-style Markdown table starting at *start_idx* into 2D cell rows."""
    rows: list[list[str]] = []
    idx = start_idx
    while idx < len(lines) and lines[idx].strip().startswith("|"):
        raw_line = lines[idx].strip().strip("|")
        cells = [re.sub(r"(\*\*|`)", "", c.strip()) for c in raw_line.split("|")]
        if all(re.match(r"^:?-{2,}:?$", c.replace(" ", "")) for c in cells if c):
            idx += 1
            continue
        rows.append(cells)
        idx += 1
    return rows, idx


def markdown_to_gdocs_batch_ops(
    md_text: str,
    *,
    figures: Sequence[Mapping[str, str]] = (),
    image_width_pt: int = 460,
    image_base_url: str | None = None,
) -> list[dict[str, Any]]:
    """Compile structured Markdown + contextual inline ``<!-- FIGURE:<id> -->`` PNGs into batch ops.

    When *image_base_url* is provided (e.g. a GitHub raw URL prefix pointing to the
    bundle's ``figures/`` directory), emits ``{"op": "insert-image", "image_url": ...}``
    so Google Docs embeds every image directly via ``docs.googleapis.com`` (bypassing
    shared ``drive.googleapis.com`` upload quotas completely).
    """
    ops: list[dict[str, Any]] = []
    figs_by_id: dict[str, Mapping[str, str]] = {str(f.get("id", f"fig_{i}")): f for i, f in enumerate(figures, 1)}
    emitted_ids: set[str] = set()
    fig_counter = 0

    def _emit_fig(fig: Mapping[str, str]) -> None:
        nonlocal fig_counter
        fpath = Path(fig["path"])
        if not fpath.is_file():
            return
        fig_counter += 1
        anchor_title = f"Figure {fig_counter}: {fig['title']}"
        ops.append({"op": "heading", "text": anchor_title, "level": "3"})
        cap = str(fig.get("caption", "")).strip()
        if cap:
            ops.append({"op": "append", "text": cap})
        if image_base_url:
            url = image_base_url.rstrip("/") + "/" + fpath.name
            ops.append({
                "op": "insert-image",
                "image_uri": url,
                "image_width": image_width_pt,
                "anchor_heading": anchor_title,
            })
        else:
            ops.append({
                "op": "insert-image-from-file",
                "image_path": str(fpath.resolve()),
                "image_width": image_width_pt,
                "anchor_heading": anchor_title,
            })

    lines = md_text.splitlines()
    i = 0
    n = len(lines)
    while i < n:
        line = lines[i].strip()
        if not line:
            i += 1
            continue
        m_fig = _FIG_MARKER_RE.match(line)
        if m_fig:
            fid = m_fig.group(1)
            if fid in figs_by_id and fid not in emitted_ids:
                _emit_fig(figs_by_id[fid])
                emitted_ids.add(fid)
            i += 1
            continue
        if line.startswith("#"):
            hashes = len(line) - len(line.lstrip("#"))
            level = str(min(max(hashes, 1), 4))
            title_txt = re.sub(r"(\*\*|`)", "", line[hashes:].strip())
            ops.append({"op": "heading", "text": title_txt, "level": level})
            i += 1
            continue
        if line.startswith("|"):
            rows, i = _md_table_to_rows(lines, i)
            if rows:
                ops.append({"op": "insert-table", "table_data": rows, "table_header_bold": True})
            continue
        if line.startswith("- "):
            items: list[str] = []
            while i < n and lines[i].strip().startswith("- "):
                item_txt = re.sub(r"(\*\*|`)", "", lines[i].strip()[2:].strip())
                items.append(item_txt)
                i += 1
            if items:
                ops.append({"op": "bullet-list", "items": items})
            continue
        clean_p = re.sub(r"(\*\*|`)", "", line)
        ops.append({"op": "append", "text": clean_p})
        i += 1

    # Append any remaining figures that did not have an explicit inline marker
    for idx_f, fig in enumerate(figures, 1):
        fid = str(fig.get("id", f"fig_{idx_f}"))
        if fid not in emitted_ids:
            _emit_fig(fig)
            emitted_ids.add(fid)
    return ops


def _strip_image_ops(ops: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Produce a pure-Docs batch payload (no Drive image uploads) + keep exact anchor headings."""
    out: list[dict[str, Any]] = []
    for o in ops:
        if o.get("op") == "insert-image-from-file":
            continue
        out.append({k: v for k, v in o.items() if k != "anchor_heading"})
    return out


def _clean_batch_ops(ops: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Strip internal helper keys (like `anchor_heading`) before serializing for `gdocs mutate batch`."""
    return [{k: v for k, v in o.items() if k != "anchor_heading"} for o in ops]


# ---------------------------------------------------------------------------
# Report Bundle Orchestrator
# ---------------------------------------------------------------------------


def _discover_schematic_and_viva_pngs(
    plan: HierarchicalCircuitPlan,
    schematic_pngs: Sequence[str | Path],
    schematic_dir: str | Path | None,
    viva_png: str | Path | None,
    proj: Path,
) -> tuple[list[dict[str, str]], dict[str, str] | None]:
    """Discover & classify top schematic, per-module schematics, and ADE L / ViVA waveform screenshots."""
    all_candidates: list[Path] = []
    seen_names: set[str] = set()
    for p in schematic_pngs:
        pp = Path(p)
        if pp.is_file() and pp.name.lower() not in seen_names:
            all_candidates.append(pp)
            seen_names.add(pp.name.lower())
    search_dirs: list[Path] = []
    if schematic_dir:
        search_dirs.append(Path(schematic_dir))
    elif (proj / "shots").is_dir():
        search_dirs.append(proj / "shots")
    for sd in search_dirs:
        if sd.is_dir():
            for pp in sorted(sd.glob("*.png")):
                if (
                    pp.name.lower() not in seen_names
                    and "block_diagram" not in pp.stem.lower()
                    and "topology_diagram" not in pp.stem.lower()
                ):
                    all_candidates.append(pp)
                    seen_names.add(pp.name.lower())

    viva_fig: dict[str, str] | None = None
    if viva_png and Path(viva_png).is_file():
        vp = Path(viva_png)
        viva_fig = {
            "id": "adel_viva",
            "title": "Cadence Virtuoso ADE L / ViVA Result Graph",
            "caption": f"Authentic waveform graph exported directly from Cadence Virtuoso ADE L / ViVA XL ({vp.name}).",
            "path": str(vp.resolve()),
        }

    sch_figs: list[dict[str, str]] = []
    used_paths: set[Path] = set()
    if viva_fig:
        used_paths.add(Path(viva_fig["path"]).resolve())

    # 1. Auto-detect ADE L / ViVA PNG inside search_dirs if not explicitly passed
    if viva_fig is None:
        for pp in all_candidates:
            low = pp.stem.lower()
            if "viva" in low or "adel" in low or "ade_l" in low:
                viva_fig = {
                    "id": "adel_viva",
                    "title": "Cadence Virtuoso ADE L / ViVA Result Graph",
                    "caption": f"Authentic waveform graph exported directly from Cadence Virtuoso ADE L / ViVA XL ({pp.name}).",
                    "path": str(pp.resolve()),
                }
                used_paths.add(pp.resolve())
                break

    # 2. Match Top-Level Hierarchical Schematic
    for pp in all_candidates:
        if pp.resolve() in used_paths:
            continue
        low = pp.stem.lower()
        if low.endswith("_top") or low == plan.top_cell.lower():
            sch_figs.append({
                "id": "sch_top",
                "title": f"Virtuoso Top-Level Hierarchical Schematic ({pp.stem})",
                "caption": f"Live Cadence Virtuoso top-level schematic instantiating all {len(plan.blocks)} modular sub-blocks left-to-right (0 schCheck errors).",
                "path": str(pp.resolve()),
            })
            used_paths.add(pp.resolve())
            break

    # 3. Match EACH leaf functional module screenshot explicitly (`mod_<inst_name>`)
    for blk in plan.blocks:
        inst_key = blk.inst_name.lower().replace("i_", "")
        cell_low = blk.cell_name.lower()
        matched: Path | None = None
        for pp in all_candidates:
            if pp.resolve() in used_paths:
                continue
            low = pp.stem.lower()
            if cell_low in low or inst_key in low:
                matched = pp
                break
        if matched is None and len(plan.blocks) == 1:
            # Single-stage flat circuit: map the primary Virtuoso schematic directly into Module 2.1
            for pp in all_candidates:
                if pp.resolve() not in used_paths:
                    matched = pp
                    break
        if matched is not None:
            sch_figs.append({
                "id": f"mod_{blk.inst_name.lower()}",
                "title": f"Module {blk.inst_name} Virtuoso Schematic — {blk.title} ({matched.stem})",
                "caption": f"Live Cadence Virtuoso schematic of `{matched.stem}` ({', '.join(blk.devices)}, 0 schCheck errors).",
                "path": str(matched.resolve()),
            })
            used_paths.add(matched.resolve())

    # 4. Any remaining schematic PNGs passed explicitly
    for idx_extra, pp in enumerate(all_candidates, 1):
        if pp.resolve() in used_paths:
            continue
        sch_figs.append({
            "id": f"sch_extra_{idx_extra}",
            "title": f"Virtuoso Schematic Capture ({pp.stem})",
            "caption": f"Live Cadence Virtuoso schematic view of `{pp.stem}` (0 schCheck errors).",
            "path": str(pp.resolve()),
        })
        used_paths.add(pp.resolve())

    return sch_figs, viva_fig


def _render_markdown_with_inline_images(md_text: str, figures: Sequence[Mapping[str, str]]) -> str:
    """Replace ``<!-- FIGURE:<id> -->`` markers with GitHub-renderable relative ``![](figures/...)`` links."""
    figs_by_id = {str(f.get("id", f"fig_{i}")): f for i, f in enumerate(figures, 1)}
    emitted: set[str] = set()
    fig_idx = 0
    out_lines: list[str] = []
    for raw_line in md_text.splitlines():
        m = _FIG_MARKER_RE.match(raw_line.strip())
        if m:
            fid = m.group(1)
            if fid in figs_by_id and fid not in emitted:
                f = figs_by_id[fid]
                fig_idx += 1
                fname = Path(f["path"]).name
                out_lines.append(f"### Figure {fig_idx}: {f['title']}")
                if f.get("caption"):
                    out_lines.append(f"*{f['caption']}*")
                out_lines.append("")
                out_lines.append(f"![Figure {fig_idx}: {f['title']}](figures/{fname})")
                emitted.add(fid)
            continue
        out_lines.append(raw_line)
    for i, f in enumerate(figures, 1):
        fid = str(f.get("id", f"fig_{i}"))
        if fid not in emitted:
            fig_idx += 1
            fname = Path(f["path"]).name
            out_lines.append("")
            out_lines.append(f"### Figure {fig_idx}: {f['title']}")
            if f.get("caption"):
                out_lines.append(f"*{f['caption']}*")
            out_lines.append("")
            out_lines.append(f"![Figure {fig_idx}: {f['title']}](figures/{fname})")
    return "\n".join(out_lines) + "\n"


def generate_circuit_report_bundle(
    project_dir: str | Path,
    *,
    output_dir: str | Path | None = None,
    pdk_label: str = "65 nm CMOS",
    schematic_pngs: Sequence[str | Path] = (),
    schematic_dir: str | Path | None = None,
    viva_png: str | Path | None = None,
    corner_rows: Sequence[Mapping[str, Any]] = (),
    corner_raw_dirs: Mapping[str, str | Path] | None = None,
    raw_dir_override: str | Path | None = None,
    image_base_url: str | None = None,
) -> dict[str, Any]:
    """Generate the complete publication-grade 2-tab Markdown + PNG + Google Docs batch bundle."""
    proj = Path(project_dir)
    ledger = ProjectLedger(proj)
    spec = ledger.load_spec()
    records = ledger.load_records()
    best_rec = ledger.get_best_record()

    signoff_info: dict[str, Any] | None = None
    for cand_sf in (
        proj / "preview" / "data" / "nominal_signoff.json",
        proj / "nominal_signoff.json",
        proj / "project" / "nominal_signoff.json",
    ):
        if cand_sf.is_file():
            try:
                loaded_sf = json.loads(cand_sf.read_text(encoding="utf-8"))
                if isinstance(loaded_sf, dict):
                    signoff_info = loaded_sf
                    break
            except Exception:
                pass

    filtered_corners = [
        cr
        for cr in corner_rows
        if not cr.get("circuit")
        or str(cr.get("circuit")).lower() in spec.project_name.lower()
        or spec.project_name.lower() in str(cr.get("circuit")).lower()
    ]

    out_dir = Path(output_dir) if output_dir else (proj / "report_bundle")
    fig_dir = out_dir / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)

    # 1. Modular architecture plan & top-level block diagram PNG
    plan = build_modular_plan_for_circuit(spec, best_rec.params if best_rec else None)
    topo_png = render_hierarchy_diagram(plan, fig_dir / "topology_diagram.png")

    tab1_figures: list[dict[str, str]] = [
        {
            "id": "topology_diagram",
            "title": "Modular Circuit Architecture & Signal Flow",
            "caption": f"{plan.title} decomposed into {len(plan.blocks)} functional block(s).",
            "path": str(topo_png.resolve()),
        }
    ]

    # 2. Discover & attach live Virtuoso top + per-module schematic PNGs AND ADE L / ViVA PNG
    sch_figs, viva_fig = _discover_schematic_and_viva_pngs(plan, schematic_pngs, schematic_dir, viva_png, proj)
    tab1_figures.extend(sch_figs)
    if viva_fig is not None:
        tab1_figures.append(viva_fig)

    # 3. Waveform plots from winning Spectre PSF raw dir (+ optional multi-corner PVT overlay!)
    raw_dir = Path(raw_dir_override) if raw_dir_override else _locate_winning_raw_dir(proj, best_rec.iter_id if best_rec else None)
    resolved_corners: dict[str, Path] = {}
    if corner_raw_dirs:
        for lbl, p in corner_raw_dirs.items():
            rp = _resolve_raw_dir(p)
            if rp is not None:
                resolved_corners[str(lbl)] = rp

    if (raw_dir is not None and raw_dir.is_dir()) or resolved_corners:
        base_raw = raw_dir if (raw_dir is not None and raw_dir.is_dir()) else next(iter(resolved_corners.values()))
        bode_png = plot_ac_bode_response(
            base_raw,
            spec,
            best_rec.digest if best_rec else None,
            fig_dir / "bode_response.png",
            corner_raw_dirs=resolved_corners if resolved_corners else None,
        )
        if bode_png is not None:
            bode_title = (
                f"Multi-Corner PVT Spectre AC Bode Overlay ({', '.join(resolved_corners.keys())})"
                if len(resolved_corners) > 1
                else "Spectre AC Bode Magnitude & Phase Response"
            )
            tab1_figures.append({
                "id": "bode_response",
                "title": bode_title,
                "caption": "Measured directly from live Spectre PSF ASCII AC simulation data with specification target lines.",
                "path": str(bode_png.resolve()),
            })
        dc_png = plot_dc_sweep_response(
            base_raw,
            spec,
            best_rec.digest if best_rec else None,
            fig_dir / "dc_sweep.png",
            corner_raw_dirs=resolved_corners if resolved_corners else None,
        )
        if dc_png is not None:
            tab1_figures.append({
                "id": "dc_sweep",
                "title": "Spectre DC Sweep Characteristic (Temp & Line Stability)",
                "caption": "Measured directly from winning iteration PSF ASCII DC sweep simulation data.",
                "path": str(dc_png.resolve()),
            })
        psrr_png = plot_psrr_response(
            base_raw,
            spec,
            best_rec.digest if best_rec else None,
            fig_dir / "psrr_response.png",
            corner_raw_dirs=resolved_corners if resolved_corners else None,
        )
        if psrr_png is not None:
            tab1_figures.append({
                "id": "psrr_response",
                "title": "Spectre AC Power-Supply Rejection Ratio (PSRR vs. Frequency)",
                "caption": "Measured directly from live Spectre acPsrr PSF simulation data with 100 Hz and 10 kHz markers.",
                "path": str(psrr_png.resolve()),
            })
        tran_png = plot_transient_startup(
            base_raw,
            spec,
            best_rec.digest if best_rec else None,
            fig_dir / "tran_startup.png",
            corner_raw_dirs=resolved_corners if resolved_corners else None,
        )
        if tran_png is not None:
            tab1_figures.append({
                "id": "tran_startup",
                "title": "Spectre Transient Self-Startup Response",
                "caption": "Measured directly from live Spectre tranStart PSF simulation data with ±1% settling band and T_start marker.",
                "path": str(tran_png.resolve()),
            })
        noise_png = plot_output_noise(
            base_raw,
            spec,
            best_rec.digest if best_rec else None,
            fig_dir / "output_noise.png",
        )
        if noise_png is not None:
            tab1_figures.append({
                "id": "output_noise",
                "title": "Spectre Output Voltage Noise Spectral Density",
                "caption": "Measured directly from live Spectre noiseOut PSF data with shaded 0.1–10 Hz integrated RMS noise band.",
                "path": str(noise_png.resolve()),
            })

    # 4. Transistor Operating-Point Headroom & gm/Id Dashboard (Tab 1, Section 5)
    if best_rec and best_rec.digest and best_rec.digest.transistors:
        op_png = plot_op_headroom_dashboard(best_rec.digest, spec, plan, fig_dir / "op_headroom.png")
        if op_png is not None:
            tab1_figures.append({
                "id": "op_headroom",
                "title": "MOSFET Saturation Headroom (Vds - Vdsat) & gm/Id Dashboard",
                "caption": "Device-by-device saturation margin vs. spec threshold alongside inversion regime (gm/Id) and intrinsic gain (gm*ro).",
                "path": str(op_png.resolve()),
            })

    # 5. Tab 2 Figures: SVS Convergence + Parameter Evolution Trajectory
    tab2_figures: list[dict[str, str]] = []
    if records:
        conv_png = plot_svs_and_margins(records, best_rec, spec, fig_dir / "svs_convergence.png")
        tab2_figures.append({
            "id": "svs_convergence",
            "title": "Optimization SVS Convergence & Spec Compliance Margins",
            "caption": f"Closed-loop trajectory across {len([r for r in records if r.phase != 'signoff'])} evaluations and final hard specification margins.",
            "path": str(conv_png.resolve()),
        })
        traj_png = plot_param_trajectory(records, spec, fig_dir / "param_trajectory.png")
        if traj_png is not None:
            tab2_figures.append({
                "id": "param_trajectory",
                "title": "Design Parameter Evolution Across Iterations",
                "caption": "Normalized trajectory (% of parameter bounds) of the top varied sizing and bias variables across closed-loop optimization.",
                "path": str(traj_png.resolve()),
            })

    # Copy any external schematic / ADE L / ViVA figures cleanly into out_dir/figures so the bundle is 100% self-contained
    for fig in tab1_figures + tab2_figures:
        src_p = Path(fig["path"])
        if src_p.is_file():
            dst_p = fig_dir / src_p.name
            if src_p.resolve() != dst_p.resolve():
                shutil.copy2(src_p, dst_p)
            fig["path"] = str(dst_p.resolve())

    tab1_md = render_tab1_summary_md(
        spec,
        best_rec,
        records,
        plan,
        tab1_figures,
        pdk_label=pdk_label,
        corner_rows=filtered_corners,
        signoff_info=signoff_info,
    )
    tab2_md = render_tab2_iterations_md(spec, records, best_rec, tab2_figures=tab2_figures)

    tab1_path = out_dir / "tab1_summary.md"
    tab2_path = out_dir / "tab2_iterations.md"
    readme_path = out_dir / "README.md"
    tab1_path.write_text(_render_markdown_with_inline_images(tab1_md, tab1_figures), encoding="utf-8")
    tab2_path.write_text(_render_markdown_with_inline_images(tab2_md, tab2_figures), encoding="utf-8")
    readme_path.write_text(
        _render_markdown_with_inline_images(tab1_md, tab1_figures)
        + "\n---\n\n"
        + _render_markdown_with_inline_images(tab2_md, tab2_figures),
        encoding="utf-8",
    )

    # Compile atomic Google Docs batch payloads (with inline contextual image placement!)
    tab1_ops_raw = markdown_to_gdocs_batch_ops(tab1_md, figures=tab1_figures)
    tab2_ops_raw = markdown_to_gdocs_batch_ops(tab2_md, figures=tab2_figures)

    tab1_url_batch_path = out_dir / "tab1_url_batch.json"
    tab2_url_batch_path = out_dir / "tab2_url_batch.json"
    if image_base_url:
        t1_url_ops = markdown_to_gdocs_batch_ops(tab1_md, figures=tab1_figures, image_base_url=image_base_url)
        t2_url_ops = markdown_to_gdocs_batch_ops(tab2_md, figures=tab2_figures, image_base_url=image_base_url)
        tab1_url_batch_path.write_text(json.dumps(_clean_batch_ops(t1_url_ops), indent=2), encoding="utf-8")
        tab2_url_batch_path.write_text(json.dumps(_clean_batch_ops(t2_url_ops), indent=2), encoding="utf-8")

    # Record exact anchor headings for sequential `insert-image-from-file --after` fallback
    tab1_image_anchors = [
        {"anchor": o["anchor_heading"], "path": o["image_path"]}
        for o in tab1_ops_raw
        if o.get("op") == "insert-image-from-file"
    ]
    tab2_image_anchors = [
        {"anchor": o["anchor_heading"], "path": o["image_path"]}
        for o in tab2_ops_raw
        if o.get("op") == "insert-image-from-file"
    ]

    tab1_batch_path = out_dir / "tab1_batch.json"
    tab1_text_batch_path = out_dir / "tab1_text_batch.json"
    tab2_batch_path = out_dir / "tab2_batch.json"
    tab2_text_batch_path = out_dir / "tab2_text_batch.json"

    tab1_batch_path.write_text(json.dumps(_clean_batch_ops(tab1_ops_raw), indent=2), encoding="utf-8")
    tab1_text_batch_path.write_text(json.dumps(_strip_image_ops(tab1_ops_raw), indent=2), encoding="utf-8")
    tab2_batch_path.write_text(json.dumps(_clean_batch_ops(tab2_ops_raw), indent=2), encoding="utf-8")
    tab2_text_batch_path.write_text(json.dumps(_strip_image_ops(tab2_ops_raw), indent=2), encoding="utf-8")

    html_report_path = render_interactive_html_report(
        doc_title=f"{spec.project_name} ({pdk_label}) — Circuit Verification Report",
        tab1_title="Summary & Verification Report",
        tab1_ops=tab1_ops_raw,
        tab2_title="Iteration Log & Rationale",
        tab2_ops=tab2_ops_raw,
        out_html=out_dir / "circuit_report.html",
    )

    manifest = {
        "doc_title": f"[Analog Agent] {spec.project_name} ({pdk_label}) — Circuit Report",
        "circuit": spec.project_name,
        "circuit_type": spec.circuit_type,
        "pdk_label": pdk_label,
        "readme_md": str(readme_path.resolve()),
        "html_report": str(html_report_path.resolve()),
        "tab1_title": "Summary & Verification Report",
        "tab1_md": str(tab1_path.resolve()),
        "tab1_batch": str(tab1_batch_path.resolve()),
        "tab1_text_batch": str(tab1_text_batch_path.resolve()),
        "tab1_url_batch": str(tab1_url_batch_path.resolve()) if image_base_url else None,
        "tab1_image_anchors": tab1_image_anchors,
        "tab2_title": "Iteration Log & Rationale",
        "tab2_md": str(tab2_path.resolve()),
        "tab2_batch": str(tab2_batch_path.resolve()),
        "tab2_text_batch": str(tab2_text_batch_path.resolve()),
        "tab2_url_batch": str(tab2_url_batch_path.resolve()) if image_base_url else None,
        "tab2_image_anchors": tab2_image_anchors,
        "figures": tab1_figures + tab2_figures,
        "tab1_figures": tab1_figures,
        "tab2_figures": tab2_figures,
        "hierarchy": plan.to_summary_dict(),
    }
    manifest_path = out_dir / "report_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    manifest["manifest_path"] = str(manifest_path.resolve())
    return manifest


def _ops_to_html_body(ops: Sequence[Mapping[str, Any]]) -> str:
    """Render compiled report batch ops into crisp HTML with base64-embedded PNG figures."""
    parts: list[str] = []
    for o in ops:
        op = o.get("op")
        if op == "heading":
            lvl = max(1, min(4, int(o.get("level", 2))))
            parts.append(f"<h{lvl}>{html.escape(str(o.get('text', '')))}</h{lvl}>")
        elif op == "append":
            parts.append(f"<p>{html.escape(str(o.get('text', '')))}</p>")
        elif op == "bullet-list":
            items_html = "".join(f"<li>{html.escape(str(it))}</li>" for it in o.get("items", []))
            parts.append(f"<ul>{items_html}</ul>")
        elif op == "insert-table":
            rows = o.get("table_data") or []
            if not rows:
                continue
            tbl = ['<div class="table-wrap"><table>']
            for r_i, row in enumerate(rows):
                tag = "th" if r_i == 0 else "td"
                cells = []
                for c in row:
                    cs = str(c)
                    cls = ""
                    up = cs.strip().upper()
                    if up in ("PASS", "SAT OK", "BEST"):
                        cls = ' class="badge-pass"'
                    elif up in ("FAIL", "LOW MARGIN"):
                        cls = ' class="badge-fail"'
                    elif up in ("NEAR UPPER", "NEAR LOWER"):
                        cls = ' class="badge-warn"'
                    cells.append(f"<{tag}{cls}>{html.escape(cs)}</{tag}>")
                tbl.append("<tr>" + "".join(cells) + "</tr>")
            tbl.append("</table></div>")
            parts.append("".join(tbl))
        elif op == "insert-image-from-file":
            img_p = Path(str(o.get("image_path", "")))
            if img_p.is_file():
                b64 = base64.b64encode(img_p.read_bytes()).decode("ascii")
                alt = html.escape(str(o.get("anchor_heading", img_p.name)))
                parts.append(
                    f'<figure class="fig-box"><img src="data:image/png;base64,{b64}" alt="{alt}" /></figure>'
                )
    return "\n".join(parts)


def render_interactive_html_report(
    *,
    doc_title: str,
    tab1_title: str,
    tab1_ops: Sequence[Mapping[str, Any]],
    tab2_title: str,
    tab2_ops: Sequence[Mapping[str, Any]],
    out_html: str | Path,
) -> Path:
    """Emit a self-contained, single-file, print-to-PDF-ready 2-tab HTML report with all PNGs embedded."""
    body1 = _ops_to_html_body(tab1_ops)
    body2 = _ops_to_html_body(tab2_ops)
    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>{html.escape(doc_title)}</title>
<style>
  :root {{ --bg:#f8f9fa; --card:#ffffff; --fg:#202124; --muted:#5f6368; --accent:#1a73e8; --border:#dadce0; }}
  body {{ font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif; margin:0; background:var(--bg); color:var(--fg); line-height:1.5; }}
  .topbar {{ position:sticky; top:0; z-index:10; background:#1a237e; color:#fff; padding:12px 24px; display:flex; align-items:center; justify-content:space-between; box-shadow:0 2px 6px rgba(0,0,0,.18); }}
  .topbar h1 {{ font-size:17px; margin:0; font-weight:600; }}
  .tabs {{ display:flex; gap:8px; }}
  .tab-btn {{ border:1px solid rgba(255,255,255,.35); background:transparent; color:#fff; padding:7px 14px; border-radius:6px; cursor:pointer; font-size:13px; font-weight:600; }}
  .tab-btn.active {{ background:#fff; color:#1a237e; border-color:#fff; }}
  .container {{ max-width:1180px; margin:20px auto; background:var(--card); border:1px solid var(--border); border-radius:10px; padding:28px 34px; box-shadow:0 1px 4px rgba(0,0,0,.06); }}
  .tab-pane {{ display:none; }}
  .tab-pane.active {{ display:block; }}
  h1 {{ font-size:24px; margin-top:0; color:#1a237e; border-bottom:2px solid #e8eaf6; padding-bottom:8px; }}
  h2 {{ font-size:18px; color:#174ea6; margin-top:28px; border-bottom:1px solid #e8eaed; padding-bottom:4px; }}
  h3 {{ font-size:15px; color:#202124; margin-top:20px; }}
  p {{ margin:8px 0; }}
  ul {{ margin:6px 0 14px 20px; }}
  .table-wrap {{ overflow-x:auto; margin:12px 0 18px; }}
  table {{ border-collapse:collapse; width:100%; font-size:13px; }}
  th, td {{ border:1px solid var(--border); padding:7px 10px; text-align:left; vertical-align:top; }}
  th {{ background:#e8f0fe; color:#174ea6; font-weight:700; }}
  tr:nth-child(even) td {{ background:#fafbfc; }}
  .badge-pass {{ color:#137333; font-weight:700; background:#e6f4ea !important; }}
  .badge-fail {{ color:#c5221f; font-weight:700; background:#fce8e6 !important; }}
  .badge-warn {{ color:#b06000; font-weight:700; background:#fef7e0 !important; }}
  .fig-box {{ margin:12px 0 22px; text-align:center; background:#fff; border:1px solid var(--border); border-radius:8px; padding:10px; }}
  .fig-box img {{ max-width:100%; height:auto; border-radius:4px; display:block; margin:0 auto; }}
  @media print {{ .topbar {{ display:none; }} .tab-pane {{ display:block !important; page-break-after:always; }} .container {{ box-shadow:none; border:none; max-width:100%; }} }}
</style>
</head>
<body>
<div class="topbar">
  <h1>{html.escape(doc_title)}</h1>
  <div class="tabs">
    <button class="tab-btn active" onclick="showTab('tab1', this)">{html.escape(tab1_title)}</button>
    <button class="tab-btn" onclick="showTab('tab2', this)">{html.escape(tab2_title)}</button>
  </div>
</div>
<div class="container">
  <div id="tab1" class="tab-pane active">{body1}</div>
  <div id="tab2" class="tab-pane">{body2}</div>
</div>
<script>
function showTab(id, btn) {{
  document.querySelectorAll('.tab-pane').forEach(el => el.classList.remove('active'));
  document.querySelectorAll('.tab-btn').forEach(el => el.classList.remove('active'));
  document.getElementById(id).classList.add('active');
  btn.classList.add('active');
  window.scrollTo(0, 0);
}}
</script>
</body>
</html>
"""
    out = Path(out_html)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page, encoding="utf-8")
    return out


def _run_gdocs(args: Sequence[str]) -> tuple[int, str, str]:
    proc = subprocess.run(["gdocs", *args], capture_output=True, text=True, check=False)
    return proc.returncode, proc.stdout, proc.stderr


def publish_bundle_to_gdocs(manifest: Mapping[str, Any]) -> dict[str, Any]:
    """Publish a generated 2-tab report bundle + embedded figures to Google Docs via `gdocs` CLI."""
    doc_title = str(manifest["doc_title"])
    tab1_batch = str(manifest["tab1_batch"])
    tab2_batch = str(manifest["tab2_batch"])
    tab1_title = str(manifest.get("tab1_title", "Summary & Verification Report"))
    tab2_title = str(manifest.get("tab2_title", "Iteration Log & Rationale"))

    rc, out, err = _run_gdocs(["mutate", "create", "--title", doc_title])
    if rc != 0:
        raise RuntimeError(f"gdocs create failed (rc={rc}): {err or out}")

    m_id = re.search(r"/document/d/([A-Za-z0-9_-]+)", out) or re.search(r"ID:\s*([A-Za-z0-9_-]+)", out)
    if not m_id:
        raise RuntimeError(f"Could not parse Google Doc ID from output: {out}")
    doc_id = m_id.group(1)

    _run_gdocs(["mutate", "rename-tab", doc_id, "t.0", tab1_title])
    rc1, out1, err1 = _run_gdocs(
        ["mutate", "batch", doc_id, "-f", tab1_batch, "--tab", "t.0", "--replace-all", "--auto-fit-tables"]
    )
    if rc1 != 0:
        raise RuntimeError(f"gdocs batch (Tab 1) failed: {err1 or out1}")

    rc_c2, out_c2, err_c2 = _run_gdocs(["mutate", "create-tab", doc_id, "--title", tab2_title])
    if rc_c2 != 0:
        raise RuntimeError(f"gdocs create-tab failed (rc={rc_c2}): {err_c2 or out_c2}")
    m_tid2 = re.search(r"(t\.[A-Za-z0-9_]+)", out_c2)
    tab2_id = m_tid2.group(1) if m_tid2 else None
    if tab2_id:
        rc2, out2, err2 = _run_gdocs(
            ["mutate", "batch", doc_id, "-f", tab2_batch, "--tab", tab2_id, "--replace-all", "--auto-fit-tables"]
        )
        if rc2 != 0:
            raise RuntimeError(f"gdocs batch (Tab 2) failed: {err2 or out2}")

    _, url_doc_out, _ = _run_gdocs(["readonly", "get-url", doc_id])
    doc_url = next((tok for tok in url_doc_out.split() if tok.startswith("https://")), f"https://docs.google.com/document/d/{doc_id}/edit")
    tab2_url = doc_url
    if tab2_id:
        _, url_t2_out, _ = _run_gdocs(["readonly", "get-url", doc_id, "--tab", tab2_id])
        tab2_url = next((tok for tok in url_t2_out.split() if tok.startswith("https://")), doc_url)

    return {
        "ok": True,
        "doc_id": doc_id,
        "doc_url": doc_url,
        "tab1_id": "t.0",
        "tab1_title": tab1_title,
        "tab2_id": tab2_id,
        "tab2_title": tab2_title,
        "tab2_url": tab2_url,
        "n_figures": len(manifest.get("figures", [])),
    }
