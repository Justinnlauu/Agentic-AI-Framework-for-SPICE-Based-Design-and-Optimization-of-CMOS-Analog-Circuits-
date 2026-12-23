# suite_10_folded_cascode — Iteration Log & Engineering Rationale

Total Optimization Iterations: 6 | Accepted Improvements: 4 (67%) | Post-Signoff Probes: 6 | Best Iteration: #1 (SVS = 0.0000)

## 1. Convergence & Parameter Evolution Overview

### Figure 1: Optimization SVS Convergence & Spec Compliance Margins
*Closed-loop trajectory across 6 evaluations and final hard specification margins.*

![Figure 1: Optimization SVS Convergence & Spec Compliance Margins](figures/svs_convergence.png)

### Figure 2: Design Parameter Evolution Across Iterations
*Normalized trajectory (% of parameter bounds) of the top varied sizing and bias variables across closed-loop optimization.*

![Figure 2: Design Parameter Evolution Across Iterations](figures/param_trajectory.png)

### Phase-by-Phase Strategy Efficiency

| Phase | Evals | Accepted (Best) | Best SVS Reached |
| :--- | :--- | :--- | :--- |
| `smoke` | 1 | 1 | 0.0000 |
| `physics` | 3 | 2 | 0.0000 |
| `signoff` | 6 | 1 | 0.0000 |
| `optimizer` | 2 | 1 | 0.0000 |

## 2. Complete Iteration-by-Iteration Change Table

| Iter | Phase | Targeted Metric | Parameter Changes | SVS | Delta SVS | Status | Engineering Rationale |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `smoke` | `fom_gbw_per_mw` | `l_in=380n; l_mir=480n; v_bn=455m; v_bncas=625m ...` | 0.0000 | baseline | **BEST** | Initial nominal baseline evaluation |
| 2 | `physics` | `min_sat_margin_v` | `v_bn: 455m -> 435m` | 0.0295 | +0.0295 | **rejected** | Holistic headroom polish: lower v_bn (-20 mV) to expand MN_TAIL Vds-Vdsat (66.7 mV) |
| 3 | `physics` | `min_sat_margin_v` | `w_tail: 15u -> 17.7u` | 0.0000 | +0.0000 | **BEST** | Holistic headroom polish: widen w_tail to lower MN_TAIL Vdsat |
| 4 | `physics` | `min_sat_margin_v` | `v_bncas: 625m -> 600m` | 0.0000 | +0.0000 | **BEST** | Holistic headroom polish: lower v_bncas (-25 mV) to rebalance MN_CS1/MN_MIR headroom |
| 5 | `signoff` | `nominal_signoff_retention` | `w_in: 18u -> 18.9u; w_ncas: 12u -> 12.6u; w_nmir: 11u -> 11.55u; w_pcas: 16u -> 16.8u ...` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_+5pct |
| 6 | `signoff` | `nominal_signoff_retention` | `w_in: 18u -> 17.1u; w_ncas: 12u -> 11.4u; w_nmir: 11u -> 10.45u; w_pcas: 16u -> 15.2u ...` | 0.0000 | +0.0000 | **BEST** | signoff_sensitivity_-5pct |
| 7 | `optimizer` | `fom_gbw_per_mw` | `l_in: 380n -> 440n; l_mir: 480n -> 530n; v_bn: 455m -> 430m; v_bncas: 625m -> 620m ...` | 0.1636 | +0.1636 | **rejected** | Holistic area & headroom polish: compress active gate area <= 52 um^2 while lifting Vds-Vdsat > 80 mV |
| 8 | `signoff` | `nominal_signoff_retention` | `w_in: 18u -> 18.9u; w_ncas: 12u -> 12.6u; w_nmir: 11u -> 11.55u; w_pcas: 16u -> 16.8u ...` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_+5pct |
| 9 | `signoff` | `nominal_signoff_retention` | `w_in: 18u -> 17.1u; w_ncas: 12u -> 11.4u; w_nmir: 11u -> 10.45u; w_pcas: 16u -> 15.2u ...` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_-5pct |
| 10 | `optimizer` | `min_sat_margin_v` | `l_in: 380n -> 400n; v_bncas: 625m -> 615m; v_bpcas: 385m -> 370m; w_in: 18u -> 16u ...` | 0.0000 | +0.0000 | **BEST** | Holistic headroom & area polish: rebalance v_bpcas/v_bncas for Vds > 80 mV & trim widths by 0.88x into Grade A |
| 11 | `signoff` | `nominal_signoff_retention` | `w_in: 16u -> 16.8u; w_ncas: 10.5u -> 11.03u; w_nmir: 9.5u -> 9.975u; w_pcas: 13.5u -> 14.18u ...` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_+5pct |
| 12 | `signoff` | `nominal_signoff_retention` | `w_in: 16u -> 15.2u; w_ncas: 10.5u -> 9.975u; w_nmir: 9.5u -> 9.025u; w_pcas: 13.5u -> 12.83u ...` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_-5pct |

