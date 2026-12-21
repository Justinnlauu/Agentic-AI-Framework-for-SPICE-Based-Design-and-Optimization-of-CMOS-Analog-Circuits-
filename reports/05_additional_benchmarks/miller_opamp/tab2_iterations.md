# tier2_miller_opamp — Iteration Log & Engineering Rationale

Total Optimization Iterations: 25 | Accepted Improvements: 9 (36%) | Post-Signoff Probes: 0 | Best Iteration: #13 (SVS = 0.0116)

## 1. Convergence & Parameter Evolution Overview

### Figure 1: Optimization SVS Convergence & Spec Compliance Margins
*Closed-loop trajectory across 25 evaluations and final hard specification margins.*

![Figure 1: Optimization SVS Convergence & Spec Compliance Margins](figures/svs_convergence.png)

### Figure 2: Design Parameter Evolution Across Iterations
*Normalized trajectory (% of parameter bounds) of the top varied sizing and bias variables across closed-loop optimization.*

![Figure 2: Design Parameter Evolution Across Iterations](figures/param_trajectory.png)

### Phase-by-Phase Strategy Efficiency

| Phase | Evals | Accepted (Best) | Best SVS Reached |
| :--- | :--- | :--- | :--- |
| `smoke` | 1 | 1 | 4.6815 |
| `physics` | 24 | 8 | 0.0116 |

## 2. Complete Iteration-by-Iteration Change Table

