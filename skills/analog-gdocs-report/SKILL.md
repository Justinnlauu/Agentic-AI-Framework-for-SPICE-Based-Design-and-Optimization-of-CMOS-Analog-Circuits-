---
name: analog-gdocs-report
description: "Generate publication-grade two-tab Google Docs circuit verification reports (Tab 1: FoM scorecard, top-level + per-module Virtuoso schematic screenshots, multi-corner spec matrix, live Cadence ADE L / ViVA result graphs, MOSFET headroom/gm-Id dashboard, and next engineering actions; Tab 2: SVS + parameter trajectory plots, phase efficiency, iteration-by-iteration parameter changes, Delta SVS, and rationale) for every CMOS analog circuit built or optimized. TRIGGER after circuit signoff or whenever the user requests a clear per-circuit summary report in Google Docs."
---

# Analog Circuit Google Docs Reporting (`analog-gdocs-report`)

Produce a clear, tapeout-ready **two-tab Google Doc** for every CMOS analog circuit built or optimized by `analog-agent`, combining **per-module Virtuoso schematic screenshots**, **authentic Cadence ADE L / ViVA result graph screenshots**, multi-corner Spectre waveform overlays, MOSFET headroom dashboards, and the full iteration-by-iteration rationale ledger.

## Document Structure (2 Mandatory Tabs)

| Tab | Title | Required Contents |
| :--- | :--- | :--- |
| **Tab 1** | `Summary & Verification Report` | 1. **Executive Verification & FoM Scorecard** (`FoM_S = UGBW*CL/IDD`, TIA `|ZT|*BW/Pdc`, active area, `min(Vds - Vdsat) >= 40 mV`, PVT pass rate, `±5%` retention).<br>2. **Modular Architecture & Per-Module Breakdown** — modular block diagram + live Virtuoso top-level schematic, followed by an individual subsection (`2.1`, `2.2`, ...) with **that exact module's live Virtuoso schematic screenshot** embedded inline.<br>3. **Target vs. Achieved Specs & Multi-Corner Matrix** (`tt/+aps`, `ss/85°C`, `ff/-40°C` full electrical metrics).<br>4. **Cadence ADE L / ViVA Result Graphs & Multi-Corner Waveforms** — authentic live Virtuoso ADE L / ViVA graph PNG + multi-corner overlaid AC Bode / DC sweep plots.<br>5. **Transistor OP Table, Headroom Dashboard (`op_headroom.png`) & Pelgrom/Noise Budget**.<br>6. **Winning Sizing, Bound Audit & Recommended Next Engineering Actions**. |
| **Tab 2** | `Iteration Log & Rationale` | 1. **Embedded Convergence & Parameter Evolution Charts** (`svs_convergence.png` + `param_trajectory.png`).<br>2. **Phase-by-Phase Strategy Efficiency Table**.<br>3. **Complete 8-Column Iteration Change Table** (`Iter`, `Phase`, `Targeted Metric`, `Parameter Changes`, `SVS`, `Delta SVS`, `Status`, rounded `Engineering Rationale`).<br>4. **Accepted Milestone Walkthrough** + **Key Trade-Offs Observed in Rejected Probes**. |

## Procedure

### Step 1 — Capture Live Per-Module Virtuoso Schematics & ADE L / ViVA Waveform Graphs

When running with live Cadence Virtuoso, capture **every** leaf module schematic, the top-level hierarchical schematic, and the authentic **ADE L / ViVA** waveform plot via `analog_agent/bridge/viva_capture.py`:
- `capture_hierarchy_schematics(client, lib, plan, shots_dir)` → exports `<top>.png` and `<module_cell>.png` for every functional sub-block (`0 schCheck errors`).
- `capture_adel_viva_graph(client, winning_raw_dir, shots_dir / "vb_adel_viva_<circuit>.png", ...)` → plots winning PSF data directly in Cadence ViVA XL (`openResults` → `awvCreatePlotWindow` → `awvPlotWaveform` → `saveGraphImage` → `awvCloseWindow`).

### Step 2 — Generate the Complete Local Report Bundle & Quantitative Dashboards

Run `analog-agent circuit-report` against the completed project directory inside gitignored `optimization/<project>/`:

