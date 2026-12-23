# suite_01_diode_load — Circuit Summary & Verification Report

Status: CONVERGED (ALL HARD SPECS PASSED) | Topology: diode_load_cs (tier1, D = 5) | Process: 65 nm CMOS GP | Generated: 2026-12-23 12:04 UTC

## 1. Executive Verification & Figure-of-Merit Scorecard

| Key Performance Indicator | Value |
| :--- | :--- |
| Nominal Spec Signoff | CONVERGED (ALL HARD SPECS PASSED) |
| Evaluations to Best Design | Iteration #30 / 20 total evaluations |
| SVS Convergence (Init -> Best) | 5.7669 -> 0.0000 |
| Worst-Case Saturation Margin (Vds - Vdsat) | 146.5 mV |
| Total Active Gate Area (W*L) | 2.16 um^2 |
| Multi-Corner PVT Verification | Not run |
| Holistic Design Health Score (DHS) | **98.5 / 100 (Grade A+)** — Headroom 100, Area 99, Power 100, Bounds 100 |
| Post-Signoff +/-5% Width Sensitivity Retention | 100% |
| Small-Signal FoM (FoM_S = UGBW*CL/IDD) | 7580.6 MHz*pF/mA (at CL=1 pF) |

## 2. Modular Circuit Architecture & Per-Module Schematic Breakdown

Architecture: suite_01_diode_load (diode_load_cs)
Modularity Gate: Single-stage primitive (tier1, 2 devices): a flat TopologySchematicBuilder sheet is sufficient.

### Figure 1: Modular Circuit Architecture & Signal Flow
*suite_01_diode_load (diode_load_cs) decomposed into 1 functional block(s).*

![Figure 1: Modular Circuit Architecture & Signal Flow](figures/topology_diagram.png)

| Module Instance | Functional Block | Role | Devices | Interface (In -> Out) | Active Devices / Bias Current |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `I_CORE` | Core Stage (diode_load_cs) | `input_stage` | MN_IN, MP_DIODE | VIN / IREF -> VOUT / IOUT | 2 MOS (max Id = 67.8 uA) |

### 2.1 Module `I_CORE` — Core Stage (diode_load_cs)
- **Role & Function:** `input_stage` — Single-stage CMOS diode_load_cs core (2 active devices).
- **Port Interface:** Inputs: `VIN / IREF` | Outputs: `VOUT / IOUT` | Supplies: `VDD, VSS`
- **Devices:** MN_IN, MP_DIODE
- **Stage Operating Summary:** 2 active MOSFETs | Min Vds-Vdsat = 146.5 mV | Avg gm/Id = 8.2 1/V

### Figure 2: Module I_CORE Virtuoso Schematic — Core Stage (diode_load_cs) (c01_diode_load)
*Live Cadence Virtuoso schematic of `c01_diode_load` (MN_IN, MP_DIODE, 0 schCheck errors).*

![Figure 2: Module I_CORE Virtuoso Schematic — Core Stage (diode_load_cs) (c01_diode_load)](figures/c01_diode_load.png)

## 3. Target vs. Achieved Specifications & Multi-Corner Signoff

| Metric | Target | Achieved | Abs. Margin | Margin (%) | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `gain_db` | >= 10 dB | **11.8 dB** | 1.797 dB | +18.0% | PASS |
| `bw_3db_hz` | >= 80.00 MHz | **136.67 MHz** | 56.67 MHz | +70.8% | PASS |
| `p_dc_w` | <= 350.0 uW | **81.4 uW** | 268.6 uW | +76.7% | PASS |
| `min_sat_margin_v` | >= 50.0 mV | **146.5 mV** | 96.5 mV | +193.0% | PASS |

## 4. Cadence ADE L / ViVA Result Graphs & Simulated Waveforms

Direct electrical verification graphs exported from Cadence Virtuoso ADE L / ViVA XL and live Spectre PSF data (including multi-corner PVT overlays where simulated).

### Figure 3: Cadence Virtuoso ADE L / ViVA Result Graph
*Authentic waveform graph exported directly from Cadence Virtuoso ADE L / ViVA XL (vb_adel_viva_01_diode_load.png).*

![Figure 3: Cadence Virtuoso ADE L / ViVA Result Graph](figures/vb_adel_viva_01_diode_load.png)

### Figure 4: Spectre AC Bode Magnitude & Phase Response
*Measured directly from live Spectre PSF ASCII AC simulation data with specification target lines.*

![Figure 4: Spectre AC Bode Magnitude & Phase Response](figures/bode_response.png)


## 5. Transistor Operating Points, Headroom & Manufacturability

