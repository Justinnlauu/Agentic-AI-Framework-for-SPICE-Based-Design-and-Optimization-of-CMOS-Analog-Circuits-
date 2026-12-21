---
name: analog-gdocs-report
description: "Generate structured two-tab Google Docs circuit verification reports (Tab 1: topology, schematic/block diagrams, spec table, and output waveform graphs; Tab 2: iteration-by-iteration parameter changes and engineering rationale) for every CMOS analog circuit built or optimized. TRIGGER after circuit signoff or whenever the user requests a clear per-circuit summary report in Google Docs."
---

# Analog Circuit Google Docs Reporting (`analog-gdocs-report`)

Produce a clear, publication-ready **two-tab Google Doc** for every CMOS analog circuit built or optimized by `analog-agent`, combining deterministic PSF waveform plots, modular topology diagrams, Virtuoso schematic captures, and the full iteration-by-iteration rationale ledger.

## Document Structure (2 Mandatory Tabs)

| Tab | Title | Required Contents |
| :--- | :--- | :--- |
| **Tab 1** | `Summary & Verification Report` | Executive convergence status (`SVS`, evals, `±5%` retention, active area, `Vds - Vdsat >= 40 mV`), modular circuit topology & inter-stage bus table, winning device sizing table, target vs. achieved specification table (nominal + golden `+aps`/PVT corners), transistor OP & Pelgrom matching summary, and **embedded high-DPI screenshots/graphs** (topology diagram, Virtuoso schematic capture, AC Bode / DC compliance waveforms, SVS convergence curve). |
| **Tab 2** | `Iteration Log & Rationale` | Complete iteration-by-iteration table (`Iter`, `Phase`, `Targeted Metric`, `Parameter Changes`, `SVS`, `Accepted?`, `Rationale`) plus an accepted-milestone engineering walkthrough explaining *why* each sizing move improved or regressed the circuit. |

## Procedure

### Step 1 — Generate the Local Report Bundle & Waveform Graphs

Run `analog-agent circuit-report` against the completed project directory inside gitignored `optimization/<project>/`:

```bash
analog-agent circuit-report optimization/<project> \
  --pdk-label "65 nm CMOS" \
  --schematic-png optimization/<project>/shots/top.png
```

This deterministically generates under `optimization/<project>/report_bundle/`:
- `tab1_summary.md` & `tab1_batch.json` — Tab 1 Summary & Verification Report (Markdown + atomic `gdocs mutate batch` JSON payload with bold-header tables and embedded figure PNG ops).
- `tab2_iterations.md` & `tab2_batch.json` — Tab 2 Iteration Log & Rationale (Markdown + atomic `gdocs mutate batch` JSON payload).
- `figures/topology_diagram.png` — Modular block diagram showing functional stages and inter-stage signal/feedback nets.
- `figures/bode_response.png` and/or `figures/dc_sweep.png` — High-DPI Spectre output waveform plots extracted directly from the winning iteration's PSF ASCII (`ac.ac`, `dcSweep.dc`, `dcTemp.dc`).
- `figures/svs_convergence.png` — Log-scale SVS convergence curve + final signed spec-margin bar chart.
- `report_manifest.json` — Machine-readable manifest listing Tab 1/2 Markdown/batch files and all figures.

### Step 2 — Publish Directly to a Two-Tab Google Doc

Invoke bare `gdocs` commands directly from the shell (so the signed-in plugin credentials and permission checks apply cleanly):

1. Create the pageless Google Doc and capture `DOC_ID`:
   ```bash
   gdocs mutate create --title "[Analog Agent] <circuit> — Circuit Report"
   ```
2. Rename Tab 1 (`t.0`) and populate all tables, text, and embedded PNG figures atomically:
   ```bash
   gdocs mutate rename-tab DOC_ID t.0 "Summary & Verification Report"
   gdocs mutate batch DOC_ID -f optimization/<project>/report_bundle/tab1_batch.json --tab t.0 --replace-all --auto-fit-tables
   ```
   *(If `drive.googleapis.com` hits a temporary per-minute quota on image uploads inside `tab1_batch.json`, populate Tab 1 text/tables first via `tab1_text_batch.json` — which uses only `docs.googleapis.com` — and then embed each PNG sequentially with `gdocs mutate insert-image-from-file DOC_ID <png_path> --tab t.0 --after "Figure N:"`.)*
3. Create Tab 2 and populate the complete iteration change table + engineering rationale:
   ```bash
   gdocs mutate create-tab DOC_ID --title "Iteration Log & Rationale"
   # Capture TAB2_ID from output (or `gdocs readonly list-tabs DOC_ID`)
   gdocs mutate batch DOC_ID -f optimization/<project>/report_bundle/tab2_batch.json --tab TAB2_ID --replace-all --auto-fit-tables
   ```
4. Verify tabs and fetch validated clickable UI links (`gdocs readonly list-tabs DOC_ID`, `gdocs readonly get-url DOC_ID`, and `gdocs readonly get-url DOC_ID --tab TAB2_ID`) and present both links to the user.

## Verification & NDA Safety Gates

- **Zero Proprietary Leakage:** Never include proprietary foundry file paths, NDA model-card text, or host IPs in `tab1_summary.md` or Google Docs. Use clean generic process labels (e.g., `"65 nm CMOS"`, `"130 nm CMOS"`).
- **Figure Integrity Gate:** Verify all figure PNGs exist and are non-empty (`> 10 KB`) before calling `insert-image-from-file`.
- **Two-Tab Audit:** Confirm `gdocs readonly list-tabs DOC_ID` reports both `"Summary & Verification Report"` and `"Iteration Log & Rationale"`, and always share the clickable `https://docs.google.com/document/d/...` URL.
- **No Destructive Deletes:** Never call `gdocs mutate delete-doc` or share documents publicly unless explicitly instructed by the user.
