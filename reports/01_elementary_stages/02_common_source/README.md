# suite_02_common_source — Circuit Summary & Verification Report

Status: CONVERGED (ALL HARD SPECS PASSED) | Topology: common_source_amp (tier1, D = 5) | Process: 65 nm CMOS GP | Generated: 2026-12-23 12:04 UTC

## 1. Executive Verification & Figure-of-Merit Scorecard

| Key Performance Indicator | Value |
| :--- | :--- |
| Nominal Spec Signoff | CONVERGED (ALL HARD SPECS PASSED) |
| Evaluations to Best Design | Iteration #6 / 6 total evaluations |
| SVS Convergence (Init -> Best) | 3.9537 -> 0.0000 |
| Worst-Case Saturation Margin (Vds - Vdsat) | 330.4 mV |
| Total Active Gate Area (W*L) | 1.74 um^2 |
| Multi-Corner PVT Verification | Not run |
| Holistic Design Health Score (DHS) | **92.8 / 100 (Grade A+)** — Headroom 100, Area 99, Power 80, Bounds 100 |
| Post-Signoff +/-5% Width Sensitivity Retention | 100% |
| Small-Signal FoM (FoM_S = UGBW*CL/IDD) | 2352.9 MHz*pF/mA (at CL=1 pF) |

## 2. Modular Circuit Architecture & Per-Module Schematic Breakdown

Architecture: suite_02_common_source (common_source_amp)
Modularity Gate: Single-stage primitive (tier1, 2 devices): a flat TopologySchematicBuilder sheet is sufficient.

### Figure 1: Modular Circuit Architecture & Signal Flow
*suite_02_common_source (common_source_amp) decomposed into 1 functional block(s).*

![Figure 1: Modular Circuit Architecture & Signal Flow](figures/topology_diagram.png)

| Module Instance | Functional Block | Role | Devices | Interface (In -> Out) | Active Devices / Bias Current |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `I_CORE` | Core Stage (common_source_amp) | `input_stage` | MN_IN, MP_LOAD | VIN / IREF -> VOUT / IOUT | 2 MOS (max Id = 193.5 uA) |

### 2.1 Module `I_CORE` — Core Stage (common_source_amp)
- **Role & Function:** `input_stage` — Single-stage CMOS common_source_amp core (2 active devices).
- **Port Interface:** Inputs: `VIN / IREF` | Outputs: `VOUT / IOUT` | Supplies: `VDD, VSS`
- **Devices:** MN_IN, MP_LOAD
- **Stage Operating Summary:** 2 active MOSFETs | Min Vds-Vdsat = 330.4 mV | Avg gm/Id = 7.0 1/V

### Figure 2: Module I_CORE Virtuoso Schematic — Core Stage (common_source_amp) (c02_common_source)
*Live Cadence Virtuoso schematic of `c02_common_source` (MN_IN, MP_LOAD, 0 schCheck errors).*

![Figure 2: Module I_CORE Virtuoso Schematic — Core Stage (common_source_amp) (c02_common_source)](figures/c02_common_source.png)

## 3. Target vs. Achieved Specifications & Multi-Corner Signoff

| Metric | Target | Achieved | Abs. Margin | Margin (%) | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `gain_db` | >= 20 dB | **22.61 dB** | 2.607 dB | +13.0% | PASS |
| `ugbw_hz` | >= 50.00 MHz | **455.32 MHz** | 405.32 MHz | +810.6% | PASS |
| `p_dc_w` | <= 250.0 uW | **232.2 uW** | 17.8 uW | +7.1% | PASS |
| `v_swing_v` | >= 0.5 V | **1.029 V** | 0.5287 V | +105.7% | PASS |
| `min_sat_margin_v` | >= 50.0 mV | **0.3304 V** | 0.2804 V | +560.8% | PASS |

## 4. Cadence ADE L / ViVA Result Graphs & Simulated Waveforms

Direct electrical verification graphs exported from Cadence Virtuoso ADE L / ViVA XL and live Spectre PSF data (including multi-corner PVT overlays where simulated).

### Figure 3: Cadence Virtuoso ADE L / ViVA Result Graph
*Authentic waveform graph exported directly from Cadence Virtuoso ADE L / ViVA XL (vb_adel_viva_02_common_source.png).*

![Figure 3: Cadence Virtuoso ADE L / ViVA Result Graph](figures/vb_adel_viva_02_common_source.png)

### Figure 4: Spectre AC Bode Magnitude & Phase Response
*Measured directly from live Spectre PSF ASCII AC simulation data with specification target lines.*

![Figure 4: Spectre AC Bode Magnitude & Phase Response](figures/bode_response.png)


## 5. Transistor Operating Points, Headroom & Manufacturability

Worst Pelgrom sigma_Vth: 4.59 mV | Worst Current Mismatch: 6.18% | Est. Input-Referred Thermal Noise: 3.63 nV/sqrt(Hz)

| Device | Module | Region | Id | gm | gm/Id | gm*ro | Vds - Vdsat | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `MN_IN` | `I_CORE` | saturation | 193.5 uA | 1482.9 uS | 7.7 1/V | 27.0 | 330.4 mV | SAT OK |
| `MP_LOAD` | `I_CORE` | saturation | 193.5 uA | 1226.0 uS | 6.3 1/V | 22.3 | 432.1 mV | SAT OK |

### Figure 5: MOSFET Saturation Headroom (Vds - Vdsat) & gm/Id Dashboard
*Device-by-device saturation margin vs. spec threshold alongside inversion regime (gm/Id) and intrinsic gain (gm*ro).*

![Figure 5: MOSFET Saturation Headroom (Vds - Vdsat) & gm/Id Dashboard](figures/op_headroom.png)

## 6. Winning Device Sizing, Bound Audit & Next Engineering Actions

| Parameter | Initial | Winning Final | Change (%) | Bounds | Bound Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `w_in` | `8u` | **3.225u** | -59.7% | [400n, 80u] | NEAR LOWER |
| `l_in` | `180n` | **180n** | +0.0% | [60n, 2u] | INTERIOR |
| `w_load` | `16u` | **6.45u** | -59.7% | [400n, 80u] | INTERIOR |
| `l_load` | `180n` | **180n** | +0.0% | [60n, 2u] | INTERIOR |
| `v_bp` | `650m` | **605m** | -6.9% | [200m, 950m] | INTERIOR |

### Recommended Engineering Next Actions
- Tight nominal margin on `p_dc_w` (+7.1% headroom) — consider corner-aware re-centering before layout freeze.
- Parameter `w_in` is near its lower bound (3.225u vs min 400n); verify minimum PDK L/W DRC & matching rules.

---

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
