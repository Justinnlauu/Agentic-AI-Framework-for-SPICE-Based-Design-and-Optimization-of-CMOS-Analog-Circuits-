---
name: analog-pdk-grounding
description: "Step 0 of CMOS analog design: define a machine-readable DesignSpec contract and inspect a live Virtuoso PDK (e.g., TSMC 65nm) to discover real cell names, symbol pins, editable CDF parameters, and legal grids before creating schematics or netlists."
---

# Analog PDK Grounding & Spec Contract (Step 0)

Never hardcode commercial foundry cell names, terminal orders, or CDF parameter names from memory. Inspect the target Virtuoso session first and persist discovered metadata strictly inside a gitignored `optimization/<project>/` directory.

## Workflow

1. **Check bridge health (read-only)**:
   ```bash
   virtuoso-bridge doctor
   ```
   If unconfigured, follow [`skills/virtuoso/references/connection.md`](../virtuoso/references/connection.md).

2. **Initialize the project spec contract**:
   ```bash
   analog-agent init-project optimization/<project> \
     --circuit current_mirror_2t \
     --polarity nmos \
     --pdk tsmc65 \
     --vdd 1.2 \
     --i-ref 50u \
     --ratio 1.0
   ```
   Edit `optimization/<project>/spec.yaml` to match the user's exact hard constraints (`op`, `target`, `hard: true`) and optimization objective (`objective_metric`, `objective_sense`).

3. **Discover live libraries and candidate MOS cells** (read-only):
   ```bash
   virtuoso-bridge eval 'mapcar(lambda((l) l~>name) ddGetLibList())'
   virtuoso-bridge eval 'mapcar(lambda((c) c~>name) ddGetObj("<pdkLib>")~>cells)'
   ```
   Use [`skills/search/SKILL.md`](../search/SKILL.md) (`unified_search`) if an offline index is available.

4. **Introspect editable CDF parameters and symbol pins**:
   ```bash
   analog-agent discover-pdk optimization/<project> \
     --lib <pdkLib> \
     --nmos <nmosCell> \
     --pmos <pmosCell> \
     --corner tt
   ```
   Inspect the resulting `optimization/<project>/pdk_profile.json`:
   - Confirm `terminals` order (typically `D G S B`).
   - Confirm `shorthand_map` (commercial TSMC PDKs commonly lock `nf` as read-only and require `fingers`, and may treat `w` as total width or per-finger width—check `width_is_per_finger` and the raw `editable_cdf` prompts).
   - Confirm `grid_m` and `min_l_m` / `min_w_m` bounds match the process node.

## Rules

- Never commit `pdk_profile.json`, model include paths, or foundry files to git.
- Do not guess PDK model card paths—obtain them either from the user's lab setup or from a real Virtuoso netlist export (`analog-agent export-and-split`).
