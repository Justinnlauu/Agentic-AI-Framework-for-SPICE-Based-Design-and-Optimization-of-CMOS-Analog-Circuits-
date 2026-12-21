"""Live Cadence Virtuoso schematic-hierarchy & ADE L / ViVA waveform graph capture helpers.

Provides two production-ready visual verification primitives for per-circuit
reporting (``analog-gdocs-report`` & ``analog-hierarchical-modular``):

1. ``capture_hierarchy_schematics`` — captures a clean PNG screenshot of the
   top-level hierarchical schematic AND every leaf functional module cell
   (plus optional ``symbol`` views) so every module in a complex circuit is
   documented visually.
2. ``capture_adel_viva_graph`` — uploads a Spectre PSF ``run.raw`` directory to
   the EDA host (or uses an existing remote raw path), renders the waveform in
   real Cadence Virtuoso **ADE L / ViVA XL** (``openResults`` + ``awvCreatePlotWindow``
   + ``awvPlotWaveform`` + ``saveGraphImage``), pulls the resulting high-res PNG
   locally, and closes the ViVA window cleanly.
"""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any, Sequence

from analog_agent.bridge.modular_builder import HierarchicalCircuitPlan


def _skill_escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace('"', '\\"')


def _build_viva_plot_skill(
    *,
    remote_raw_dir: str,
    remote_png: str,
    analysis: str = "ac",
    signal: str = "vout",
    ref_signal: str | None = None,
    title: str = "ADE L / ViVA Waveform Result",
    mag_label: str = "Magnitude (dB)",
    phase_label: str = "Phase (deg)",
    x_label: str = "Frequency",
    width: int = 1200,
    height: int = 760,
    invert_mag: bool = False,
) -> str:
    """Build a self-contained SKILL/OCEAN snippet that plots in ADE L / ViVA and exports PNG."""
    raw_esc = _skill_escape(remote_raw_dir)
    png_esc = _skill_escape(remote_png)
    title_esc = _skill_escape(title)
    mag_esc = _skill_escape(mag_label)
    ph_esc = _skill_escape(phase_label)
    x_esc = _skill_escape(x_label)

    sig_clean = signal.lstrip("/")
    sig_slash = "/" + sig_clean
    if analysis.lower() in ("ac", "ac_zout", "stb"):
        res_sym = "'ac_zout" if analysis.lower() == "ac_zout" else "'ac"
        if ref_signal:
            ref_clean = ref_signal.lstrip("/")
            ref_slash = "/" + ref_clean
            sig_expr = (
                f'let((s1 s2) '
                f's1 = or(getData("{sig_clean}" ?result {res_sym}) getData("{sig_slash}" ?result {res_sym}) v("{sig_slash}") v("{sig_clean}")) '
                f's2 = or(getData("{ref_clean}" ?result {res_sym}) getData("{ref_slash}" ?result {res_sym}) v("{ref_slash}") v("{ref_clean}")) '
                f'when(s1 && s2 difference(s1 s2)))'
            )
        else:
            sig_expr = (
                f'or(getData("{sig_clean}" ?result {res_sym}) '
                f'getData("{sig_slash}" ?result {res_sym}) '
                f'v("{sig_slash}") v("{sig_clean}"))'
            )
        mag_expr = "minus(dB20(wf))" if invert_mag else "dB20(wf)"
        return f'''
let((res wf mag ph win ok)
  res = openResults("{raw_esc}")
  selectResult({res_sym})
  wf = {sig_expr}
  unless(wf error("ViVA signal not found: {sig_clean}"))
  mag = {mag_expr}
  ph = phaseDegUnwrapped(wf)
  win = awvCreatePlotWindow()
  awvSetCurrentWindow(win)
  awvSetDisplayMode(win "strip")
  awvPlotWaveform(win list(mag ph) ?expr list("{mag_esc}" "{ph_esc}") ?stripNumber list(1 2))
  awvLogXAxis(win t)
  awvSetXAxisLabel(win "{x_esc}")
  awvSetCurrentSubwindow(win 1)
  when(isCallable(quote(awvSetSubwindowTitle)) awvSetSubwindowTitle(win "{title_esc}"))
  ok = saveGraphImage(?window win ?fileName "{png_esc}" ?exactCopy t ?quality 100 ?width {int(width)} ?height {int(height)})
  awvCloseWindow(win)
  list(ok not(null(res)) not(null(mag)) not(null(ph)))
)
'''.strip()

    # DC sweep (current mirror I_out vs V_out, or bandgap V_ref vs Temp)
    res_sym = "'dcSweep" if analysis.lower() == "dcsweep" else "'dc"
    return f'''
let((res wf win ok)
  res = openResults("{raw_esc}")
  or(selectResult({res_sym}) selectResult('dc) selectResult('dcTemp))
  wf = or(getData("{sig_clean}") getData("{sig_slash}") i("{sig_slash}") v("{sig_slash}") v("{sig_clean}"))
  unless(wf error("ViVA DC sweep signal not found: {sig_clean}"))
  win = awvCreatePlotWindow()
  awvSetCurrentWindow(win)
  awvPlotWaveform(win list(wf) ?expr list("{mag_esc}"))
  awvSetXAxisLabel(win "{x_esc}")
  when(isCallable(quote(awvSetSubwindowTitle)) awvSetSubwindowTitle(win "{title_esc}"))
  ok = saveGraphImage(?window win ?fileName "{png_esc}" ?exactCopy t ?quality 100 ?width {int(width)} ?height {int(height)})
  awvCloseWindow(win)
  list(ok not(null(res)) not(null(wf)))
)
'''.strip()


