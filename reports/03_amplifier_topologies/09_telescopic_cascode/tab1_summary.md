# suite_09_telescopic_cascode — Circuit Summary & Verification Report

Status: CONVERGED (ALL HARD SPECS PASSED) | Topology: telescopic_cascode_ota (tier2, D = 11) | Process: 65 nm CMOS GP | Generated: 2026-12-26 06:41 UTC

## 1. Executive Verification & Figure-of-Merit Scorecard

| Key Performance Indicator | Value |
| :--- | :--- |
| Nominal Spec Signoff | CONVERGED (ALL HARD SPECS PASSED) |
| Evaluations to Best Design | Iteration #5 / 8 total evaluations |
| SVS Convergence (Init -> Best) | 2.6549 -> 0.0000 |
| Worst-Case Saturation Margin (Vds - Vdsat) | 73.5 mV |
| Total Active Gate Area (W*L) | 69.60 um^2 |
| Multi-Corner PVT Verification | Not run |
| Holistic Design Health Score (DHS) | **93.0 / 100 (Grade A+)** — Headroom 89, Area 95, Power 100, Bounds 100 |
| Post-Signoff +/-5% Width Sensitivity Retention | 100% |
| Small-Signal FoM (FoM_S = UGBW*CL/IDD) | 1012.6 MHz*pF/mA (at CL=1 pF) |

## 2. Modular Circuit Architecture & Per-Module Schematic Breakdown

Architecture: Telescopic Cascode OTA (3-Module Hierarchical Architecture)
Modularity Gate: Recommended modular hierarchy (tier2, 9 devices, D=11): separating into functional stages improves schematic readability, per-stage debugging, and reuse.

### Figure 1: Modular Circuit Architecture & Signal Flow
*Telescopic Cascode OTA (3-Module Hierarchical Architecture) decomposed into 3 functional block(s).*

![Figure 1: Modular Circuit Architecture & Signal Flow](figures/topology_diagram.png)

### Figure 2: Virtuoso Top-Level Hierarchical Schematic (c09_telescopic_top)
*Live Cadence Virtuoso top-level schematic instantiating all 3 modular sub-blocks left-to-right (0 schCheck errors).*

![Figure 2: Virtuoso Top-Level Hierarchical Schematic (c09_telescopic_top)](figures/c09_telescopic_top.png)

| Module Instance | Functional Block | Role | Devices | Interface (In -> Out) | Active Devices / Bias Current |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `I_DIFF_IN` | Stage 1: NMOS Differential Input & Tail | `input_stage` | MN_INP, MN_INN, MN_TAIL | VINP, VINN, VBN -> N_SP, N_SN | 3 MOS (max Id = 132.9 uA) |
| `I_CASCODE` | Stage 2: Complementary Cascode Shield Stack | `cascode_stage` | MN_CASP, MN_CASN, MP_CAS1, MP_CAS2 | N_SP, N_SN, VBNCAS, VBPCAS -> N_MIR, VOUT | 4 MOS (max Id = 66.4 uA) |
| `I_PMOS_LOAD` | Stage 3: Matched PMOS Active Mirror Load | `bias_mirror` | MP_LD1, MP_LD2, R_BP_BLEED | N_MIR, VBP -> N_P1, N_P2 | 2 MOS (max Id = 66.4 uA) |

Key Inter-Stage Signal & Feedback Buses:
- `I_DIFF_IN` -> `I_CASCODE` via `N_SP / N_SN`
- `I_CASCODE` -> `I_PMOS_LOAD` via `N_MIR / N_P1 / N_P2`

### 2.1 Module `I_DIFF_IN` — Stage 1: NMOS Differential Input & Tail
- **Role & Function:** `input_stage` — Input differential pair stacked on NMOS tail current source.
- **Port Interface:** Inputs: `VINP, VINN, VBN` | Outputs: `N_SP, N_SN` | Supplies: `VDD, VSS`
- **Devices:** MN_INP, MN_INN, MN_TAIL
- **Stage Operating Summary:** 3 active MOSFETs | Min Vds-Vdsat = 82.6 mV | Avg gm/Id = 18.3 1/V

