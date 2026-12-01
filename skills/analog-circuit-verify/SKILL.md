---
name: analog-circuit-verify
description: "Steps 1-2 of CMOS analog design: create or export a Virtuoso schematic, split clean DUT/testbench/run Spectre decks, and pass the 3-Gate Pre-Flight Verification stack (structural schCheck + netlist linter + dcOp operating-point smoke check) before running optimization."
---

# Circuit Creation & 3-Gate Verification (Steps 1–2)

Ensure the circuit topology, terminal polarity, PDK CDF callbacks, and DC operating point are all valid before spending compute on sweeps or optimization.

## Step 1: Build Golden Schematic & Split Clean Decks

1. **Create schematic in Virtuoso** (uses `create()`, applies initial PDK CDF callbacks via `set_instance_params`, runs `schCheck` + `dbSave`):
   ```bash
   analog-agent build-schematic optimization/<project> \
     --lib <workLib> \
     --cell <cellName> \
     --guard
   ```
   Pass `--replace` **only** with explicit authorization to overwrite an existing schematic view.

2. **Export golden netlist and split `raw/` → `dut/` + `tb/` + `runs/`**:
   ```bash
   analog-agent export-and-split optimization/<project> \
     --lib <workLib> \
     --cell <cellName>
   ```
   Follow [`skills/netlist/SKILL.md`](../netlist/SKILL.md) rules:
   - Never edit `raw/input.scs` in place.
   - Keep `netlist/dut/*.scs` pure (only `subckt`, explicit `// MOS terminal order: D G S B` comment; zero supplies, probes, saves, or analyses).
   - Keep supplies, probes, `dcOp`, `dcOpInfo`, `dcSweep`, `ac_zout`, and `saveOptions options save=selected` inside `netlist/tb/`.
   - Declare tunable `parameters` **once** at the top of `netlist/runs/run_base.scs` (Spectre 21.1 does not re-evaluate dependent parameters after an `include`, and rejects `-param X=Y`).

## Step 2: 3-Gate Pre-Flight Verification

Run the automated verifier:
```bash
analog-agent verify optimization/<project> --mode ax
```

All three gates must pass before entering the sizing loop:
- **Gate 2A (Structural)**: `schCheck` reports 0 errors on the Virtuoso schematic, and `skills/netlist/scripts/check_spectre_netlist.py` reports 0 structural errors on both `--mode dut` and `--mode tb`.
- **Gate 2B (DC OP Smoke Gate)**: `sim_ok == true`, `dcOpInfo.info` parses cleanly, and all expected mirror transistors appear in `digest.transistors` with non-zero drain currents.
- **Gate 2C (Testbench Integrity)**: Output bias node, reference current polarity (NMOS sink vs. PMOS source), and `save=selected` signals match the intended circuit measurements.