def capture_hierarchy_schematics(
    client: Any,
    library: str,
    plan: HierarchicalCircuitPlan,
    output_dir: str | Path,
    *,
    include_symbols: bool = False,
    margin: float = 0.78,
) -> list[dict[str, str]]:
    """Capture live Virtuoso PNG screenshots of the top cell AND every leaf module cell.

    Returns an ordered list of figure metadata dicts:
    ``[{"module_inst": ..., "cell": ..., "view": ..., "title": ..., "caption": ..., "path": ...}, ...]``
    """
    from virtuoso_bridge.virtuoso.schematic.manifest import capture_schematic_cell

    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    captured: list[dict[str, str]] = []

    # 1. Top-level hierarchical schematic first
    top_png = out_dir / f"{plan.top_cell}.png"
    capture_schematic_cell(client, library, plan.top_cell, top_png, view="schematic", margin=margin)
    captured.append({
        "module_inst": "TOP",
        "cell": plan.top_cell,
        "view": "schematic",
        "title": f"Virtuoso Top-Level Hierarchical Schematic ({plan.top_cell})",
        "caption": f"Live Cadence Virtuoso top-level schematic instantiating all {len(plan.blocks)} modular sub-blocks left-to-right.",
        "path": str(top_png.resolve()),
    })

    # 2. Every leaf module schematic (and optional symbol view)
    for blk in plan.blocks:
        leaf_png = out_dir / f"{blk.cell_name}.png"
        capture_schematic_cell(client, library, blk.cell_name, leaf_png, view="schematic", margin=margin)
        captured.append({
            "module_inst": blk.inst_name,
            "cell": blk.cell_name,
            "view": "schematic",
            "title": f"Module {blk.inst_name} Schematic — {blk.title} ({blk.cell_name})",
            "caption": f"Live Virtuoso schematic of module `{blk.inst_name}` ({', '.join(blk.devices)}): {blk.summary}",
            "path": str(leaf_png.resolve()),
        })
        if include_symbols:
            sym_png = out_dir / f"{blk.cell_name}_symbol.png"
            capture_schematic_cell(client, library, blk.cell_name, sym_png, view="symbol", margin=margin)
            captured.append({
                "module_inst": blk.inst_name,
                "cell": blk.cell_name,
                "view": "symbol",
                "title": f"Module {blk.inst_name} Symbol ({blk.cell_name})",
                "caption": f"Auto-generated Virtuoso box symbol for `{blk.inst_name}` (Inputs: {', '.join(blk.inputs) or '—'}; Outputs: {', '.join(blk.outputs) or '—'}).",
                "path": str(sym_png.resolve()),
            })

    return captured


def capture_adel_viva_graph(
    client: Any,
    local_raw_dir: str | Path,
    output_png: str | Path,
    *,
    analysis: str = "ac",
    signal: str = "vout",
    ref_signal: str | None = None,
    title: str = "ADE L / ViVA Simulation Result",
    mag_label: str = "|Av(f)| (dB)",
    phase_label: str = "Phase(f) (deg)",
    x_label: str = "Frequency",
    width: int = 1200,
    height: int = 760,
    invert_mag: bool = False,
    remote_tmp_root: str = "/tmp/vb_adel_viva",
    timeout: int = 90,
) -> Path:
    """Upload a local Spectre PSF ``run.raw`` directory and export a real Cadence ADE L / ViVA PNG."""
    raw_dir = Path(local_raw_dir)
    if not raw_dir.is_dir():
        raise FileNotFoundError(f"PSF raw directory not found: {raw_dir}")

    # Deterministic per-run remote staging path
    digest = hashlib.sha1(str(raw_dir.resolve()).encode("utf-8")).hexdigest()[:10]
    remote_job = f"{remote_tmp_root}_{digest}"
    remote_raw = f"{remote_job}/run.raw"
    remote_png = f"{remote_job}/adel_viva_plot.png"

    # Stage PSF files to the remote EDA host via SFTP/SSH
    client.execute_skill(f'system("mkdir -p {remote_raw}")', timeout=30)
    uploaded = 0
    for f in sorted(raw_dir.iterdir()):
        if f.is_file():
            client.upload_file(f, f"{remote_raw}/{f.name}")
            uploaded += 1
    if uploaded == 0:
        raise RuntimeError(f"No PSF files found inside {raw_dir}")

    skill = _build_viva_plot_skill(
        remote_raw_dir=remote_raw,
        remote_png=remote_png,
        analysis=analysis,
        signal=signal,
        ref_signal=ref_signal,
        title=title,
        mag_label=mag_label,
        phase_label=phase_label,
        x_label=x_label,
        width=width,
        height=height,
        invert_mag=invert_mag,
    )
    res = client.execute_skill(skill, timeout=timeout)
    if getattr(res, "errors", None):
        raise RuntimeError(f"ADE L / ViVA plot failed: {res.errors}")

    out_path = Path(output_png)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    client.download_file(remote_png, out_path)
    if not out_path.is_file() or out_path.stat().st_size < 2000:
        raise RuntimeError(f"ADE L / ViVA PNG download empty or missing: {out_path} (skill out={getattr(res, 'output', None)!r})")
    return out_path
