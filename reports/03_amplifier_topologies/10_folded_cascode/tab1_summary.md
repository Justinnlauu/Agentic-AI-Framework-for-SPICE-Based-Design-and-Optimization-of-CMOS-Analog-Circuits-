# suite_10_folded_cascode — Circuit Summary & Verification Report

Status: NEAR-PASS / PARTIAL (SVS = 0.1494) | Topology: folded_cascode_ota (tier2, D = 12) | Process: 65 nm CMOS GP | Generated: 2026-12-21 11:42 UTC

## 1. Executive Verification & Figure-of-Merit Scorecard

| Key Performance Indicator | Value |
| :--- | :--- |
| Nominal Spec Signoff | NEAR-PASS / PARTIAL (SVS = 0.1494) |
| Evaluations to Best Design | Iteration #16 / 18 total evaluations |
| SVS Convergence (Init -> Best) | 2.2189 -> 0.1494 |
| Worst-Case Saturation Margin (Vds - Vdsat) | 44.6 mV |
| Total Active Gate Area (W*L) | 36.80 um^2 |
| Multi-Corner PVT Verification | Not run |
| Post-Signoff +/-5% Width Sensitivity Retention | 0% |
| Small-Signal FoM (FoM_S = UGBW*CL/IDD) | 355.3 MHz*pF/mA (at CL=1 pF) |

## 2. Modular Circuit Architecture & Per-Module Schematic Breakdown

Architecture: Folded-Cascode OTA (3-Module Hierarchical Architecture)
Modularity Gate: Recommended modular hierarchy (tier2, 11 devices, D=12): separating into functional stages improves schematic readability, per-stage debugging, and reuse.

### Figure 1: Modular Circuit Architecture & Signal Flow
*Folded-Cascode OTA (3-Module Hierarchical Architecture) decomposed into 3 functional block(s).*

![Figure 1: Modular Circuit Architecture & Signal Flow](figures/topology_diagram.png)

### Figure 2: Virtuoso Top-Level Hierarchical Schematic (c10_folded_top)
*Live Cadence Virtuoso top-level schematic instantiating all 3 modular sub-blocks left-to-right (0 schCheck errors).*

![Figure 2: Virtuoso Top-Level Hierarchical Schematic (c10_folded_top)](figures/c10_folded_top.png)

| Module Instance | Functional Block | Role | Devices | Interface (In -> Out) | Active Devices / Bias Current |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `I_DIFF_IN` | NMOS Differential Input & Tail | `input_stage` | MN_INP, MN_INN, MN_TAIL | VINP, VINN, VBN -> N_F1, N_F2 | 3 MOS (max Id = 324.9 uA) |
| `I_FOLD_CAS` | PMOS Folding & Cascode Current Mirrors | `cascode_stage` | MP_FOLD1, MP_FOLD2, MP_CAS1, MP_CAS2 | N_F1, N_F2, VBPFOLD, VBPCAS -> N_MIR, VOUT | 4 MOS (max Id = 271.8 uA) |
| `I_NMOS_LOAD` | Cascode NMOS Active Load Mirror | `bias_mirror` | MN_CS1, MN_CS2, MN_MIR1, MN_MIR2 | N_MIR, VBNCAS -> VOUT | 4 MOS (max Id = 109.3 uA) |

Key Inter-Stage Signal & Feedback Buses:
- `I_DIFF_IN` -> `I_FOLD_CAS` via `N_F1 / N_F2`
- `I_FOLD_CAS` -> `I_NMOS_LOAD` via `N_MIR / VOUT`

### 2.1 Module `I_DIFF_IN` — NMOS Differential Input & Tail
- **Role & Function:** `input_stage` — High-gm input transconductor injecting differential current into folding nodes.
- **Port Interface:** Inputs: `VINP, VINN, VBN` | Outputs: `N_F1, N_F2` | Supplies: `VDD, VSS`
- **Devices:** MN_INP, MN_INN, MN_TAIL
- **Stage Operating Summary:** 3 active MOSFETs | Min Vds-Vdsat = 56.4 mV | Avg gm/Id = 15.6 1/V

### Figure 3: Module I_DIFF_IN Virtuoso Schematic — NMOS Differential Input & Tail (c10_folded_diff_in)
*Live Cadence Virtuoso schematic of `c10_folded_diff_in` (MN_INP, MN_INN, MN_TAIL, 0 schCheck errors).*

