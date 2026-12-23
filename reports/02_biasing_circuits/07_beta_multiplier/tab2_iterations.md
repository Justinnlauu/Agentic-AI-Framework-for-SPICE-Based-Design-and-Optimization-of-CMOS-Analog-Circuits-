# suite_07_beta_multiplier — Iteration Log & Engineering Rationale

Total Optimization Iterations: 7 | Accepted Improvements: 3 (43%) | Post-Signoff Probes: 8 | Best Iteration: #11 (SVS = 0.0000)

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
| `smoke` | 1 | 1 | 3.1367 |
| `physics` | 4 | 2 | 0.0000 |
| `signoff` | 8 | 0 | 0.0000 |
| `optimizer` | 2 | 0 | 0.0000 |

## 2. Complete Iteration-by-Iteration Change Table

| Iter | Phase | Targeted Metric | Parameter Changes | SVS | Delta SVS | Status | Engineering Rationale |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `smoke` | `fom_line_sens` | `l_n=450n; l_p=450n; r_bias=3.2k; w_n=2.4u ...` | 3.1367 | baseline | **BEST** | Initial nominal baseline evaluation |
| 2 | `physics` | `i_ref_err_pct` | `r_bias: 3.2k -> 4.08k` | 0.0000 | -3.1367 | **BEST** | CMOS reference skill: analytical R_bias trim (1.27x) for I_ref=28.27 uA -> 20.0 uA |
| 3 | `physics` | `fom_line_sens` | `w_n: 2.4u -> 1.97u` | 0.0000 | +0.0000 | **BEST** | FoM/Area Pareto polish on w_n (2.4u -> 1.97u) |
| 4 | `physics` | `fom_line_sens` | `w_n: 1.97u -> 1.615u` | 1.2872 | +1.2872 | **rejected** | FoM/Area Pareto polish on w_n (1.97u -> 1.615u) |
| 5 | `physics` | `fom_line_sens` | `w_p: 4.8u -> 3.935u` | 0.0000 | +0.0000 | **rejected** | FoM/Area Pareto polish on w_p (4.8u -> 3.935u) |
| 6 | `signoff` | `nominal_signoff_retention` | `w_n: 1.97u -> 2.07u; w_p: 3.935u -> 4.13u` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_+5pct |
| 7 | `signoff` | `nominal_signoff_retention` | `w_n: 1.97u -> 1.87u; w_p: 3.935u -> 3.74u` | 0.2298 | +0.2298 | **SIGNOFF** | signoff_sensitivity_-5pct |
| 8 | `optimizer` | `i_ref_err_pct` | `r_bias: 4.08k -> 3.55k; w_n: 1.97u -> 1.935u; w_p: 3.935u -> 3.87u` | 2.6622 | +2.6622 | **rejected** | Holistic retention polish: center I_ref right at 20.0 uA (<1.5% err) for 100% +/-5% width retention |
| 9 | `signoff` | `nominal_signoff_retention` | `w_n: 1.97u -> 2.07u; w_p: 3.935u -> 4.13u` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_+5pct |
| 10 | `signoff` | `nominal_signoff_retention` | `w_n: 1.97u -> 1.87u; w_p: 3.935u -> 3.74u` | 0.2298 | +0.2298 | **SIGNOFF** | signoff_sensitivity_-5pct |
| 11 | `optimizer` | `i_ref_err_pct` | `r_bias: 4.08k -> 4.44k; w_p: 3.935u -> 3.93u` | 0.0000 | +0.0000 | **rejected** | Holistic retention polish: analytical R_bias trim (4.08k -> 4.44k) centering I_ref at 20.0 uA for 100% +/-5% width retention |
| 12 | `signoff` | `nominal_signoff_retention` | `w_n: 1.97u -> 2.07u; w_p: 3.935u -> 4.13u` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_+5pct |
| 13 | `signoff` | `nominal_signoff_retention` | `w_n: 1.97u -> 1.87u; w_p: 3.935u -> 3.74u` | 0.2298 | +0.2298 | **SIGNOFF** | signoff_sensitivity_-5pct |
| 14 | `signoff` | `nominal_signoff_retention` | `w_n: 1.97u -> 2.07u; w_p: 3.93u -> 4.125u` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_+5pct |
| 15 | `signoff` | `nominal_signoff_retention` | `w_n: 1.97u -> 1.87u; w_p: 3.93u -> 3.735u` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_-5pct |

## 3. Accepted Milestone Engineering Walkthrough

### Iteration 1 (SVS = 3.1367, Hard Specs Passed: 3/4)
- **Targeted Metric:** `fom_line_sens`
- **Parameter Update:** `l_n`: `init` -> `450n`, `l_p`: `init` -> `450n`, `r_bias`: `init` -> `3.2k`, `w_n`: `init` -> `2.4u`, `w_p`: `init` -> `4.8u`
- **Rationale:** Initial nominal baseline evaluation
- **Remaining Gaps:** `i_ref_err_pct` (41.37 % vs <= 10 %)

### Iteration 2 (SVS = 0.0000, Hard Specs Passed: 4/4)
- **Targeted Metric:** `i_ref_err_pct`
- **Parameter Update:** `r_bias`: `3.2k` -> `4.08k`
- **Rationale:** CMOS reference skill: analytical R_bias trim (1.27x) for I_ref=28.27 uA -> 20.0 uA
- **Remaining Gaps:** None — all hard specifications met!

### Iteration 3 (SVS = 0.0000, Hard Specs Passed: 4/4)
- **Targeted Metric:** `fom_line_sens`
- **Parameter Update:** `w_n`: `2.4u` -> `1.97u`
- **Rationale:** FoM/Area Pareto polish on w_n (2.4u -> 1.97u)
- **Remaining Gaps:** None — all hard specifications met!

## 4. Key Trade-Offs Observed in Rejected Probes

- **Iter 4 (`fom_line_sens`):** Moving `w_n` (1.97u -> 1.615u) regressed SVS to 1.2872 — FoM/Area Pareto polish on w_n (1.97u -> 1.615u)
- **Iter 5 (`fom_line_sens`):** Moving `w_p` (4.8u -> 3.935u) regressed SVS to 0.0000 — FoM/Area Pareto polish on w_p (4.8u -> 3.935u)
- **Iter 8 (`i_ref_err_pct`):** Moving `r_bias` (4.08k -> 3.55k), `w_n` (1.97u -> 1.935u), `w_p` (3.935u -> 3.87u) regressed SVS to 2.6622 — Holistic retention polish: center I_ref right at 20.0 uA (<1.5% err) for 100% +/-5% width retention
- **Iter 11 (`i_ref_err_pct`):** Moving `r_bias` (4.08k -> 4.44k), `w_p` (3.935u -> 3.93u) regressed SVS to 0.0000 — Holistic retention polish: analytical R_bias trim (4.08k -> 4.44k) centering I_ref at 20.0 uA for 100% +/-5% width retention
