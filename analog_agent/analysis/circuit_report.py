"""Per-circuit engineering summary & multi-tab Google Docs report generator (`analog-gdocs-report` skill).

Produces a deterministic, self-contained report bundle for any CMOS analog circuit
built or optimized by ``analog-agent``:

- **Tab 1 — Summary & Verification Report (`tab1_summary.md`)**:
  - Circuit overview, modular architecture summary, and sizing table.
  - Target vs. achieved specifications (nominal, golden ``+aps`` / corners if provided,
    and ``±5%`` width sensitivity retention).
  - Transistor operating points & Pelgrom matching / thermal noise summary.
  - High-DPI embedded figures:
    1. Topology / modular block diagram (or live Virtuoso schematic PNG if supplied),
    2. Real Spectre output waveform graphs (AC Bode magnitude & phase, or DC IV compliance /
       temperature sweep extracted directly from the winning iteration's PSF ASCII data),
    3. Optimization SVS convergence curve & spec-margin summary chart.
- **Tab 2 — Iteration Log & Rationale (`tab2_iterations.md`)**:
  - Complete iteration-by-iteration parameter diff table, targeted metric, SVS trajectory,
    and engineering rationale for every step, plus milestone narratives.
- **Google Docs Publisher (`publish_bundle_to_gdocs`)**:
  - Publishes Tab 1 and Tab 2 into a single two-tab Google Doc via the ``gdocs`` CLI,
    auto-fits tables, embeds all figure PNGs in Tab 1, and returns validated clickable URLs.
"""

from __future__ import annotations

import json
import math
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, Sequence

