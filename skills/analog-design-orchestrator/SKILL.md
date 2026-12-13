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

1. **Step 0 — Spec & Multi-Device PDK Grounding**: Load [`analog-pdk-grounding`](../analog-pdk-grounding/SKILL.md). Initialize `spec.yaml` (`--circuit <block_name>`), declare `parameters` (`cdf_targets`), `device_roles`, `metric_extractors`, and `constraints`, and inspect live PDK devices (`analog-agent discover-pdk ... --device ALIAS=CELL`).
2. **Steps 1–2 — Topology-Faithful Schematic, Deck Split & 3-Gate Verification**: Load [`analog-schematic-topology`](../analog-schematic-topology/SKILL.md) when drawing or arranging schematics/symbols (`VDD` top, `VSS` bottom, left-to-right signal spine, `0` `schCheck` errors/warnings, PNG check). Load [`analog-circuit-verify`](../analog-circuit-verify/SKILL.md) to split `dut/`/`tb/`/`runs/` and pass all three pre-flight gates.
3. **Steps 3–4 — Multi-Fidelity Simulation & Universal PSF Analysis**: Load [`analog-measure-analyze`](../analog-measure-analyze/SKILL.md). Run standalone Spectre via `analog-agent eval` and inspect the `AnalysisDigest` (auto-discovered role-aware `TransistorOP` table + declarative AC/DC/Tran/Eye/Noise metrics + signed `SpecMargin` vector).
4. **Steps 5–6 — Universal 4-Tier Sizing, Parallel Sensitivity & Rollback Ledger**: Load [`analog-sizing-iterate`](../analog-sizing-iterate/SKILL.md) and its matching circuit-class playbook (`references/*.md`).
   - Repair DC operating-region violations (`role_ok == false`) first using universal $g_m/I_D$ physics.
   - Run `analog-agent sensitivity` (`SpectrePool`) to measure local metric elasticities and detect `pareto_conflicts` before coupled moves.
   - Refine inside the feasible basin with `analog-agent optimize` (`coordinate`, `scipy`, or `turbo`), log physical `--rationale` on every step, and `rollback` regressions. Escalate topology when `pareto_conflicts` prove a physical trade-off wall.
5. **Step 7 — Generic CDF Back-Annotation & Signoff**: Push winning parameters (`MOS` + `res`/`cap`/`ind` via `cdf_targets`) back into Virtuoso with `analog-agent backannotate ... --verify-sim` (`+preset=aps`), and generate `HISTORY.md` + the HTML review dashboard with `analog-agent report`.

## Safety & Repository Boundaries

- Keep all live PDK profiles, raw exported netlists, simulation outputs, and `iterations.jsonl` strictly inside gitignored `optimization/<project>/`. Never commit foundry PDK paths or model decks.
- On shared hosts/CIWs, isolate ports per project (`-p <profile>`), pass `--guard` on live Virtuoso commands, and follow [`skills/virtuoso/references/shared-ciw-dialogs.md`](../virtuoso/references/shared-ciw-dialogs.md).
- Always state separately what was verified offline vs. on live Cadence/PDK hardware.
