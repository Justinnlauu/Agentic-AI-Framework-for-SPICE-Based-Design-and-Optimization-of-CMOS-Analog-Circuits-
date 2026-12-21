---
name: analog-design-orchestrator
description: "Coordinate end-to-end SPICE-based CMOS analog circuit design and optimization on top of virtuoso-bridge-lite. TRIGGER when the user asks to design, draw, size, verify, optimize, or back-annotate any CMOS analog circuit (current mirror, CS/diff-pair, OTA, op-amp, TIA, limiting amplifier, comparator, or bandgap) in Virtuoso/Spectre."
---

# Analog Design Orchestrator (Two-Loop Workflow)

Coordinate SPICE-based CMOS analog design across **any** circuit topology by separating fast standalone Spectre inner-loop exploration from golden Virtuoso schematic/CDF truth. Never skip verification gates or overwrite existing user designs without authorization.

## Choose the Entry Mode First

- **Mode A — Greenfield Spec → Schematic → Sizing**: Start at **Step 0**, draw a topology-faithful schematic (`analog-schematic-topology`), export/split decks, verify, size, and back-annotate.
- **Mode B — Existing Virtuoso Schematic → Parameterize & Optimize**: Inspect the existing cell (`client.schematic.read`), initialize `spec.yaml` (`analog-pdk-grounding`), run `export-and-split` (`analog-circuit-verify`), then iterate sizing (`analog-measure-analyze` + `analog-sizing-iterate`) and `backannotate` winning `cdf_targets`.
- **Mode C — Standalone `.scs` Netlist Optimization (No Virtuoso GUI Required)**: Initialize `spec.yaml` + `netlist/{dut,tb,runs}/`, verify with `analog-agent verify`, and run Steps 3–6 using standalone Spectre (`SpectreSimulator` / `SpectrePool`).

## Two-Loop Procedure

1. **Step 0 — Spec, PDK Grounding & First-Principles $g_m/I_D$ Init**: Load [`analog-pdk-grounding`](../analog-pdk-grounding/SKILL.md) to initialize `spec.yaml` and inspect live PDK devices (`analog-agent discover-pdk ... --device ALIAS=CELL`). Load [`analog-gm-id-design`](../analog-gm-id-design/SKILL.md) (`analog-agent synthesize-init`) to synthesize a physics-grounded initial operating point directly from `spec.yaml`.
2. **Steps 1–2 — Topology-Faithful / Modular Schematic, Deck Split & 3-Gate Verification**: Load [`analog-schematic-topology`](../analog-schematic-topology/SKILL.md) for single-stage primitives, or [`analog-hierarchical-modular`](../analog-hierarchical-modular/SKILL.md) (`analog-agent build-modular`) whenever `N_MOS >= 6` or Tier 2–3 to decompose complex circuits into readable leaf schematics + symbols + hierarchical top-level assembly (`0` `schCheck` errors/warnings, PNG check). Load [`analog-circuit-verify`](../analog-circuit-verify/SKILL.md) to split `dut/`/`tb/`/`runs/` and pass all three pre-flight gates.
3. **Steps 3–4 — Multi-Fidelity Simulation & Universal PSF Analysis**: Load [`analog-measure-analyze`](../analog-measure-analyze/SKILL.md). Run standalone Spectre via `analog-agent eval` and inspect the `AnalysisDigest` (auto-discovered role-aware `TransistorOP` table + declarative AC/STB/DC/Tran/Eye/Noise metrics + signed `SpecMargin` vector + physical health).
4. **Steps 5–6 — Physics-Guided Sizing, Domain Skills & Rollback Ledger**: Load [`analog-sizing-iterate`](../analog-sizing-iterate/SKILL.md) alongside domain skills as needed:
   - Stability, Miller $R_z$/$C_c$, cascode bias stacks & TIA peaking: [`analog-stability-compensation`](../analog-stability-compensation/SKILL.md).
   - Sub-1V bandgap voltage trimming, TC ratio & PSRR: [`analog-bandgap-reference`](../analog-bandgap-reference/SKILL.md).
   - Pelgrom mismatch, thermal/$1/f$ noise & area efficiency: [`analog-noise-matching`](../analog-noise-matching/SKILL.md).
   - Multi-trial benchmarking, ablations & statistical thesis reporting: [`analog-campaign-benchmark`](../analog-campaign-benchmark/SKILL.md).
   - Repair DC operating-region violations (`role_ok == false`) first, run `analog-agent sensitivity`, refine with `analog-agent optimize`, and `rollback` regressions.
5. **Step 7 — Nominal Signoff, Generic CDF Back-Annotation & Two-Tab Google Docs Reporting**: Run `analog-agent signoff optimization/<project> --pct 5.0`, push winning parameters (`MOS` + `res`/`cap`/`ind` via `cdf_targets`) back into Virtuoso with `analog-agent backannotate ... --verify-sim` (`+preset=aps`), generate `HISTORY.md` + HTML dashboard (`analog-agent report`), and load [`analog-gdocs-report`](../analog-gdocs-report/SKILL.md) (`analog-agent circuit-report ... --publish-gdocs`) to publish a 2-tab Google Doc (Tab 1: topology, schematic/waveform figures & spec summary; Tab 2: full iteration log & rationale).

## Safety & Repository Boundaries

- Keep all live PDK profiles, raw exported netlists, simulation outputs, and `iterations.jsonl` strictly inside gitignored `optimization/<project>/`. Never commit foundry PDK paths or model decks.
- On shared hosts/CIWs, isolate ports per project (`-p <profile>`), pass `--guard` on live Virtuoso commands, and follow [`skills/virtuoso/references/shared-ciw-dialogs.md`](../virtuoso/references/shared-ciw-dialogs.md).
- Always state separately what was verified offline vs. on live Cadence/PDK hardware.
