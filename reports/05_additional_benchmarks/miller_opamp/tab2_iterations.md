# tier2_miller_opamp — Iteration Log & Engineering Rationale

Total Optimization Iterations: 40 | Accepted Improvements: 12 (30%) | Post-Signoff Probes: 16 | Best Iteration: #52 (SVS = 0.0000)

## 1. Convergence & Parameter Evolution Overview

### Figure 1: Optimization SVS Convergence & Spec Compliance Margins
*Closed-loop trajectory across 40 evaluations and final hard specification margins.*

![Figure 1: Optimization SVS Convergence & Spec Compliance Margins](figures/svs_convergence.png)

### Figure 2: Design Parameter Evolution Across Iterations
*Normalized trajectory (% of parameter bounds) of the top varied sizing and bias variables across closed-loop optimization.*

![Figure 2: Design Parameter Evolution Across Iterations](figures/param_trajectory.png)

### Phase-by-Phase Strategy Efficiency

| Phase | Evals | Accepted (Best) | Best SVS Reached |
| :--- | :--- | :--- | :--- |
| `smoke` | 1 | 1 | 4.6815 |
| `physics` | 38 | 11 | 0.0000 |
| `optimizer` | 1 | 0 | 0.0413 |
| `signoff` | 16 | 0 | 0.0000 |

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
| 26 | `optimizer` | `gain_db` | `c_c: 1p -> 1.05p; l_in: 530n -> 680n; l_load: 475n -> 620n; r_z: 1.5k -> 2.7k ...` | 0.0413 | +0.0297 | **rejected** | PVT guardband + holistic area polish: co-lengthen (l_in=680n, l_load=620n) & tune Rz=2.7k for >62 dB & >68 deg PM across ss/85C at <43 um... |
| 27 | `physics` | `gain_db` | `c_c: 1p -> 950f; l_in: 530n -> 520n; l_load: 475n -> 480n; r_z: 1.5k -> 2.9k ...` | 0.0134 | +0.0018 | **rejected** | Miller coupled gain + LHP-zero pole-cancellation + compact area centering (Cc=0.95p, Rz=2.9k, Area=32.8um^2) |
| 28 | `physics` | `gain_db` | `c_c: 1p -> 950f; l_in: 530n -> 620n; l_load: 475n -> 580n; r_z: 1.5k -> 3.1k ...` | 0.0000 | -0.0116 | **BEST** | Miller PVT-guardbanded gain+PM boost (l_in=620n, l_load=580n, Rz=3.1k, Area=36.8um^2) |
| 29 | `physics` | `gain_db` | `c_c: 1p -> 950f; l_in: 530n -> 680n; l_load: 475n -> 640n; r_z: 1.5k -> 3.2k ...` | 0.0120 | +0.0120 | **rejected** | Miller PVT-guardbanded high-ro + LHP-zero centering (l_in=680n, l_load=640n, Rz=3.2k, Area=39.9um^2) |
| 30 | `signoff` | `nominal_signoff_retention` | `w_in: 12u -> 12.6u; w_load: 6u -> 6.3u; w_out_n: 10.5u -> 11.03u; w_out_p: 16.5u -> 17.33u ...` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_+5pct |
| 31 | `signoff` | `nominal_signoff_retention` | `w_in: 12u -> 11.4u; w_load: 6u -> 5.7u; w_out_n: 10.5u -> 9.975u; w_out_p: 16.5u -> 15.68u ...` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_-5pct |
| 32 | `physics` | `gain_db` | `c_c: 950f -> 1.1p; l_in: 620n -> 680n; r_z: 3.1k -> 2.5k; v_bn: 440m -> 450m ...` | 1.4266 | +1.4266 | **rejected** | PVT guardband auto-centering: boost gm1 (w_in=26u, l_in=680n) & fp2 (w_out_p=28u, Cc=1.1p, Rz=2.5k) for ss/85C margin |
| 33 | `physics` | `gain_db` | `c_c: 950f -> 1.15p; l_in: 620n -> 720n; l_load: 580n -> 600n; r_z: 3.1k -> 2.3k ...` | 2.3321 | +2.3321 | **rejected** | PVT guardband auto-centering v2: high-gm1 + wide-fp2 + LHP-zero (w_in=28u, l_in=720n, l_load=600n, w_out_p=32u, Cc=1.15p, Rz=2.3k) |
| 34 | `signoff` | `nominal_signoff_retention` | `w_in: 12u -> 12.6u; w_load: 6u -> 6.3u; w_out_n: 10.5u -> 11.03u; w_out_p: 16.5u -> 17.33u ...` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_+5pct |
| 35 | `signoff` | `nominal_signoff_retention` | `w_in: 12u -> 11.4u; w_load: 6u -> 5.7u; w_out_n: 10.5u -> 9.975u; w_out_p: 16.5u -> 15.68u ...` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_-5pct |
| 36 | `physics` | `gain_db` | `c_c: 950f -> 900f; l_in: 620n -> 660n; r_z: 3.1k -> 2.65k; w_in: 12u -> 20u ...` | 0.0309 | +0.0309 | **rejected** | PVT guardband ratio-locked centering: widen w_in=20u (boost gm1 -> Av & UGBW) + 1.2x balanced stage-2 scale & LHP-zero Rz=2.65k |
| 37 | `physics` | `gain_db` | `l_in: 620n -> 680n; r_z: 3.1k -> 2.5k; w_in: 12u -> 22u; w_load: 6u -> 7.8u ...` | 0.0077 | +0.0077 | **rejected** | PVT guardband ratio-locked centering v2: w_in=22u, l_in=680n, 1.3x balanced stage-2 scale (Cc=0.95p, Rz=2.5k) for 3/3 PVT pass |
| 38 | `signoff` | `nominal_signoff_retention` | `w_in: 12u -> 12.6u; w_load: 6u -> 6.3u; w_out_n: 10.5u -> 11.03u; w_out_p: 16.5u -> 17.33u ...` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_+5pct |
| 39 | `signoff` | `nominal_signoff_retention` | `w_in: 12u -> 11.4u; w_load: 6u -> 5.7u; w_out_n: 10.5u -> 9.975u; w_out_p: 16.5u -> 15.68u ...` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_-5pct |
| 40 | `physics` | `gain_db` | `c_c: 950f -> 1.45p; l_in: 620n -> 840n; l_load: 580n -> 640n; r_z: 3.1k -> 1.9k ...` | 0.0000 | +0.0000 | **rejected** | PVT guardband 3-corner lock: widen pole-split Cc=1.45p + boost stage-1/2 bias (v_bn=0.455V, l_in=840n, l_load=640n, Rz=1.9k) |
| 41 | `physics` | `gain_db` | `c_c: 950f -> 1.65p; l_in: 620n -> 880n; l_load: 580n -> 660n; r_z: 3.1k -> 1.65k ...` | 0.0000 | +0.0000 | **rejected** | PVT guardband 3-corner lock v2: Cc=1.65p + higher stage-2 gm2 (w_out_p=27.5u, w_out_n=17.5u, l_in=880n, l_load=660n, Rz=1.65k) |
| 42 | `signoff` | `nominal_signoff_retention` | `w_in: 26u -> 27.3u; w_load: 10u -> 10.5u; w_out_n: 17.5u -> 18.38u; w_out_p: 27.5u -> 28.88u ...` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_+5pct |
| 43 | `signoff` | `nominal_signoff_retention` | `w_in: 26u -> 24.7u; w_load: 10u -> 9.5u; w_out_n: 17.5u -> 16.62u; w_out_p: 27.5u -> 26.13u ...` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_-5pct |
| 44 | `physics` | `gain_db` | `r_z: 3.1k -> 2.95k; v_bn: 440m -> 420m; w_in: 12u -> 17u; w_load: 6u -> 5.5u ...` | 0.1079 | +0.1079 | **rejected** | Holistic 3-corner PVT & compact-area polish: low-Vov v_bn=0.42V, w_in=17u, l_in=620n, l_load=580n, Cc=0.95p, LHP-zero Rz=2.95k (Area=47.2... |
| 45 | `physics` | `gain_db` | `l_in: 620n -> 660n; l_load: 580n -> 600n; r_z: 3.1k -> 3.15k; v_bn: 440m -> 415m ...` | 0.1807 | +0.1807 | **rejected** | Holistic 3-corner PVT & compact-area polish v2: v_bn=0.415V, w_in=18u, l_in=660n, l_load=600n, Cc=0.95p, LHP-zero Rz=3.15k (Area=50.8um2) |
| 46 | `signoff` | `nominal_signoff_retention` | `w_in: 12u -> 12.6u; w_load: 6u -> 6.3u; w_out_n: 10.5u -> 11.03u; w_out_p: 16.5u -> 17.33u ...` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_+5pct |
| 47 | `signoff` | `nominal_signoff_retention` | `w_in: 12u -> 11.4u; w_load: 6u -> 5.7u; w_out_n: 10.5u -> 9.975u; w_out_p: 16.5u -> 15.68u ...` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_-5pct |
| 48 | `physics` | `gain_db` | `c_c: 950f -> 1.32p; r_z: 3.1k -> 1.95k; v_bn: 440m -> 425m; w_in: 12u -> 30.6u ...` | 0.0000 | +0.0000 | **BEST** | Constant-gm/Id 1.80x width scaling of #44 against fixed CL=2pF (v_bn=0.425V, Cc=1.32p, Rz=1.95k, Area=85.0um2) for 3/3 PVT corners |
| 49 | `physics` | `gain_db` | `c_c: 1.32p -> 1.42p; r_z: 1.95k -> 1.8k; w_in: 30.6u -> 32.3u; w_load: 9.9u -> 10.45u ...` | 0.0000 | +0.0000 | **rejected** | Constant-gm/Id 1.90x width scaling of #44 against fixed CL=2pF (v_bn=0.425V, Cc=1.42p, Rz=1.80k, Area=89.7um2) for 3/3 PVT corners |
| 50 | `signoff` | `nominal_signoff_retention` | `w_in: 30.6u -> 32.13u; w_load: 9.9u -> 10.39u; w_out_n: 17.8u -> 18.69u; w_out_p: 29.7u -> 31.19u ...` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_+5pct |
| 51 | `signoff` | `nominal_signoff_retention` | `w_in: 30.6u -> 29.07u; w_load: 9.9u -> 9.405u; w_out_n: 17.8u -> 16.91u; w_out_p: 29.7u -> 28.21u ...` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_-5pct |
| 52 | `physics` | `gain_db` | `c_c: 1.32p -> 1.48p; r_z: 1.95k -> 1.85k; w_out_n: 17.8u -> 17.65u; w_out_p: 29.7u -> 29.4u` | 0.0000 | +0.0000 | **BEST** | Constant-gm/Id 3-corner PVT lock: pole-split Cc=1.48p & LHP-zero Rz=1.85k at v_bn=0.425V (Area=84.8um2) for 3/3 PVT corners PASS |
| 53 | `signoff` | `nominal_signoff_retention` | `w_in: 30.6u -> 32.13u; w_load: 9.9u -> 10.39u; w_out_n: 17.8u -> 18.69u; w_out_p: 29.7u -> 31.19u ...` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_+5pct |
| 54 | `signoff` | `nominal_signoff_retention` | `w_in: 30.6u -> 29.07u; w_load: 9.9u -> 9.405u; w_out_n: 17.8u -> 16.91u; w_out_p: 29.7u -> 28.21u ...` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_-5pct |
| 55 | `signoff` | `nominal_signoff_retention` | `w_in: 30.6u -> 32.13u; w_load: 9.9u -> 10.39u; w_out_n: 17.65u -> 18.53u; w_out_p: 29.4u -> 30.87u ...` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_+5pct |
| 56 | `signoff` | `nominal_signoff_retention` | `w_in: 30.6u -> 29.07u; w_load: 9.9u -> 9.405u; w_out_n: 17.65u -> 16.77u; w_out_p: 29.4u -> 27.93u ...` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_-5pct |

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

### Iteration 28 (SVS = 0.0000, Hard Specs Passed: 6/6)
- **Targeted Metric:** `gain_db`
- **Parameter Update:** `c_c`: `1p` -> `950f`, `l_in`: `530n` -> `620n`, `l_load`: `475n` -> `580n`, `r_z`: `1.5k` -> `3.1k`, `v_bn`: `420m` -> `440m`, `w_load`: `10u` -> `6u`
- **Rationale:** Miller PVT-guardbanded gain+PM boost (l_in=620n, l_load=580n, Rz=3.1k, Area=36.8um^2)
- **Remaining Gaps:** None — all hard specifications met!

### Iteration 48 (SVS = 0.0000, Hard Specs Passed: 6/6)
- **Targeted Metric:** `gain_db`
- **Parameter Update:** `c_c`: `950f` -> `1.32p`, `r_z`: `3.1k` -> `1.95k`, `v_bn`: `440m` -> `425m`, `w_in`: `12u` -> `30.6u`, `w_load`: `6u` -> `9.9u`, `w_out_n`: `10.5u` -> `17.8u`
- **Rationale:** Constant-gm/Id 1.80x width scaling of #44 against fixed CL=2pF (v_bn=0.425V, Cc=1.32p, Rz=1.95k, Area=85.0um2) for 3/3 PVT corners
- **Remaining Gaps:** None — all hard specifications met!

### Iteration 52 (SVS = 0.0000, Hard Specs Passed: 6/6)
- **Targeted Metric:** `gain_db`
- **Parameter Update:** `c_c`: `1.32p` -> `1.48p`, `r_z`: `1.95k` -> `1.85k`, `w_out_n`: `17.8u` -> `17.65u`, `w_out_p`: `29.7u` -> `29.4u`
- **Rationale:** Constant-gm/Id 3-corner PVT lock: pole-split Cc=1.48p & LHP-zero Rz=1.85k at v_bn=0.425V (Area=84.8um2) for 3/3 PVT corners PASS
- **Remaining Gaps:** None — all hard specifications met!

## 4. Key Trade-Offs Observed in Rejected Probes

- **Iter 5 (`gain_db`):** Moving `l_in` (180n -> 250n), `l_load` (250n -> 350n) regressed SVS to 0.4462 — Coupled gain skill: co-lengthen (l_in, l_load) by 1.40x (+8.3 dB needed) to raise NMOS+PMOS ro
- **Iter 6 (`gain_db`):** Moving `l_load` (250n -> 325n) regressed SVS to 0.4168 — Coupled gain skill: lengthen load l_load to boost gain without increasing input capacitance
- **Iter 10 (`gain_db`):** Moving `l_in` (305n -> 340n), `l_load` (425n -> 475n) regressed SVS to 0.0376 — Coupled gain skill: co-lengthen (l_in, l_load) by 1.12x (+2.1 dB needed) to raise NMOS+PMOS ro
- **Iter 11 (`gain_db`):** Moving `l_load` (425n -> 475n) regressed SVS to 0.0475 — Coupled gain skill: lengthen load l_load to boost gain without increasing input capacitance
- **Iter 14 (`gain_db`):** Moving `l_in` (530n -> 595n), `l_load` (475n -> 530n) regressed SVS to 0.0625 — Coupled gain skill: co-lengthen (l_in, l_load) by 1.12x (+0.7 dB needed) to raise NMOS+PMOS ro
