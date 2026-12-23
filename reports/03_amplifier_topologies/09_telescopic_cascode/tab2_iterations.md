# suite_09_telescopic_cascode — Iteration Log & Engineering Rationale

Total Optimization Iterations: 8 | Accepted Improvements: 5 (62%) | Post-Signoff Probes: 4 | Best Iteration: #5 (SVS = 0.0000)

## 1. Convergence & Parameter Evolution Overview

### Figure 1: Optimization SVS Convergence & Spec Compliance Margins
*Closed-loop trajectory across 8 evaluations and final hard specification margins.*

![Figure 1: Optimization SVS Convergence & Spec Compliance Margins](figures/svs_convergence.png)

### Figure 2: Design Parameter Evolution Across Iterations
*Normalized trajectory (% of parameter bounds) of the top varied sizing and bias variables across closed-loop optimization.*

![Figure 2: Design Parameter Evolution Across Iterations](figures/param_trajectory.png)

### Phase-by-Phase Strategy Efficiency

| Phase | Evals | Accepted (Best) | Best SVS Reached |
| :--- | :--- | :--- | :--- |
| `smoke` | 1 | 1 | 2.6549 |
| `physics` | 6 | 4 | 0.0000 |
| `signoff` | 4 | 1 | 0.0000 |
| `optimizer` | 1 | 0 | 0.6362 |

## 2. Complete Iteration-by-Iteration Change Table