### Figure 3: Module I_DIFF_IN Virtuoso Schematic — Stage 1: NMOS Differential Input & Tail (c09_telescopic_diff_in)
*Live Cadence Virtuoso schematic of `c09_telescopic_diff_in` (MN_INP, MN_INN, MN_TAIL, 0 schCheck errors).*

![Figure 3: Module I_DIFF_IN Virtuoso Schematic — Stage 1: NMOS Differential Input & Tail (c09_telescopic_diff_in)](figures/c09_telescopic_diff_in.png)

### 2.2 Module `I_CASCODE` — Stage 2: Complementary Cascode Shield Stack
- **Role & Function:** `cascode_stage` — Dual NMOS/PMOS cascodes multiplying output impedance by gm*ro.
- **Port Interface:** Inputs: `N_SP, N_SN, VBNCAS, VBPCAS` | Outputs: `N_MIR, VOUT` | Supplies: `VDD, VSS`
- **Devices:** MN_CASP, MN_CASN, MP_CAS1, MP_CAS2
- **Stage Operating Summary:** 4 active MOSFETs | Min Vds-Vdsat = 73.5 mV | Avg gm/Id = 15.3 1/V

### Figure 4: Module I_CASCODE Virtuoso Schematic — Stage 2: Complementary Cascode Shield Stack (c09_telescopic_cascode)
*Live Cadence Virtuoso schematic of `c09_telescopic_cascode` (MN_CASP, MN_CASN, MP_CAS1, MP_CAS2, 0 schCheck errors).*

![Figure 4: Module I_CASCODE Virtuoso Schematic — Stage 2: Complementary Cascode Shield Stack (c09_telescopic_cascode)](figures/c09_telescopic_cascode.png)

### 2.3 Module `I_PMOS_LOAD` — Stage 3: Matched PMOS Active Mirror Load
- **Role & Function:** `bias_mirror` — Matched PMOS load mirror converting differential current to single-ended output.
- **Port Interface:** Inputs: `N_MIR, VBP` | Outputs: `N_P1, N_P2` | Supplies: `VDD, VSS`
- **Devices:** MP_LD1, MP_LD2, R_BP_BLEED
- **Stage Operating Summary:** 2 active MOSFETs | Min Vds-Vdsat = 81.4 mV | Avg gm/Id = 7.8 1/V

### Figure 5: Module I_PMOS_LOAD Virtuoso Schematic — Stage 3: Matched PMOS Active Mirror Load (c09_telescopic_pmos_load)
*Live Cadence Virtuoso schematic of `c09_telescopic_pmos_load` (MP_LD1, MP_LD2, R_BP_BLEED, 0 schCheck errors).*

![Figure 5: Module I_PMOS_LOAD Virtuoso Schematic — Stage 3: Matched PMOS Active Mirror Load (c09_telescopic_pmos_load)](figures/c09_telescopic_pmos_load.png)

## 3. Target vs. Achieved Specifications & Multi-Corner Signoff

| Metric | Target | Achieved | Abs. Margin | Margin (%) | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `gain_db` | >= 55 dB | **58.36 dB** | 3.365 dB | +6.1% | PASS |
| `ugbw_hz` | >= 80.00 MHz | **134.55 MHz** | 54.55 MHz | +68.2% | PASS |
| `phase_margin_deg` | >= 65 deg | **81.05 deg** | 16.05 deg | +24.7% | PASS |
| `p_dc_w` | <= 450.0 uW | **159.5 uW** | 290.5 uW | +64.6% | PASS |
| `v_swing_v` | >= 0.35 V | **1.085 V** | 0.7348 V | +209.9% | PASS |
| `min_sat_margin_v` | >= 40.0 mV | **73.5 mV** | 33.5 mV | +83.8% | PASS |

## 4. Cadence ADE L / ViVA Result Graphs & Simulated Waveforms

Direct electrical verification graphs exported from Cadence Virtuoso ADE L / ViVA XL and live Spectre PSF data (including multi-corner PVT overlays where simulated).

### Figure 6: Cadence Virtuoso ADE L / ViVA Result Graph
*Authentic waveform graph exported directly from Cadence Virtuoso ADE L / ViVA XL (vb_adel_viva_09_telescopic_cascode.png).*

