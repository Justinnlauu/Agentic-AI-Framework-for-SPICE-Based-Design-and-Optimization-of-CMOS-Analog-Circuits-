# tier3_shunt_feedback_tia — Iteration Log & Engineering Rationale

Total Optimization Iterations: 18 | Accepted Improvements: 13 (72%) | Post-Signoff Probes: 2 | Best Iteration: #20 (SVS = 0.0000)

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
| `smoke` | 1 | 1 | 2.4723 |
| `physics` | 17 | 12 | 0.0000 |
| `signoff` | 2 | 1 | 0.0000 |

## 2. Complete Iteration-by-Iteration Change Table

| Iter | Phase | Targeted Metric | Parameter Changes | SVS | Delta SVS | Status | Engineering Rationale |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `smoke` | `fom_tia_gbw_per_mw` | `l_buf=100n; l_core=65n; l_pk=1.5n; r_fb=1.2k ...` | 2.4723 | baseline | **BEST** | Initial nominal baseline evaluation |
| 2 | `physics` | `min_sat_margin_v` | `v_bbuf: 550m -> 585m` | 3.1016 | +0.6293 | **rejected** | MN_BSINK violates saturation (MN_BSINK left saturation: in triode (region=1, Vds=0.0959, Vdsat=0.1429).): relieve excess stack current (l... |
| 3 | `physics` | `min_sat_margin_v` | `w_n_core: 24u -> 30u` | 2.7494 | +0.2770 | **rejected** | MN_BSINK violates saturation (MN_BSINK left saturation: in triode (region=1, Vds=0.0959, Vdsat=0.1429).): relieve excess stack current (l... |
| 4 | `physics` | `min_sat_margin_v` | `v_bbuf: 550m -> 490m` | 1.2027 | -1.2696 | **BEST** | MN_BSINK violates saturation (MN_BSINK left saturation: in triode (region=1, Vds=0.0959, Vdsat=0.1429).): relieve excess stack current (l... |
| 5 | `physics` | `min_sat_margin_v` | `v_bbuf: 490m -> 450m` | 0.3127 | -0.8900 | **BEST** | MN_BSINK violates saturation (MN_BSINK left saturation: in triode (region=1, Vds=0.1209, Vdsat=0.1173).): relieve excess stack current (l... |
| 6 | `physics` | `bw_3db_hz` | `l_pk: 1.5n -> 1.85n` | 0.3085 | -0.0042 | **BEST** | bw_3db_hz below target (3436610998.6 vs 5000000000.0): increase gm (widen input/core or raise bias current) or shorten L / reduce compens... |
| 7 | `physics` | `bw_3db_hz` | `l_pk: 1.85n -> 2.85n` | 0.2956 | -0.0129 | **BEST** | bw_3db_hz below target (3457822420.3 vs 5000000000.0): increase gm (widen input/core or raise bias current) or shorten L / reduce compens... |
| 8 | `physics` | `bw_3db_hz` | `l_pk: 2.85n -> 4.4n` | 0.2730 | -0.0226 | **BEST** | bw_3db_hz below target (3522456584.2 vs 5000000000.0): increase gm (widen input/core or raise bias current) or shorten L / reduce compens... |
| 9 | `physics` | `bw_3db_hz` | `l_pk: 4.4n -> 6.8n` | 0.2348 | -0.0382 | **BEST** | bw_3db_hz below target (3635437351.8 vs 5000000000.0): increase gm (widen input/core or raise bias current) or shorten L / reduce compens... |
| 10 | `physics` | `bw_3db_hz` | `l_pk: 6.8n -> 10n` | 0.1713 | -0.0635 | **BEST** | bw_3db_hz below target (3826336482.2 vs 5000000000.0): increase gm (widen input/core or raise bias current) or shorten L / reduce compens... |
| 11 | `physics` | `bw_3db_hz` | `w_n_core: 24u -> 13.2u` | 0.1097 | -0.0616 | **BEST** | bw_3db_hz below target (4143659941.6 vs 5000000000.0): increase gm (widen input/core or raise bias current) or shorten L / reduce compens... |
| 12 | `physics` | `bw_3db_hz` | `w_n_core: 13.2u -> 7.26u` | 0.0685 | -0.0411 | **BEST** | bw_3db_hz below target (4451580297.5 vs 5000000000.0): increase gm (widen input/core or raise bias current) or shorten L / reduce compens... |
| 13 | `physics` | `bw_3db_hz` | `w_n_core: 7.26u -> 3.995u` | 0.0660 | -0.0025 | **BEST** | bw_3db_hz below target (4657307939.8 vs 5000000000.0): increase gm (widen input/core or raise bias current) or shorten L / reduce compens... |
| 14 | `physics` | `bw_3db_hz` | `w_n_core: 3.995u -> 2.195u` | 0.0952 | +0.0292 | **rejected** | bw_3db_hz below target (4669934783.2 vs 5000000000.0): increase gm (widen input/core or raise bias current) or shorten L / reduce compens... |
| 15 | `physics` | `bw_3db_hz` | `l_core: 65n -> 60n` | 0.1636 | +0.0976 | **rejected** | bw_3db_hz below target (4669934783.2 vs 5000000000.0): increase gm (widen input/core or raise bias current) or shorten L / reduce compens... |
| 16 | `physics` | `bw_3db_hz` | `w_n_core: 3.995u -> 6.19u` | 0.0653 | -0.0007 | **BEST** | bw_3db_hz below target (4669934783.2 vs 5000000000.0): increase gm (widen input/core or raise bias current) or shorten L / reduce compens... |
| 17 | `physics` | `bw_3db_hz` | `w_n_core: 6.19u -> 9.595u` | 0.0846 | +0.0192 | **rejected** | bw_3db_hz below target (4673269959.2 vs 5000000000.0): increase gm (widen input/core or raise bias current) or shorten L / reduce compens... |
| 18 | `physics` | `bw_3db_hz` | `l_core: 65n -> 70n` | 0.0000 | -0.0653 | **BEST** | bw_3db_hz below target (4673269959.2 vs 5000000000.0): increase gm (widen input/core or raise bias current) or shorten L / reduce compens... |
| 19 | `signoff` | `nominal_signoff_retention` | `w_bsink: 16u -> 16.8u; w_buf: 20u -> 21u; w_n_core: 6.19u -> 6.5u; w_p_core: 36u -> 37.8u` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_+5pct |
| 20 | `signoff` | `nominal_signoff_retention` | `w_bsink: 16u -> 15.2u; w_buf: 20u -> 19u; w_n_core: 6.19u -> 5.88u; w_p_core: 36u -> 34.2u` | 0.0000 | +0.0000 | **BEST** | signoff_sensitivity_-5pct |

## 3. Accepted Milestone Engineering Walkthrough

### Iteration 1 (SVS = 2.4723, Hard Specs Passed: 2/5)
- **Targeted Metric:** `fom_tia_gbw_per_mw`
- **Parameter Update:** `l_buf`: `init` -> `100n`, `l_core`: `init` -> `65n`, `l_pk`: `init` -> `1.5n`, `r_fb`: `init` -> `1.2k`, `v_bbuf`: `init` -> `550m`, `w_bsink`: `init` -> `16u`
- **Rationale:** Initial nominal baseline evaluation
- **Remaining Gaps:** `zt_db_ohm` (55.56 dBOhm vs >= 58 dBOhm), `bw_3db_hz` (3.72 GHz vs >= 5.00 GHz), `min_sat_margin_v` (-47.0 mV vs >= 40.0 mV)

### Iteration 4 (SVS = 1.2027, Hard Specs Passed: 2/5)
- **Targeted Metric:** `min_sat_margin_v`
- **Parameter Update:** `v_bbuf`: `550m` -> `490m`
- **Rationale:** MN_BSINK violates saturation (MN_BSINK left saturation: in triode (region=1, Vds=0.0959, Vdsat=0.1429).): relieve excess stack current (lower v_bn) or widen headroom-limited device to restore Vds - Vdsat >= 50 mV. (v_bbuf: 550m -> 490m)
- **Remaining Gaps:** `zt_db_ohm` (57.29 dBOhm vs >= 58 dBOhm), `bw_3db_hz` (3.60 GHz vs >= 5.00 GHz), `min_sat_margin_v` (3.6 mV vs >= 40.0 mV)

### Iteration 5 (SVS = 0.3127, Hard Specs Passed: 3/5)
- **Targeted Metric:** `min_sat_margin_v`
- **Parameter Update:** `v_bbuf`: `490m` -> `450m`
- **Rationale:** MN_BSINK violates saturation (MN_BSINK left saturation: in triode (region=1, Vds=0.1209, Vdsat=0.1173).): relieve excess stack current (lower v_bn) or widen headroom-limited device to restore Vds - Vdsat >= 50 mV. (v_bbuf: 490m -> 450m)
- **Remaining Gaps:** `zt_db_ohm` (58 dBOhm vs >= 58 dBOhm), `bw_3db_hz` (3.44 GHz vs >= 5.00 GHz)

### Iteration 6 (SVS = 0.3085, Hard Specs Passed: 3/5)
- **Targeted Metric:** `bw_3db_hz`
- **Parameter Update:** `l_pk`: `1.5n` -> `1.85n`
- **Rationale:** bw_3db_hz below target (3436610998.6 vs 5000000000.0): increase gm (widen input/core or raise bias current) or shorten L / reduce compensation capacitance Cc to push dominant pole higher. (l_pk: 1.5n -> 1.85n)
- **Remaining Gaps:** `zt_db_ohm` (58 dBOhm vs >= 58 dBOhm), `bw_3db_hz` (3.46 GHz vs >= 5.00 GHz)

### Iteration 7 (SVS = 0.2956, Hard Specs Passed: 3/5)
- **Targeted Metric:** `bw_3db_hz`
- **Parameter Update:** `l_pk`: `1.85n` -> `2.85n`
- **Rationale:** bw_3db_hz below target (3457822420.3 vs 5000000000.0): increase gm (widen input/core or raise bias current) or shorten L / reduce compensation capacitance Cc to push dominant pole higher. (l_pk: 1.85n -> 2.85n)
- **Remaining Gaps:** `zt_db_ohm` (58 dBOhm vs >= 58 dBOhm), `bw_3db_hz` (3.52 GHz vs >= 5.00 GHz)

### Iteration 8 (SVS = 0.2730, Hard Specs Passed: 3/5)
- **Targeted Metric:** `bw_3db_hz`
- **Parameter Update:** `l_pk`: `2.85n` -> `4.4n`
- **Rationale:** bw_3db_hz below target (3522456584.2 vs 5000000000.0): increase gm (widen input/core or raise bias current) or shorten L / reduce compensation capacitance Cc to push dominant pole higher. (l_pk: 2.85n -> 4.4n)
- **Remaining Gaps:** `zt_db_ohm` (58 dBOhm vs >= 58 dBOhm), `bw_3db_hz` (3.64 GHz vs >= 5.00 GHz)

### Iteration 9 (SVS = 0.2348, Hard Specs Passed: 3/5)
- **Targeted Metric:** `bw_3db_hz`
- **Parameter Update:** `l_pk`: `4.4n` -> `6.8n`
- **Rationale:** bw_3db_hz below target (3635437351.8 vs 5000000000.0): increase gm (widen input/core or raise bias current) or shorten L / reduce compensation capacitance Cc to push dominant pole higher. (l_pk: 4.4n -> 6.8n)
- **Remaining Gaps:** `zt_db_ohm` (58 dBOhm vs >= 58 dBOhm), `bw_3db_hz` (3.83 GHz vs >= 5.00 GHz)

### Iteration 10 (SVS = 0.1713, Hard Specs Passed: 3/5)
- **Targeted Metric:** `bw_3db_hz`
- **Parameter Update:** `l_pk`: `6.8n` -> `10n`
- **Rationale:** bw_3db_hz below target (3826336482.2 vs 5000000000.0): increase gm (widen input/core or raise bias current) or shorten L / reduce compensation capacitance Cc to push dominant pole higher. (l_pk: 6.8n -> 10n)
- **Remaining Gaps:** `zt_db_ohm` (58 dBOhm vs >= 58 dBOhm), `bw_3db_hz` (4.14 GHz vs >= 5.00 GHz)

### Iteration 11 (SVS = 0.1097, Hard Specs Passed: 4/5)
- **Targeted Metric:** `bw_3db_hz`
- **Parameter Update:** `w_n_core`: `24u` -> `13.2u`
- **Rationale:** bw_3db_hz below target (4143659941.6 vs 5000000000.0): increase gm (widen input/core or raise bias current) or shorten L / reduce compensation capacitance Cc to push dominant pole higher. (w_n_core: 24u -> 13.2u)
- **Remaining Gaps:** `bw_3db_hz` (4.45 GHz vs >= 5.00 GHz)

### Iteration 12 (SVS = 0.0685, Hard Specs Passed: 4/5)
- **Targeted Metric:** `bw_3db_hz`
- **Parameter Update:** `w_n_core`: `13.2u` -> `7.26u`
- **Rationale:** bw_3db_hz below target (4451580297.5 vs 5000000000.0): increase gm (widen input/core or raise bias current) or shorten L / reduce compensation capacitance Cc to push dominant pole higher. (w_n_core: 13.2u -> 7.26u)
- **Remaining Gaps:** `bw_3db_hz` (4.66 GHz vs >= 5.00 GHz)

### Iteration 13 (SVS = 0.0660, Hard Specs Passed: 4/5)
- **Targeted Metric:** `bw_3db_hz`
- **Parameter Update:** `w_n_core`: `7.26u` -> `3.995u`
- **Rationale:** bw_3db_hz below target (4657307939.8 vs 5000000000.0): increase gm (widen input/core or raise bias current) or shorten L / reduce compensation capacitance Cc to push dominant pole higher. (w_n_core: 7.26u -> 3.995u)
- **Remaining Gaps:** `bw_3db_hz` (4.67 GHz vs >= 5.00 GHz)

### Iteration 16 (SVS = 0.0653, Hard Specs Passed: 4/5)
- **Targeted Metric:** `bw_3db_hz`
- **Parameter Update:** `w_n_core`: `3.995u` -> `6.19u`
- **Rationale:** bw_3db_hz below target (4669934783.2 vs 5000000000.0): increase gm (widen input/core or raise bias current) or shorten L / reduce compensation capacitance Cc to push dominant pole higher. (w_n_core: 3.995u -> 6.19u)
- **Remaining Gaps:** `bw_3db_hz` (4.67 GHz vs >= 5.00 GHz)

### Iteration 18 (SVS = 0.0000, Hard Specs Passed: 5/5)
- **Targeted Metric:** `bw_3db_hz`
- **Parameter Update:** `l_core`: `65n` -> `70n`
- **Rationale:** bw_3db_hz below target (4673269959.2 vs 5000000000.0): increase gm (widen input/core or raise bias current) or shorten L / reduce compensation capacitance Cc to push dominant pole higher. (l_core: 65n -> 70n)
- **Remaining Gaps:** None — all hard specifications met!

## 4. Key Trade-Offs Observed in Rejected Probes

- **Iter 2 (`min_sat_margin_v`):** Moving `v_bbuf` (550m -> 585m) regressed SVS to 3.1016 — MN_BSINK violates saturation (MN_BSINK left saturation: in triode (region=1, Vds=0.0959, Vdsat=0.1429).): relieve excess stack current (l...
- **Iter 3 (`min_sat_margin_v`):** Moving `w_n_core` (24u -> 30u) regressed SVS to 2.7494 — MN_BSINK violates saturation (MN_BSINK left saturation: in triode (region=1, Vds=0.0959, Vdsat=0.1429).): relieve excess stack current (l...
- **Iter 14 (`bw_3db_hz`):** Moving `w_n_core` (3.995u -> 2.195u) regressed SVS to 0.0952 — bw_3db_hz below target (4669934783.2 vs 5000000000.0): increase gm (widen input/core or raise bias current) or shorten L / reduce compens...
- **Iter 15 (`bw_3db_hz`):** Moving `l_core` (65n -> 60n) regressed SVS to 0.1636 — bw_3db_hz below target (4669934783.2 vs 5000000000.0): increase gm (widen input/core or raise bias current) or shorten L / reduce compens...
- **Iter 17 (`bw_3db_hz`):** Moving `w_n_core` (6.19u -> 9.595u) regressed SVS to 0.0846 — bw_3db_hz below target (4673269959.2 vs 5000000000.0): increase gm (widen input/core or raise bias current) or shorten L / reduce compens...