| Iter | Phase | Targeted Metric | Parameter Changes | SVS | Delta SVS | Status | Engineering Rationale |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `smoke` | `fom_gbw_per_mw` | `l_in=280n; l_pload=480n; v_bn=445m; v_bncas=740m ...` | 2.6549 | baseline | **BEST** | Initial nominal baseline evaluation |
| 2 | `physics` | `min_sat_margin_v` | `v_bn: 445m -> 430m; v_bncas: 740m -> 750m; v_bp: 680m -> 705m; v_bpcas: 430m -> 450m` | 1.9885 | -0.6664 | **BEST** | Cascode stability/headroom skill: measured-Vth (Vtn=0.39V, Vtp=0.32V) bias stack centering |
| 3 | `physics` | `min_sat_margin_v` | `v_bncas: 750m -> 755m; v_bp: 705m -> 715m; v_bpcas: 450m -> 455m` | 2.1250 | +0.1366 | **rejected** | Cascode stability/headroom skill: measured-Vth (Vtn=0.39V, Vtp=0.32V) bias stack centering |
| 4 | `physics` | `min_sat_margin_v` | `v_bn: 430m -> 395m` | 0.0000 | -1.9885 | **BEST** | MP_LD1 violates saturation (MP_LD1 left saturation: in triode (region=1, Vds=-0.2422, Vdsat=-0.2798).): relieve excess stack current (low... |
| 5 | `physics` | `min_sat_margin_v` | `v_bpcas: 450m -> 425m` | 0.0000 | +0.0000 | **rejected** | Holistic headroom polish: lower v_bpcas (-25 mV) to give MP_LD1 more Vsd cushion |
| 6 | `physics` | `fom_gbw_per_mw` | `w_in: 24u -> 20.16u; w_ncas: 18u -> 15.12u; w_pcas: 24u -> 20.16u; w_pload: 10u -> 8.4u ...` | 0.0000 | +0.0000 | **BEST** | Holistic area compression: co-scale widths by 0.84x to reduce active gate area (69.6 um^2) & parasitic Cgs |
| 7 | `physics` | `min_sat_margin_v` | `v_bpcas: 425m -> 445m` | 0.0000 | +0.0000 | **BEST** | Holistic headroom polish: raise v_bpcas (+20 mV) to expand MP_CAS1 Vsd cushion |
| 8 | `signoff` | `nominal_signoff_retention` | `w_in: 20.16u -> 21.17u; w_ncas: 15.12u -> 15.88u; w_pcas: 20.16u -> 21.17u; w_pload: 8.4u -> 8.82u ...` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_+5pct |
| 9 | `signoff` | `nominal_signoff_retention` | `w_in: 20.16u -> 19.15u; w_ncas: 15.12u -> 14.37u; w_pcas: 20.16u -> 19.15u; w_pload: 8.4u -> 7.98u ...` | 0.0000 | +0.0000 | **BEST** | signoff_sensitivity_-5pct |
| 10 | `optimizer` | `fom_gbw_per_mw` | `l_in: 280n -> 320n; l_pload: 480n -> 540n; v_bn: 395m -> 420m; v_bp: 705m -> 680m ...` | 0.6362 | +0.6362 | **rejected** | Holistic area & headroom polish: compress active gate area <= 40.5 um^2 while keeping Vds-Vdsat > 72 mV |
| 11 | `signoff` | `nominal_signoff_retention` | `w_in: 20.16u -> 21.17u; w_ncas: 15.12u -> 15.88u; w_pcas: 20.16u -> 21.17u; w_pload: 8.4u -> 8.82u ...` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_+5pct |
| 12 | `signoff` | `nominal_signoff_retention` | `w_in: 20.16u -> 19.15u; w_ncas: 15.12u -> 14.37u; w_pcas: 20.16u -> 19.15u; w_pload: 8.4u -> 7.98u ...` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_-5pct |

## 3. Accepted Milestone Engineering Walkthrough

### Iteration 1 (SVS = 2.6549, Hard Specs Passed: 4/6)
- **Targeted Metric:** `fom_gbw_per_mw`
- **Parameter Update:** `l_in`: `init` -> `280n`, `l_pload`: `init` -> `480n`, `v_bn`: `init` -> `445m`, `v_bncas`: `init` -> `740m`, `v_bp`: `init` -> `680m`, `v_bpcas`: `init` -> `430m`
- **Rationale:** Initial nominal baseline evaluation
- **Remaining Gaps:** `gain_db` (50.43 dB vs >= 55 dB), `min_sat_margin_v` (-62.9 mV vs >= 40.0 mV)

### Iteration 2 (SVS = 1.9885, Hard Specs Passed: 4/6)
- **Targeted Metric:** `min_sat_margin_v`
- **Parameter Update:** `v_bn`: `445m` -> `430m`, `v_bncas`: `740m` -> `750m`, `v_bp`: `680m` -> `705m`, `v_bpcas`: `430m` -> `450m`
- **Rationale:** Cascode stability/headroom skill: measured-Vth (Vtn=0.39V, Vtp=0.32V) bias stack centering
- **Remaining Gaps:** `gain_db` (52.34 dB vs >= 55 dB), `min_sat_margin_v` (-37.6 mV vs >= 40.0 mV)

### Iteration 4 (SVS = 0.0000, Hard Specs Passed: 6/6)
- **Targeted Metric:** `min_sat_margin_v`
- **Parameter Update:** `v_bn`: `430m` -> `395m`
- **Rationale:** MP_LD1 violates saturation (MP_LD1 left saturation: in triode (region=1, Vds=-0.2422, Vdsat=-0.2798).): relieve excess stack current (lower v_bn) or widen headroom-limited device to restore Vds - Vdsat >= 50 mV. (v_bn: 430m -> 395m)
- **Remaining Gaps:** None — all hard specifications met!

### Iteration 6 (SVS = 0.0000, Hard Specs Passed: 6/6)
- **Targeted Metric:** `fom_gbw_per_mw`
- **Parameter Update:** `w_in`: `24u` -> `20.16u`, `w_ncas`: `18u` -> `15.12u`, `w_pcas`: `24u` -> `20.16u`, `w_pload`: `10u` -> `8.4u`, `w_tail`: `28u` -> `23.52u`
- **Rationale:** Holistic area compression: co-scale widths by 0.84x to reduce active gate area (69.6 um^2) & parasitic Cgs
- **Remaining Gaps:** None — all hard specifications met!

### Iteration 7 (SVS = 0.0000, Hard Specs Passed: 6/6)
- **Targeted Metric:** `min_sat_margin_v`
- **Parameter Update:** `v_bpcas`: `425m` -> `445m`
- **Rationale:** Holistic headroom polish: raise v_bpcas (+20 mV) to expand MP_CAS1 Vsd cushion
- **Remaining Gaps:** None — all hard specifications met!

## 4. Key Trade-Offs Observed in Rejected Probes

- **Iter 3 (`min_sat_margin_v`):** Moving `v_bncas` (750m -> 755m), `v_bp` (705m -> 715m), `v_bpcas` (450m -> 455m) regressed SVS to 2.1250 — Cascode stability/headroom skill: measured-Vth (Vtn=0.39V, Vtp=0.32V) bias stack centering
- **Iter 5 (`min_sat_margin_v`):** Moving `v_bpcas` (450m -> 425m) regressed SVS to 0.0000 — Holistic headroom polish: lower v_bpcas (-25 mV) to give MP_LD1 more Vsd cushion
- **Iter 10 (`fom_gbw_per_mw`):** Moving `l_in` (280n -> 320n), `l_pload` (480n -> 540n), `v_bn` (395m -> 420m) regressed SVS to 0.6362 — Holistic area & headroom polish: compress active gate area <= 40.5 um^2 while keeping Vds-Vdsat > 72 mV
