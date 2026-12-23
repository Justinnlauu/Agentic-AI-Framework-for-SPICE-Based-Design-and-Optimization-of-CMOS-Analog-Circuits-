# suite_11_subthreshold_2t_ref — Iteration Log & Engineering Rationale

Total Optimization Iterations: 7 | Accepted Improvements: 5 (71%) | Post-Signoff Probes: 2 | Best Iteration: #7 (SVS = 0.0000)

## 1. Convergence & Parameter Evolution Overview

### Figure 1: Optimization SVS Convergence & Spec Compliance Margins
*Closed-loop trajectory across 7 evaluations and final hard specification margins.*

![Figure 1: Optimization SVS Convergence & Spec Compliance Margins](figures/svs_convergence.png)

### Figure 2: Design Parameter Evolution Across Iterations
*Normalized trajectory (% of parameter bounds) of the top varied sizing and bias variables across closed-loop optimization.*

![Figure 2: Design Parameter Evolution Across Iterations](figures/param_trajectory.png)

### Phase-by-Phase Strategy Efficiency

| Phase | Evals | Accepted (Best) | Best SVS Reached |
| :--- | :--- | :--- | :--- |
| `smoke` | 1 | 1 | 2.7972 |
| `physics` | 6 | 4 | 0.0000 |
| `signoff` | 2 | 1 | 0.0000 |

## 2. Complete Iteration-by-Iteration Change Table

| Iter | Phase | Targeted Metric | Parameter Changes | SVS | Delta SVS | Status | Engineering Rationale |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `smoke` | `fom_tc_ppm` | `l_bot=3u; l_top=3u; w_bot=4.5u; w_top=2.4u` | 2.7972 | baseline | **BEST** | Initial nominal baseline evaluation |
| 2 | `physics` | `temp_tc_ppm` | `w_bot: 4.5u -> 3.735u; w_top: 2.4u -> 2.89u` | 1.4193 | -1.3779 | **BEST** | CMOS reference skill: area-neutral symmetric Zero-TC ratio shift (octave-up, K*1.45x) |
| 3 | `physics` | `temp_tc_ppm` | `w_bot: 3.735u -> 3.1u; w_top: 2.89u -> 3.48u` | 0.0318 | -1.3875 | **BEST** | CMOS reference skill: area-neutral symmetric Zero-TC ratio shift (octave-up, K*1.45x) |
| 4 | `physics` | `temp_tc_ppm` | `w_bot: 3.1u -> 2.575u; w_top: 3.48u -> 4.19u` | 0.0000 | -0.0318 | **BEST** | CMOS reference skill: area-neutral symmetric Zero-TC ratio shift (octave-up, K*1.45x) |
| 5 | `physics` | `fom_tc_ppm` | `w_top: 4.19u -> 3.435u` | 0.0000 | +0.0000 | **BEST** | FoM/Area Pareto polish on w_top (4.19u -> 3.435u) |
| 6 | `physics` | `fom_tc_ppm` | `w_top: 3.435u -> 2.815u` | 0.0000 | +0.0000 | **rejected** | FoM/Area Pareto polish on w_top (3.435u -> 2.815u) |
| 7 | `physics` | `fom_tc_ppm` | `w_bot: 2.575u -> 2.11u` | 0.0000 | +0.0000 | **rejected** | FoM/Area Pareto polish on w_bot (2.575u -> 2.11u) |
| 8 | `signoff` | `nominal_signoff_retention` | `w_bot: 2.575u -> 2.705u; w_top: 3.435u -> 3.605u` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_+5pct |
| 9 | `signoff` | `nominal_signoff_retention` | `w_bot: 2.575u -> 2.445u; w_top: 3.435u -> 3.265u` | 0.0000 | +0.0000 | **BEST** | signoff_sensitivity_-5pct |

## 3. Accepted Milestone Engineering Walkthrough

### Iteration 1 (SVS = 2.7972, Hard Specs Passed: 4/5)
- **Targeted Metric:** `fom_tc_ppm`
- **Parameter Update:** `l_bot`: `init` -> `3u`, `l_top`: `init` -> `3u`, `w_bot`: `init` -> `4.5u`, `w_top`: `init` -> `2.4u`
- **Rationale:** Initial nominal baseline evaluation
- **Remaining Gaps:** `temp_tc_ppm` (227.8 ppm/C vs <= 60 ppm/C)

### Iteration 2 (SVS = 1.4193, Hard Specs Passed: 4/5)
- **Targeted Metric:** `temp_tc_ppm`
- **Parameter Update:** `w_bot`: `4.5u` -> `3.735u`, `w_top`: `2.4u` -> `2.89u`
- **Rationale:** CMOS reference skill: area-neutral symmetric Zero-TC ratio shift (octave-up, K*1.45x)
- **Remaining Gaps:** `temp_tc_ppm` (145.2 ppm/C vs <= 60 ppm/C)

### Iteration 3 (SVS = 0.0318, Hard Specs Passed: 4/5)
- **Targeted Metric:** `temp_tc_ppm`
- **Parameter Update:** `w_bot`: `3.735u` -> `3.1u`, `w_top`: `2.89u` -> `3.48u`
- **Rationale:** CMOS reference skill: area-neutral symmetric Zero-TC ratio shift (octave-up, K*1.45x)
- **Remaining Gaps:** `temp_tc_ppm` (61.91 ppm/C vs <= 60 ppm/C)

### Iteration 4 (SVS = 0.0000, Hard Specs Passed: 5/5)
- **Targeted Metric:** `temp_tc_ppm`
- **Parameter Update:** `w_bot`: `3.1u` -> `2.575u`, `w_top`: `3.48u` -> `4.19u`
- **Rationale:** CMOS reference skill: area-neutral symmetric Zero-TC ratio shift (octave-up, K*1.45x)
- **Remaining Gaps:** None — all hard specifications met!

### Iteration 5 (SVS = 0.0000, Hard Specs Passed: 5/5)
- **Targeted Metric:** `fom_tc_ppm`
- **Parameter Update:** `w_top`: `4.19u` -> `3.435u`
- **Rationale:** FoM/Area Pareto polish on w_top (4.19u -> 3.435u)
- **Remaining Gaps:** None — all hard specifications met!

## 4. Key Trade-Offs Observed in Rejected Probes

- **Iter 6 (`fom_tc_ppm`):** Moving `w_top` (3.435u -> 2.815u) regressed SVS to 0.0000 — FoM/Area Pareto polish on w_top (3.435u -> 2.815u)
- **Iter 7 (`fom_tc_ppm`):** Moving `w_bot` (2.575u -> 2.11u) regressed SVS to 0.0000 — FoM/Area Pareto polish on w_bot (2.575u -> 2.11u)
