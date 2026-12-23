# suite_06_cascode_mirror — Iteration Log & Engineering Rationale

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
| `smoke` | 1 | 1 | 2.1898 |
| `physics` | 5 | 3 | 0.0000 |
| `signoff` | 2 | 1 | 0.0000 |

## 2. Complete Iteration-by-Iteration Change Table

| Iter | Phase | Targeted Metric | Parameter Changes | SVS | Delta SVS | Status | Engineering Rationale |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `smoke` | `r_out_dc_ohm` | `l_cas=250n; l_mir=350n; nf_out=4; v_cas=780m ...` | 2.1898 | baseline | **BEST** | Initial nominal baseline evaluation |
| 2 | `physics` | `min_sat_margin_v` | `v_cas: 780m -> 815m` | 2.7666 | +0.5768 | **rejected** | M_CAS_REF violates saturation (M_CAS_REF left saturation: in triode (region=1, Vds=0.0575, Vdsat=0.1111).): relieve excess stack current... |
| 3 | `physics` | `min_sat_margin_v` | `w_unit: 2u -> 2.5u` | 2.5086 | +0.3188 | **rejected** | M_CAS_REF violates saturation (M_CAS_REF left saturation: in triode (region=1, Vds=0.0575, Vdsat=0.1111).): relieve excess stack current... |
| 4 | `physics` | `min_sat_margin_v` | `v_cas: 780m -> 720m` | 1.1123 | -1.0775 | **BEST** | M_CAS_REF violates saturation (M_CAS_REF left saturation: in triode (region=1, Vds=0.0575, Vdsat=0.1111).): relieve excess stack current... |
| 5 | `physics` | `min_sat_margin_v` | `v_cas: 720m -> 665m` | 0.0354 | -1.0769 | **BEST** | M_CAS_REF violates saturation (M_CAS_REF left saturation: in triode (region=1, Vds=0.0952, Vdsat=0.1002).): relieve excess stack current... |
| 6 | `physics` | `min_sat_margin_v` | `v_cas: 665m -> 630m` | 0.0000 | -0.0354 | **BEST** | M_CAS_REF violates saturation (M_CAS_REF saturation margin 43.4 mV < 45 mV.): relieve excess stack current (lower v_bn) or widen headroom... |
| 7 | `signoff` | `nominal_signoff_retention` | `w_unit: 2u -> 2.1u` | 0.0000 | +0.0000 | **BEST** | signoff_sensitivity_+5pct |
| 8 | `signoff` | `nominal_signoff_retention` | `w_unit: 2u -> 1.9u` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_-5pct |

## 3. Accepted Milestone Engineering Walkthrough

### Iteration 1 (SVS = 2.1898, Hard Specs Passed: 3/4)
- **Targeted Metric:** `r_out_dc_ohm`
- **Parameter Update:** `l_cas`: `init` -> `250n`, `l_mir`: `init` -> `350n`, `nf_out`: `init` -> `4`, `v_cas`: `init` -> `780m`, `w_unit`: `init` -> `2u`
- **Rationale:** Initial nominal baseline evaluation
- **Remaining Gaps:** `min_sat_margin_v` (-53.5 mV vs >= 45.0 mV)

### Iteration 4 (SVS = 1.1123, Hard Specs Passed: 3/4)
- **Targeted Metric:** `min_sat_margin_v`
- **Parameter Update:** `v_cas`: `780m` -> `720m`
- **Rationale:** M_CAS_REF violates saturation (M_CAS_REF left saturation: in triode (region=1, Vds=0.0575, Vdsat=0.1111).): relieve excess stack current (lower v_bn) or widen headroom-limited device to restore Vds - Vdsat >= 50 mV. (v_cas: 780m -> 720m)
- **Remaining Gaps:** `min_sat_margin_v` (-5.1 mV vs >= 45.0 mV)

### Iteration 5 (SVS = 0.0354, Hard Specs Passed: 3/4)
- **Targeted Metric:** `min_sat_margin_v`
- **Parameter Update:** `v_cas`: `720m` -> `665m`
- **Rationale:** M_CAS_REF violates saturation (M_CAS_REF left saturation: in triode (region=1, Vds=0.0952, Vdsat=0.1002).): relieve excess stack current (lower v_bn) or widen headroom-limited device to restore Vds - Vdsat >= 50 mV. (v_cas: 720m -> 665m)
- **Remaining Gaps:** `min_sat_margin_v` (43.4 mV vs >= 45.0 mV)

### Iteration 6 (SVS = 0.0000, Hard Specs Passed: 4/4)
- **Targeted Metric:** `min_sat_margin_v`
- **Parameter Update:** `v_cas`: `665m` -> `630m`
- **Rationale:** M_CAS_REF violates saturation (M_CAS_REF saturation margin 43.4 mV < 45 mV.): relieve excess stack current (lower v_bn) or widen headroom-limited device to restore Vds - Vdsat >= 50 mV. (v_cas: 665m -> 630m)
- **Remaining Gaps:** None — all hard specifications met!

## 4. Key Trade-Offs Observed in Rejected Probes

- **Iter 2 (`min_sat_margin_v`):** Moving `v_cas` (780m -> 815m) regressed SVS to 2.7666 — M_CAS_REF violates saturation (M_CAS_REF left saturation: in triode (region=1, Vds=0.0575, Vdsat=0.1111).): relieve excess stack current...
- **Iter 3 (`min_sat_margin_v`):** Moving `w_unit` (2u -> 2.5u) regressed SVS to 2.5086 — M_CAS_REF violates saturation (M_CAS_REF left saturation: in triode (region=1, Vds=0.0575, Vdsat=0.1111).): relieve excess stack current...
