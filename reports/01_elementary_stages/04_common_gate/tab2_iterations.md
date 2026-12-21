# suite_04_common_gate — Iteration Log & Engineering Rationale

Total Optimization Iterations: 4 | Accepted Improvements: 2 (50%) | Post-Signoff Probes: 2 | Best Iteration: #6 (SVS = 0.0000)

## 1. Convergence & Parameter Evolution Overview

### Figure 1: Optimization SVS Convergence & Spec Compliance Margins
*Closed-loop trajectory across 4 evaluations and final hard specification margins.*

![Figure 1: Optimization SVS Convergence & Spec Compliance Margins](figures/svs_convergence.png)

### Figure 2: Design Parameter Evolution Across Iterations
*Normalized trajectory (% of parameter bounds) of the top varied sizing and bias variables across closed-loop optimization.*

![Figure 2: Design Parameter Evolution Across Iterations](figures/param_trajectory.png)

### Phase-by-Phase Strategy Efficiency

| Phase | Evals | Accepted (Best) | Best SVS Reached |
| :--- | :--- | :--- | :--- |
| `smoke` | 1 | 1 | 2.7813 |
| `physics` | 3 | 1 | 0.0000 |
| `signoff` | 2 | 1 | 0.0000 |

## 2. Complete Iteration-by-Iteration Change Table

| Iter | Phase | Targeted Metric | Parameter Changes | SVS | Delta SVS | Status | Engineering Rationale |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `smoke` | `fom_gbw_per_mw` | `l_cg=150n; l_ld=250n; v_bg=680m; v_bp=680m ...` | 2.7813 | baseline | **BEST** | Initial nominal baseline evaluation |
| 2 | `physics` | `min_sat_margin_v` | `v_bg: 680m -> 715m` | 3.7343 | +0.9530 | **rejected** | MN_CG violates saturation (MN_CG left saturation: in triode (region=1, Vds=0.0600, Vdsat=0.1185).): relieve excess stack current (lower v... |
| 3 | `physics` | `min_sat_margin_v` | `v_bp: 680m -> 715m` | 3.4855 | +0.7042 | **rejected** | MN_CG violates saturation (MN_CG left saturation: in triode (region=1, Vds=0.0600, Vdsat=0.1185).): relieve excess stack current (lower v... |
| 4 | `physics` | `min_sat_margin_v` | `v_bg: 680m -> 620m` | 0.0000 | -2.7813 | **BEST** | MN_CG violates saturation (MN_CG left saturation: in triode (region=1, Vds=0.0600, Vdsat=0.1185).): relieve excess stack current (lower v... |
| 5 | `signoff` | `nominal_signoff_retention` | `w_cg: 14u -> 14.7u; w_ld: 16u -> 16.8u` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_+5pct |
| 6 | `signoff` | `nominal_signoff_retention` | `w_cg: 14u -> 13.3u; w_ld: 16u -> 15.2u` | 0.0000 | +0.0000 | **BEST** | signoff_sensitivity_-5pct |

## 3. Accepted Milestone Engineering Walkthrough

### Iteration 1 (SVS = 2.7813, Hard Specs Passed: 2/4)
- **Targeted Metric:** `fom_gbw_per_mw`
- **Parameter Update:** `l_cg`: `init` -> `150n`, `l_ld`: `init` -> `250n`, `v_bg`: `init` -> `680m`, `v_bp`: `init` -> `680m`, `w_cg`: `init` -> `14u`, `w_ld`: `init` -> `16u`
- **Rationale:** Initial nominal baseline evaluation
- **Remaining Gaps:** `gain_db` (5.809 dB vs >= 15 dB), `min_sat_margin_v` (-58.4 mV vs >= 50.0 mV)

### Iteration 4 (SVS = 0.0000, Hard Specs Passed: 4/4)
- **Targeted Metric:** `min_sat_margin_v`
- **Parameter Update:** `v_bg`: `680m` -> `620m`
- **Rationale:** MN_CG violates saturation (MN_CG left saturation: in triode (region=1, Vds=0.0600, Vdsat=0.1185).): relieve excess stack current (lower v_bn) or widen headroom-limited device to restore Vds - Vdsat >= 50 mV. (v_bg: 680m -> 620m)
- **Remaining Gaps:** None — all hard specifications met!

## 4. Key Trade-Offs Observed in Rejected Probes

- **Iter 2 (`min_sat_margin_v`):** Moving `v_bg` (680m -> 715m) regressed SVS to 3.7343 — MN_CG violates saturation (MN_CG left saturation: in triode (region=1, Vds=0.0600, Vdsat=0.1185).): relieve excess stack current (lower v...
- **Iter 3 (`min_sat_margin_v`):** Moving `v_bp` (680m -> 715m) regressed SVS to 3.4855 — MN_CG violates saturation (MN_CG left saturation: in triode (region=1, Vds=0.0600, Vdsat=0.1185).): relieve excess stack current (lower v...
