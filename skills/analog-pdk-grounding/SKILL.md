---
name: analog-pdk-grounding
description: "Step 0 of CMOS analog design: define a machine-readable DesignSpec contract for any analog circuit and inspect a live Virtuoso PDK (e.g., TSMC 65nm, SilTerra 130nm) to discover multi-flavor MOS cells, passives, symbol pins, editable CDF parameters, and legal grids."
---

# Analog PDK Grounding & Spec Contract (Step 0)

Never hardcode commercial foundry cell names, terminal orders, or CDF parameter names from memory. Inspect the target Virtuoso session first and persist discovered metadata strictly inside a gitignored `optimization/<project>/` directory.

## Workflow

1. **Check bridge health (read-only)**:
   ```bash
   virtuoso-bridge doctor
   ```
   On shared Linux accounts with multiple running Virtuoso sessions, inspect processes first and select a dedicated profile (`-p <profile>`) per [`skills/virtuoso/references/connection.md`](../virtuoso/references/connection.md).

2. **Initialize the project spec contract** (supports built-in `current_mirror_2t` / `current_mirror_cascode` or **any** custom block name such as `ota_5t`, `opamp_2stage`, `tia_siso`, `la_cm_stage`):
   ```bash
   analog-agent init-project optimization/<project> \
     --circuit ota_5t \
     --pdk silterraC13 \
     --vdd 1.2
   ```
   Edit `optimization/<project>/spec.yaml` to configure `parameters` (with `cdf_targets` like `"MN_INP@nm_hpl:wf"` or `"R_F1:r"`), `device_roles`, `metric_extractors` (see [`analog-measure-analyze`](../analog-measure-analyze/references/psf-extractors.md)), `constraints`, and `objective_metric`.

3. **Discover live libraries and candidate PDK cells** (read-only):
   ```bash
   virtuoso-bridge eval 'mapcar(lambda((l) l~>name) ddGetLibList())'
   virtuoso-bridge eval 'mapcar(lambda((c) c~>name) ddGetObj("<pdkLib>")~>cells)'
   ```

4. **Introspect editable CDF parameters and symbol pins** (including multi-threshold flavors via repeatable `--device ALIAS=CELL`):
   ```bash
   analog-agent discover-pdk optimization/<project> \
     --lib silterraC13 \
     --nmos nm_hp \
     --pmos pm_hpl \
     --device nm_hpl=nm_hpl \
     --corner tt
   ```
   Inspect `optimization/<project>/pdk_profile.json`:
   - Confirm `terminals` order (typically `D G S B`).
   - Confirm `shorthand_map` across kits: TSMC commonly locks `nf` as read-only and uses `fingers`/`w`/`l`; SilTerra/PAS uses `fingerWidth`, `numFinger`, `fingerLength` (and `PasCdfFormInit`).
   - Confirm `width_is_per_finger`, `grid_m`, and `min_l_m` / `min_w_m` bounds match the process node.

## Rules

- Never commit `pdk_profile.json`, model include paths, or foundry files to git.
- Do not guess PDK model card paths or sections—obtain them from the user's ADE setup or from a real Virtuoso netlist export (`analog-agent export-and-split`).
