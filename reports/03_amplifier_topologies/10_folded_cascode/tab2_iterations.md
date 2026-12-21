# suite_10_folded_cascode — Iteration Log & Engineering Rationale

Total Optimization Iterations: 18 | Accepted Improvements: 6 (33%) | Post-Signoff Probes: 0 | Best Iteration: #16 (SVS = 0.1494)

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
| `smoke` | 1 | 1 | 2.2189 |
| `physics` | 17 | 5 | 0.1494 |

## 2. Complete Iteration-by-Iteration Change Table

| Iter | Phase | Targeted Metric | Parameter Changes | SVS | Delta SVS | Status | Engineering Rationale |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `smoke` | `fom_gbw_per_mw` | `l_in=180n; l_mir=250n; v_bn=520m; v_bncas=680m ...` | 2.2189 | baseline | **BEST** | Initial nominal baseline evaluation |
| 2 | `physics` | `min_sat_margin_v` | `v_bn: 520m -> 525m; v_bncas: 680m -> 725m; v_bpcas: 400m -> 385m; v_bpfold: 650m -> 655m` | 3.5152 | +1.2964 | **rejected** | Cascode stability/headroom skill: measured-Vth (Vtn=0.39V, Vtp=0.35V) bias stack centering |
| 3 | `physics` | `min_sat_margin_v` | `v_bn: 520m -> 485m` | 0.7520 | -1.4668 | **BEST** | MN_TAIL violates saturation (MN_TAIL left saturation: in triode (region=1, Vds=0.1558, Vdsat=0.1798).): relieve excess stack current (low... |
| 4 | `physics` | `min_sat_margin_v` | `v_bn: 485m -> 510m; v_bncas: 680m -> 725m; v_bpcas: 400m -> 385m; v_bpfold: 650m -> 655m` | 2.7998 | +2.0478 | **rejected** | Cascode stability/headroom skill: measured-Vth (Vtn=0.39V, Vtp=0.34V) bias stack centering |
| 5 | `physics` | `min_sat_margin_v` | `v_bn: 485m -> 470m` | 0.3132 | -0.4388 | **BEST** | MN_TAIL violates saturation (MN_TAIL saturation margin 16.0 mV < 40 mV.): relieve excess stack current (lower v_bn) or widen headroom-lim... |
| 6 | `physics` | `min_sat_margin_v` | `v_bn: 470m -> 505m; v_bncas: 680m -> 725m; v_bpcas: 400m -> 385m; v_bpfold: 650m -> 655m` | 2.5803 | +2.2671 | **rejected** | Cascode stability/headroom skill: measured-Vth (Vtn=0.39V, Vtp=0.34V) bias stack centering |
| 7 | `physics` | `min_sat_margin_v` | `v_bn: 470m -> 465m` | 0.1689 | -0.1443 | **BEST** | MN_TAIL violates saturation (MN_TAIL saturation margin 33.8 mV < 40 mV.): relieve excess stack current (lower v_bn) or widen headroom-lim... |
| 8 | `physics` | `min_sat_margin_v` | `v_bn: 465m -> 430m` | 0.2273 | +0.0584 | **rejected** | MN_TAIL violates saturation (MN_TAIL saturation margin 39.7 mV < 40 mV.): relieve excess stack current (lower v_bn) or widen headroom-lim... |
| 9 | `physics` | `min_sat_margin_v` | `v_bpfold: 650m -> 685m` | 1.4283 | +1.2594 | **rejected** | MN_TAIL violates saturation (MN_TAIL saturation margin 39.7 mV < 40 mV.): relieve excess stack current (lower v_bn) or widen headroom-lim... |
| 10 | `physics` | `min_sat_margin_v` | `v_bn: 465m -> 525m` | 2.5072 | +2.3383 | **rejected** | MN_TAIL violates saturation (MN_TAIL saturation margin 39.7 mV < 40 mV.): relieve excess stack current (lower v_bn) or widen headroom-lim... |
| 11 | `physics` | `min_sat_margin_v` | `v_bpfold: 650m -> 615m` | 1.4553 | +1.2864 | **rejected** | MN_TAIL violates saturation (MN_TAIL saturation margin 39.7 mV < 40 mV.): relieve excess stack current (lower v_bn) or widen headroom-lim... |
| 12 | `physics` | `min_sat_margin_v` | `v_bpcas: 400m -> 435m` | 0.1562 | -0.0127 | **BEST** | MN_TAIL violates saturation (MN_TAIL saturation margin 39.7 mV < 40 mV.): relieve excess stack current (lower v_bn) or widen headroom-lim... |
| 13 | `physics` | `gain_db` | `l_in: 180n -> 250n; l_mir: 250n -> 350n` | 0.2443 | +0.0881 | **rejected** | Coupled gain skill: co-lengthen (l_in, l_mir) by 1.40x (+8.9 dB needed) to raise NMOS+PMOS ro |
| 14 | `physics` | `gain_db` | `l_mir: 250n -> 325n` | 0.1944 | +0.0381 | **rejected** | Coupled gain skill: lengthen load l_mir to boost gain without increasing input capacitance |
| 15 | `physics` | `gain_db` | `l_in: 180n -> 225n` | 0.3177 | +0.1615 | **rejected** | gain_db below target (49.10 vs 58.0): increase channel length L to boost output resistance ro = 1/gds (intrinsic gain gm/gds), or widen i... |
| 16 | `physics` | `gain_db` | `l_in: 180n -> 100n` | 0.1494 | -0.0068 | **BEST** | gain_db below target (49.10 vs 58.0): increase channel length L to boost output resistance ro = 1/gds (intrinsic gain gm/gds), or widen i... |
| 17 | `physics` | `gain_db` | `l_in: 100n -> 140n; l_mir: 250n -> 350n` | 0.1998 | +0.0504 | **rejected** | Coupled gain skill: co-lengthen (l_in, l_mir) by 1.40x (+8.5 dB needed) to raise NMOS+PMOS ro |
| 18 | `physics` | `gain_db` | `l_mir: 250n -> 325n` | 0.1665 | +0.0171 | **rejected** | Coupled gain skill: lengthen load l_mir to boost gain without increasing input capacitance |

## 3. Accepted Milestone Engineering Walkthrough

### Iteration 1 (SVS = 2.2189, Hard Specs Passed: 3/6)
- **Targeted Metric:** `fom_gbw_per_mw`
- **Parameter Update:** `l_in`: `init` -> `180n`, `l_mir`: `init` -> `250n`, `v_bn`: `init` -> `520m`, `v_bncas`: `init` -> `680m`, `v_bpcas`: `init` -> `400m`, `v_bpfold`: `init` -> `650m`
- **Rationale:** Initial nominal baseline evaluation
- **Remaining Gaps:** `gain_db` (48.03 dB vs >= 58 dB), `p_dc_w` (686.2 uW vs <= 650.0 uW), `min_sat_margin_v` (-39.7 mV vs >= 40.0 mV)

### Iteration 3 (SVS = 0.7520, Hard Specs Passed: 3/6)
- **Targeted Metric:** `min_sat_margin_v`
- **Parameter Update:** `v_bn`: `520m` -> `485m`
- **Rationale:** MN_TAIL violates saturation (MN_TAIL left saturation: in triode (region=1, Vds=0.1558, Vdsat=0.1798).): relieve excess stack current (lower v_bn) or widen headroom-limited device to restore Vds - Vdsat >= 50 mV. (v_bn: 520m -> 485m)
- **Remaining Gaps:** `gain_db` (50.92 dB vs >= 58 dB), `p_dc_w` (669.9 uW vs <= 650.0 uW), `min_sat_margin_v` (16.0 mV vs >= 40.0 mV)

### Iteration 5 (SVS = 0.3132, Hard Specs Passed: 3/6)
- **Targeted Metric:** `min_sat_margin_v`
- **Parameter Update:** `v_bn`: `485m` -> `470m`
- **Rationale:** MN_TAIL violates saturation (MN_TAIL saturation margin 16.0 mV < 40 mV.): relieve excess stack current (lower v_bn) or widen headroom-limited device to restore Vds - Vdsat >= 50 mV. (v_bn: 485m -> 470m)
- **Remaining Gaps:** `gain_db` (50.15 dB vs >= 58 dB), `p_dc_w` (664.1 uW vs <= 650.0 uW), `min_sat_margin_v` (33.8 mV vs >= 40.0 mV)

### Iteration 7 (SVS = 0.1689, Hard Specs Passed: 3/6)
- **Targeted Metric:** `min_sat_margin_v`
- **Parameter Update:** `v_bn`: `470m` -> `465m`
- **Rationale:** MN_TAIL violates saturation (MN_TAIL saturation margin 33.8 mV < 40 mV.): relieve excess stack current (lower v_bn) or widen headroom-limited device to restore Vds - Vdsat >= 50 mV. (v_bn: 470m -> 465m)
- **Remaining Gaps:** `gain_db` (49.71 dB vs >= 58 dB), `p_dc_w` (662.2 uW vs <= 650.0 uW), `min_sat_margin_v` (39.7 mV vs >= 40.0 mV)

### Iteration 12 (SVS = 0.1562, Hard Specs Passed: 4/6)
- **Targeted Metric:** `min_sat_margin_v`
- **Parameter Update:** `v_bpcas`: `400m` -> `435m`
- **Rationale:** MN_TAIL violates saturation (MN_TAIL saturation margin 39.7 mV < 40 mV.): relieve excess stack current (lower v_bn) or widen headroom-limited device to restore Vds - Vdsat >= 50 mV. (v_bpcas: 400m -> 435m)
- **Remaining Gaps:** `gain_db` (49.1 dB vs >= 58 dB), `p_dc_w` (651.8 uW vs <= 650.0 uW)

### Iteration 16 (SVS = 0.1494, Hard Specs Passed: 4/6)
- **Targeted Metric:** `gain_db`
- **Parameter Update:** `l_in`: `180n` -> `100n`
- **Rationale:** gain_db below target (49.10 vs 58.0): increase channel length L to boost output resistance ro = 1/gds (intrinsic gain gm/gds), or widen input stage for higher gm. (l_in: 180n -> 100n)
- **Remaining Gaps:** `gain_db` (49.55 dB vs >= 58 dB), `p_dc_w` (652.4 uW vs <= 650.0 uW)

## 4. Key Trade-Offs Observed in Rejected Probes

- **Iter 2 (`min_sat_margin_v`):** Moving `v_bn` (520m -> 525m), `v_bncas` (680m -> 725m), `v_bpcas` (400m -> 385m) regressed SVS to 3.5152 — Cascode stability/headroom skill: measured-Vth (Vtn=0.39V, Vtp=0.35V) bias stack centering
- **Iter 4 (`min_sat_margin_v`):** Moving `v_bn` (485m -> 510m), `v_bncas` (680m -> 725m), `v_bpcas` (400m -> 385m) regressed SVS to 2.7998 — Cascode stability/headroom skill: measured-Vth (Vtn=0.39V, Vtp=0.34V) bias stack centering
- **Iter 6 (`min_sat_margin_v`):** Moving `v_bn` (470m -> 505m), `v_bncas` (680m -> 725m), `v_bpcas` (400m -> 385m) regressed SVS to 2.5803 — Cascode stability/headroom skill: measured-Vth (Vtn=0.39V, Vtp=0.34V) bias stack centering
- **Iter 8 (`min_sat_margin_v`):** Moving `v_bn` (465m -> 430m) regressed SVS to 0.2273 — MN_TAIL violates saturation (MN_TAIL saturation margin 39.7 mV < 40 mV.): relieve excess stack current (lower v_bn) or widen headroom-lim...
- **Iter 9 (`min_sat_margin_v`):** Moving `v_bpfold` (650m -> 685m) regressed SVS to 1.4283 — MN_TAIL violates saturation (MN_TAIL saturation margin 39.7 mV < 40 mV.): relieve excess stack current (lower v_bn) or widen headroom-lim...
