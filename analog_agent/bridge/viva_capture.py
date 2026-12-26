"""Live Cadence Virtuoso workspace organization, pure-canvas schematic capture & ADE L / ViVA waveform export.

Provides production visual-verification & Cadence host organization primitives:

1. ``setup_cadence_suite_workspace`` — creates a cleanly organized host filesystem
   hierarchy (``<host_root>/<category>/<circuit>/{netlist,sim,adel_viva,shots}``)
   AND a dedicated Virtuoso OA library with native Library Manager categories
   (``01_Elementary_Stages``, ``02_Biasing_Circuits``, ``03_Amplifier_Topologies``,
   ``04_Final_Benchmark``).
2. ``export_clean_schematic_png`` — uses Cadence Virtuoso's native ``hiExportImage``
   (``?exportRegion 'entireDesign``) to export pure-canvas, full-color schematic PNGs
   with zero OS chrome, Property Editor sidebars, or hostname leakage.
3. ``capture_hierarchy_schematics`` — captures the top-level hierarchical schematic
   AND every leaf functional module cell cleanly.
4. ``capture_adel_viva_graph`` — uploads a Spectre PSF ``run.raw`` directory into
   a clean remote staging path and exports authentic **Cadence Virtuoso ADE L / ViVA XL**
   waveform result screenshots (AC Bode, DC IV sweep, Temperature sweep, or Line regulation).
"""

from __future__ import annotations

import hashlib
import re
import shutil
import tempfile
import time
import uuid
from pathlib import Path
from typing import Any, Mapping, Sequence

from analog_agent.bridge.modular_builder import HierarchicalCircuitPlan


def _safe_download_file(client: Any, remote_path: str, local_path: Path, *, min_bytes: int = 1500) -> Path:
    """Download *remote_path* via a short temp staging file (avoids Windows MAX_PATH `.vbtmp` overflow)."""
    local_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_dst = Path(tempfile.gettempdir()) / f"vb_dl_{uuid.uuid4().hex[:8]}{local_path.suffix or '.bin'}"
    last_err: Any = None
    try:
        for _ in range(3):
            res = client.download_file(remote_path, tmp_dst)
            if tmp_dst.is_file() and tmp_dst.stat().st_size >= min_bytes:
                shutil.copy2(tmp_dst, local_path)
                return local_path
            last_err = getattr(res, "errors", None) or getattr(res, "status", None)
            time.sleep(0.35)
    finally:
        tmp_dst.unlink(missing_ok=True)
    raise RuntimeError(f"Failed downloading {remote_path} -> {local_path}: {last_err}")


def _skill_escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace('"', '\\"')


def setup_cadence_suite_workspace(
    client: Any,
    *,
    lib_name: str = "analog_suite_10",
    tech_lib: str | None = None,
    host_root: str = "~/proj/analog_agent_suite",
    categories: Mapping[str, Sequence[str]] | None = None,
) -> dict[str, Any]:
    """Create a neatly structured Cadence host folder tree and Virtuoso OA library + categories."""
    cat_map = dict(categories or {
        "01_Elementary_Stages": ("01_diode_load", "02_common_source", "03_source_follower", "04_common_gate"),
        "02_Biasing_Circuits": ("05_current_mirror", "06_cascode_mirror", "07_beta_multiplier"),
        "03_Amplifier_Topologies": ("08_diff_pair", "09_telescopic_cascode", "10_folded_cascode"),
        "04_Final_Benchmark": ("11_subthreshold_2t_ref",),
    })

    # 1. Create tidy directory tree on Cadence Linux host
    mkdir_cmds: list[str] = [f"mkdir -p {host_root}"]
    for cat, circuits in cat_map.items():
        cat_dir = cat.lower()
        for cname in circuits:
            for sub in ("netlist", "sim", "adel_viva", "shots"):
                mkdir_cmds.append(f"mkdir -p {host_root}/{cat_dir}/{cname}/{sub}")
    client.execute_skill(f'system("{_skill_escape(" && ".join(mkdir_cmds))}")', timeout=30)

    # 2. Ensure dedicated Virtuoso OA library exists and is attached to tech_lib
    lib_esc = _skill_escape(lib_name)
    lib_path_esc = _skill_escape(f"{host_root}/{lib_name}")
    tech_clause = (
        f'when(ddGetObj("{_skill_escape(tech_lib)}") techBindTechFile(libId "{_skill_escape(tech_lib)}" "tech.db" t))'
        if tech_lib
        else "nil"
    )
    lib_skill = f'''
let((libId)
  libId = ddGetObj("{lib_esc}")
  unless(libId
    libId = ddCreateLib("{lib_esc}" "{lib_path_esc}")
    {tech_clause}
  )
  not(null(libId))
)
'''.strip()
    res = client.execute_skill(lib_skill, timeout=30)
    return {
        "ok": not bool(getattr(res, "errors", None)),
        "lib_name": lib_name,
        "host_root": host_root,
        "categories": list(cat_map.keys()),
        "output": getattr(res, "output", None),
        "errors": list(getattr(res, "errors", []) or []),
    }


