# suite_09_telescopic_cascode — Iteration Log & Engineering Rationale

Total Optimization Iterations: 18 | Accepted Improvements: 8 (44%) | Post-Signoff Probes: 0 | Best Iteration: #14 (SVS = 0.0581)

## 1. Convergence & Parameter Evolution Overview

### Figure 1: Optimization SVS Convergence & Spec Compliance Margins
*Closed-loop trajectory across 18 evaluations and final hard specification margins.*

![Figure 1: Optimization SVS Convergence & Spec Compliance Margins](figures/svs_convergence.png)

### Figure 2: Design Parameter Evolution Across Iterations
*Normalized trajectory (% of parameter bounds) of the top varied sizing and bias variables across closed-loop optimization.*

![Figure 2: Design Parameter Evolution Across Iterations](figures/param_trajectory.png)

### Phase-by-Phase Strategy Efficiency

| Phase | Evals | Accepted (Best) | Best SVS Reached |
| :--- | :--- | :--- | :--- |
| `smoke` | 1 | 1 | 4.8721 |
| `physics` | 17 | 7 | 0.0581 |

## 2. Complete Iteration-by-Iteration Change Table

| Iter | Phase | Targeted Metric | Parameter Changes | SVS | Delta SVS | Status | Engineering Rationale |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `smoke` | `fom_gbw_per_mw` | `l_in=180n; l_pload=250n; v_bn=520m; v_bncas=780m ...` | 4.8721 | baseline | **BEST** | Initial nominal baseline evaluation |
| 2 | `physics` | `min_sat_margin_v` | `v_bn: 520m -> 535m; v_bncas: 780m -> 885m; v_bp: 680m -> 685m; v_bpcas: 450m -> 435m` | 5.3307 | +0.4586 | **rejected** | Cascode stability/headroom skill: measured-Vth (Vtn=0.40V, Vtp=0.33V) bias stack centering |
| 3 | `physics` | `min_sat_margin_v` | `v_bn: 520m -> 485m` | 2.7797 | -2.0923 | **BEST** | MP_LD1 violates saturation (MP_LD1 left saturation: in triode (region=1, Vds=-0.1587, Vdsat=-0.2913).): relieve excess stack current (low... |
| 4 | `physics` | `min_sat_margin_v` | `v_bn: 485m -> 520m; v_bncas: 780m -> 885m; v_bp: 680m -> 685m; v_bpcas: 450m -> 435m` | 4.4549 | +1.6751 | **rejected** | Cascode stability/headroom skill: measured-Vth (Vtn=0.40V, Vtp=0.33V) bias stack centering |
| 5 | `physics` | `min_sat_margin_v` | `v_bn: 485m -> 440m` | 0.6520 | -2.1277 | **BEST** | MP_LD1 violates saturation (MP_LD1 left saturation: in triode (region=1, Vds=-0.1818, Vdsat=-0.2426).): relieve excess stack current (low... |
| 6 | `physics` | `min_sat_margin_v` | `v_bn: 440m -> 510m; v_bncas: 780m -> 885m; v_bpcas: 450m -> 430m` | 3.7108 | +3.0587 | **rejected** | Cascode stability/headroom skill: measured-Vth (Vtn=0.40V, Vtp=0.34V) bias stack centering |
| 7 | `physics` | `min_sat_margin_v` | `w_pload: 14u -> 17.5u` | 0.6511 | -0.0010 | **BEST** | MP_LD1 violates saturation (MP_LD1 saturation margin 29.6 mV < 40 mV.): relieve excess stack current (lower v_bn) or widen headroom-limit... |
| 8 | `physics` | `min_sat_margin_v` | `v_bn: 440m -> 510m; v_bncas: 780m -> 885m; v_bpcas: 450m -> 430m` | 2.9348 | +2.2838 | **rejected** | Cascode stability/headroom skill: measured-Vth (Vtn=0.40V, Vtp=0.34V) bias stack centering |
| 9 | `physics` | `min_sat_margin_v` | `w_in: 16u -> 20u` | 0.3873 | -0.2638 | **BEST** | MN_TAIL violates saturation (MN_TAIL saturation margin 17.8 mV < 40 mV.): relieve excess stack current (lower v_bn) or widen headroom-lim... |
| 10 | `physics` | `min_sat_margin_v` | `v_bn: 440m -> 510m; v_bncas: 780m -> 890m; v_bpcas: 450m -> 430m` | 3.3190 | +2.9317 | **rejected** | Cascode stability/headroom skill: measured-Vth (Vtn=0.41V, Vtp=0.34V) bias stack centering |
| 11 | `physics` | `min_sat_margin_v` | `w_in: 20u -> 24.58u` | 0.1546 | -0.2327 | **BEST** | MN_TAIL violates saturation (MN_TAIL saturation margin 28.1 mV < 40 mV.): relieve excess stack current (lower v_bn) or widen headroom-lim... |
| 12 | `physics` | `min_sat_margin_v` | `v_bn: 440m -> 510m; v_bncas: 780m -> 890m; v_bpcas: 450m -> 430m` | 3.6206 | +3.4660 | **rejected** | Cascode stability/headroom skill: measured-Vth (Vtn=0.41V, Vtp=0.34V) bias stack centering |
| 13 | `physics` | `min_sat_margin_v` | `w_in: 24.58u -> 26.61u` | 0.0837 | -0.0709 | **BEST** | MN_TAIL violates saturation (MN_TAIL saturation margin 37.2 mV < 40 mV.): relieve excess stack current (lower v_bn) or widen headroom-lim... |
| 14 | `physics` | `gain_db` | `l_in: 180n -> 225n; l_pload: 250n -> 315n` | 0.0581 | -0.0256 | **BEST** | Coupled gain skill: co-lengthen (l_in, l_pload) by 1.25x (+4.6 dB needed) to raise NMOS+PMOS ro |
| 15 | `physics` | `gain_db` | `l_in: 225n -> 265n; l_pload: 315n -> 370n` | 0.0608 | +0.0027 | **rejected** | Coupled gain skill: co-lengthen (l_in, l_pload) by 1.18x (+3.2 dB needed) to raise NMOS+PMOS ro |
| 16 | `physics` | `gain_db` | `l_pload: 315n -> 365n` | 0.0729 | +0.0147 | **rejected** | Coupled gain skill: lengthen load l_pload to boost gain without increasing input capacitance |
| 17 | `physics` | `gain_db` | `l_in: 225n -> 280n` | 0.0910 | +0.0329 | **rejected** | gain_db below target (51.80 vs 55.0): increase channel length L to boost output resistance ro = 1/gds (intrinsic gain gm/gds), or widen i... |
| 18 | `physics` | `gain_db` | `l_in: 225n -> 125n` | 0.0924 | +0.0342 | **rejected** | gain_db below target (51.80 vs 55.0): increase channel length L to boost output resistance ro = 1/gds (intrinsic gain gm/gds), or widen i... |

## 3. Accepted Milestone Engineering Walkthrough

### Iteration 1 (SVS = 4.8721, Hard Specs Passed: 3/6)
- **Targeted Metric:** `fom_gbw_per_mw`
- **Parameter Update:** `l_in`: `init` -> `180n`, `l_pload`: `init` -> `250n`, `v_bn`: `init` -> `520m`, `v_bncas`: `init` -> `780m`, `v_bp`: `init` -> `680m`, `v_bpcas`: `init` -> `450m`
- **Rationale:** Initial nominal baseline evaluation
- **Remaining Gaps:** `gain_db` (40.28 dB vs >= 55 dB), `p_dc_w` (581.1 uW vs <= 450.0 uW), `min_sat_margin_v` (-132.5 mV vs >= 40.0 mV)

### Iteration 3 (SVS = 2.7797, Hard Specs Passed: 3/6)
- **Targeted Metric:** `min_sat_margin_v`
- **Parameter Update:** `v_bn`: `520m` -> `485m`
- **Rationale:** MP_LD1 violates saturation (MP_LD1 left saturation: in triode (region=1, Vds=-0.1587, Vdsat=-0.2913).): relieve excess stack current (lower v_bn) or widen headroom-limited device to restore Vds - Vdsat >= 50 mV. (v_bn: 520m -> 485m)
- **Remaining Gaps:** `gain_db` (43.09 dB vs >= 55 dB), `p_dc_w` (470.5 uW vs <= 450.0 uW), `min_sat_margin_v` (-60.7 mV vs >= 40.0 mV)

### Iteration 5 (SVS = 0.6520, Hard Specs Passed: 4/6)
- **Targeted Metric:** `min_sat_margin_v`
- **Parameter Update:** `v_bn`: `485m` -> `440m`
- **Rationale:** MP_LD1 violates saturation (MP_LD1 left saturation: in triode (region=1, Vds=-0.1818, Vdsat=-0.2426).): relieve excess stack current (lower v_bn) or widen headroom-limited device to restore Vds - Vdsat >= 50 mV. (v_bn: 485m -> 440m)
- **Remaining Gaps:** `gain_db` (49.71 dB vs >= 55 dB), `min_sat_margin_v` (17.8 mV vs >= 40.0 mV)

### Iteration 7 (SVS = 0.6511, Hard Specs Passed: 4/6)
- **Targeted Metric:** `min_sat_margin_v`
- **Parameter Update:** `w_pload`: `14u` -> `17.5u`
- **Rationale:** MP_LD1 violates saturation (MP_LD1 saturation margin 29.6 mV < 40 mV.): relieve excess stack current (lower v_bn) or widen headroom-limited device to restore Vds - Vdsat >= 50 mV. (w_pload: 14u -> 17.5u)
- **Remaining Gaps:** `gain_db` (49.74 dB vs >= 55 dB), `min_sat_margin_v` (17.8 mV vs >= 40.0 mV)

### Iteration 9 (SVS = 0.3873, Hard Specs Passed: 4/6)
- **Targeted Metric:** `min_sat_margin_v`
- **Parameter Update:** `w_in`: `16u` -> `20u`
- **Rationale:** MN_TAIL violates saturation (MN_TAIL saturation margin 17.8 mV < 40 mV.): relieve excess stack current (lower v_bn) or widen headroom-limited device to restore Vds - Vdsat >= 50 mV. (w_in: 16u -> 20u)
- **Remaining Gaps:** `gain_db` (50.05 dB vs >= 55 dB), `min_sat_margin_v` (28.1 mV vs >= 40.0 mV)

### Iteration 11 (SVS = 0.1546, Hard Specs Passed: 4/6)
- **Targeted Metric:** `min_sat_margin_v`
- **Parameter Update:** `w_in`: `20u` -> `24.58u`
- **Rationale:** MN_TAIL violates saturation (MN_TAIL saturation margin 28.1 mV < 40 mV.): relieve excess stack current (lower v_bn) or widen headroom-limited device to restore Vds - Vdsat >= 50 mV. (w_in: 20u -> 24.58u)
- **Remaining Gaps:** `gain_db` (50.31 dB vs >= 55 dB), `min_sat_margin_v` (37.2 mV vs >= 40.0 mV)

### Iteration 13 (SVS = 0.0837, Hard Specs Passed: 5/6)
- **Targeted Metric:** `min_sat_margin_v`
- **Parameter Update:** `w_in`: `24.58u` -> `26.61u`
- **Rationale:** MN_TAIL violates saturation (MN_TAIL saturation margin 37.2 mV < 40 mV.): relieve excess stack current (lower v_bn) or widen headroom-limited device to restore Vds - Vdsat >= 50 mV. (w_in: 24.58u -> 26.61u)
- **Remaining Gaps:** `gain_db` (50.4 dB vs >= 55 dB)

### Iteration 14 (SVS = 0.0581, Hard Specs Passed: 5/6)
- **Targeted Metric:** `gain_db`
- **Parameter Update:** `l_in`: `180n` -> `225n`, `l_pload`: `250n` -> `315n`
- **Rationale:** Coupled gain skill: co-lengthen (l_in, l_pload) by 1.25x (+4.6 dB needed) to raise NMOS+PMOS ro
- **Remaining Gaps:** `gain_db` (51.8 dB vs >= 55 dB)

## 4. Key Trade-Offs Observed in Rejected Probes

- **Iter 2 (`min_sat_margin_v`):** Moving `v_bn` (520m -> 535m), `v_bncas` (780m -> 885m), `v_bp` (680m -> 685m) regressed SVS to 5.3307 — Cascode stability/headroom skill: measured-Vth (Vtn=0.40V, Vtp=0.33V) bias stack centering
- **Iter 4 (`min_sat_margin_v`):** Moving `v_bn` (485m -> 520m), `v_bncas` (780m -> 885m), `v_bp` (680m -> 685m) regressed SVS to 4.4549 — Cascode stability/headroom skill: measured-Vth (Vtn=0.40V, Vtp=0.33V) bias stack centering
- **Iter 6 (`min_sat_margin_v`):** Moving `v_bn` (440m -> 510m), `v_bncas` (780m -> 885m), `v_bpcas` (450m -> 430m) regressed SVS to 3.7108 — Cascode stability/headroom skill: measured-Vth (Vtn=0.40V, Vtp=0.34V) bias stack centering
- **Iter 8 (`min_sat_margin_v`):** Moving `v_bn` (440m -> 510m), `v_bncas` (780m -> 885m), `v_bpcas` (450m -> 430m) regressed SVS to 2.9348 — Cascode stability/headroom skill: measured-Vth (Vtn=0.40V, Vtp=0.34V) bias stack centering
- **Iter 10 (`min_sat_margin_v`):** Moving `v_bn` (440m -> 510m), `v_bncas` (780m -> 890m), `v_bpcas` (450m -> 430m) regressed SVS to 3.3190 — Cascode stability/headroom skill: measured-Vth (Vtn=0.41V, Vtp=0.34V) bias stack centering