## 3. Accepted Milestone Engineering Walkthrough

### Iteration 1 (SVS = 0.0000, Hard Specs Passed: 6/6)
- **Targeted Metric:** `fom_gbw_per_mw`
- **Parameter Update:** `l_in`: `init` -> `380n`, `l_mir`: `init` -> `480n`, `v_bn`: `init` -> `455m`, `v_bncas`: `init` -> `625m`, `v_bpcas`: `init` -> `385m`, `v_bpfold`: `init` -> `680m`
- **Rationale:** Initial nominal baseline evaluation
- **Remaining Gaps:** None — all hard specifications met!

### Iteration 3 (SVS = 0.0000, Hard Specs Passed: 6/6)
- **Targeted Metric:** `min_sat_margin_v`
- **Parameter Update:** `w_tail`: `15u` -> `17.7u`
- **Rationale:** Holistic headroom polish: widen w_tail to lower MN_TAIL Vdsat
- **Remaining Gaps:** None — all hard specifications met!

### Iteration 4 (SVS = 0.0000, Hard Specs Passed: 6/6)
- **Targeted Metric:** `min_sat_margin_v`
- **Parameter Update:** `v_bncas`: `625m` -> `600m`
- **Rationale:** Holistic headroom polish: lower v_bncas (-25 mV) to rebalance MN_CS1/MN_MIR headroom
- **Remaining Gaps:** None — all hard specifications met!

### Iteration 10 (SVS = 0.0000, Hard Specs Passed: 6/6)
- **Targeted Metric:** `min_sat_margin_v`
- **Parameter Update:** `l_in`: `380n` -> `400n`, `v_bncas`: `625m` -> `615m`, `v_bpcas`: `385m` -> `370m`, `w_in`: `18u` -> `16u`, `w_ncas`: `12u` -> `10.5u`, `w_nmir`: `11u` -> `9.5u`
- **Rationale:** Holistic headroom & area polish: rebalance v_bpcas/v_bncas for Vds > 80 mV & trim widths by 0.88x into Grade A
- **Remaining Gaps:** None — all hard specifications met!

## 4. Key Trade-Offs Observed in Rejected Probes

- **Iter 2 (`min_sat_margin_v`):** Moving `v_bn` (455m -> 435m) regressed SVS to 0.0295 — Holistic headroom polish: lower v_bn (-20 mV) to expand MN_TAIL Vds-Vdsat (66.7 mV)
- **Iter 7 (`fom_gbw_per_mw`):** Moving `l_in` (380n -> 440n), `l_mir` (480n -> 530n), `v_bn` (455m -> 430m) regressed SVS to 0.1636 — Holistic area & headroom polish: compress active gate area <= 52 um^2 while lifting Vds-Vdsat > 80 mV