def register_cells_in_virtuoso_category(
    client: Any,
    lib_name: str,
    category_name: str,
    cell_names: Sequence[str],
) -> dict[str, Any]:
    """Assign cells cleanly into a Virtuoso Library Manager Category (`.Cat`) for tidy browsing."""
    lib_esc = _skill_escape(lib_name)
    cat_esc = _skill_escape(category_name)
    adds = "\n  ".join(
        f'when(ddGetObj("{lib_esc}" "{_skill_escape(cn)}") ddCatAddItem(catId "{_skill_escape(cn)}" "cell"))'
        for cn in cell_names
    )
    skill = f'''
let((libId catId)
  libId = ddGetObj("{lib_esc}")
  when(libId
    catId = ddCatOpen(libId "{cat_esc}" "a")
    when(catId
      {adds}
      ddCatSave(catId)
      ddCatClose(catId)
      t
    )
  )
)
'''.strip()
    res = client.execute_skill(skill, timeout=30)
    return {
        "ok": not bool(getattr(res, "errors", None)),
        "category": category_name,
        "cells": list(cell_names),
        "errors": list(getattr(res, "errors", []) or []),
    }


def export_clean_schematic_png(
    client: Any,
    library: str,
    cell: str,
    output_png: str | Path,
    *,
    view: str = "schematic",
    width: int = 1200,
    height: int = 760,
    bg_type: str = "black",
    remote_tmp_dir: str = "/tmp/analog_suite_shots",
    timeout: int = 90,
) -> Path:
    """Export a pure-canvas, zero-chrome Virtuoso schematic/symbol PNG via ``hiExportImage``."""
    out = Path(output_png)
    out.parent.mkdir(parents=True, exist_ok=True)

    opened = client.open_window(library, cell, view=view, timeout=timeout)
    match = re.search(r"window:(\d+)", str(getattr(opened, "output", "")))
    if match is None:
        raise RuntimeError(f"Cannot resolve editor window for {library}/{cell}: {getattr(opened, 'output', None)!r}")
    wnum = int(match.group(1))

    remote_png = f"{remote_tmp_dir}/{cell}_{view}.png"
    client.execute_skill(f'system("mkdir -p {_skill_escape(remote_tmp_dir)}")', timeout=20)
    bg_sym = "'white" if bg_type.lower() == "white" else "'black"
    skill = f'''
let((win ok)
  foreach(w hiGetWindowList() when(w~>windowNum == {wnum} win = w))
  unless(win error("editor window not found"))
  hiZoomIn(win win~>cellView~>bBox)
  hiZoomRelativeScale(win 0.85)
  ok = hiExportImage(
    ?fileName "{_skill_escape(remote_png)}"
    ?window win
    ?exportRegion 'entireDesign
    ?bgType {bg_sym}
    ?colorType 'fullColor
    ?width {int(width)}
    ?height {int(height)}
  )
  hiCloseWindow(win)
  list(ok isFile("{_skill_escape(remote_png)}") fileLength("{_skill_escape(remote_png)}"))
)
'''.strip()
    res = client.execute_skill(skill, timeout=timeout)
    if getattr(res, "errors", None):
        raise RuntimeError(f"hiExportImage failed for {library}/{cell}: {res.errors}")
    return _safe_download_file(client, remote_png, out, min_bytes=1500)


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
    ana = analysis.lower()
    if ana in ("ac", "ac_zout", "stb"):
        res_sym = "'ac_zout" if ana == "ac_zout" else "'ac"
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
  when(isCallable(quote(awvSetSubwindowTitle)) awvSetSubwindowTitle(win "{title_esc}"))
  ok = saveGraphImage(?window win ?fileName "{png_esc}" ?exactCopy t ?quality 100 ?width {int(width)} ?height {int(height)})
  awvCloseWindow(win)
  list(ok not(null(res)) not(null(mag)) not(null(ph)))
)
'''.strip()

    if ana in ("acpsrr", "psrr"):
        return f'''
let((res wf psrr win ok)
  res = openResults("{raw_esc}")
  or(selectResult("acPsrr-ac") selectResult('acPsrr) selectResult('ac))
  wf = or(getData("{sig_clean}" ?result "acPsrr-ac") getData("{sig_slash}" ?result "acPsrr-ac") getData("{sig_clean}") v("{sig_slash}") v("{sig_clean}"))
  unless(wf error("ViVA PSRR signal not found: {sig_clean}"))
  psrr = dB20(wf)
  win = awvCreatePlotWindow()
  awvSetCurrentWindow(win)
  awvPlotWaveform(win list(psrr) ?expr list("{mag_esc}"))
  awvLogXAxis(win t)
  awvSetXAxisLabel(win "{x_esc}")
  when(isCallable(quote(awvSetSubwindowTitle)) awvSetSubwindowTitle(win "{title_esc}"))
  ok = saveGraphImage(?window win ?fileName "{png_esc}" ?exactCopy t ?quality 100 ?width {int(width)} ?height {int(height)})
  awvCloseWindow(win)
  list(ok not(null(res)) not(null(psrr)))
)
'''.strip()

    if ana in ("tran", "transtart"):
        return f'''
