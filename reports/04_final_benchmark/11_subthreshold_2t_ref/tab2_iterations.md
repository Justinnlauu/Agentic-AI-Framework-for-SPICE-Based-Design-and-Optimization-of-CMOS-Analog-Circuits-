# suite_11_subthreshold_2t_ref — Iteration Log & Engineering Rationale

Total Optimization Iterations: 5 | Accepted Improvements: 3 (60%) | Post-Signoff Probes: 2 | Best Iteration: #5 (SVS = 0.0000)

## 1. Convergence & Parameter Evolution Overview

### Figure 1: Optimization SVS Convergence & Spec Compliance Margins
*Closed-loop trajectory across 5 evaluations and final hard specification margins.*

![Figure 1: Optimization SVS Convergence & Spec Compliance Margins](figures/svs_convergence.png)

### Figure 2: Design Parameter Evolution Across Iterations
*Normalized trajectory (% of parameter bounds) of the top varied sizing and bias variables across closed-loop optimization.*

![Figure 2: Design Parameter Evolution Across Iterations](figures/param_trajectory.png)

### Phase-by-Phase Strategy Efficiency

| Phase | Evals | Accepted (Best) | Best SVS Reached |
| :--- | :--- | :--- | :--- |
| `smoke` | 1 | 1 | 0.0000 |
| `physics` | 4 | 2 | 0.0000 |
| `signoff` | 2 | 0 | 0.0000 |

## 2. Complete Iteration-by-Iteration Change Table

| Iter | Phase | Targeted Metric | Parameter Changes | SVS | Delta SVS | Status | Engineering Rationale |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `smoke` | `fom_tc_ppm` | `c_out=3.5p; l_bot=6u; l_cas=15u; l_top=6u ...` | 0.0000 | baseline | **BEST** | Initial nominal baseline evaluation |
| 2 | `physics` | `fom_tc_ppm` | `w_bot: 1.8u -> 1.51u; w_cas: 800n -> 670n; w_top: 3.42u -> 2.87u` | 0.5365 | +0.5365 | **rejected** | Holistic area compression: co-scale widths by 0.84x to reduce active gate area (43.3 um^2) & parasitic Cgs |
| 3 | `physics` | `fom_tc_ppm` | `w_cas: 800n -> 660n` | 0.0000 | +0.0000 | **BEST** | FoM/Area Pareto polish on w_cas (800n -> 660n) |
| 4 | `physics` | `fom_tc_ppm` | `w_bot: 1.8u -> 1.51u; w_cas: 660n -> 550n; w_top: 3.42u -> 2.87u` | 0.5482 | +0.5482 | **rejected** | Holistic area compression: co-scale widths by 0.84x to reduce active gate area (41.2 um^2) & parasitic Cgs |
| 5 | `physics` | `fom_tc_ppm` | `w_cas: 660n -> 540n` | 0.0000 | +0.0000 | **BEST** | FoM/Area Pareto polish on w_cas (660n -> 540n) |
| 6 | `signoff` | `nominal_signoff_retention` | `w_bot: 1.8u -> 1.89u; w_cas: 540n -> 570n; w_top: 3.42u -> 3.59u` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_+5pct |
| 7 | `signoff` | `nominal_signoff_retention` | `w_bot: 1.8u -> 1.71u; w_cas: 540n -> 510n; w_top: 3.42u -> 3.25u` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_-5pct |

## 3. Accepted Milestone Engineering Walkthrough

### Iteration 1 (SVS = 0.0000, Hard Specs Passed: 9/9)
- **Targeted Metric:** `fom_tc_ppm`
- **Parameter Update:** `c_out`: `init` -> `3.5p`, `l_bot`: `init` -> `6u`, `l_cas`: `init` -> `15u`, `l_top`: `init` -> `6u`, `w_bot`: `init` -> `1.8u`, `w_cas`: `init` -> `800n`
- **Rationale:** Initial nominal baseline evaluation
- **Remaining Gaps:** None — all hard specifications met!

### Iteration 3 (SVS = 0.0000, Hard Specs Passed: 9/9)
- **Targeted Metric:** `fom_tc_ppm`
- **Parameter Update:** `w_cas`: `800n` -> `660n`
- **Rationale:** FoM/Area Pareto polish on w_cas (800n -> 660n)
- **Remaining Gaps:** None — all hard specifications met!

### Iteration 5 (SVS = 0.0000, Hard Specs Passed: 9/9)
- **Targeted Metric:** `fom_tc_ppm`
- **Parameter Update:** `w_cas`: `660n` -> `540n`
- **Rationale:** FoM/Area Pareto polish on w_cas (660n -> 540n)
- **Remaining Gaps:** None — all hard specifications met!

## 4. Key Trade-Offs Observed in Rejected Probes

- **Iter 2 (`fom_tc_ppm`):** Moving `w_bot` (1.8u -> 1.51u), `w_cas` (800n -> 670n), `w_top` (3.42u -> 2.87u) regressed SVS to 0.5365 — Holistic area compression: co-scale widths by 0.84x to reduce active gate area (43.3 um^2) & parasitic Cgs
- **Iter 4 (`fom_tc_ppm`):** Moving `w_bot` (1.8u -> 1.51u), `w_cas` (660n -> 550n), `w_top` (3.42u -> 2.87u) regressed SVS to 0.5482 — Holistic area compression: co-scale widths by 0.84x to reduce active gate area (41.2 um^2) & parasitic Cgs