```bash
analog-agent circuit-report optimization/<project> \
  --pdk-label "65 nm CMOS GP" \
  --schematic-dir optimization/<project>/shots \
  --corners-json optimization/t65_corners/tsmc65_corners_summary.json \
  --corner-raw-dir "tt / 27C (+aps)=optimization/t65_corners/<c>_tt_aps" \
  --corner-raw-dir "ss / 85C=optimization/t65_corners/<c>_ss_85C" \
  --corner-raw-dir "ff / -40C=optimization/t65_corners/<c>_ff_m40C"
```

This deterministically generates under `optimization/<project>/report_bundle/`:
- `tab1_summary.md`, `tab1_batch.json`, `tab1_text_batch.json` — Tab 1 with contextual inline `<!-- FIGURE:<id> -->` placements so every module screenshot, ADE L / ViVA graph, multi-corner Bode plot, and headroom dashboard lands directly inside its engineering section.
- `tab2_iterations.md`, `tab2_batch.json`, `tab2_text_batch.json` — Tab 2 with inline `svs_convergence.png` and `param_trajectory.png`.
- `figures/{topology_diagram,bode_response,op_headroom,svs_convergence,param_trajectory}.png` + auto-matched per-module schematic PNGs & `vb_adel_viva_*.png`.
- `report_manifest.json` — Machine-readable manifest including `tab1_image_anchors` and `tab2_image_anchors` for exact `--after "Figure N: ..."` placement.

### Step 3 — Publish Directly to a Two-Tab Google Doc (with All Images Embedded Inline)

Invoke bare `gdocs` commands directly from the shell (so signed-in OAuth credentials apply cleanly):

1. Create the pageless Google Doc and capture `DOC_ID`:
   ```bash
   gdocs mutate create --title "[Analog Agent] <circuit> — Circuit Report"
   ```
2. Rename Tab 1 (`t.0`) and populate all tables, text, and inline PNG figures atomically:
   ```bash
   gdocs mutate rename-tab DOC_ID t.0 "Summary & Verification Report"
   # Preferred (zero Drive API quota usage): pass --image-base-url pointing to pushed GitHub raw `reports/<cat>/<circuit>/figures`
   gdocs mutate batch DOC_ID -f reports/<cat>/<circuit>/tab1_url_batch.json --tab t.0 --replace-all --auto-fit-tables
   # Alternative (local Drive upload when not pushing figures to GitHub):
   gdocs mutate batch DOC_ID -f optimization/<project>/report_bundle/tab1_batch.json --tab t.0 --replace-all --auto-fit-tables
   ```
   *(Using `tab1_url_batch.json` / `tab2_url_batch.json` compiles `{"op": "insert-image", "image_url": ...}` strictly on `docs.googleapis.com`, guaranteeing 100% visible embedded screenshots with zero `drive.googleapis.com` rate-limit failures!)*
3. Create Tab 2 and populate the convergence plots, parameter trajectory, iteration change table, and rationale:
   ```bash
   gdocs mutate create-tab DOC_ID --title "Iteration Log & Rationale"
   gdocs mutate batch DOC_ID -f optimization/<project>/report_bundle/tab2_batch.json --tab TAB2_ID --replace-all --auto-fit-tables
   ```
4. Verify both tabs and fetch validated clickable UI links (`gdocs readonly list-tabs DOC_ID`, `gdocs readonly get-url DOC_ID`, `gdocs readonly get-url DOC_ID --tab TAB2_ID`).

## Verification & NDA Safety Gates

- **Zero Proprietary Leakage:** Never include proprietary foundry file paths, NDA model-card text, or host IPs in `tab1_summary.md` or Google Docs. Use clean generic process labels (e.g., `"65 nm CMOS GP"`, `"130 nm CMOS"`).
- **Complete Visual Coverage Gate:** Verify that (a) **every** modular sub-block has its own Virtuoso schematic screenshot embedded under its subsection, (b) at least one authentic **ADE L / ViVA** result graph is embedded in Section 4, and (c) all PNG files exist and exceed `10 KB`.
- **Two-Tab Audit:** Confirm `gdocs readonly list-tabs DOC_ID` reports both `"Summary & Verification Report"` and `"Iteration Log & Rationale"`, and always present clickable `https://docs.google.com/document/d/...` URLs.
- **No Destructive Deletes:** Never call `gdocs mutate delete-doc` or share documents publicly unless explicitly instructed by the user.
