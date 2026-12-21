# suite_01_diode_load — Circuit Summary & Verification Report

Status: CONVERGED (ALL HARD SPECS PASSED) | Topology: diode_load_cs (tier1, D = 5) | Process: 65 nm CMOS GP | Generated: 2026-12-21 08:09 UTC

## 1. Executive Verification & Figure-of-Merit Scorecard

| Key Performance Indicator | Value |
| :--- | :--- |
| Nominal Spec Signoff | CONVERGED (ALL HARD SPECS PASSED) |
| Evaluations to Best Design | Iteration #13 / 12 total evaluations |
| SVS Convergence (Init -> Best) | 5.7669 -> 0.0000 |
| Worst-Case Saturation Margin (Vds - Vdsat) | 60.7 mV |
| Total Active Gate Area (W*L) | 1.03 um^2 |
| Multi-Corner PVT Verification | Not run |
| Post-Signoff +/-5% Width Sensitivity Retention | 100% |
| Small-Signal FoM (FoM_S = UGBW*CL/IDD) | 6797.4 MHz*pF/mA (at CL=1 pF) |

## 2. Modular Circuit Architecture & Per-Module Schematic Breakdown

Architecture: suite_01_diode_load (diode_load_cs)
Modularity Gate: Single-stage primitive (tier1, 2 devices): a flat TopologySchematicBuilder sheet is sufficient.

### Figure 1: Modular Circuit Architecture & Signal Flow
*suite_01_diode_load (diode_load_cs) decomposed into 1 functional block(s).*

![Figure 1: Modular Circuit Architecture & Signal Flow](figures/topology_diagram.png)

| Module Instance | Functional Block | Role | Devices | Interface (In -> Out) | Active Devices / Bias Current |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `I_CORE` | Core Stage (diode_load_cs) | `input_stage` | MN_IN, MP_DIODE | VIN / IREF -> VOUT / IOUT | 2 MOS (max Id = 42.0 uA) |

### 2.1 Module `I_CORE` — Core Stage (diode_load_cs)
- **Role & Function:** `input_stage` — Single-stage CMOS diode_load_cs core (2 active devices).
- **Port Interface:** Inputs: `VIN / IREF` | Outputs: `VOUT / IOUT` | Supplies: `VDD, VSS`
- **Devices:** MN_IN, MP_DIODE
- **Stage Operating Summary:** 2 active MOSFETs | Min Vds-Vdsat = 60.7 mV | Avg gm/Id = 7.1 1/V

### Figure 2: Module I_CORE Virtuoso Schematic — Core Stage (diode_load_cs) (c01_diode_load)
*Live Cadence Virtuoso schematic of `c01_diode_load` (MN_IN, MP_DIODE, 0 schCheck errors).*

![Figure 2: Module I_CORE Virtuoso Schematic — Core Stage (diode_load_cs) (c01_diode_load)](figures/c01_diode_load.png)

## 3. Target vs. Achieved Specifications & Multi-Corner Signoff

| Metric | Target | Achieved | Abs. Margin | Margin (%) | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `gain_db` | >= 10 dB | **10.44 dB** | 0.4382 dB | +4.4% | PASS |
| `bw_3db_hz` | >= 80.00 MHz | **89.96 MHz** | 9.96 MHz | +12.5% | PASS |
| `p_dc_w` | <= 350.0 uW | **50.4 uW** | 299.6 uW | +85.6% | PASS |
| `min_sat_margin_v` | >= 50.0 mV | **60.7 mV** | 10.7 mV | +21.4% | PASS |

## 4. Cadence ADE L / ViVA Result Graphs & Simulated Waveforms

Direct electrical verification graphs exported from Cadence Virtuoso ADE L / ViVA XL and live Spectre PSF data (including multi-corner PVT overlays where simulated).

### Figure 3: Cadence Virtuoso ADE L / ViVA Result Graph
*Authentic waveform graph exported directly from Cadence Virtuoso ADE L / ViVA XL (vb_adel_viva_01_diode_load.png).*

![Figure 3: Cadence Virtuoso ADE L / ViVA Result Graph](figures/vb_adel_viva_01_diode_load.png)

### Figure 4: Spectre AC Bode Magnitude & Phase Response
*Measured directly from live Spectre PSF ASCII AC simulation data with specification target lines.*

![Figure 4: Spectre AC Bode Magnitude & Phase Response](figures/bode_response.png)


## 5. Transistor Operating Points, Headroom & Manufacturability

