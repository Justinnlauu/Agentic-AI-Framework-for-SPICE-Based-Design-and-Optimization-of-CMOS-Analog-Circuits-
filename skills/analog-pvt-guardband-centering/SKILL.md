---
name: analog-pvt-guardband-centering
description: "Compute worst-case PVT corner (tt/+aps, ss/85C, ff/-40C) and +/-5% lithographic metric drift vectors, then automatically guardband nominal spec targets so fast single-corner nominal optimization converges to 100% multi-corner-passing silicon. TRIGGER after nominal convergence when tightening a circuit for full PVT corner signoff or high sensitivity retention."
---

# Dynamic Nominal-to-PVT Guardband Auto-Centering (`analog-pvt-guardband-centering`)

Bridge fast 1-run nominal SPICE sizing and full multi-corner (`tt/+aps`, `ss/85 °C`, `ff/-40 °C`) tapeout signoff without multiplying inner-loop Spectre evaluations by $N_{\text{corners}}$. Implemented in [guardband.py](../../analog_agent/optimizer/guardband.py) and exposed via `analog-agent guardband-check`.

## Guardband Shift Formulation

Given a converged or near-converged nominal operating point $M_{\text{nom}}$ and a sparse 3-corner evaluation set $\{M_c\}_{c \in \{\text{tt}, \text{ss/85C}, \text{ff/-40C}\}}$:

| Constraint Direction | Measured Worst-Case Corner Drift $\Delta_m$ | Guardbanded Nominal Target $T_m^{\text{guard}}$ |
| :--- | :--- | :--- |
| Lower bound ($M \ge T_m$, e.g. `gain_db >= 60 dB`, `phase_margin_deg >= 60 deg`) | $\Delta_m = \max\!\left(0,\; M_{\text{nom}} - \min_c M_c\right)$ | $T_m^{\text{guard}} = T_m + \gamma \cdot \Delta_m$ |
| Upper bound ($M \le T_m$, e.g. `p_dc_w <= 600 uW`, `peaking_db <= 1.5 dB`) | $\Delta_m = \max\!\left(0,\; \max_c M_c - M_{\text{nom}}\right)$ | $T_m^{\text{guard}} = T_m - \gamma \cdot \Delta_m$ |

With safety factor $\gamma = 1.12$ (`+12%` cushion), re-running `PhysicsGuidedOptimizer` for `5–10` fast nominal iterations against $T_m^{\text{guard}}$ shifts the nominal design center (e.g. raising nominal `gain_db` from `59.3 dB` to `62.2 dB` and `phase_margin_deg` from `60.8°` to `68.5°` via RHP-zero `R_z` + channel-length co-scaling) so **`ss/85 °C` and `ff/-40 °C` pass simultaneously (`3/3` PVT corners `SVS = 0.0000`)**.

## Workflow Procedure

1. **Nominal Baseline & Corner Audit:** Run `analog-agent signoff` and evaluate the 3 golden corners (`tt/+aps`, `ss/85 °C`, `ff/-40 °C`).
2. **Compute Guardbanded Spec (`guardband-check`):**
   ```bash
   analog-agent guardband-check optimization/<project> \
     --corners-json optimization/t65_corners/tsmc65_corners_summary.json \
     --safety-factor 1.12 \
     --emit-spec optimization/<project>_guarded/spec.yaml
   ```
3. **Fast Guardbanded Re-Centering:** Run nominal optimization on the emitted `spec.yaml`, then re-verify all 3 PVT corners and `±5%` width retention (`analog-agent health-audit`).

## Verification Gate

- **Multi-Corner Signoff Gate:** Confirm `all_corners_passed == true` (`SVS == 0.0000` across `tt/+aps`, `ss/85 °C`, and `ff/-40 °C`), `min_sat_margin_v` satisfied across all corners, and `retention_rate == 1.0`.