![Figure 3: Module I_DIFF_IN Virtuoso Schematic — NMOS Differential Input & Tail (c10_folded_diff_in)](figures/c10_folded_diff_in.png)

### 2.2 Module `I_FOLD_CAS` — PMOS Folding & Cascode Current Mirrors
- **Role & Function:** `cascode_stage` — PMOS bias folding sources and high-ro cascode transistors.
- **Port Interface:** Inputs: `N_F1, N_F2, VBPFOLD, VBPCAS` | Outputs: `N_MIR, VOUT` | Supplies: `VDD, VSS`
- **Devices:** MP_FOLD1, MP_FOLD2, MP_CAS1, MP_CAS2
- **Stage Operating Summary:** 4 active MOSFETs | Min Vds-Vdsat = 44.7 mV | Avg gm/Id = 9.0 1/V

### Figure 4: Module I_FOLD_CAS Virtuoso Schematic — PMOS Folding & Cascode Current Mirrors (c10_folded_fold_cas)
*Live Cadence Virtuoso schematic of `c10_folded_fold_cas` (MP_FOLD1, MP_FOLD2, MP_CAS1, MP_CAS2, 0 schCheck errors).*

![Figure 4: Module I_FOLD_CAS Virtuoso Schematic — PMOS Folding & Cascode Current Mirrors (c10_folded_fold_cas)](figures/c10_folded_fold_cas.png)

### 2.3 Module `I_NMOS_LOAD` — Cascode NMOS Active Load Mirror
- **Role & Function:** `bias_mirror` — Cascode NMOS current mirror converting differential folded current to single-ended output.
- **Port Interface:** Inputs: `N_MIR, VBNCAS` | Outputs: `VOUT` | Supplies: `VDD, VSS`
- **Devices:** MN_CS1, MN_CS2, MN_MIR1, MN_MIR2
- **Stage Operating Summary:** 4 active MOSFETs | Min Vds-Vdsat = 44.6 mV | Avg gm/Id = 14.5 1/V

### Figure 5: Module I_NMOS_LOAD Virtuoso Schematic — Cascode NMOS Active Load Mirror (c10_folded_nmos_load)
*Live Cadence Virtuoso schematic of `c10_folded_nmos_load` (MN_CS1, MN_CS2, MN_MIR1, MN_MIR2, 0 schCheck errors).*

![Figure 5: Module I_NMOS_LOAD Virtuoso Schematic — Cascode NMOS Active Load Mirror (c10_folded_nmos_load)](figures/c10_folded_nmos_load.png)

## 3. Target vs. Achieved Specifications & Multi-Corner Signoff

| Metric | Target | Achieved | Abs. Margin | Margin (%) | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `gain_db` | >= 58 dB | **49.55 dB** | -8.453 dB | -14.6% | FAIL |
| `ugbw_hz` | >= 60.00 MHz | **193.18 MHz** | 133.18 MHz | +222.0% | PASS |
| `phase_margin_deg` | >= 60 deg | **85.63 deg** | 25.63 deg | +42.7% | PASS |
| `p_dc_w` | <= 650.0 uW | **652.4 uW** | -2.4 uW | -0.4% | FAIL |
| `v_swing_v` | >= 0.55 V | **0.8002 V** | 0.2502 V | +45.5% | PASS |
| `min_sat_margin_v` | >= 40.0 mV | **44.6 mV** | 4.6 mV | +11.5% | PASS |

## 4. Cadence ADE L / ViVA Result Graphs & Simulated Waveforms

Direct electrical verification graphs exported from Cadence Virtuoso ADE L / ViVA XL and live Spectre PSF data (including multi-corner PVT overlays where simulated).

### Figure 6: Cadence Virtuoso ADE L / ViVA Result Graph
*Authentic waveform graph exported directly from Cadence Virtuoso ADE L / ViVA XL (vb_adel_viva_10_folded_cascode.png).*

![Figure 6: Cadence Virtuoso ADE L / ViVA Result Graph](figures/vb_adel_viva_10_folded_cascode.png)

### Figure 7: Spectre AC Bode Magnitude & Phase Response
*Measured directly from live Spectre PSF ASCII AC simulation data with specification target lines.*

![Figure 7: Spectre AC Bode Magnitude & Phase Response](figures/bode_response.png)


## 5. Transistor Operating Points, Headroom & Manufacturability

Worst Pelgrom sigma_Vth: N/A mV | Worst Current Mismatch: N/A% | Est. Input-Referred Thermal Noise: N/A nV/sqrt(Hz)