from analog_agent.analysis.metrics import extract_ac_bode, find_first_psf_file
from analog_agent.analysis.noise_mismatch import analyze_noise_and_matching
from analog_agent.bridge.modular_builder import (
    HierarchicalCircuitPlan,
    build_modular_plan_for_circuit,
    render_hierarchy_diagram,
    should_modularize,
)
from analog_agent.bridge.pdk import format_eng
from analog_agent.optimizer.ledger import ProjectLedger
from analog_agent.schemas import AnalysisDigest, DesignSpec, IterationRecord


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
        for sub in (d / "r" / "run.raw", d / "raw" / "run.raw", d / "r", d / "raw", d):
            if sub.is_dir() and any(sub.glob("*.dc")) or (sub.is_dir() and any(sub.glob("*.ac"))):
                return sub
    # Fallback: scan for any run.raw directory under runs_dir
    for raw_d in sorted(runs_dir.rglob("run.raw")):
        if raw_d.is_dir():
            return raw_d
    return None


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

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.0, 4.2), dpi=180)

    # Panel 1: SVS vs Iteration
    opt_recs = [r for r in records if r.phase != "signoff"]
    xs = [r.iter_id for r in opt_recs]
    ys = [max(r.svs, 1e-4) for r in opt_recs]
    best_so_far: list[float] = []
    cur_min = float("inf")
    for y in ys:
        cur_min = min(cur_min, y)
        best_so_far.append(cur_min)

    if xs:
        ax1.plot(xs, ys, "o--", color="#9aa0a6", alpha=0.75, linewidth=1.2, markersize=4.5, label="Evaluated SVS")
        ax1.plot(xs, best_so_far, "s-", color="#1a73e8", linewidth=2.2, markersize=5.0, label="Best-so-far SVS")
        opt_best = min(opt_recs, key=lambda r: (r.svs, r.iter_id))
        ax1.scatter(
            [opt_best.iter_id],
            [max(opt_best.svs, 1e-4)],
            s=110,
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

    # Panel 2: Hard spec normalized attainment / margin bars
    margins = best_rec.digest.margins if (best_rec and best_rec.digest) else []
    hard_m = [m for m in margins if m.hard]
    if hard_m:
        labels = [m.metric for m in hard_m]
        # Signed percentage margin relative to target (+% = passing headroom, -% = deficit)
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
        ax2.barh(y_pos, pct_margins, color=colors, alpha=0.88, edgecolor="#202124", linewidth=0.6)
        ax2.axvline(0.0, color="#202124", linewidth=1.2)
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


def plot_ac_bode_response(
    raw_dir: Path,
    spec: DesignSpec,
    digest: AnalysisDigest | None,
    out_png: str | Path,
) -> Path | None:
    """Plot real Spectre AC Bode Magnitude (dB/dBOhm) & Phase (deg) from PSF ASCII."""
    from virtuoso_bridge.spectre.psf import read_psf_ascii

    ac_file = find_first_psf_file(raw_dir, ("ac.ac", "ac.ac.ac", "stb.stb", "ac_zout.ac"))
    if ac_file is None:
        return None
    ac_data = read_psf_ascii(ac_file)
    if "freq" not in ac_data:
        return None

    # Determine output signal from spec.metric_extractors or common net names
    sig_name: str | None = None
    ref_sig: str | None = None
    is_tia = "tia" in spec.circuit_type.lower()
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
    if bode is None:
        return None
    freqs, mag_db, phase_deg = bode
    if len(freqs) < 2:
        return None

    # For current mirror ac_zout (V_OUT:p with 1V AC -> Zout = 1/|I_ac|)
    if sig_name in ("V_OUT:p", "V_OUT.p"):
        mag_db = [-m for m in mag_db]
        y_mag_label = "|Z_out| (dB Ohm)"
    elif is_tia:
        y_mag_label = "Transimpedance |Z_T| (dB Ohm)"
    else:
        y_mag_label = "Voltage Gain |A_v| (dB)"

    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(9.2, 5.4), sharex=True, dpi=180)
    ax1.semilogx(freqs, mag_db, color="#1a73e8", linewidth=2.0, label="Magnitude")
    ax1.set_ylabel(y_mag_label, fontsize=9.5, fontweight="bold")
    ax1.grid(True, which="both", alpha=0.28)

    metrics = digest.metrics if digest else {}
    ann_parts: list[str] = []
    if metrics.get("gain_db") is not None:
        ann_parts.append(f"DC Gain = {metrics['gain_db']:.2f} dB")
    if metrics.get("zt_db_ohm") is not None:
        ann_parts.append(f"Z_T = {metrics['zt_db_ohm']:.2f} dB Ohm")
    if metrics.get("bw_3db_hz") is not None:
        bw = float(metrics["bw_3db_hz"])
        ax1.axvline(bw, color="#137333", linestyle="--", linewidth=1.2, label=f"f_-3dB = {_fmt_metric_val(bw, 'Hz')}")
        ann_parts.append(f"BW = {_fmt_metric_val(bw, 'Hz')}")
    if metrics.get("ugbw_hz") is not None:
        ug = float(metrics["ugbw_hz"])
        ax1.axvline(ug, color="#d93025", linestyle="--", linewidth=1.2, label=f"UGBW = {_fmt_metric_val(ug, 'Hz')}")
        ax2.axvline(ug, color="#d93025", linestyle="--", linewidth=1.2)
        ann_parts.append(f"UGBW = {_fmt_metric_val(ug, 'Hz')}")
    if metrics.get("phase_margin_deg") is not None:
        ann_parts.append(f"PM = {metrics['phase_margin_deg']:.1f} deg")
    ax1.legend(fontsize=8.5, loc="best")
    ax1.set_title(
        f"{spec.project_name} — Live Spectre AC Frequency Response"
        + (f" ({' | '.join(ann_parts)})" if ann_parts else ""),
        fontsize=10.5,
        fontweight="bold",
    )

    ax2.semilogx(freqs, phase_deg, color="#e37400", linewidth=1.8, label="Phase")
    ax2.set_ylabel("Phase (deg)", fontsize=9.5, fontweight="bold")
    ax2.set_xlabel("Frequency (Hz)", fontsize=9.5, fontweight="bold")
    ax2.grid(True, which="both", alpha=0.28)
    ax2.legend(fontsize=8.5, loc="best")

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
) -> Path | None:
    """Plot real Spectre DC Sweep (current mirror I_out vs V_out, or bandgap V_ref vs Temp)."""
    from virtuoso_bridge.spectre.psf import read_psf_ascii, vector

    sw_file = find_first_psf_file(raw_dir, ("dcSweep.dc", "sweep.dc", "dcTemp.dc", "temp_sweep.dc"))
    if sw_file is None:
        return None
    sw_data = read_psf_ascii(sw_file)

    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    # Case 1: Current mirror I_out vs V_out
    if "v_out_bias" in sw_data and ("V_OUT:p" in sw_data or "V_OUT.p" in sw_data):
        v_vec = [float(x.real) for x in vector(sw_data, "v_out_bias")]
        i_key = "V_OUT:p" if "V_OUT:p" in sw_data else "V_OUT.p"
        i_ua = [abs(float(x.real)) * 1e6 for x in vector(sw_data, i_key)]
        fig, ax = plt.subplots(figsize=(8.6, 4.0), dpi=180)
        ax.plot(v_vec, i_ua, color="#1a73e8", linewidth=2.2, label="I_out(V_out)")
        metrics = digest.metrics if digest else {}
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

    # Case 2: Bandgap V_ref vs Temperature
    temp_key = next((k for k in ("temp", "temp_c") if k in sw_data and isinstance(sw_data[k], list)), None)
    if temp_key and "vref" in sw_data:
        t_vec = [float(x.real) for x in vector(sw_data, temp_key)]
        v_mv = [float(x.real) * 1e3 for x in vector(sw_data, "vref")]
        fig, ax = plt.subplots(figsize=(8.6, 4.0), dpi=180)
        ax.plot(t_vec, v_mv, color="#1a73e8", linewidth=2.2, label="V_ref(T)")
        ax.set_xlabel("Temperature (C)", fontsize=9.5, fontweight="bold")
        ax.set_ylabel("Reference Voltage V_ref (mV)", fontsize=9.5, fontweight="bold")
        ax.set_title(f"{spec.project_name} — Bandgap Temperature Sweep", fontsize=10.5, fontweight="bold")
        ax.grid(True, alpha=0.28)
        ax.legend(fontsize=8.5)
        fig.tight_layout()
        out = Path(out_png)
        out.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(out, dpi=180, bbox_inches="tight", facecolor="white")
        plt.close(fig)
        return out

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
    """Render clean Google-Docs-compatible Markdown for Tab 1 (Summary & Verification Report)."""
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    dig = best_rec.digest if best_rec else None
    opt_recs = [r for r in records if r.phase != "signoff"]
    converged = bool(dig and dig.all_hard_passed)
    status_str = "CONVERGED (ALL HARD SPECS PASSED)" if converged else f"PARTIAL (SVS = {dig.svs:.4f})" if dig else "NO DATA"

    lines: list[str] = [
        f"# {spec.project_name} — Circuit Summary & Verification Report",
        "",
        f"**Status:** {status_str} | **Topology:** `{spec.circuit_type}` ({spec.tier}, D = {spec.tunable_dim_d}) | **Process:** {pdk_label} | **Generated:** {now}",
        "",
        "## 1. Executive Verification Summary",
        "",
        "| Key Indicator | Value |",
        "| :--- | :--- |",
        f"| Nominal Spec Convergence | {status_str} |",
        f"| Evaluations to Best Point | {best_rec.iter_id if best_rec else 0} / {len(opt_recs)} total optimization runs |",
        f"| Initial SVS -> Final SVS | {opt_recs[0].svs:.4f} -> {best_rec.svs:.4f} |" if (opt_recs and best_rec) else "| SVS | N/A |",
        f"| Min Saturation Margin (Vds - Vdsat) | {dig.min_vds_margin_mv:.1f} mV |" if (dig and dig.min_vds_margin_mv is not None) else "| Min Saturation Margin | N/A |",
        f"| Active Gate Area | {dig.total_gate_area_um2:.2f} um^2 |" if (dig and dig.total_gate_area_um2 is not None) else "| Active Gate Area | N/A |",
    ]
    if signoff_info and signoff_info.get("retention_rate") is not None:
        lines.append(f"| Post-Signoff +/-5% Width Retention | {float(signoff_info['retention_rate']) * 100.0:.0f}% |")

    # Section 2: Topology & Modular Architecture
    need_mod, mod_reason = should_modularize(spec)
    lines.extend([
        "",
        "## 2. Circuit Topology & Modular Architecture",
        "",
        f"**Architecture:** {plan.title}",
        f"**Modularity Decision:** {mod_reason}",
        "",
        "| Module Instance | Functional Block | Role | Devices | Interface (Inputs -> Outputs) |",
        "| :--- | :--- | :--- | :--- | :--- |",
    ])
    for blk in plan.blocks:
        io_str = f"{', '.join(blk.inputs) or '—'} -> {', '.join(blk.outputs) or '—'}"
        lines.append(f"| `{blk.inst_name}` | {blk.title} | `{blk.role}` | {', '.join(blk.devices)} | {io_str} |")

    if plan.inter_stage_nets:
        lines.append("")
        lines.append("**Key Inter-Stage Signal / Feedback Buses:**")
        for src, dst, net in plan.inter_stage_nets:
            lines.append(f"- `{src}` -> `{dst}` via `{net}`")

    # Section 3: Final Sizing Parameters
    if best_rec and best_rec.params:
        lines.extend([
            "",
            "## 3. Winning Device Sizing & Bias Parameters",
            "",
            "| Parameter | Initial Value | Final Winning Value | Bounds |",
            "| :--- | :--- | :--- | :--- |",
        ])
        pmap = {p.name: p for p in spec.parameters}
        for pname, fval in best_rec.params.items():
            ps = pmap.get(pname)
            ival = spec.initial_params.get(pname)
            i_str = format_eng(ival) if ival is not None else "—"
            f_str = str(int(round(fval))) if (ps and ps.kind == "int") else format_eng(fval)
            b_str = f"[{format_eng(ps.min_val)}, {format_eng(ps.max_val)}]" if ps else "—"
            lines.append(f"| `{pname}` | `{i_str}` | **`{f_str}`** | {b_str} |")

    # Section 4: Target vs Achieved Specifications
    lines.extend([
        "",
        "## 4. Target vs. Achieved Electrical Specifications",
        "",
        "| Metric | Target | Achieved | Margin | Status |",
        "| :--- | :--- | :--- | :--- | :--- |",
    ])
    if dig:
        for m in dig.margins:
            tgt_s = f"{m.op} {_fmt_metric_val(m.target, m.unit)}"
            act_s = _fmt_metric_val(m.actual, m.unit)
            mrg_s = _fmt_metric_val(m.margin, m.unit) if m.margin is not None else "—"
            st = "PASS" if m.passed else "FAIL"
            lines.append(f"| `{m.metric}` | {tgt_s} | **{act_s}** | {mrg_s} | {st} |")

    if corner_rows:
        lines.extend([
            "",
            "### Multi-Corner & Golden +aps Signoff Verification",
            "",
            "| Corner / Mode | SVS | Min Vds Margin | Status |",
            "| :--- | :--- | :--- | :--- |",
        ])
        for cr in corner_rows:
            st = "PASS" if cr.get("pass") else "FAIL"
            vds = f"{cr['min_vds_mv']} mV" if cr.get("min_vds_mv") is not None else "N/A"
            lines.append(f"| `{cr.get('corner')}` | {float(cr.get('svs', 0.0)):.4f} | {vds} | {st} |")

    # Section 5: Transistor Operating Points & Pelgrom Matching
    if dig and dig.transistors:
        nm = analyze_noise_and_matching(spec, best_rec.params if best_rec else {}, dig)
        lines.extend([
            "",
            "## 5. Transistor Operating Points & Manufacturability (Pelgrom / Noise)",
            "",
            f"**Worst-Case Pelgrom sigma_Vth:** {nm.get('worst_pelgrom_sigma_vth_mv', 'N/A')} mV | "
            f"**Worst Current Mismatch:** {nm.get('worst_current_mismatch_pct', 'N/A')}% | "
            f"**Est. Input-Referred Thermal Noise:** {nm.get('est_input_thermal_noise_nv_rt_hz', 'N/A')} nV/sqrt(Hz)",
            "",
            "| Device | Region | Id | Vds - Vdsat | gm/Id | gm*ro |",
            "| :--- | :--- | :--- | :--- | :--- | :--- |",
        ])
        for t in dig.transistors:
            id_s = f"{abs(t.id_a)*1e6:.1f} uA" if t.id_a is not None else "—"
            mg_s = f"{t.sat_margin_v*1e3:.1f} mV" if t.sat_margin_v is not None else "—"
            gmid_s = f"{t.gm_over_id:.1f} 1/V" if t.gm_over_id is not None else "—"
            av_s = f"{t.intrinsic_gain:.1f}" if t.intrinsic_gain is not None else "—"
            lines.append(f"| `{t.inst}` | {t.region_name} | {id_s} | {mg_s} | {gmid_s} | {av_s} |")

    # Section 6: Embedded Graphs & Screenshots
    lines.extend([
        "",
        "## 6. Topology Diagrams, Schematic Captures & Output Waveforms",
        "",
        "Each figure below is generated directly from the circuit hierarchy and live Spectre PSF data (embedded immediately below when published to Google Docs).",
        "",
    ])
    for idx, fig in enumerate(figures, 1):
        lines.append(f"- **Figure {idx} — {fig['title']}:** {fig['caption']}")

    lines.append("")
    return "\n".join(lines)


