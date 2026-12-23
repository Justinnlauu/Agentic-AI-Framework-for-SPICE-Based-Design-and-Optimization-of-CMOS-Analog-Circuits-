# suite_05_current_mirror — Iteration Log & Engineering Rationale

Total Optimization Iterations: 12 | Accepted Improvements: 8 (67%) | Post-Signoff Probes: 8 | Best Iteration: #10 (SVS = 0.0000)

## 1. Convergence & Parameter Evolution Overview

### Figure 1: Optimization SVS Convergence & Spec Compliance Margins
*Closed-loop trajectory across 12 evaluations and final hard specification margins.*

![Figure 1: Optimization SVS Convergence & Spec Compliance Margins](figures/svs_convergence.png)

### Figure 2: Design Parameter Evolution Across Iterations
*Normalized trajectory (% of parameter bounds) of the top varied sizing and bias variables across closed-loop optimization.*

![Figure 2: Design Parameter Evolution Across Iterations](figures/param_trajectory.png)

### Phase-by-Phase Strategy Efficiency

| Phase | Evals | Accepted (Best) | Best SVS Reached |
| :--- | :--- | :--- | :--- |
| `smoke` | 1 | 1 | 3.3225 |
| `physics` | 9 | 7 | 0.0000 |
| `signoff` | 8 | 1 | 0.0000 |
| `optimizer` | 2 | 0 | 0.1592 |

## 2. Complete Iteration-by-Iteration Change Table

