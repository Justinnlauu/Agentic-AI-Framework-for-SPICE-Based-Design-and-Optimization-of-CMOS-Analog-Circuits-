# suite_11_subthreshold_2t_ref — Iteration Log & Engineering Rationale

Total Optimization Iterations: 18 | Accepted Improvements: 5 (28%) | Post-Signoff Probes: 0 | Best Iteration: #17 (SVS = 5.4987)

## 1. Convergence & Parameter Evolution Overview

### Figure 1: Optimization SVS Convergence & Spec Compliance Margins
*Closed-loop trajectory across 18 evaluations and final hard specification margins.*

![Figure 1: Optimization SVS Convergence & Spec Compliance Margins](figures/svs_convergence.png)

### Figure 2: Design Parameter Evolution Across Iterations
*Normalized trajectory (% of parameter bounds) of the top varied sizing and bias variables across closed-loop optimization.*

![Figure 2: Design Parameter Evolution Across Iterations](figures/param_trajectory.png)

### Phase-by-Phase Strategy Efficiency

| Phase | Evals | Accepted (Best) | Best SVS Reached |
| :--- | :--- | :--- | :--- |
| `smoke` | 1 | 1 | 8.5202 |
| `physics` | 17 | 4 | 5.4987 |

## 2. Complete Iteration-by-Iteration Change Table