| Iter | Phase | Targeted Metric | Parameter Changes | SVS | Delta SVS | Status | Engineering Rationale |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `smoke` | `fom_gbw_per_mw` | `c_c=1p; l_in=180n; l_load=250n; r_z=1.5k ...` | 4.6815 | baseline | **BEST** | Initial nominal baseline evaluation |
| 2 | `physics` | `min_sat_margin_v` | `v_bn: 550m -> 515m` | 3.3794 | -1.3021 | **BEST** | MN_TAIL violates saturation (MN_TAIL left saturation: in triode (region=1, Vds=0.1386, Vdsat=0.1996).): relieve excess stack current (low... |
| 3 | `physics` | `min_sat_margin_v` | `v_bn: 515m -> 455m` | 0.8269 | -2.5525 | **BEST** | MN_TAIL violates saturation (MN_TAIL left saturation: in triode (region=1, Vds=0.1529, Vdsat=0.1768).): relieve excess stack current (low... |
| 4 | `physics` | `min_sat_margin_v` | `v_bn: 455m -> 420m` | 0.3827 | -0.4442 | **BEST** | MN_TAIL violates saturation (MN_TAIL saturation margin 46.3 mV < 50 mV.): relieve excess stack current (lower v_bn) or widen headroom-lim... |
| 5 | `physics` | `gain_db` | `l_in: 180n -> 250n; l_load: 250n -> 350n` | 0.4462 | +0.0635 | **rejected** | Coupled gain skill: co-lengthen (l_in, l_load) by 1.40x (+8.3 dB needed) to raise NMOS+PMOS ro |
| 6 | `physics` | `gain_db` | `l_load: 250n -> 325n` | 0.4168 | +0.0341 | **rejected** | Coupled gain skill: lengthen load l_load to boost gain without increasing input capacitance |
| 7 | `physics` | `v_swing_v` | `w_out_p: 24u -> 30u` | 0.1180 | -0.2647 | **BEST** | v_swing_v missed target (0.5286 vs 0.7): widen output/mirror devices to lower Vov/Vdsat headroom, adjust L to balance ro vs Vdsat, and ce... |
| 8 | `physics` | `gain_db` | `l_in: 180n -> 250n; l_load: 250n -> 345n` | 0.0697 | -0.0483 | **BEST** | Coupled gain skill: co-lengthen (l_in, l_load) by 1.39x (+7.1 dB needed) to raise NMOS+PMOS ro |
| 9 | `physics` | `gain_db` | `l_in: 250n -> 305n; l_load: 345n -> 425n` | 0.0350 | -0.0347 | **BEST** | Coupled gain skill: co-lengthen (l_in, l_load) by 1.23x (+4.2 dB needed) to raise NMOS+PMOS ro |
| 10 | `physics` | `gain_db` | `l_in: 305n -> 340n; l_load: 425n -> 475n` | 0.0376 | +0.0027 | **rejected** | Coupled gain skill: co-lengthen (l_in, l_load) by 1.12x (+2.1 dB needed) to raise NMOS+PMOS ro |
| 11 | `physics` | `gain_db` | `l_load: 425n -> 475n` | 0.0475 | +0.0126 | **rejected** | Coupled gain skill: lengthen load l_load to boost gain without increasing input capacitance |
| 12 | `physics` | `gain_db` | `l_in: 305n -> 475n` | 0.0278 | -0.0071 | **BEST** | gain_db below target (57.90 vs 60.0): increase channel length L to boost output resistance ro = 1/gds (intrinsic gain gm/gds), or widen i... |
| 13 | `physics` | `gain_db` | `l_in: 475n -> 530n; l_load: 425n -> 475n` | 0.0116 | -0.0162 | **BEST** | Coupled gain skill: co-lengthen (l_in, l_load) by 1.12x (+1.7 dB needed) to raise NMOS+PMOS ro |
| 14 | `physics` | `gain_db` | `l_in: 530n -> 595n; l_load: 475n -> 530n` | 0.0625 | +0.0508 | **rejected** | Coupled gain skill: co-lengthen (l_in, l_load) by 1.12x (+0.7 dB needed) to raise NMOS+PMOS ro |
| 15 | `physics` | `gain_db` | `l_load: 475n -> 530n` | 0.0727 | +0.0611 | **rejected** | Coupled gain skill: lengthen load l_load to boost gain without increasing input capacitance |
| 16 | `physics` | `gain_db` | `l_in: 530n -> 820n` | 0.0131 | +0.0015 | **rejected** | gain_db below target (59.30 vs 60.0): increase channel length L to boost output resistance ro = 1/gds (intrinsic gain gm/gds), or widen i... |
| 17 | `physics` | `gain_db` | `l_in: 530n -> 290n` | 0.0522 | +0.0406 | **rejected** | gain_db below target (59.30 vs 60.0): increase channel length L to boost output resistance ro = 1/gds (intrinsic gain gm/gds), or widen i... |
| 18 | `physics` | `gain_db` | `l_load: 475n -> 675n` | 0.2575 | +0.2459 | **rejected** | gain_db below target (59.30 vs 60.0): increase channel length L to boost output resistance ro = 1/gds (intrinsic gain gm/gds), or widen i... |
| 19 | `physics` | `gain_db` | `l_load: 475n -> 725n` | 0.3108 | +0.2991 | **rejected** | gain_db below target (59.30 vs 60.0): increase channel length L to boost output resistance ro = 1/gds (intrinsic gain gm/gds), or widen i... |
| 20 | `physics` | `gain_db` | `l_load: 475n -> 735n` | 0.3209 | +0.3093 | **rejected** | gain_db below target (59.30 vs 60.0): increase channel length L to boost output resistance ro = 1/gds (intrinsic gain gm/gds), or widen i... |
| 21 | `physics` | `gain_db` | `w_in: 12u -> 15u` | 0.0132 | +0.0016 | **rejected** | gain_db below target (59.30 vs 60.0): increase channel length L to boost output resistance ro = 1/gds (intrinsic gain gm/gds), or widen i... |
| 22 | `physics` | `gain_db` | `w_in: 12u -> 18.6u` | 0.0269 | +0.0153 | **rejected** | gain_db below target (59.30 vs 60.0): increase channel length L to boost output resistance ro = 1/gds (intrinsic gain gm/gds), or widen i... |
| 23 | `physics` | `gain_db` | `v_bn: 420m -> 390m` | 0.0857 | +0.0741 | **rejected** | gain_db below target (59.30 vs 60.0): increase channel length L to boost output resistance ro = 1/gds (intrinsic gain gm/gds), or widen i... |
| 24 | `physics` | `gain_db` | `v_bn: 420m -> 360m` | 0.2995 | +0.2879 | **rejected** | gain_db below target (59.30 vs 60.0): increase channel length L to boost output resistance ro = 1/gds (intrinsic gain gm/gds), or widen i... |
| 25 | `physics` | `gain_db` | `l_in: 530n -> 450n` | 0.0129 | +0.0013 | **rejected** | Reverse probe on l_in: gain_db below target (59.30 vs 60.0): increase channel length L to boost output resistance ro = 1/gds (intrinsic g... |

## 3. Accepted Milestone Engineering Walkthrough

### Iteration 1 (SVS = 4.6815, Hard Specs Passed: 2/6)
- **Targeted Metric:** `fom_gbw_per_mw`
- **Parameter Update:** `c_c`: `init` -> `1p`, `l_in`: `init` -> `180n`, `l_load`: `init` -> `250n`, `r_z`: `init` -> `1.5k`, `v_bn`: `init` -> `550m`, `w_in`: `init` -> `12u`
- **Rationale:** Initial nominal baseline evaluation
- **Remaining Gaps:** `gain_db` (29.47 dB vs >= 60 dB), `p_dc_w` (1.411 mW vs <= 600.0 uW), `v_swing_v` (0.2791 V vs >= 0.7 V), `min_sat_margin_v` (-61.0 mV vs >= 50.0 mV)

### Iteration 2 (SVS = 3.3794, Hard Specs Passed: 2/6)
- **Targeted Metric:** `min_sat_margin_v`
- **Parameter Update:** `v_bn`: `550m` -> `515m`
- **Rationale:** MN_TAIL violates saturation (MN_TAIL left saturation: in triode (region=1, Vds=0.1386, Vdsat=0.1996).): relieve excess stack current (lower v_bn) or widen headroom-limited device to restore Vds - Vdsat >= 50 mV. (v_bn: 550m -> 515m)
- **Remaining Gaps:** `gain_db` (34.94 dB vs >= 60 dB), `p_dc_w` (1.160 mW vs <= 600.0 uW), `v_swing_v` (0.3137 V vs >= 0.7 V), `min_sat_margin_v` (-23.8 mV vs >= 50.0 mV)

### Iteration 3 (SVS = 0.8269, Hard Specs Passed: 2/6)
- **Targeted Metric:** `min_sat_margin_v`
- **Parameter Update:** `v_bn`: `515m` -> `455m`
- **Rationale:** MN_TAIL violates saturation (MN_TAIL left saturation: in triode (region=1, Vds=0.1529, Vdsat=0.1768).): relieve excess stack current (lower v_bn) or widen headroom-limited device to restore Vds - Vdsat >= 50 mV. (v_bn: 515m -> 455m)
- **Remaining Gaps:** `gain_db` (48.01 dB vs >= 60 dB), `p_dc_w` (699.1 uW vs <= 600.0 uW), `v_swing_v` (0.4292 V vs >= 0.7 V), `min_sat_margin_v` (46.3 mV vs >= 50.0 mV)

### Iteration 4 (SVS = 0.3827, Hard Specs Passed: 4/6)
- **Targeted Metric:** `min_sat_margin_v`
- **Parameter Update:** `v_bn`: `455m` -> `420m`
- **Rationale:** MN_TAIL violates saturation (MN_TAIL saturation margin 46.3 mV < 50 mV.): relieve excess stack current (lower v_bn) or widen headroom-limited device to restore Vds - Vdsat >= 50 mV. (v_bn: 455m -> 420m)
- **Remaining Gaps:** `gain_db` (51.73 dB vs >= 60 dB), `v_swing_v` (0.5286 V vs >= 0.7 V)

### Iteration 7 (SVS = 0.1180, Hard Specs Passed: 5/6)
- **Targeted Metric:** `v_swing_v`
- **Parameter Update:** `w_out_p`: `24u` -> `30u`
- **Rationale:** v_swing_v missed target (0.5286 vs 0.7): widen output/mirror devices to lower Vov/Vdsat headroom, adjust L to balance ro vs Vdsat, and center quiescent Vout near VDD/2. (w_out_p: 24u -> 30u)
- **Remaining Gaps:** `gain_db` (52.92 dB vs >= 60 dB)

### Iteration 8 (SVS = 0.0697, Hard Specs Passed: 5/6)
- **Targeted Metric:** `gain_db`
- **Parameter Update:** `l_in`: `180n` -> `250n`, `l_load`: `250n` -> `345n`
- **Rationale:** Coupled gain skill: co-lengthen (l_in, l_load) by 1.39x (+7.1 dB needed) to raise NMOS+PMOS ro
- **Remaining Gaps:** `gain_db` (55.82 dB vs >= 60 dB)

### Iteration 9 (SVS = 0.0350, Hard Specs Passed: 5/6)
- **Targeted Metric:** `gain_db`
- **Parameter Update:** `l_in`: `250n` -> `305n`, `l_load`: `345n` -> `425n`
- **Rationale:** Coupled gain skill: co-lengthen (l_in, l_load) by 1.23x (+4.2 dB needed) to raise NMOS+PMOS ro
- **Remaining Gaps:** `gain_db` (57.9 dB vs >= 60 dB)

### Iteration 12 (SVS = 0.0278, Hard Specs Passed: 5/6)
- **Targeted Metric:** `gain_db`
- **Parameter Update:** `l_in`: `305n` -> `475n`
- **Rationale:** gain_db below target (57.90 vs 60.0): increase channel length L to boost output resistance ro = 1/gds (intrinsic gain gm/gds), or widen input stage for higher gm. (l_in: 305n -> 475n)
- **Remaining Gaps:** `gain_db` (58.33 dB vs >= 60 dB)

### Iteration 13 (SVS = 0.0116, Hard Specs Passed: 5/6)
- **Targeted Metric:** `gain_db`
- **Parameter Update:** `l_in`: `475n` -> `530n`, `l_load`: `425n` -> `475n`
- **Rationale:** Coupled gain skill: co-lengthen (l_in, l_load) by 1.12x (+1.7 dB needed) to raise NMOS+PMOS ro
- **Remaining Gaps:** `gain_db` (59.3 dB vs >= 60 dB)

## 4. Key Trade-Offs Observed in Rejected Probes

- **Iter 5 (`gain_db`):** Moving `l_in` (180n -> 250n), `l_load` (250n -> 350n) regressed SVS to 0.4462 — Coupled gain skill: co-lengthen (l_in, l_load) by 1.40x (+8.3 dB needed) to raise NMOS+PMOS ro
- **Iter 6 (`gain_db`):** Moving `l_load` (250n -> 325n) regressed SVS to 0.4168 — Coupled gain skill: lengthen load l_load to boost gain without increasing input capacitance
- **Iter 10 (`gain_db`):** Moving `l_in` (305n -> 340n), `l_load` (425n -> 475n) regressed SVS to 0.0376 — Coupled gain skill: co-lengthen (l_in, l_load) by 1.12x (+2.1 dB needed) to raise NMOS+PMOS ro
- **Iter 11 (`gain_db`):** Moving `l_load` (425n -> 475n) regressed SVS to 0.0475 — Coupled gain skill: lengthen load l_load to boost gain without increasing input capacitance
- **Iter 14 (`gain_db`):** Moving `l_in` (530n -> 595n), `l_load` (475n -> 530n) regressed SVS to 0.0625 — Coupled gain skill: co-lengthen (l_in, l_load) by 1.12x (+0.7 dB needed) to raise NMOS+PMOS ro