| Iter | Phase | Targeted Metric | Parameter Changes | SVS | Delta SVS | Status | Engineering Rationale |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `smoke` | `v_out_min_v` | `l_mir=200n; nf_out=2; nf_ref=2; w_unit=2u` | 3.3225 | baseline | **BEST** | Initial nominal baseline evaluation |
| 2 | `physics` | `ratio_error_pct` | `l_mir: 200n -> 250n` | 2.7493 | -0.5732 | **BEST** | ratio_error_pct above target (6.86 vs 2.0): integer finger ratio already matched; lengthen L to suppress channel-length modulation (lambd... |
| 3 | `physics` | `ratio_error_pct` | `l_mir: 250n -> 390n` | 1.0505 | -1.6988 | **BEST** | ratio_error_pct above target (5.91 vs 2.0): integer finger ratio already matched; lengthen L to suppress channel-length modulation (lambd... |
| 4 | `physics` | `ratio_error_pct` | `l_mir: 390n -> 465n` | 0.5893 | -0.4612 | **BEST** | ratio_error_pct above target (3.42 vs 2.0): integer finger ratio already matched; lengthen L to suppress channel-length modulation (lambd... |
| 5 | `physics` | `ratio_error_pct` | `l_mir: 465n -> 545n` | 0.2836 | -0.3056 | **BEST** | ratio_error_pct above target (2.75 vs 2.0): integer finger ratio already matched; lengthen L to suppress channel-length modulation (lambd... |
| 6 | `physics` | `v_out_min_v` | `w_unit: 2u -> 2.5u` | 0.5461 | +0.2625 | **rejected** | v_out_min_v missed target (0.3496 vs 0.3): widen output/mirror devices to lower Vov/Vdsat headroom, adjust L to balance ro vs Vdsat, and... |
| 7 | `physics` | `v_out_min_v` | `l_mir: 545n -> 845n` | 0.0686 | -0.2150 | **BEST** | v_out_min_v missed target (0.3496 vs 0.3): widen output/mirror devices to lower Vov/Vdsat headroom, adjust L to balance ro vs Vdsat, and... |
| 8 | `physics` | `v_out_min_v` | `w_unit: 2u -> 1.1u` | 0.1247 | +0.0560 | **rejected** | v_out_min_v missed target (0.3206 vs 0.3): widen output/mirror devices to lower Vov/Vdsat headroom, adjust L to balance ro vs Vdsat, and... |
| 9 | `physics` | `v_out_min_v` | `l_mir: 845n -> 1.16u` | 0.0304 | -0.0382 | **BEST** | v_out_min_v missed target (0.3206 vs 0.3): widen output/mirror devices to lower Vov/Vdsat headroom, adjust L to balance ro vs Vdsat, and... |
| 10 | `physics` | `v_out_min_v` | `w_unit: 2u -> 3.1u` | 0.0000 | -0.0304 | **BEST** | v_out_min_v missed target (0.3091 vs 0.3): widen output/mirror devices to lower Vov/Vdsat headroom, adjust L to balance ro vs Vdsat, and... |
| 11 | `signoff` | `nominal_signoff_retention` | `w_unit: 3.1u -> 3.255u` | 0.0000 | +0.0000 | **BEST** | signoff_sensitivity_+5pct |
| 12 | `signoff` | `nominal_signoff_retention` | `w_unit: 3.1u -> 2.945u` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_-5pct |
| 13 | `optimizer` | `r_out_dc_ohm` | `l_mir: 1.16u -> 550n; w_unit: 3.1u -> 1.8u` | 0.1592 | +0.1592 | **rejected** | Holistic area compression: compact unit finger geometry (Area < 4 um^2) while keeping Rout > 110 kOhm |
| 14 | `signoff` | `nominal_signoff_retention` | `w_unit: 3.1u -> 3.255u` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_+5pct |
| 15 | `signoff` | `nominal_signoff_retention` | `w_unit: 3.1u -> 2.945u` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_-5pct |
| 16 | `optimizer` | `r_out_dc_ohm` | `l_mir: 1.16u -> 620n; w_unit: 3.1u -> 2.8u` | 0.4342 | +0.4342 | **rejected** | Holistic area compression: reduce l_mir (1.16u -> 620n) to cut active gate area by 2x while preserving Vmin <= 0.30 V & Rout >= 120 kOhm |
| 17 | `signoff` | `nominal_signoff_retention` | `w_unit: 3.1u -> 3.255u` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_+5pct |
| 18 | `signoff` | `nominal_signoff_retention` | `w_unit: 3.1u -> 2.945u` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_-5pct |
| 19 | `signoff` | `nominal_signoff_retention` | `w_unit: 3.1u -> 3.255u` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_+5pct |
| 20 | `signoff` | `nominal_signoff_retention` | `w_unit: 3.1u -> 2.945u` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_-5pct |

## 3. Accepted Milestone Engineering Walkthrough

### Iteration 1 (SVS = 3.3225, Hard Specs Passed: 2/5)
- **Targeted Metric:** `v_out_min_v`
- **Parameter Update:** `l_mir`: `init` -> `200n`, `nf_out`: `init` -> `2`, `nf_ref`: `init` -> `2`, `w_unit`: `init` -> `2u`
- **Rationale:** Initial nominal baseline evaluation
- **Remaining Gaps:** `ratio_error_pct` (6.86 % vs <= 2 %), `r_out_dc_ohm` (59.9 kOhm vs >= 100.0 kOhm), `v_out_min_v` (0.4474 V vs <= 0.3 V)

### Iteration 2 (SVS = 2.7493, Hard Specs Passed: 2/5)
- **Targeted Metric:** `ratio_error_pct`
- **Parameter Update:** `l_mir`: `200n` -> `250n`
- **Rationale:** ratio_error_pct above target (6.86 vs 2.0): integer finger ratio already matched; lengthen L to suppress channel-length modulation (lambda). (l_mir: 200n -> 250n)
- **Remaining Gaps:** `ratio_error_pct` (5.911 % vs <= 2 %), `r_out_dc_ohm` (65.6 kOhm vs >= 100.0 kOhm), `v_out_min_v` (0.4351 V vs <= 0.3 V)

### Iteration 3 (SVS = 1.0505, Hard Specs Passed: 2/5)
- **Targeted Metric:** `ratio_error_pct`
- **Parameter Update:** `l_mir`: `250n` -> `390n`
- **Rationale:** ratio_error_pct above target (5.91 vs 2.0): integer finger ratio already matched; lengthen L to suppress channel-length modulation (lambda). (l_mir: 250n -> 390n)
- **Remaining Gaps:** `ratio_error_pct` (3.42 % vs <= 2 %), `r_out_dc_ohm` (93.3 kOhm vs >= 100.0 kOhm), `v_out_min_v` (0.3821 V vs <= 0.3 V)

### Iteration 4 (SVS = 0.5893, Hard Specs Passed: 3/5)
- **Targeted Metric:** `ratio_error_pct`
- **Parameter Update:** `l_mir`: `390n` -> `465n`
- **Rationale:** ratio_error_pct above target (3.42 vs 2.0): integer finger ratio already matched; lengthen L to suppress channel-length modulation (lambda). (l_mir: 390n -> 465n)
- **Remaining Gaps:** `ratio_error_pct` (2.752 % vs <= 2 %), `v_out_min_v` (0.364 V vs <= 0.3 V)

### Iteration 5 (SVS = 0.2836, Hard Specs Passed: 3/5)
- **Targeted Metric:** `ratio_error_pct`
- **Parameter Update:** `l_mir`: `465n` -> `545n`
- **Rationale:** ratio_error_pct above target (2.75 vs 2.0): integer finger ratio already matched; lengthen L to suppress channel-length modulation (lambda). (l_mir: 465n -> 545n)
- **Remaining Gaps:** `ratio_error_pct` (2.237 % vs <= 2 %), `v_out_min_v` (0.3496 V vs <= 0.3 V)

### Iteration 7 (SVS = 0.0686, Hard Specs Passed: 4/5)
- **Targeted Metric:** `v_out_min_v`
- **Parameter Update:** `l_mir`: `545n` -> `845n`
- **Rationale:** v_out_min_v missed target (0.3496 vs 0.3): widen output/mirror devices to lower Vov/Vdsat headroom, adjust L to balance ro vs Vdsat, and center quiescent Vout near VDD/2. (l_mir: 545n -> 845n)
- **Remaining Gaps:** `v_out_min_v` (0.3206 V vs <= 0.3 V)

### Iteration 9 (SVS = 0.0304, Hard Specs Passed: 4/5)
- **Targeted Metric:** `v_out_min_v`
- **Parameter Update:** `l_mir`: `845n` -> `1.16u`
- **Rationale:** v_out_min_v missed target (0.3206 vs 0.3): widen output/mirror devices to lower Vov/Vdsat headroom, adjust L to balance ro vs Vdsat, and center quiescent Vout near VDD/2. (l_mir: 845n -> 1.16u)
- **Remaining Gaps:** `v_out_min_v` (0.3091 V vs <= 0.3 V)

### Iteration 10 (SVS = 0.0000, Hard Specs Passed: 5/5)
- **Targeted Metric:** `v_out_min_v`
- **Parameter Update:** `w_unit`: `2u` -> `3.1u`
- **Rationale:** v_out_min_v missed target (0.3091 vs 0.3): widen output/mirror devices to lower Vov/Vdsat headroom, adjust L to balance ro vs Vdsat, and center quiescent Vout near VDD/2. (w_unit: 2u -> 3.1u)
- **Remaining Gaps:** None — all hard specifications met!

## 4. Key Trade-Offs Observed in Rejected Probes

- **Iter 6 (`v_out_min_v`):** Moving `w_unit` (2u -> 2.5u) regressed SVS to 0.5461 — v_out_min_v missed target (0.3496 vs 0.3): widen output/mirror devices to lower Vov/Vdsat headroom, adjust L to balance ro vs Vdsat, and...
- **Iter 8 (`v_out_min_v`):** Moving `w_unit` (2u -> 1.1u) regressed SVS to 0.1247 — v_out_min_v missed target (0.3206 vs 0.3): widen output/mirror devices to lower Vov/Vdsat headroom, adjust L to balance ro vs Vdsat, and...
- **Iter 13 (`r_out_dc_ohm`):** Moving `l_mir` (1.16u -> 550n), `w_unit` (3.1u -> 1.8u) regressed SVS to 0.1592 — Holistic area compression: compact unit finger geometry (Area < 4 um^2) while keeping Rout > 110 kOhm
- **Iter 16 (`r_out_dc_ohm`):** Moving `l_mir` (1.16u -> 620n), `w_unit` (3.1u -> 2.8u) regressed SVS to 0.4342 — Holistic area compression: reduce l_mir (1.16u -> 620n) to cut active gate area by 2x while preserving Vmin <= 0.30 V & Rout >= 120 kOhm