let((res wf win ok)
  res = openResults("{raw_esc}")
  or(selectResult("tranStart-tran") selectResult('tranStart) selectResult('tran))
  wf = or(getData("{sig_clean}" ?result "tranStart-tran") getData("{sig_slash}" ?result "tranStart-tran") getData("{sig_clean}") v("{sig_slash}") v("{sig_clean}"))
  unless(wf error("ViVA transient signal not found: {sig_clean}"))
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

    if ana in ("noise", "noiseout"):
        return f'''
let((res wf win ok)
  res = openResults("{raw_esc}")
  or(selectResult("noiseOut-noise") selectResult('noiseOut) selectResult('noise))
  wf = or(getData("{sig_clean}" ?result "noiseOut-noise") getData("out" ?result "noiseOut-noise") getData("{sig_clean}") getData("out"))
  unless(wf error("ViVA noise signal not found: {sig_clean}"))
  win = awvCreatePlotWindow()
  awvSetCurrentWindow(win)
  awvPlotWaveform(win list(wf) ?expr list("{mag_esc}"))
  awvLogXAxis(win t)
  awvLogYAxis(win t)
  awvSetXAxisLabel(win "{x_esc}")
  when(isCallable(quote(awvSetSubwindowTitle)) awvSetSubwindowTitle(win "{title_esc}"))
  ok = saveGraphImage(?window win ?fileName "{png_esc}" ?exactCopy t ?quality 100 ?width {int(width)} ?height {int(height)})
  awvCloseWindow(win)
  list(ok not(null(res)) not(null(wf)))
)
'''.strip()

    # DC sweep (current mirror I_out vs V_out, Beta-multiplier line sweep, or Subthreshold 2T Temp sweep)
    res_str_map = {
        "dcsweep": '"dcSweep-dc"',
        "dctemp": '"dcTemp-dc"',
        "dcline": '"dcLine-dc"',
        "dc": "'dc",
    }
    res_target = res_str_map.get(ana, '"dcSweep-dc"')
    return f'''
let((res wf win ok)
  res = openResults("{raw_esc}")
  or(selectResult({res_target}) selectResult("dcSweep-dc") selectResult("dcTemp-dc") selectResult("dcLine-dc") selectResult('dc))
  wf = or(getData("{sig_clean}" ?result {res_target}) getData("{sig_slash}" ?result {res_target}) getData("{sig_clean}") getData("{sig_slash}") i("{sig_slash}") v("{sig_slash}") v("{sig_clean}"))
  unless(wf error("ViVA DC sweep signal not found: {sig_clean}"))
  when({"t" if invert_mag else "nil"} wf = abs(wf))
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
    pure_canvas: bool = True,
    margin: float = 0.78,
) -> list[dict[str, str]]:
    """Capture live Virtuoso PNG screenshots of the top cell AND every leaf module cell."""
    from virtuoso_bridge.virtuoso.schematic.manifest import capture_schematic_cell

    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    captured: list[dict[str, str]] = []

    def _cap(cell: str, dst: Path, view: str = "schematic") -> None:
        if pure_canvas:
            export_clean_schematic_png(client, library, cell, dst, view=view)
        else:
            capture_schematic_cell(client, library, cell, dst, view=view, margin=margin)

    top_png = out_dir / f"{plan.top_cell}.png"
    _cap(plan.top_cell, top_png, view="schematic")
    captured.append({
        "module_inst": "TOP",
        "cell": plan.top_cell,
        "view": "schematic",
        "title": f"Virtuoso Top-Level Hierarchical Schematic ({plan.top_cell})",
        "caption": f"Live Cadence Virtuoso top-level schematic instantiating all {len(plan.blocks)} modular sub-blocks left-to-right.",
        "path": str(top_png.resolve()),
    })

    for blk in plan.blocks:
        leaf_png = out_dir / f"{blk.cell_name}.png"
        _cap(blk.cell_name, leaf_png, view="schematic")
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
            _cap(blk.cell_name, sym_png, view="symbol")
            captured.append({
                "module_inst": blk.inst_name,
                "cell": blk.cell_name,
                "view": "symbol",
                "title": f"Module {blk.inst_name} Symbol ({blk.cell_name})",
                "caption": f"Auto-generated Virtuoso box symbol for `{blk.inst_name}`.",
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
    remote_tmp_root: str = "/tmp/analog_suite_viva",
    timeout: int = 90,
) -> Path:
    """Upload a local Spectre PSF ``run.raw`` directory and export a real Cadence ADE L / ViVA PNG."""
    raw_dir = Path(local_raw_dir)
    if not raw_dir.is_dir():
        raise FileNotFoundError(f"PSF raw directory not found: {raw_dir}")

    digest = hashlib.sha1(str(raw_dir.resolve()).encode("utf-8")).hexdigest()[:10]
    remote_job = f"{remote_tmp_root}/{digest}"
    remote_raw = f"{remote_job}/run.raw"
    remote_png = f"{remote_job}/adel_viva_plot.png"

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
    return _safe_download_file(client, remote_png, out_path, min_bytes=2000)
