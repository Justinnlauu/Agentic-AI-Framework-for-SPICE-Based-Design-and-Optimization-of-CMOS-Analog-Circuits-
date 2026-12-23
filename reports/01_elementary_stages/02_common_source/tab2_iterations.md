# suite_02_common_source — Iteration Log & Engineering Rationale

Total Optimization Iterations: 6 | Accepted Improvements: 4 (67%) | Post-Signoff Probes: 2 | Best Iteration: #6 (SVS = 0.0000)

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
| `smoke` | 1 | 1 | 3.9537 |
| `physics` | 5 | 3 | 0.0000 |
| `signoff` | 2 | 1 | 0.0000 |

## 2. Complete Iteration-by-Iteration Change Table

| Iter | Phase | Targeted Metric | Parameter Changes | SVS | Delta SVS | Status | Engineering Rationale |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `smoke` | `fom_gbw_per_mw` | `l_in=180n; l_load=180n; v_bp=650m; w_in=8u ...` | 3.9537 | baseline | **BEST** | Initial nominal baseline evaluation |
| 2 | `physics` | `p_dc_w` | `w_in: 8u -> 4.4u; w_load: 16u -> 8.8u` | 2.7971 | -1.1566 | **BEST** | Coupled active-load skill: co-scale (w_in, w_load) by 0.55x to cut P_dc at constant Vout |
| 3 | `physics` | `min_sat_margin_v` | `v_bp: 650m -> 685m` | 19.5673 | +16.7702 | **rejected** | MN_IN violates saturation (MN_IN left saturation: in triode (region=1, Vds=0.1482, Vdsat=0.1840).): relieve excess stack current (lower v... |
| 4 | `physics` | `min_sat_margin_v` | `w_in: 4.4u -> 5.5u` | 19.3723 | +16.5752 | **rejected** | MN_IN violates saturation (MN_IN left saturation: in triode (region=1, Vds=0.1482, Vdsat=0.1840).): relieve excess stack current (lower v... |
| 5 | `physics` | `min_sat_margin_v` | `v_bp: 650m -> 605m` | 0.2554 | -2.5416 | **BEST** | MN_IN violates saturation (MN_IN left saturation: in triode (region=1, Vds=0.1482, Vdsat=0.1840).): relieve excess stack current (lower v... |
| 6 | `physics` | `p_dc_w` | `w_in: 4.4u -> 3.225u; w_load: 8.8u -> 6.45u` | 0.0000 | -0.2554 | **BEST** | Coupled active-load skill: co-scale (w_in, w_load) by 0.73x to cut P_dc at constant Vout |
| 7 | `signoff` | `nominal_signoff_retention` | `w_in: 3.225u -> 3.385u; w_load: 6.45u -> 6.77u` | 0.0000 | +0.0000 | **BEST** | signoff_sensitivity_+5pct |
| 8 | `signoff` | `nominal_signoff_retention` | `w_in: 3.225u -> 3.065u; w_load: 6.45u -> 6.13u` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_-5pct |

## 3. Accepted Milestone Engineering Walkthrough

### Iteration 1 (SVS = 3.9537, Hard Specs Passed: 1/5)
- **Targeted Metric:** `fom_gbw_per_mw`
- **Parameter Update:** `l_in`: `init` -> `180n`, `l_load`: `init` -> `180n`, `v_bp`: `init` -> `650m`, `w_in`: `init` -> `8u`, `w_load`: `init` -> `16u`
- **Rationale:** Initial nominal baseline evaluation
- **Remaining Gaps:** `gain_db` (4.535 dB vs >= 20 dB), `p_dc_w` (442.0 uW vs <= 250.0 uW), `v_swing_v` (0.2701 V vs >= 0.5 V), `min_sat_margin_v` (-47.6 mV vs >= 50.0 mV)

### Iteration 2 (SVS = 2.7971, Hard Specs Passed: 2/5)
- **Targeted Metric:** `p_dc_w`
- **Parameter Update:** `w_in`: `8u` -> `4.4u`, `w_load`: `16u` -> `8.8u`
- **Rationale:** Coupled active-load skill: co-scale (w_in, w_load) by 0.55x to cut P_dc at constant Vout
- **Remaining Gaps:** `gain_db` (6.528 dB vs >= 20 dB), `v_swing_v` (0.2964 V vs >= 0.5 V), `min_sat_margin_v` (-35.8 mV vs >= 50.0 mV)

### Iteration 5 (SVS = 0.2554, Hard Specs Passed: 4/5)
- **Targeted Metric:** `min_sat_margin_v`
- **Parameter Update:** `v_bp`: `650m` -> `605m`
- **Rationale:** MN_IN violates saturation (MN_IN left saturation: in triode (region=1, Vds=0.1482, Vdsat=0.1840).): relieve excess stack current (lower v_bn) or widen headroom-limited device to restore Vds - Vdsat >= 50 mV. (v_bp: 650m -> 605m)
- **Remaining Gaps:** `p_dc_w` (313.9 uW vs <= 250.0 uW)

### Iteration 6 (SVS = 0.0000, Hard Specs Passed: 5/5)
- **Targeted Metric:** `p_dc_w`
- **Parameter Update:** `w_in`: `4.4u` -> `3.225u`, `w_load`: `8.8u` -> `6.45u`
- **Rationale:** Coupled active-load skill: co-scale (w_in, w_load) by 0.73x to cut P_dc at constant Vout
- **Remaining Gaps:** None — all hard specifications met!

## 4. Key Trade-Offs Observed in Rejected Probes

- **Iter 3 (`min_sat_margin_v`):** Moving `v_bp` (650m -> 685m) regressed SVS to 19.5673 — MN_IN violates saturation (MN_IN left saturation: in triode (region=1, Vds=0.1482, Vdsat=0.1840).): relieve excess stack current (lower v...
- **Iter 4 (`min_sat_margin_v`):** Moving `w_in` (4.4u -> 5.5u) regressed SVS to 19.3723 — MN_IN violates saturation (MN_IN left saturation: in triode (region=1, Vds=0.1482, Vdsat=0.1840).): relieve excess stack current (lower v...