| Device | Module | Region | Id | gm | gm/Id | gm*ro | Vds - Vdsat | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `MN_INP` | `I_DIFF_IN` | subthreshold | 162.5 uA | 2946.9 uS | 18.1 1/V | 32.7 | 657.4 mV | SAT OK |
| `MN_INN` | `I_DIFF_IN` | subthreshold | 162.5 uA | 2947.0 uS | 18.1 1/V | 32.7 | 657.4 mV | SAT OK |
| `MN_TAIL` | `I_DIFF_IN` | saturation | 324.9 uA | 3425.0 uS | 10.5 1/V | 15.0 | 56.4 mV | SAT OK |
| `MP_FOLD1` | `I_FOLD_CAS` | saturation | 271.8 uA | 1961.8 uS | 7.2 1/V | 11.1 | 44.7 mV | SAT OK |
| `MP_FOLD2` | `I_FOLD_CAS` | saturation | 271.8 uA | 1961.8 uS | 7.2 1/V | 11.1 | 44.7 mV | SAT OK |
| `MP_CAS1` | `I_FOLD_CAS` | saturation | 109.3 uA | 1171.0 uS | 10.7 1/V | 36.4 | 367.1 mV | SAT OK |
| `MP_CAS2` | `I_FOLD_CAS` | saturation | 109.3 uA | 1170.9 uS | 10.7 1/V | 36.3 | 366.1 mV | SAT OK |
| `MN_CS1` | `I_NMOS_LOAD` | saturation | 109.3 uA | 1566.6 uS | 14.3 1/V | 14.8 | 44.6 mV | SAT OK |
| `MN_CS2` | `I_NMOS_LOAD` | saturation | 109.3 uA | 1567.7 uS | 14.3 1/V | 15.0 | 45.6 mV | SAT OK |
| `MN_MIR1` | `I_NMOS_LOAD` | saturation | 109.3 uA | 1610.5 uS | 14.7 1/V | 31.0 | 139.0 mV | SAT OK |
| `MN_MIR2` | `I_NMOS_LOAD` | saturation | 109.3 uA | 1610.5 uS | 14.7 1/V | 31.0 | 139.1 mV | SAT OK |

### Figure 8: MOSFET Saturation Headroom (Vds - Vdsat) & gm/Id Dashboard
*Device-by-device saturation margin vs. spec threshold alongside inversion regime (gm/Id) and intrinsic gain (gm*ro).*

![Figure 8: MOSFET Saturation Headroom (Vds - Vdsat) & gm/Id Dashboard](figures/op_headroom.png)

## 6. Winning Device Sizing, Bound Audit & Next Engineering Actions

| Parameter | Initial | Winning Final | Change (%) | Bounds | Bound Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `w_in` | `14u` | **14u** | +0.0% | [400n, 120u] | INTERIOR |
| `l_in` | `180n` | **100n** | -44.4% | [60n, 2u] | NEAR LOWER |
| `w_tail` | `16u` | **16u** | +0.0% | [400n, 120u] | INTERIOR |
| `w_pfold` | `20u` | **20u** | +0.0% | [400n, 120u] | INTERIOR |
| `w_pcas` | `16u` | **16u** | +0.0% | [400n, 120u] | INTERIOR |
| `w_ncas` | `12u` | **12u** | +0.0% | [400n, 120u] | INTERIOR |
| `w_nmir` | `12u` | **12u** | +0.0% | [400n, 120u] | INTERIOR |
| `l_mir` | `250n` | **250n** | +0.0% | [60n, 2u] | INTERIOR |
| `v_bn` | `520m` | **465m** | -10.6% | [250m, 850m] | INTERIOR |
| `v_bpfold` | `650m` | **650m** | +0.0% | [300m, 900m] | INTERIOR |
| `v_bpcas` | `400m` | **435m** | +8.7% | [150m, 750m] | INTERIOR |
| `v_bncas` | `680m` | **680m** | +0.0% | [400m, 950m] | INTERIOR |

### Recommended Engineering Next Actions
- Close nominal hard-spec gap on `gain_db` (achieved 49.55 dB vs. target >= 58 dB).
- Close nominal hard-spec gap on `p_dc_w` (achieved 652.4 uW vs. target <= 650.0 uW).
- Parameter `l_in` is near its lower bound (100n vs min 60n); verify minimum PDK L/W DRC & matching rules.