| Iter | Phase | Targeted Metric | Parameter Changes | SVS | Delta SVS | Status | Engineering Rationale |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `smoke` | `fom_tc_ppm` | `l_bot=1u; l_top=4u; w_bot=20u; w_top=2u` | 8.5202 | baseline | **BEST** | Initial nominal baseline evaluation |
| 2 | `physics` | `line_reg_mv_v` | `l_bot: 1u -> 1.45u; l_top: 4u -> 5.8u` | 6.7849 | -1.7353 | **BEST** | Subthreshold 2T skill: co-lengthen (l_top, l_bot) by 1.45x at fixed ratio to suppress DIBL line sensitivity |
| 3 | `physics` | `line_reg_mv_v` | `l_bot: 1.45u -> 2.105u; l_top: 5.8u -> 8.41u` | 6.4626 | -0.3223 | **BEST** | Subthreshold 2T skill: co-lengthen (l_top, l_bot) by 1.45x at fixed ratio to suppress DIBL line sensitivity |
| 4 | `physics` | `line_reg_mv_v` | `l_bot: 2.105u -> 3.05u; l_top: 8.41u -> 10u` | 5.6742 | -0.7884 | **BEST** | Subthreshold 2T skill: co-lengthen (l_top, l_bot) by 1.45x at fixed ratio to suppress DIBL line sensitivity |
| 5 | `physics` | `line_reg_mv_v` | `l_bot: 3.05u -> 4.42u` | 8.2234 | +2.5492 | **rejected** | Subthreshold 2T skill: co-lengthen (l_top, l_bot) by 1.45x at fixed ratio to suppress DIBL line sensitivity |
| 6 | `physics` | `temp_tc_ppm` | `w_top: 2u -> 3.3u` | 7.8190 | +2.1448 | **rejected** | Subthreshold 2T Zero-TC skill: raise weak-inversion (W/L)_top/(W/L)_bot ratio (1.65x) to cancel CTAT/PTAT slope |
| 7 | `physics` | `temp_tc_ppm` | `w_top: 2u -> 1.2u` | 6.4925 | +0.8183 | **rejected** | Subthreshold 2T Zero-TC skill: lower weak-inversion (W/L)_top/(W/L)_bot ratio (0.60x) to cancel CTAT/PTAT slope |
| 8 | `physics` | `temp_tc_ppm` | `w_top: 2u -> 2.5u` | 6.3792 | +0.7050 | **rejected** | Subthreshold 2T Zero-TC skill: fine-raise weak-inversion (W/L)_top/(W/L)_bot ratio (1.25x) to cancel CTAT/PTAT slope |
| 9 | `physics` | `temp_tc_ppm` | `w_top: 2u -> 1.6u` | 6.0392 | +0.3650 | **rejected** | Subthreshold 2T Zero-TC skill: fine-lower weak-inversion (W/L)_top/(W/L)_bot ratio (0.80x) to cancel CTAT/PTAT slope |
| 10 | `physics` | `temp_tc_ppm` | `w_bot: 20u -> 33u` | 6.5994 | +0.9252 | **rejected** | Subthreshold 2T Zero-TC skill: widen w_bot (1.65x) to shift PTAT log-ratio term toward Zero-TC |
| 11 | `physics` | `temp_tc_ppm` | `w_bot: 20u -> 12u` | 7.6106 | +1.9364 | **rejected** | Subthreshold 2T Zero-TC skill: narrow w_bot (0.60x) to shift PTAT log-ratio term toward Zero-TC |
| 12 | `physics` | `temp_tc_ppm` | `w_top: 2u -> 1.1u` | 6.6137 | +0.9395 | **rejected** | temp_tc_ppm missed target (353.4 <= 60.0): perturb dominant sensitivity knobs in the constraint-improving direction. (w_top: 2u -> 1.1u) |
| 13 | `physics` | `temp_tc_ppm` | `w_top: 2u -> 3.1u` | 7.5038 | +1.8296 | **rejected** | temp_tc_ppm missed target (353.4 <= 60.0): perturb dominant sensitivity knobs in the constraint-improving direction. (w_top: 2u -> 3.1u) |
| 14 | `physics` | `temp_tc_ppm` | `l_top: 10u -> 9.1u` | 5.7106 | +0.0364 | **rejected** | temp_tc_ppm missed target (353.4 <= 60.0): perturb dominant sensitivity knobs in the constraint-improving direction. (l_top: 10u -> 9.1u) |
| 15 | `physics` | `temp_tc_ppm` | `w_bot: 20u -> 31u` | 6.4823 | +0.8081 | **rejected** | temp_tc_ppm missed target (353.4 <= 60.0): perturb dominant sensitivity knobs in the constraint-improving direction. (w_bot: 20u -> 31u) |
| 16 | `physics` | `temp_tc_ppm` | `w_bot: 20u -> 11u` | 8.0110 | +2.3368 | **rejected** | temp_tc_ppm missed target (353.4 <= 60.0): perturb dominant sensitivity knobs in the constraint-improving direction. (w_bot: 20u -> 11u) |
| 17 | `physics` | `temp_tc_ppm` | `w_top: 2u -> 2.11u` | 5.4987 | -0.1755 | **BEST** | Reverse probe on w_top: temp_tc_ppm missed target (353.4 <= 60.0): perturb dominant sensitivity knobs in the constraint-improving directi... |
| 18 | `physics` | `line_reg_mv_v` | `l_bot: 3.05u -> 4.42u` | 8.4996 | +3.0009 | **rejected** | Subthreshold 2T skill: co-lengthen (l_top, l_bot) by 1.45x at fixed ratio to suppress DIBL line sensitivity |

## 3. Accepted Milestone Engineering Walkthrough

### Iteration 1 (SVS = 8.5202, Hard Specs Passed: 3/5)
- **Targeted Metric:** `fom_tc_ppm`
- **Parameter Update:** `l_bot`: `init` -> `1u`, `l_top`: `init` -> `4u`, `w_bot`: `init` -> `20u`, `w_top`: `init` -> `2u`
- **Rationale:** Initial nominal baseline evaluation
- **Remaining Gaps:** `temp_tc_ppm` (542.9 ppm/C vs <= 60 ppm/C), `line_reg_mv_v` (22.07 mV/V vs <= 15 mV/V)