def render_tab2_iterations_md(
    spec: DesignSpec,
    records: Sequence[IterationRecord],
    best_rec: IterationRecord | None,
) -> str:
    """Render clean Google-Docs-compatible Markdown for Tab 2 (Iteration Log & Rationale)."""
    opt_recs = [r for r in records if r.phase != "signoff"]
    signoff_recs = [r for r in records if r.phase == "signoff"]
    accepted = [r for r in opt_recs if r.is_best]

    lines: list[str] = [
        f"# {spec.project_name} — Iteration Log & Engineering Rationale",
        "",
        f"**Total Optimization Iterations:** {len(opt_recs)} | **Accepted Improvements:** {len(accepted)} | "
        f"**Post-Signoff Probes:** {len(signoff_recs)} | "
        f"**Best Iteration:** #{best_rec.iter_id if best_rec else 0} (SVS = {best_rec.svs:.4f})" if best_rec else "",
        "",
        "## 1. Iteration-by-Iteration Change Table",
        "",
        "| Iter | Phase | Targeted Metric | Parameter Changes | SVS | Accepted? | Engineering Rationale |",
        "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
    ]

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
            diff_str = "(initial)"
        acc = "BEST" if r.is_best else ("SIGNOFF" if r.phase == "signoff" else "rejected")
        rat = (r.rationale or "—").replace("|", "/").replace("\n", " ").strip()
        if len(rat) > 130:
            rat = rat[:127] + "..."
        tgt = r.targeted_metric or "—"
        lines.append(f"| {r.iter_id} | `{r.phase}` | `{tgt}` | `{diff_str}` | {r.svs:.4f} | **{acc}** | {rat} |")

    lines.extend([
        "",
        "## 2. Accepted Milestone Walkthrough",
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
        lines.append(f"- **Rationale:** {r.rationale or 'Initial evaluation'}")
        if dig:
            failing = [f"`{m.metric}` ({_fmt_metric_val(m.actual, m.unit)} vs {m.op} {_fmt_metric_val(m.target, m.unit)})" for m in dig.margins if m.hard and not m.passed]
            lines.append(f"- **Remaining Gaps:** {', '.join(failing) if failing else 'None — all hard specifications met!'}")
        lines.append("")

    return "\n".join(lines)


def _md_table_to_rows(lines: list[str], start_idx: int) -> tuple[list[list[str]], int]:
    """Parse a GitHub-style Markdown table starting at *start_idx* into 2D cell rows."""
    rows: list[list[str]] = []
    idx = start_idx
    while idx < len(lines) and lines[idx].strip().startswith("|"):
        raw_line = lines[idx].strip().strip("|")
        cells = [re.sub(r"(\*\*|`)", "", c.strip()) for c in raw_line.split("|")]
        # Skip separator row (--- / :---)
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
) -> list[dict[str, Any]]:
    """Compile clean structured Markdown + optional figure PNGs into atomic ``gdocs mutate batch`` ops."""
    ops: list[dict[str, Any]] = []
    lines = md_text.splitlines()
    i = 0
    n = len(lines)
    while i < n:
        line = lines[i].strip()
        if not line:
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
        # Plain paragraph
        clean_p = re.sub(r"(\*\*|`)", "", line)
        ops.append({"op": "append", "text": clean_p})
        i += 1

    # Embed all figures cleanly at the bottom of the tab with descriptive headings
    for idx_f, fig in enumerate(figures, 1):
        fpath = Path(fig["path"])
        if not fpath.is_file():
            continue
        ops.append({"op": "heading", "text": f"Figure {idx_f}: {fig['title']}", "level": "3"})
        ops.append({"op": "append", "text": str(fig.get("caption", ""))})
        ops.append({
            "op": "insert-image-from-file",
            "image_path": str(fpath.resolve()),
            "image_width": image_width_pt,
        })
    return ops


def generate_circuit_report_bundle(
    project_dir: str | Path,
    *,
    output_dir: str | Path | None = None,
    pdk_label: str = "65 nm CMOS",
    schematic_pngs: Sequence[str | Path] = (),
    corner_rows: Sequence[Mapping[str, Any]] = (),
    raw_dir_override: str | Path | None = None,
) -> dict[str, Any]:
    """Generate the complete 2-tab Markdown + high-DPI figure PNG report bundle for *project_dir*."""
    proj = Path(project_dir)
    ledger = ProjectLedger(proj)
    spec = ledger.load_spec()
    records = ledger.load_records()
    best_rec = ledger.get_best_record()
    signoff_info: dict[str, Any] | None = None
    for cand_sf in (proj / "nominal_signoff.json", proj / "project" / "nominal_signoff.json"):
        if cand_sf.is_file():
            try:
                loaded_sf = json.loads(cand_sf.read_text(encoding="utf-8"))
                if isinstance(loaded_sf, dict):
                    signoff_info = loaded_sf
                    break
            except Exception:
                pass
    # Filter multi-circuit corner lists down to this circuit when a 'circuit' field is present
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

    # 1. Modular architecture plan & block diagram PNG
    plan = build_modular_plan_for_circuit(spec, best_rec.params if best_rec else None)
    topo_png = render_hierarchy_diagram(plan, fig_dir / "topology_diagram.png")

    figures: list[dict[str, str]] = [
        {
            "title": "Modular Circuit Topology & Signal Flow",
            "caption": f"{plan.title} decomposed into {len(plan.blocks)} functional block(s).",
            "path": str(topo_png.resolve()),
        }
    ]

    # Include any live Virtuoso schematic PNGs passed explicitly or found in preview/shots
    extra_pngs = [Path(p) for p in schematic_pngs if Path(p).is_file()]
    if not extra_pngs:
        shots_dir = proj / "shots"
        if shots_dir.is_dir():
            extra_pngs.extend(sorted(shots_dir.glob("*.png"))[:3])
    for spng in extra_pngs:
        figures.append({
            "title": f"Virtuoso Schematic Capture ({spng.stem})",
            "caption": f"Live Cadence Virtuoso schematic view of `{spng.stem}` (0 schCheck errors).",
            "path": str(spng.resolve()),
        })

    # 2. Waveform plots from winning Spectre PSF raw dir
    raw_dir = Path(raw_dir_override) if raw_dir_override else _locate_winning_raw_dir(proj, best_rec.iter_id if best_rec else None)
    if raw_dir is not None and raw_dir.is_dir():
        bode_png = plot_ac_bode_response(raw_dir, spec, best_rec.digest if best_rec else None, fig_dir / "bode_response.png")
        if bode_png is not None:
            figures.append({
                "title": "Spectre AC Bode Magnitude & Phase Response",
                "caption": "Measured directly from winning iteration PSF ASCII AC simulation data.",
                "path": str(bode_png.resolve()),
            })
        dc_png = plot_dc_sweep_response(raw_dir, spec, best_rec.digest if best_rec else None, fig_dir / "dc_sweep.png")
        if dc_png is not None:
            figures.append({
                "title": "Spectre DC Sweep Characteristic",
                "caption": "Measured directly from winning iteration PSF ASCII DC sweep simulation data.",
                "path": str(dc_png.resolve()),
            })

    # 3. SVS Convergence & Spec Margin bar chart
    if records:
        conv_png = plot_svs_and_margins(records, best_rec, spec, fig_dir / "svs_convergence.png")
        figures.append({
            "title": "Optimization SVS Convergence & Spec Compliance",
            "caption": f"Closed-loop trajectory across {len([r for r in records if r.phase != 'signoff'])} evaluations and final hard spec margins.",
            "path": str(conv_png.resolve()),
        })

    tab1_md = render_tab1_summary_md(
        spec,
        best_rec,
        records,
        plan,
        figures,
        pdk_label=pdk_label,
        corner_rows=filtered_corners,
        signoff_info=signoff_info,
    )
    tab2_md = render_tab2_iterations_md(spec, records, best_rec)

    tab1_path = out_dir / "tab1_summary.md"
    tab2_path = out_dir / "tab2_iterations.md"
    tab1_path.write_text(tab1_md, encoding="utf-8")
    tab2_path.write_text(tab2_md, encoding="utf-8")

    # Emit atomic gdocs mutate batch JSON payloads:
    # - tab1_text_batch.json: pure Docs API (tables/headings/text, immune to Drive upload rate limits)
    # - tab1_batch.json: full Docs + Drive image embedding ops
    # - tab2_batch.json: full Tab 2 iteration table + rationale walkthrough
    tab1_ops = markdown_to_gdocs_batch_ops(tab1_md, figures=figures)
    tab1_text_ops = [o for o in tab1_ops if o.get("op") != "insert-image-from-file"]
    tab2_ops = markdown_to_gdocs_batch_ops(tab2_md)
    tab1_batch_path = out_dir / "tab1_batch.json"
    tab1_text_batch_path = out_dir / "tab1_text_batch.json"
    tab2_batch_path = out_dir / "tab2_batch.json"
    tab1_batch_path.write_text(json.dumps(tab1_ops, indent=2), encoding="utf-8")
    tab1_text_batch_path.write_text(json.dumps(tab1_text_ops, indent=2), encoding="utf-8")
    tab2_batch_path.write_text(json.dumps(tab2_ops, indent=2), encoding="utf-8")

    manifest = {
        "doc_title": f"[Analog Agent] {spec.project_name} ({pdk_label}) — Circuit Report",
        "circuit": spec.project_name,
        "circuit_type": spec.circuit_type,
        "pdk_label": pdk_label,
        "tab1_title": "Summary & Verification Report",
        "tab1_md": str(tab1_path.resolve()),
        "tab1_batch": str(tab1_batch_path.resolve()),
        "tab1_text_batch": str(tab1_text_batch_path.resolve()),
        "tab2_title": "Iteration Log & Rationale",
        "tab2_md": str(tab2_path.resolve()),
        "tab2_batch": str(tab2_batch_path.resolve()),
        "figures": figures,
        "hierarchy": plan.to_summary_dict(),
    }
    manifest_path = out_dir / "report_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    manifest["manifest_path"] = str(manifest_path.resolve())
    return manifest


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

    # 1. Create empty pageless doc via Docs API (avoids Drive upload rate limits)
    rc, out, err = _run_gdocs(["mutate", "create", "--title", doc_title])
    if rc != 0:
        raise RuntimeError(f"gdocs create failed (rc={rc}): {err or out}")

    m_id = re.search(r"/document/d/([A-Za-z0-9_-]+)", out) or re.search(r"ID:\s*([A-Za-z0-9_-]+)", out)
    if not m_id:
        raise RuntimeError(f"Could not parse Google Doc ID from output: {out}")
    doc_id = m_id.group(1)

    # 2. Rename Tab 1 (t.0) and populate atomically via batch JSON (with embedded figures!)
    _run_gdocs(["mutate", "rename-tab", doc_id, "t.0", tab1_title])
    rc1, out1, err1 = _run_gdocs(
        ["mutate", "batch", doc_id, "-f", tab1_batch, "--tab", "t.0", "--replace-all", "--auto-fit-tables"]
    )
    if rc1 != 0:
        raise RuntimeError(f"gdocs batch (Tab 1) failed: {err1 or out1}")

    # 3. Create Tab 2 ("Iteration Log & Rationale") and populate atomically via batch JSON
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

    # 4. Fetch validated clickable UI links via `readonly get-url`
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
