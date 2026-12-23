# suite_08_diff_pair — Iteration Log & Engineering Rationale

Total Optimization Iterations: 8 | Accepted Improvements: 8 (100%) | Post-Signoff Probes: 2 | Best Iteration: #8 (SVS = 0.0000)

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
| `smoke` | 1 | 1 | 3.0789 |
| `physics` | 7 | 7 | 0.0000 |
| `signoff` | 2 | 1 | 0.0000 |

## 2. Complete Iteration-by-Iteration Change Table

| Iter | Phase | Targeted Metric | Parameter Changes | SVS | Delta SVS | Status | Engineering Rationale |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `smoke` | `fom_gbw_per_mw` | `l_in=180n; l_load=250n; l_tail=250n; v_bn=550m ...` | 3.0789 | baseline | **BEST** | Initial nominal baseline evaluation |
| 2 | `physics` | `min_sat_margin_v` | `v_bn: 550m -> 515m` | 2.0083 | -1.0706 | **BEST** | MN_TAIL violates saturation (MN_TAIL left saturation: in triode (region=1, Vds=0.1368, Vdsat=0.1998).): relieve excess stack current (low... |
| 3 | `physics` | `min_sat_margin_v` | `v_bn: 515m -> 455m` | 0.1305 | -1.8778 | **BEST** | MN_TAIL violates saturation (MN_TAIL left saturation: in triode (region=1, Vds=0.1510, Vdsat=0.1770).): relieve excess stack current (low... |
| 4 | `physics` | `min_sat_margin_v` | `w_in: 10u -> 12.5u` | 0.0074 | -0.1231 | **BEST** | MN_TAIL violates saturation (MN_TAIL saturation margin 44.5 mV < 50 mV.): relieve excess stack current (lower v_bn) or widen headroom-lim... |
| 5 | `physics` | `gain_db` | `l_in: 180n -> 200n; l_load: 250n -> 280n` | 0.0000 | -0.0074 | **BEST** | Coupled gain skill: co-lengthen (l_in, l_load) by 1.12x (+0.5 dB needed) to raise NMOS+PMOS ro |
| 6 | `physics` | `min_sat_margin_v` | `v_bn: 455m -> 435m` | 0.0000 | +0.0000 | **BEST** | Holistic headroom polish: lower v_bn (-20 mV) to expand MN_TAIL Vds-Vdsat (53.2 mV) |
| 7 | `physics` | `min_sat_margin_v` | `v_bn: 435m -> 415m` | 0.0000 | +0.0000 | **BEST** | Holistic headroom polish: lower v_bn (-20 mV) to expand MN_TAIL Vds-Vdsat (77.5 mV) |
| 8 | `physics` | `fom_gbw_per_mw` | `w_in: 12.5u -> 11.25u; w_load: 8u -> 7.2u; w_tail: 12u -> 10.8u` | 0.0000 | +0.0000 | **BEST** | Holistic area compression: co-scale widths by 0.90x to reduce active gate area (12.5 um^2) & parasitic Cgs |
| 9 | `signoff` | `nominal_signoff_retention` | `w_in: 11.25u -> 11.81u; w_load: 7.2u -> 7.56u; w_tail: 10.8u -> 11.34u` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_+5pct |
| 10 | `signoff` | `nominal_signoff_retention` | `w_in: 11.25u -> 10.69u; w_load: 7.2u -> 6.84u; w_tail: 10.8u -> 10.26u` | 0.0000 | +0.0000 | **BEST** | signoff_sensitivity_-5pct |

## 3. Accepted Milestone Engineering Walkthrough

### Iteration 1 (SVS = 3.0789, Hard Specs Passed: 3/6)
- **Targeted Metric:** `fom_gbw_per_mw`
- **Parameter Update:** `l_in`: `init` -> `180n`, `l_load`: `init` -> `250n`, `l_tail`: `init` -> `250n`, `v_bn`: `init` -> `550m`, `w_in`: `init` -> `10u`, `w_load`: `init` -> `8u`
- **Rationale:** Initial nominal baseline evaluation
- **Remaining Gaps:** `gain_db` (25.98 dB vs >= 28 dB), `p_dc_w` (524.4 uW vs <= 300.0 uW), `min_sat_margin_v` (-62.9 mV vs >= 50.0 mV)

### Iteration 2 (SVS = 2.0083, Hard Specs Passed: 3/6)
- **Targeted Metric:** `min_sat_margin_v`
- **Parameter Update:** `v_bn`: `550m` -> `515m`
- **Rationale:** MN_TAIL violates saturation (MN_TAIL left saturation: in triode (region=1, Vds=0.1368, Vdsat=0.1998).): relieve excess stack current (lower v_bn) or widen headroom-limited device to restore Vds - Vdsat >= 50 mV. (v_bn: 550m -> 515m)
- **Remaining Gaps:** `gain_db` (26.49 dB vs >= 28 dB), `p_dc_w` (430.8 uW vs <= 300.0 uW), `min_sat_margin_v` (-25.9 mV vs >= 50.0 mV)

### Iteration 3 (SVS = 0.1305, Hard Specs Passed: 4/6)
- **Targeted Metric:** `min_sat_margin_v`
- **Parameter Update:** `v_bn`: `515m` -> `455m`
- **Rationale:** MN_TAIL violates saturation (MN_TAIL left saturation: in triode (region=1, Vds=0.1510, Vdsat=0.1770).): relieve excess stack current (lower v_bn) or widen headroom-limited device to restore Vds - Vdsat >= 50 mV. (v_bn: 515m -> 455m)
- **Remaining Gaps:** `gain_db` (27.44 dB vs >= 28 dB), `min_sat_margin_v` (44.5 mV vs >= 50.0 mV)

### Iteration 4 (SVS = 0.0074, Hard Specs Passed: 5/6)
- **Targeted Metric:** `min_sat_margin_v`
- **Parameter Update:** `w_in`: `10u` -> `12.5u`
- **Rationale:** MN_TAIL violates saturation (MN_TAIL saturation margin 44.5 mV < 50 mV.): relieve excess stack current (lower v_bn) or widen headroom-limited device to restore Vds - Vdsat >= 50 mV. (w_in: 10u -> 12.5u)
- **Remaining Gaps:** `gain_db` (27.79 dB vs >= 28 dB)

### Iteration 5 (SVS = 0.0000, Hard Specs Passed: 6/6)
- **Targeted Metric:** `gain_db`
- **Parameter Update:** `l_in`: `180n` -> `200n`, `l_load`: `250n` -> `280n`
- **Rationale:** Coupled gain skill: co-lengthen (l_in, l_load) by 1.12x (+0.5 dB needed) to raise NMOS+PMOS ro
- **Remaining Gaps:** None — all hard specifications met!

### Iteration 6 (SVS = 0.0000, Hard Specs Passed: 6/6)
- **Targeted Metric:** `min_sat_margin_v`
- **Parameter Update:** `v_bn`: `455m` -> `435m`
- **Rationale:** Holistic headroom polish: lower v_bn (-20 mV) to expand MN_TAIL Vds-Vdsat (53.2 mV)
- **Remaining Gaps:** None — all hard specifications met!

### Iteration 7 (SVS = 0.0000, Hard Specs Passed: 6/6)
- **Targeted Metric:** `min_sat_margin_v`
- **Parameter Update:** `v_bn`: `435m` -> `415m`
- **Rationale:** Holistic headroom polish: lower v_bn (-20 mV) to expand MN_TAIL Vds-Vdsat (77.5 mV)
- **Remaining Gaps:** None — all hard specifications met!

### Iteration 8 (SVS = 0.0000, Hard Specs Passed: 6/6)
- **Targeted Metric:** `fom_gbw_per_mw`
- **Parameter Update:** `w_in`: `12.5u` -> `11.25u`, `w_load`: `8u` -> `7.2u`, `w_tail`: `12u` -> `10.8u`
- **Rationale:** Holistic area compression: co-scale widths by 0.90x to reduce active gate area (12.5 um^2) & parasitic Cgs
- **Remaining Gaps:** None — all hard specifications met!
