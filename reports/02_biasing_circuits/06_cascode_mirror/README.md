# suite_06_cascode_mirror — Circuit Summary & Verification Report

Status: CONVERGED (ALL HARD SPECS PASSED) | Topology: current_mirror_cascode (tier1, D = 5) | Process: 65 nm CMOS GP | Generated: 2026-12-21 11:38 UTC

## 1. Executive Verification & Figure-of-Merit Scorecard

| Key Performance Indicator | Value |
| :--- | :--- |
| Nominal Spec Signoff | CONVERGED (ALL HARD SPECS PASSED) |
| Evaluations to Best Design | Iteration #7 / 6 total evaluations |
| SVS Convergence (Init -> Best) | 2.1898 -> 0.0000 |
| Worst-Case Saturation Margin (Vds - Vdsat) | 70.7 mV |
| Total Active Gate Area (W*L) | 10.08 um^2 |
| Multi-Corner PVT Verification | Not run |
| Post-Signoff +/-5% Width Sensitivity Retention | 100% |
| Output Impedance / Power | 22593.4 kOhm/mW |

## 2. Modular Circuit Architecture & Per-Module Schematic Breakdown

Architecture: suite_06_cascode_mirror (current_mirror_cascode)
Modularity Gate: Recommended modular hierarchy for multi-stage topology 'current_mirror_cascode'.

### Figure 1: Modular Circuit Architecture & Signal Flow
*suite_06_cascode_mirror (current_mirror_cascode) decomposed into 1 functional block(s).*

![Figure 1: Modular Circuit Architecture & Signal Flow](figures/topology_diagram.png)

| Module Instance | Functional Block | Role | Devices | Interface (In -> Out) | Active Devices / Bias Current |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `I_CORE` | Core Stage (current_mirror_cascode) | `input_stage` | M_REF, M_OUT, M_CAS_REF, M_CAS_OUT | VIN / IREF -> VOUT / IOUT | 4 MOS (max Id = 50.2 uA) |

### 2.1 Module `I_CORE` — Core Stage (current_mirror_cascode)
- **Role & Function:** `input_stage` — Single-stage CMOS current_mirror_cascode core (4 active devices).
- **Port Interface:** Inputs: `VIN / IREF` | Outputs: `VOUT / IOUT` | Supplies: `VDD, VSS`
- **Devices:** M_REF, M_OUT, M_CAS_REF, M_CAS_OUT
- **Stage Operating Summary:** 4 active MOSFETs | Min Vds-Vdsat = 70.7 mV | Avg gm/Id = 16.0 1/V

### Figure 2: Module I_CORE Virtuoso Schematic — Core Stage (current_mirror_cascode) (c06_cascode_mirror)
*Live Cadence Virtuoso schematic of `c06_cascode_mirror` (M_REF, M_OUT, M_CAS_REF, M_CAS_OUT, 0 schCheck errors).*

![Figure 2: Module I_CORE Virtuoso Schematic — Core Stage (current_mirror_cascode) (c06_cascode_mirror)](figures/c06_cascode_mirror.png)

## 3. Target vs. Achieved Specifications & Multi-Corner Signoff

| Metric | Target | Achieved | Abs. Margin | Margin (%) | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `ratio_error_pct` | <= 1.5 % | **0.3708 %** | 1.129 % | +75.3% | PASS |
| `r_out_dc_ohm` | >= 1.00 MOhm | **2.72 MOhm** | 1.72 MOhm | +171.6% | PASS |
| `v_out_min_v` | <= 0.55 V | **169.8 mV** | 0.3802 V | +69.1% | PASS |
| `min_sat_margin_v` | >= 45.0 mV | **70.7 mV** | 25.7 mV | +57.1% | PASS |

## 4. Cadence ADE L / ViVA Result Graphs & Simulated Waveforms

Direct electrical verification graphs exported from Cadence Virtuoso ADE L / ViVA XL and live Spectre PSF data (including multi-corner PVT overlays where simulated).

### Figure 3: Cadence Virtuoso ADE L / ViVA Result Graph
*Authentic waveform graph exported directly from Cadence Virtuoso ADE L / ViVA XL (vb_adel_viva_06_cascode_mirror.png).*

![Figure 3: Cadence Virtuoso ADE L / ViVA Result Graph](figures/vb_adel_viva_06_cascode_mirror.png)

### Figure 4: Spectre AC Bode Magnitude & Phase Response
*Measured directly from live Spectre PSF ASCII AC simulation data with specification target lines.*

![Figure 4: Spectre AC Bode Magnitude & Phase Response](figures/bode_response.png)

### Figure 5: Spectre DC Sweep Characteristic
*Measured directly from winning iteration PSF ASCII DC sweep simulation data.*

![Figure 5: Spectre DC Sweep Characteristic](figures/dc_sweep.png)


## 5. Transistor Operating Points, Headroom & Manufacturability

Worst Pelgrom sigma_Vth: N/A mV | Worst Current Mismatch: N/A% | Est. Input-Referred Thermal Noise: N/A nV/sqrt(Hz)

| Device | Module | Region | Id | gm | gm/Id | gm*ro | Vds - Vdsat | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `M_REF` | `I_CORE` | saturation | 50.0 uA | 748.0 uS | 15.0 1/V | 34.8 | 123.0 mV | SAT OK |
| `M_OUT` | `I_CORE` | saturation | 50.2 uA | 750.8 uS | 15.0 1/V | 36.0 | 132.1 mV | SAT OK |
| `M_CAS_REF` | `I_CORE` | saturation | 50.0 uA | 839.3 uS | 16.8 1/V | 22.4 | 70.7 mV | SAT OK |
| `M_CAS_OUT` | `I_CORE` | subthreshold | 50.2 uA | 869.3 uS | 17.3 1/V | 48.8 | 476.2 mV | SAT OK |

### Figure 6: MOSFET Saturation Headroom (Vds - Vdsat) & gm/Id Dashboard
*Device-by-device saturation margin vs. spec threshold alongside inversion regime (gm/Id) and intrinsic gain (gm*ro).*

![Figure 6: MOSFET Saturation Headroom (Vds - Vdsat) & gm/Id Dashboard](figures/op_headroom.png)

## 6. Winning Device Sizing, Bound Audit & Next Engineering Actions

| Parameter | Initial | Winning Final | Change (%) | Bounds | Bound Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `w_unit` | `2u` | **2.1u** | +5.0% | [500n, 10u] | INTERIOR |
| `l_mir` | `350n` | **350n** | +0.0% | [120n, 1.5u] | INTERIOR |
| `l_cas` | `250n` | **250n** | +0.0% | [100n, 1u] | INTERIOR |
| `v_cas` | `780m` | **630m** | -19.2% | [550m, 1.05] | INTERIOR |
| `nf_out` | `4` | **4** | +0.0% | [2, 8] | INTERIOR |

### Recommended Engineering Next Actions
- All nominal hard specifications pass with comfortable margin — proceed to PVT corner sweep, Virtuoso layout/PEX, and Monte Carlo mismatch signoff.

---

# suite_06_cascode_mirror — Iteration Log & Engineering Rationale

Total Optimization Iterations: 6 | Accepted Improvements: 4 (67%) | Post-Signoff Probes: 2 | Best Iteration: #7 (SVS = 0.0000)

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