![Figure 6: Cadence Virtuoso ADE L / ViVA Result Graph](figures/vb_adel_viva_09_telescopic_cascode.png)

### Figure 7: Spectre AC Bode Magnitude & Phase Response
*Measured directly from live Spectre PSF ASCII AC simulation data with specification target lines.*

![Figure 7: Spectre AC Bode Magnitude & Phase Response](figures/bode_response.png)


## 5. Transistor Operating Points, Headroom & Manufacturability

Worst Pelgrom sigma_Vth: 1.35 mV | Worst Current Mismatch: 1.82% | Est. Input-Referred Thermal Noise: 9.07 nV/sqrt(Hz)

| Device | Module | Region | Id | gm | gm/Id | gm*ro | Vds - Vdsat | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `MN_INP` | `I_DIFF_IN` | subthreshold | 66.4 uA | 1344.4 uS | 20.2 1/V | 31.0 | 92.4 mV | SAT OK |
| `MN_INN` | `I_DIFF_IN` | subthreshold | 66.4 uA | 1344.1 uS | 20.2 1/V | 30.9 | 92.0 mV | SAT OK |
| `MN_CASP` | `I_CASCODE` | subthreshold | 66.4 uA | 1267.2 uS | 19.1 1/V | 43.7 | 235.4 mV | SAT OK |
| `MN_CASN` | `I_CASCODE` | subthreshold | 66.4 uA | 1265.9 uS | 19.1 1/V | 42.8 | 219.4 mV | SAT OK |
| `MP_LD1` | `I_PMOS_LOAD` | saturation | 66.4 uA | 518.8 uS | 7.8 1/V | 22.2 | 81.4 mV | SAT OK |
| `MP_LD2` | `I_PMOS_LOAD` | saturation | 66.4 uA | 518.9 uS | 7.8 1/V | 22.3 | 81.9 mV | SAT OK |
| `MP_CAS1` | `I_CASCODE` | saturation | 66.4 uA | 759.1 uS | 11.4 1/V | 24.6 | 73.5 mV | SAT OK |
| `MP_CAS2` | `I_CASCODE` | saturation | 66.4 uA | 763.1 uS | 11.5 1/V | 28.4 | 89.5 mV | SAT OK |
| `MN_TAIL` | `I_DIFF_IN` | saturation | 132.9 uA | 1912.0 uS | 14.4 1/V | 29.7 | 82.6 mV | SAT OK |

### Figure 8: MOSFET Saturation Headroom (Vds - Vdsat) & gm/Id Dashboard
*Device-by-device saturation margin vs. spec threshold alongside inversion regime (gm/Id) and intrinsic gain (gm*ro).*

![Figure 8: MOSFET Saturation Headroom (Vds - Vdsat) & gm/Id Dashboard](figures/op_headroom.png)

## 6. Winning Device Sizing, Bound Audit & Next Engineering Actions

| Parameter | Initial | Winning Final | Change (%) | Bounds | Bound Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `w_in` | `24u` | **24u** | +0.0% | [400n, 100u] | INTERIOR |
| `l_in` | `280n` | **280n** | +0.0% | [60n, 2u] | INTERIOR |
| `w_ncas` | `18u` | **18u** | +0.0% | [400n, 100u] | INTERIOR |
| `w_pload` | `10u` | **10u** | +0.0% | [400n, 100u] | INTERIOR |
| `l_pload` | `480n` | **480n** | +0.0% | [60n, 2u] | INTERIOR |
| `w_pcas` | `24u` | **24u** | +0.0% | [400n, 100u] | INTERIOR |
| `w_tail` | `28u` | **28u** | +0.0% | [400n, 100u] | INTERIOR |
| `v_bn` | `445m` | **395m** | -11.2% | [250m, 850m] | INTERIOR |
| `v_bncas` | `740m` | **750m** | +1.4% | [450m, 1.05] | INTERIOR |
| `v_bpcas` | `430m` | **425m** | -1.2% | [200m, 800m] | INTERIOR |
| `v_bp` | `680m` | **705m** | +3.7% | [350m, 950m] | INTERIOR |

### Recommended Engineering Next Actions
- Tight nominal margin on `gain_db` (+6.1% headroom) — consider corner-aware re-centering before layout freeze.