Worst Pelgrom sigma_Vth: N/A mV | Worst Current Mismatch: N/A% | Est. Input-Referred Thermal Noise: N/A nV/sqrt(Hz)

| Device | Module | Region | Id | gm | gm/Id | gm*ro | Vds - Vdsat | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `MN_IN` | `I_CORE` | saturation | 42.0 uA | 500.4 uS | 11.9 1/V | 10.7 | 60.7 mV | SAT OK |
| `MP_DIODE` | `I_CORE` | saturation | 42.0 uA | 100.0 uS | 2.4 1/V | 31.1 | 349.2 mV | SAT OK |

### Figure 5: MOSFET Saturation Headroom (Vds - Vdsat) & gm/Id Dashboard
*Device-by-device saturation margin vs. spec threshold alongside inversion regime (gm/Id) and intrinsic gain (gm*ro).*

![Figure 5: MOSFET Saturation Headroom (Vds - Vdsat) & gm/Id Dashboard](figures/op_headroom.png)

## 6. Winning Device Sizing, Bound Audit & Next Engineering Actions

| Parameter | Initial | Winning Final | Change (%) | Bounds | Bound Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `w_in` | `12u` | **1.575u** | -86.9% | [1u, 60u] | NEAR LOWER |
| `l_in` | `120n` | **120n** | +0.0% | [65n, 1u] | INTERIOR |
| `w_ld` | `1u` | **1.05u** | +5.0% | [400n, 20u] | NEAR LOWER |
| `l_ld` | `800n` | **800n** | +0.0% | [100n, 4u] | INTERIOR |
| `v_in_cm` | `450m` | **450m** | +0.0% | [350m, 750m] | INTERIOR |

### Recommended Engineering Next Actions
- Tight nominal margin on `gain_db` (+4.4% headroom) — consider corner-aware re-centering before layout freeze.
- Parameter `w_in` is near its lower bound (1.575u vs min 1u); verify minimum PDK L/W DRC & matching rules.
- Parameter `w_ld` is near its lower bound (1.05u vs min 400n); verify minimum PDK L/W DRC & matching rules.

---

# suite_01_diode_load — Iteration Log & Engineering Rationale

Total Optimization Iterations: 12 | Accepted Improvements: 7 (58%) | Post-Signoff Probes: 2 | Best Iteration: #13 (SVS = 0.0000)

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
| `smoke` | 1 | 1 | 5.7669 |
| `physics` | 11 | 6 | 0.0000 |
| `signoff` | 2 | 1 | 0.0000 |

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
| 13 | `signoff` | `nominal_signoff_retention` | `w_in: 1.5u -> 1.575u; w_ld: 1u -> 1.05u` | 0.0000 | +0.0000 | **BEST** | signoff_sensitivity_+5pct |
| 14 | `signoff` | `nominal_signoff_retention` | `w_in: 1.5u -> 1.425u; w_ld: 1u -> 950n` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_-5pct |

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

## 4. Key Trade-Offs Observed in Rejected Probes

- **Iter 2 (`gain_db`):** Moving `l_ld` (800n -> 1.08u), `w_in` (12u -> 16.2u) regressed SVS to 6.4565 — Diode-load skill: widen w_in and lengthen l_ld together to raise sqrt((W/L)_in/(W/L)_ld) gain
- **Iter 3 (`min_sat_margin_v`):** Moving `w_in` (12u -> 15u) regressed SVS to 6.0370 — MN_IN violates saturation (MN_IN left saturation: in triode (region=1, Vds=0.0127, Vdsat=0.1081).): relieve excess stack current (lower v...
- **Iter 5 (`gain_db`):** Moving `l_ld` (800n -> 1.08u), `w_in` (6.6u -> 8.91u) regressed SVS to 5.7675 — Diode-load skill: widen w_in and lengthen l_ld together to raise sqrt((W/L)_in/(W/L)_ld) gain
- **Iter 7 (`gain_db`):** Moving `l_ld` (800n -> 1.08u), `w_in` (3.63u -> 4.9u) regressed SVS to 4.8986 — Diode-load skill: widen w_in and lengthen l_ld together to raise sqrt((W/L)_in/(W/L)_ld) gain
- **Iter 9 (`gain_db`):** Moving `l_ld` (800n -> 1.08u), `w_in` (1.995u -> 2.695u) regressed SVS to 3.6104 — Diode-load skill: widen w_in and lengthen l_ld together to raise sqrt((W/L)_in/(W/L)_ld) gain
