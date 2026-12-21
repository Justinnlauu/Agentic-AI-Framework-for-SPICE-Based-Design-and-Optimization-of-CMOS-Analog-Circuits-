---
name: analog-hierarchical-modular
description: "Decompose complex CMOS analog circuits (N_MOS >= 6, Tier 2-3, or multi-stage amplifiers/bandgaps/TIAs) into clean, reusable functional sub-blocks with leaf Virtuoso schematics, auto-generated symbols, top-level hierarchical assembly, and modular Spectre subcircuits. TRIGGER whenever building or refactoring a multi-stage or complex analog circuit so every stage can be read, probed, and verified independently."
---

# Hierarchical Modular Analog Circuit Design (`analog-hierarchical-modular`)

As analog circuits grow past a single primitive stage, flat sheets become cluttered and hard to debug. Decompose complex circuits into **functional sub-blocks**, build each leaf block with textbook layout + a clean box symbol, and assemble them left-to-right into a readable top-level hierarchical schematic and modular Spectre subcircuit tree.

## When to Modularize (Complexity Gate)

| Circuit Complexity | Examples | Recommended Structure |
| :--- | :--- | :--- |
| **Simple Primitive** (`N_MOS <= 5`, Tier 1, 1 stage) | 2T Current Mirror, Common-Source Amp, 5T Diff Pair | Single flat sheet via [`analog-schematic-topology`](../analog-schematic-topology/SKILL.md). |
| **Multi-Stage / Complex** (`N_MOS >= 6`, Tier 2–3, `>= 2` stages) | Miller Op-Amp (7 MOS + RC), Telescopic OTA (9 MOS), Folded-Cascode OTA (11 MOS), Bandgap Ref (8 MOS + 2 BJT + 4 R), Broadband TIA (core + FB + buffer), Optical RX | **Mandatory modular hierarchy**: 3–5 functional leaf cells (`schematic` + `symbol`) + 1 left-to-right top-level cell + `dut/blocks/*.scs` Spectre hierarchy. |

## Standard Functional Decomposition Patterns

1. **Two-Stage Miller Op-Amp (`miller_opamp`):**
   - `I_DIFF_IN` (`diff_in`): 5T NMOS diff pair + active PMOS mirror + tail source (`VINP, VINN, VBN -> N_STG1`), targeting $A_{v1} = g_{m1}(r_{o2} \parallel r_{o4}) \ge 35\text{ dB}$.
   - `I_COMP` (`comp`): Isolated Miller RC pole-split + RHP-zero nulling module (`C_C, R_Z` bridging `N_STG1 <-> VOUT`), targeting $R_z \approx 1/g_{m6}$ and phase margin $\text{PM} \ge 60^\circ$.
   - `I_CS_OUT` (`cs_out`): Class-A PMOS CS output stage + NMOS bias sink (`N_STG1, VBN -> VOUT`), targeting $A_{v2} \ge 25\text{ dB}$ ($A_{v,\text{tot}} \ge 60\text{ dB}$).
2. **Folded-Cascode OTA (`folded_cascode_ota`):**
   - `I_DIFF_IN` (NMOS input pair + tail) → `I_FOLD_CAS` (PMOS folding sources + cascode stack, $L \ge 180\text{ nm}$) → `I_NMOS_LOAD` (cascode NMOS current-mirror load).
3. **Bandgap Voltage Reference (`bandgap_ref`):**
   - `I_ERR_AMP` (feedback error amplifier, $A_v \ge 40\text{ dB}$) → `I_PMOS_BANK` (matched 1:1:1 long-channel PMOS mirror bank, $L \ge 500\text{ nm}$) → `I_BGR_CORE` (1:8 substrate PNP pair + PTAT/CTAT/output resistors targeting $V_{\text{REF}} = 1.20\text{ V} \pm 1\%$).
4. **Broadband Shunt-Feedback TIA (`shunt_feedback_tia`):**
   - `I_CORE_AMP` (inverting CMOS core) + `I_FB_PEAK` (`R_fb` + peaking `L_pk`) → `I_OUT_BUF` (wideband output buffer targeting $f_{-3\text{dB}} \ge 5\text{ GHz}$).

## Procedure (Bottom-Up Build & Verification)

1. **Generate Modular Plan, Block Diagram & Modular Spectre Subcircuits:**
   ```bash
   analog-agent build-modular benchmarks/tier2/miller_opamp \
     --output-dir optimization/modular_miller
   ```
   This emits:
   - `netlist/dut/blocks/<module>.scs` — one readable, reusable Spectre `subckt` per functional block.
   - `netlist/dut/<top>.scs` — clean structural top-level DUT instantiating the modules with explicit inter-stage probe nodes (`N_STG1`, `N_F1/N_F2`, `N_GP`, etc.).
   - `topology_diagram.png` — color-coded modular block diagram for review & Google Docs Tab 1.
2. **Build Live Virtuoso Hierarchy (`--lib` + `--virtuoso`):**
   ```bash
   analog-agent build-modular benchmarks/tier2/miller_opamp \
     --output-dir optimization/modular_miller \
     --virtuoso --lib <work_lib> --cell-prefix vb_mod_miller --guard -p <profile>
   ```
   The builder (`analog_agent/bridge/modular_builder.py`) executes strictly bottom-up:
   - Draws every leaf module's `schematic` via `TopologySchematicBuilder` (real orthogonal wires, inward mirror symmetry, `PasCdfFormInit` / PDK CDF callbacks).
   - Generates a clean textbook `symbol` view per leaf (inputs on left, outputs on right, `VDD` top, `VSS` bottom).
   - Runs `schCheck` + `dbSave` on **every leaf cell** (`0 errors, 0 warnings`).
   - Instantiates all leaf symbols left-to-right in the top-level schematic, connects supply rails + inter-stage buses + top I/O pins, and runs `schCheck` + `dbSave` (`0 errors, 0 warnings`).
3. **Verify Modular Decks & Capture Visual Evidence:**
   - Run Gate 2A lint (`check_spectre_netlist.py --mode dut`) on EVERY emitted `blocks/*.scs` and `<top>.scs` (`0 errors`).
   - Capture live Virtuoso PNGs of both leaf and top views via `capture_schematic_cell` and pass them into [`analog-gdocs-report`](../analog-gdocs-report/SKILL.md) (`--schematic-png`) so Tab 1 displays the full modular hierarchy!