Worst Pelgrom sigma_Vth: 5.56 mV | Worst Current Mismatch: 7.48% | Est. Input-Referred Thermal Noise: 6.13 nV/sqrt(Hz)

| Device | Module | Region | Id | gm | gm/Id | gm*ro | Vds - Vdsat | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `MN_IN` | `I_CORE` | saturation | 67.8 uA | 926.5 uS | 13.7 1/V | 19.2 | 146.5 mV | SAT OK |
| `MP_DIODE` | `I_CORE` | saturation | 67.8 uA | 183.8 uS | 2.7 1/V | 35.4 | 346.3 mV | SAT OK |

### Figure 5: MOSFET Saturation Headroom (Vds - Vdsat) & gm/Id Dashboard
*Device-by-device saturation margin vs. spec threshold alongside inversion regime (gm/Id) and intrinsic gain (gm*ro).*

![Figure 5: MOSFET Saturation Headroom (Vds - Vdsat) & gm/Id Dashboard](figures/op_headroom.png)

## 6. Winning Device Sizing, Bound Audit & Next Engineering Actions

| Parameter | Initial | Winning Final | Change (%) | Bounds | Bound Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `w_in` | `12u` | **3.3u** | -72.5% | [400n, 60u] | INTERIOR |
| `l_in` | `120n` | **120n** | +0.0% | [65n, 1u] | INTERIOR |
| `w_ld` | `1u` | **2.2u** | +120.0% | [250n, 20u] | INTERIOR |
| `l_ld` | `800n` | **800n** | +0.0% | [100n, 4u] | INTERIOR |
| `v_in_cm` | `450m` | **430m** | -4.4% | [350m, 750m] | INTERIOR |

### Recommended Engineering Next Actions
- All nominal hard specifications pass with comfortable margin — proceed to PVT corner sweep, Virtuoso layout/PEX, and Monte Carlo mismatch signoff.

---

# suite_01_diode_load — Iteration Log & Engineering Rationale

Total Optimization Iterations: 20 | Accepted Improvements: 8 (40%) | Post-Signoff Probes: 12 | Best Iteration: #30 (SVS = 0.0000)

## 1. Convergence & Parameter Evolution Overview

### Figure 1: Optimization SVS Convergence & Spec Compliance Margins
*Closed-loop trajectory across 20 evaluations and final hard specification margins.*

![Figure 1: Optimization SVS Convergence & Spec Compliance Margins](figures/svs_convergence.png)

### Figure 2: Design Parameter Evolution Across Iterations
*Normalized trajectory (% of parameter bounds) of the top varied sizing and bias variables across closed-loop optimization.*

![Figure 2: Design Parameter Evolution Across Iterations](figures/param_trajectory.png)

### Phase-by-Phase Strategy Efficiency

| Phase | Evals | Accepted (Best) | Best SVS Reached |
| :--- | :--- | :--- | :--- |
| `smoke` | 1 | 1 | 5.7669 |
| `physics` | 17 | 7 | 0.0000 |
| `signoff` | 12 | 1 | 0.0000 |
| `optimizer` | 2 | 0 | 2.2245 |

## 2. Complete Iteration-by-Iteration Change Table

