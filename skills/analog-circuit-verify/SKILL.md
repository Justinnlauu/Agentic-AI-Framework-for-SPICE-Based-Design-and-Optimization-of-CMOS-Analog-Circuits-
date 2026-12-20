---
name: analog-circuit-verify
description: "Steps 1-2 of CMOS analog design: build or export any Virtuoso schematic, split clean DUT/testbench/run Spectre decks, and pass the 3-Gate Pre-Flight Verification stack (structural schCheck + multi-bench netlist linter + role-aware dcOp smoke check) before running optimization."
---

# Circuit Creation, Deck Split & 3-Gate Verification (Steps 1–2)

Ensure the circuit topology, terminal polarity, PDK CDF callbacks, and role-aware DC operating point are all valid before spending compute on sweeps or optimization.

## Step 1: Build Topology-Faithful Golden Schematic & Split Clean Decks

1. **Create or inspect the Virtuoso schematic**:
   - When drawing a new schematic or redrawing flat cells, load [`skills/analog-schematic-topology/SKILL.md`](../analog-schematic-topology/SKILL.md) (`TopologySchematicBuilder`) so `VDD`/`VSS` rails, vertical transistor stacks, symmetric pairs, and horizontal series passives match the true circuit topology (`0` `schCheck` errors and `0` warnings).
   - For built-in current mirrors, `analog-agent build-schematic` can also be used directly. Pass `--replace` **only** with explicit user authorization.

2. **Export golden netlist and split `raw/` → `dut/` + `tb/` + `runs/`**:
   ```bash
   analog-agent export-and-split optimization/<project> \
     --lib <workLib> \
     --cell <cellName>
   ```
   Follow [`skills/netlist/SKILL.md`](../netlist/SKILL.md) rules:
   - Never edit `raw/input.scs` in place.
   - Keep `netlist/dut/*.scs` pure (`subckt` + explicit `// MOS terminal order: D G S B` comment; zero supplies, probes, saves, or analyses) and reference it via `dut_netlist` in `spec.yaml`.
   - Keep supplies, stimulus, `dcOp`, `dcOpInfo`, `ac`/`stb`/`tran`/`noise`, and `saveOptions options save=selected` inside one or more `netlist/tb/*.scs` files listed in `tb_netlists`.
   - Declare tunable `parameters` **once** at the top of `netlist/runs/run_base.scs` (`run_netlist`).

## Step 2: 3-Gate Pre-Flight Verification

Run the automated verifier across all configured DUT and testbench files:
```bash
analog-agent verify optimization/<project> --mode ax
```

All three gates must pass before entering the sizing loop:
- **Gate 2A (Structural)**: `schCheck` reports `0` errors on the Virtuoso schematic, and `check_spectre_netlist.py` reports `0` structural errors on every configured `--mode dut` and `--mode tb` file.
- **Gate 2B (Role-Aware DC OP Smoke Gate)**: `sim_ok == true`, `dcOpInfo.info` parses cleanly, and `digest.transistors` confirms expected devices are present (checking active devices for bias continuity and $\min(|V_{DS}| - |V_{DS,\text{sat}}|) \ge 50\text{ mV}$ saturation headroom while allowing standby clamps/switches declared with `expected_region: cutoff` in `device_roles`).
- **Gate 2C (Testbench Integrity)**: Stimulus polarity, AC/STB loop probe orientation, load impedance, and `save=selected` signals match every `metric_extractors` entry in `spec.yaml`.