### Iteration 2 (SVS = 6.7849, Hard Specs Passed: 3/5)
- **Targeted Metric:** `line_reg_mv_v`
- **Parameter Update:** `l_bot`: `1u` -> `1.45u`, `l_top`: `4u` -> `5.8u`
- **Rationale:** Subthreshold 2T skill: co-lengthen (l_top, l_bot) by 1.45x at fixed ratio to suppress DIBL line sensitivity
- **Remaining Gaps:** `temp_tc_ppm` (433.7 ppm/C vs <= 60 ppm/C), `line_reg_mv_v` (23.34 mV/V vs <= 15 mV/V)

### Iteration 3 (SVS = 6.4626, Hard Specs Passed: 3/5)
- **Targeted Metric:** `line_reg_mv_v`
- **Parameter Update:** `l_bot`: `1.45u` -> `2.105u`, `l_top`: `5.8u` -> `8.41u`
- **Rationale:** Subthreshold 2T skill: co-lengthen (l_top, l_bot) by 1.45x at fixed ratio to suppress DIBL line sensitivity
- **Remaining Gaps:** `temp_tc_ppm` (407.3 ppm/C vs <= 60 ppm/C), `line_reg_mv_v` (25.12 mV/V vs <= 15 mV/V)

### Iteration 4 (SVS = 5.6742, Hard Specs Passed: 3/5)
- **Targeted Metric:** `line_reg_mv_v`
- **Parameter Update:** `l_bot`: `2.105u` -> `3.05u`, `l_top`: `8.41u` -> `10u`
- **Rationale:** Subthreshold 2T skill: co-lengthen (l_top, l_bot) by 1.45x at fixed ratio to suppress DIBL line sensitivity
- **Remaining Gaps:** `temp_tc_ppm` (353.4 ppm/C vs <= 60 ppm/C), `line_reg_mv_v` (26.76 mV/V vs <= 15 mV/V)

### Iteration 17 (SVS = 5.4987, Hard Specs Passed: 3/5)
- **Targeted Metric:** `temp_tc_ppm`
- **Parameter Update:** `w_top`: `2u` -> `2.11u`
- **Rationale:** Reverse probe on w_top: temp_tc_ppm missed target (353.4 <= 60.0): perturb dominant sensitivity knobs in the constraint-improving direction. (w_top: 2u -> 2.11u)
- **Remaining Gaps:** `temp_tc_ppm` (342.3 ppm/C vs <= 60 ppm/C), `line_reg_mv_v` (26.92 mV/V vs <= 15 mV/V)

## 4. Key Trade-Offs Observed in Rejected Probes

- **Iter 5 (`line_reg_mv_v`):** Moving `l_bot` (3.05u -> 4.42u) regressed SVS to 8.2234 — Subthreshold 2T skill: co-lengthen (l_top, l_bot) by 1.45x at fixed ratio to suppress DIBL line sensitivity
- **Iter 6 (`temp_tc_ppm`):** Moving `w_top` (2u -> 3.3u) regressed SVS to 7.8190 — Subthreshold 2T Zero-TC skill: raise weak-inversion (W/L)_top/(W/L)_bot ratio (1.65x) to cancel CTAT/PTAT slope
- **Iter 7 (`temp_tc_ppm`):** Moving `w_top` (2u -> 1.2u) regressed SVS to 6.4925 — Subthreshold 2T Zero-TC skill: lower weak-inversion (W/L)_top/(W/L)_bot ratio (0.60x) to cancel CTAT/PTAT slope
- **Iter 8 (`temp_tc_ppm`):** Moving `w_top` (2u -> 2.5u) regressed SVS to 6.3792 — Subthreshold 2T Zero-TC skill: fine-raise weak-inversion (W/L)_top/(W/L)_bot ratio (1.25x) to cancel CTAT/PTAT slope
- **Iter 9 (`temp_tc_ppm`):** Moving `w_top` (2u -> 1.6u) regressed SVS to 6.0392 — Subthreshold 2T Zero-TC skill: fine-lower weak-inversion (W/L)_top/(W/L)_bot ratio (0.80x) to cancel CTAT/PTAT slope