| Iter | Phase | Targeted Metric | Parameter Changes | SVS | Delta SVS | Status | Engineering Rationale |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `smoke` | `fom_gbw_per_mw` | `l_in=120n; l_ld=800n; v_in_cm=450m; w_in=12u ...` | 5.7669 | baseline | **BEST** | Initial nominal baseline evaluation |
| 2 | `physics` | `gain_db` | `l_ld: 800n -> 1.08u; w_in: 12u -> 16.2u` | 6.4565 | +0.6896 | **rejected** | Diode-load skill: widen w_in and lengthen l_ld together to raise sqrt((W/L)_in/(W/L)_ld) gain |
| 3 | `physics` | `min_sat_margin_v` | `w_in: 12u -> 15u` | 6.0370 | +0.2701 | **rejected** | MN_IN violates saturation (MN_IN left saturation: in triode (region=1, Vds=0.0127, Vdsat=0.1081).): relieve excess stack current (lower v... |
| 4 | `physics` | `min_sat_margin_v` | `w_in: 12u -> 6.6u` | 4.9061 | -0.8608 | **BEST** | MN_IN violates saturation (MN_IN left saturation: in triode (region=1, Vds=0.0127, Vdsat=0.1081).): relieve excess stack current (lower v... |
| 5 | `physics` | `gain_db` | `l_ld: 800n -> 1.08u; w_in: 6.6u -> 8.91u` | 5.7675 | +0.8614 | **rejected** | Diode-load skill: widen w_in and lengthen l_ld together to raise sqrt((W/L)_in/(W/L)_ld) gain |
| 6 | `physics` | `min_sat_margin_v` | `w_in: 6.6u -> 3.63u` | 3.6123 | -1.2938 | **BEST** | MN_IN violates saturation (MN_IN left saturation: in triode (region=1, Vds=0.0244, Vdsat=0.1084).): relieve excess stack current (lower v... |
| 7 | `physics` | `gain_db` | `l_ld: 800n -> 1.08u; w_in: 3.63u -> 4.9u` | 4.8986 | +1.2863 | **rejected** | Diode-load skill: widen w_in and lengthen l_ld together to raise sqrt((W/L)_in/(W/L)_ld) gain |
| 8 | `physics` | `min_sat_margin_v` | `w_in: 3.63u -> 1.995u` | 1.1731 | -2.4393 | **BEST** | MN_IN violates saturation (MN_IN left saturation: in triode (region=1, Vds=0.0499, Vdsat=0.1086).): relieve excess stack current (lower v... |
| 9 | `physics` | `gain_db` | `l_ld: 800n -> 1.08u; w_in: 1.995u -> 2.695u` | 3.6104 | +2.4373 | **rejected** | Diode-load skill: widen w_in and lengthen l_ld together to raise sqrt((W/L)_in/(W/L)_ld) gain |
| 10 | `physics` | `min_sat_margin_v` | `w_in: 1.995u -> 1.095u` | 0.1356 | -1.0375 | **BEST** | MN_IN violates saturation (MN_IN saturation margin 5.4 mV < 50 mV.): relieve excess stack current (lower v_bn) or widen headroom-limited... |
| 11 | `physics` | `bw_3db_hz` | `w_in: 1.095u -> 1.255u` | 0.0691 | -0.0665 | **BEST** | bw_3db_hz below target (69150970.6 vs 80000000.0): increase gm (widen input/core or raise bias current) or shorten L / reduce compensatio... |
| 12 | `physics` | `bw_3db_hz` | `w_in: 1.255u -> 1.5u` | 0.0000 | -0.0691 | **BEST** | bw_3db_hz below target (74469615.5 vs 80000000.0): increase gm (widen input/core or raise bias current) or shorten L / reduce compensatio... |
| 13 | `physics` | `fom_gbw_per_mw` | `w_in: 1.5u -> 5.17u` | 4.4576 | +4.4576 | **rejected** | Holistic bound polish: pull w_in away from lower bound into safe interior |
| 14 | `physics` | `fom_gbw_per_mw` | `w_ld: 1u -> 820n` | 0.8046 | +0.8046 | **rejected** | FoM/Area Pareto polish on w_ld (1u -> 820n) |
| 15 | `physics` | `fom_gbw_per_mw` | `w_in: 1.5u -> 2.035u` | 1.2725 | +1.2725 | **rejected** | FoM/Area Pareto polish on w_in (1.5u -> 2.035u) |
| 16 | `signoff` | `nominal_signoff_retention` | `w_in: 1.5u -> 1.575u; w_ld: 1u -> 1.05u` | 0.0000 | +0.0000 | **BEST** | signoff_sensitivity_+5pct |
| 17 | `signoff` | `nominal_signoff_retention` | `w_in: 1.5u -> 1.425u; w_ld: 1u -> 950n` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_-5pct |
| 18 | `optimizer` | `min_sat_margin_v` | `l_ld: 800n -> 750n; v_in_cm: 450m -> 425m; w_in: 1.5u -> 4.2u; w_ld: 1u -> 1.1u` | 2.2245 | +2.2245 | **rejected** | Holistic PPA/headroom polish: center w_in away from lower bound and lift Vds-Vdsat > 110 mV |
| 19 | `signoff` | `nominal_signoff_retention` | `w_in: 1.5u -> 1.575u; w_ld: 1u -> 1.05u` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_+5pct |
| 20 | `signoff` | `nominal_signoff_retention` | `w_in: 1.5u -> 1.425u; w_ld: 1u -> 950n` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_-5pct |
| 21 | `optimizer` | `min_sat_margin_v` | `l_ld: 800n -> 1.6u; v_in_cm: 450m -> 440m; w_in: 1.5u -> 3.4u; w_ld: 1u -> 2.2u` | 2.8723 | +2.8723 | **rejected** | Holistic bound & headroom polish: co-scale (w_in, w_ld, l_ld) at constant gain ratio to pull w_in into interior & lift Vds > 75 mV |
| 22 | `signoff` | `nominal_signoff_retention` | `w_in: 1.5u -> 1.575u; w_ld: 1u -> 1.05u` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_+5pct |
| 23 | `signoff` | `nominal_signoff_retention` | `w_in: 1.5u -> 1.425u; w_ld: 1u -> 950n` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_-5pct |
| 24 | `physics` | `min_sat_margin_v` | `l_in: 120n -> 150n; l_ld: 800n -> 750n; v_in_cm: 450m -> 435m; w_in: 1.5u -> 3.6u ...` | 3.3992 | +3.3992 | **rejected** | Holistic headroom & bound-centering polish: move w_in interior (3.6u) and lower v_in_cm (0.435V) for >95 mV Vds headroom |
| 25 | `signoff` | `nominal_signoff_retention` | `w_in: 1.5u -> 1.575u; w_ld: 1u -> 1.05u` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_+5pct |
| 26 | `signoff` | `nominal_signoff_retention` | `w_in: 1.5u -> 1.425u; w_ld: 1u -> 950n` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_-5pct |
| 27 | `physics` | `min_sat_margin_v` | `v_in_cm: 450m -> 470m; w_in: 1.5u -> 4.2u; w_ld: 1u -> 1.45u` | 3.9639 | +3.9639 | **rejected** | Holistic headroom & bound-centering polish: move w_in interior (4.2u) and widen load for >100 mV Vds headroom |
| 28 | `signoff` | `nominal_signoff_retention` | `w_in: 1.5u -> 1.575u; w_ld: 1u -> 1.05u` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_+5pct |
| 29 | `signoff` | `nominal_signoff_retention` | `w_in: 1.5u -> 1.425u; w_ld: 1u -> 950n` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_-5pct |
| 30 | `physics` | `min_sat_margin_v` | `v_in_cm: 450m -> 430m; w_in: 1.5u -> 3.3u; w_ld: 1u -> 2.2u` | 0.0000 | +0.0000 | **BEST** | Holistic headroom & bound-centering polish: co-scale (w_in=3.3u, w_ld=2.2u) and lower v_in_cm=0.43V to lift Vout and open >110 mV Vds hea... |
| 31 | `signoff` | `nominal_signoff_retention` | `w_in: 3.3u -> 3.465u; w_ld: 2.2u -> 2.31u` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_+5pct |
| 32 | `signoff` | `nominal_signoff_retention` | `w_in: 3.3u -> 3.135u; w_ld: 2.2u -> 2.09u` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_-5pct |

## 3. Accepted Milestone Engineering Walkthrough

### Iteration 1 (SVS = 5.7669, Hard Specs Passed: 2/4)
- **Targeted Metric:** `fom_gbw_per_mw`
- **Parameter Update:** `l_in`: `init` -> `120n`, `l_ld`: `init` -> `800n`, `v_in_cm`: `init` -> `450m`, `w_in`: `init` -> `12u`, `w_ld`: `init` -> `1u`
- **Rationale:** Initial nominal baseline evaluation
- **Remaining Gaps:** `gain_db` (-18.59 dB vs >= 10 dB), `min_sat_margin_v` (-95.4 mV vs >= 50.0 mV)

### Iteration 4 (SVS = 4.9061, Hard Specs Passed: 2/4)
- **Targeted Metric:** `min_sat_margin_v`
- **Parameter Update:** `w_in`: `12u` -> `6.6u`
- **Rationale:** MN_IN violates saturation (MN_IN left saturation: in triode (region=1, Vds=0.0127, Vdsat=0.1081).): relieve excess stack current (lower v_bn) or widen headroom-limited device to restore Vds - Vdsat >= 50 mV. (w_in: 12u -> 6.6u)
- **Remaining Gaps:** `gain_db` (-12.26 dB vs >= 10 dB), `min_sat_margin_v` (-84.0 mV vs >= 50.0 mV)

### Iteration 6 (SVS = 3.6123, Hard Specs Passed: 2/4)
- **Targeted Metric:** `min_sat_margin_v`
- **Parameter Update:** `w_in`: `6.6u` -> `3.63u`
- **Rationale:** MN_IN violates saturation (MN_IN left saturation: in triode (region=1, Vds=0.0244, Vdsat=0.1084).): relieve excess stack current (lower v_bn) or widen headroom-limited device to restore Vds - Vdsat >= 50 mV. (w_in: 6.6u -> 3.63u)
- **Remaining Gaps:** `gain_db` (-4.39 dB vs >= 10 dB), `min_sat_margin_v` (-58.7 mV vs >= 50.0 mV)

### Iteration 8 (SVS = 1.1731, Hard Specs Passed: 2/4)
- **Targeted Metric:** `min_sat_margin_v`
- **Parameter Update:** `w_in`: `3.63u` -> `1.995u`
- **Rationale:** MN_IN violates saturation (MN_IN left saturation: in triode (region=1, Vds=0.0499, Vdsat=0.1086).): relieve excess stack current (lower v_bn) or widen headroom-limited device to restore Vds - Vdsat >= 50 mV. (w_in: 3.63u -> 1.995u)
- **Remaining Gaps:** `gain_db` (7.195 dB vs >= 10 dB), `min_sat_margin_v` (5.4 mV vs >= 50.0 mV)

### Iteration 10 (SVS = 0.1356, Hard Specs Passed: 3/4)
- **Targeted Metric:** `min_sat_margin_v`
- **Parameter Update:** `w_in`: `1.995u` -> `1.095u`
- **Rationale:** MN_IN violates saturation (MN_IN saturation margin 5.4 mV < 50 mV.): relieve excess stack current (lower v_bn) or widen headroom-limited device to restore Vds - Vdsat >= 50 mV. (w_in: 1.995u -> 1.095u)
- **Remaining Gaps:** `bw_3db_hz` (69.15 MHz vs >= 80.00 MHz)

### Iteration 11 (SVS = 0.0691, Hard Specs Passed: 3/4)
- **Targeted Metric:** `bw_3db_hz`
- **Parameter Update:** `w_in`: `1.095u` -> `1.255u`
- **Rationale:** bw_3db_hz below target (69150970.6 vs 80000000.0): increase gm (widen input/core or raise bias current) or shorten L / reduce compensation capacitance Cc to push dominant pole higher. (w_in: 1.095u -> 1.255u)
- **Remaining Gaps:** `bw_3db_hz` (74.47 MHz vs >= 80.00 MHz)

### Iteration 12 (SVS = 0.0000, Hard Specs Passed: 4/4)
- **Targeted Metric:** `bw_3db_hz`
- **Parameter Update:** `w_in`: `1.255u` -> `1.5u`
- **Rationale:** bw_3db_hz below target (74469615.5 vs 80000000.0): increase gm (widen input/core or raise bias current) or shorten L / reduce compensation capacitance Cc to push dominant pole higher. (w_in: 1.255u -> 1.5u)
- **Remaining Gaps:** None — all hard specifications met!

### Iteration 30 (SVS = 0.0000, Hard Specs Passed: 4/4)
- **Targeted Metric:** `min_sat_margin_v`
- **Parameter Update:** `v_in_cm`: `450m` -> `430m`, `w_in`: `1.5u` -> `3.3u`, `w_ld`: `1u` -> `2.2u`
- **Rationale:** Holistic headroom & bound-centering polish: co-scale (w_in=3.3u, w_ld=2.2u) and lower v_in_cm=0.43V to lift Vout and open >110 mV Vds headroom
- **Remaining Gaps:** None — all hard specifications met!

## 4. Key Trade-Offs Observed in Rejected Probes

- **Iter 2 (`gain_db`):** Moving `l_ld` (800n -> 1.08u), `w_in` (12u -> 16.2u) regressed SVS to 6.4565 — Diode-load skill: widen w_in and lengthen l_ld together to raise sqrt((W/L)_in/(W/L)_ld) gain
- **Iter 3 (`min_sat_margin_v`):** Moving `w_in` (12u -> 15u) regressed SVS to 6.0370 — MN_IN violates saturation (MN_IN left saturation: in triode (region=1, Vds=0.0127, Vdsat=0.1081).): relieve excess stack current (lower v...
- **Iter 5 (`gain_db`):** Moving `l_ld` (800n -> 1.08u), `w_in` (6.6u -> 8.91u) regressed SVS to 5.7675 — Diode-load skill: widen w_in and lengthen l_ld together to raise sqrt((W/L)_in/(W/L)_ld) gain
- **Iter 7 (`gain_db`):** Moving `l_ld` (800n -> 1.08u), `w_in` (3.63u -> 4.9u) regressed SVS to 4.8986 — Diode-load skill: widen w_in and lengthen l_ld together to raise sqrt((W/L)_in/(W/L)_ld) gain
- **Iter 9 (`gain_db`):** Moving `l_ld` (800n -> 1.08u), `w_in` (1.995u -> 2.695u) regressed SVS to 3.6104 — Diode-load skill: widen w_in and lengthen l_ld together to raise sqrt((W/L)_in/(W/L)_ld) gain
