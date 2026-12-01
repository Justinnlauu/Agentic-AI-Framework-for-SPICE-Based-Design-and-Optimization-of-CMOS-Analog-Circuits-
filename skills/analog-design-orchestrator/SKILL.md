---
name: analog-design-orchestrator
description: "Coordinate end-to-end SPICE-based CMOS analog circuit design and optimization on top of virtuoso-bridge-lite. TRIGGER when the user asks to design, size, verify, optimize, or back-annotate a CMOS analog circuit (such as a current mirror, OTA, op-amp, comparator, or bandgap) in Virtuoso/Spectre using a closed-loop workflow."
---

# Analog Design Orchestrator (Two-Loop Workflow)

Coordinate SPICE-based CMOS analog design by separating fast standalone Spectre exploration from golden Virtuoso schematic/CDF truth. Never skip verification gates or overwrite existing user designs without authorization.

## Two-Loop Procedure

1. **Step 0 — Spec & PDK Grounding**: Load [`analog-pdk-grounding`](../analog-pdk-grounding/SKILL.md). Confirm target specs (`spec.yaml`) and inspect the live PDK (`analog-agent discover-pdk`) so device cells, terminal order, editable CDF names, and legal grids are measured—never guessed.
2. **Steps 1–2 — Topology, Deck Split & 3-Gate Verification**: Load [`analog-circuit-verify`](../analog-circuit-verify/SKILL.md). Build/export the golden schematic (or curated standalone deck), split `raw/` vs `dut/`/`tb/`/`runs/` using the built-in [`netlist`](../netlist/SKILL.md) skill, and pass all three verification gates (structural lint/`schCheck`, `dcOp` operating-point smoke check, testbench sanity).
3. **Steps 3–4 — Multi-Fidelity Simulation & Deterministic Analysis**: Load [`analog-measure-analyze`](../analog-measure-analyze/SKILL.md). Run standalone Spectre (`+preset=ax`, `save=selected`) via `analog-agent eval` / `sensitivity` and read the structured `AnalysisDigest` (DC OP table + signed Spec Margin Vector).
4. **Steps 5–6 — Hybrid Sizing, Parallel Sensitivity & Experiment Logging**: Load [`analog-sizing-iterate`](../analog-sizing-iterate/SKILL.md).
   - Fix operating-region violations (cutoff/triode) first using DC OP physics rationale.
   - Run `analog-agent sensitivity` (`SpectrePool` parallel batch) to observe local metric sensitivities before making coupled jumps.
   - Once all devices are in saturation and near spec, optionally invoke `analog-agent optimize` (`coordinate`, `scipy`, or `turbo` per [`optimizer`](../optimizer/SKILL.md)).
   - Every iteration MUST record a clear physical `--rationale` in `optimization/<project>/iterations.jsonl`. Roll back (`analog-agent rollback`) on regressions.
   - **Topology escalation**: If sizing hits a physical wall (e.g., 2T current mirror cannot simultaneously meet high `r_out_dc_ohm` and low `v_out_min_v`), escalate to a richer topology (e.g., `current_mirror_cascode`) instead of looping forever.
5. **Step 7 — Outer-Loop CDF Back-Annotation & Signoff**: Push winning parameters back into Virtuoso with `analog-agent backannotate ... --verify-sim` so real PDK CDF callbacks execute (`ad/as/pd/ps/fingers`) and verify GUI-equivalent electrical performance in `+preset=aps` (and Maestro PVT/Monte Carlo when authorized). Generate the visual report with `analog-agent report`.

## Safety & Repository Boundaries

- Keep all live PDK profiles, raw exported netlists, simulation outputs, and `iterations.jsonl` strictly inside gitignored `optimization/<project>/`. Never commit foundry PDK paths or model decks.
- On a shared Virtuoso CIW, pass `--guard` on live Virtuoso commands and follow [`skills/virtuoso/references/shared-ciw-dialogs.md`](../virtuoso/references/shared-ciw-dialogs.md).
- Always state separately what was verified offline vs. on live Cadence/PDK hardware.
