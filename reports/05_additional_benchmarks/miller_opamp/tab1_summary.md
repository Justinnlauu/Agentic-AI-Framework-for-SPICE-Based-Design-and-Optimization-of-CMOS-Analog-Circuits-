# tier2_miller_opamp — Circuit Summary & Verification Report

Status: CONVERGED (ALL HARD SPECS PASSED) | Topology: miller_opamp_2stage (tier2, D = 10) | Process: 65 nm CMOS GP | Generated: 2026-12-23 12:03 UTC

## 1. Executive Verification & Figure-of-Merit Scorecard

| Key Performance Indicator | Value |
| :--- | :--- |
| Nominal Spec Signoff | CONVERGED (ALL HARD SPECS PASSED) |
| Evaluations to Best Design | Iteration #52 / 40 total evaluations |
| SVS Convergence (Init -> Best) | 4.6815 -> 0.0000 |
| Worst-Case Saturation Margin (Vds - Vdsat) | 118.2 mV |
| Total Active Gate Area (W*L) | 84.75 um^2 |
| Multi-Corner PVT Verification | 3 / 3 PVT corners PASS |
| Holistic Design Health Score (DHS) | **94.9 / 100 (Grade A+)** — Headroom 100, Area 94, Power 100, Bounds 100 |
| Post-Signoff +/-5% Width Sensitivity Retention | 100% |
| Small-Signal FoM (FoM_S = UGBW*CL/IDD) | 349.0 MHz*pF/mA (at CL=1 pF) |

## 2. Modular Circuit Architecture & Per-Module Schematic Breakdown

Architecture: Two-Stage Miller Op-Amp (3-Module Hierarchical Architecture)
Modularity Gate: Recommended modular hierarchy (tier2, 7 devices, D=10): separating into functional stages improves schematic readability, per-stage debugging, and reuse.

### Figure 1: Modular Circuit Architecture & Signal Flow
*Two-Stage Miller Op-Amp (3-Module Hierarchical Architecture) decomposed into 3 functional block(s).*

![Figure 1: Modular Circuit Architecture & Signal Flow](figures/topology_diagram.png)

### Figure 2: Virtuoso Top-Level Hierarchical Schematic (vb_mod_miller_top)
*Live Cadence Virtuoso top-level schematic instantiating all 3 modular sub-blocks left-to-right (0 schCheck errors).*

![Figure 2: Virtuoso Top-Level Hierarchical Schematic (vb_mod_miller_top)](figures/vb_mod_miller_top.png)

| Module Instance | Functional Block | Role | Devices | Interface (In -> Out) | Active Devices / Bias Current |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `I_DIFF_IN` | Stage 1: Differential Input & Active Mirror | `input_stage` | MN_INP, MN_INN, MP_LD1, MP_LD2, MN_TAIL | VINP, VINN, VBN -> VOUT1 | 5 MOS (max Id = 84.7 uA) |
| `I_COMP` | Miller RC Compensation Network | `compensation` | C_C, R_Z | IN_COMP -> OUT_COMP | Passive (2 elems) |
| `I_CS_OUT` | Stage 2: Class-A CS Output Stage | `gain_stage` | MP_OUT, MN_OUT | VIN_STG2, VBN -> VOUT | 2 MOS (max Id = 121.2 uA) |

Key Inter-Stage Signal & Feedback Buses:
- `I_DIFF_IN` -> `I_CS_OUT` via `N_STG1`
- `I_DIFF_IN` -> `I_COMP` via `N_STG1`
- `I_COMP` -> `I_CS_OUT` via `VOUT (Miller fb)`

### 2.1 Module `I_DIFF_IN` — Stage 1: Differential Input & Active Mirror
- **Role & Function:** `input_stage` — High-gm NMOS differential pair with PMOS current-mirror load and tail current source.
- **Port Interface:** Inputs: `VINP, VINN, VBN` | Outputs: `VOUT1` | Supplies: `VDD, VSS`
- **Devices:** MN_INP, MN_INN, MP_LD1, MP_LD2, MN_TAIL
- **Stage Operating Summary:** 5 active MOSFETs | Min Vds-Vdsat = 118.2 mV | Avg gm/Id = 14.0 1/V

### Figure 3: Module I_DIFF_IN Virtuoso Schematic — Stage 1: Differential Input & Active Mirror (vb_mod_miller_diff_in)
*Live Cadence Virtuoso schematic of `vb_mod_miller_diff_in` (MN_INP, MN_INN, MP_LD1, MP_LD2, MN_TAIL, 0 schCheck errors).*

![Figure 3: Module I_DIFF_IN Virtuoso Schematic — Stage 1: Differential Input & Active Mirror (vb_mod_miller_diff_in)](figures/vb_mod_miller_diff_in.png)

### 2.2 Module `I_COMP` — Miller RC Compensation Network
- **Role & Function:** `compensation` — Pole-splitting capacitance Cc with RHP-zero nulling resistor Rz.
- **Port Interface:** Inputs: `IN_COMP` | Outputs: `OUT_COMP` | Supplies: `None (passive)`
- **Devices:** C_C, R_Z

### Figure 4: Module I_COMP Virtuoso Schematic — Miller RC Compensation Network (vb_mod_miller_comp)
*Live Cadence Virtuoso schematic of `vb_mod_miller_comp` (C_C, R_Z, 0 schCheck errors).*

![Figure 4: Module I_COMP Virtuoso Schematic — Miller RC Compensation Network (vb_mod_miller_comp)](figures/vb_mod_miller_comp.png)

### 2.3 Module `I_CS_OUT` — Stage 2: Class-A CS Output Stage
- **Role & Function:** `gain_stage` — PMOS common-source output gain stage with NMOS active bias sink for rail-to-rail swing.
- **Port Interface:** Inputs: `VIN_STG2, VBN` | Outputs: `VOUT` | Supplies: `VDD, VSS`
- **Devices:** MP_OUT, MN_OUT
- **Stage Operating Summary:** 2 active MOSFETs | Min Vds-Vdsat = 217.6 mV | Avg gm/Id = 10.6 1/V

### Figure 5: Module I_CS_OUT Virtuoso Schematic — Stage 2: Class-A CS Output Stage (vb_mod_miller_cs_out)
*Live Cadence Virtuoso schematic of `vb_mod_miller_cs_out` (MP_OUT, MN_OUT, 0 schCheck errors).*

![Figure 5: Module I_CS_OUT Virtuoso Schematic — Stage 2: Class-A CS Output Stage (vb_mod_miller_cs_out)](figures/vb_mod_miller_cs_out.png)

## 3. Target vs. Achieved Specifications & Multi-Corner Signoff

| Metric | Target | Achieved | Abs. Margin | Margin (%) | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `gain_db` | >= 60 dB | **61.86 dB** | 1.858 dB | +3.1% | PASS |
| `ugbw_hz` | >= 50.00 MHz | **71.84 MHz** | 21.84 MHz | +43.7% | PASS |
| `phase_margin_deg` | >= 60 deg | **68.01 deg** | 8.011 deg | +13.4% | PASS |
| `p_dc_w` | <= 600.0 uW | **247.1 uW** | 352.9 uW | +58.8% | PASS |
| `v_swing_v` | >= 0.7 V | **0.814 V** | 114.0 mV | +16.3% | PASS |
| `min_sat_margin_v` | >= 50.0 mV | **118.2 mV** | 68.2 mV | +136.5% | PASS |

### Multi-Corner & Golden +aps Electrical Verification Matrix

| Corner / Mode | gain_db | ugbw_hz | phase_margin_deg | p_dc_w | Min Vds-Vdsat | SVS | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `tt_aps` | 61.86 dB | 71.84 MHz | 68.01 deg | 200.0 uW | 118.2 mV | 0.0000 | PASS |
| `ss_85C` | 60.53 dB | 53.17 MHz | 60.59 deg | 200.0 uW | 103.3 mV | 0.0000 | PASS |
| `ff_m40C` | 62.66 dB | 101.51 MHz | 75.37 deg | 300.0 uW | 137.4 mV | 0.0000 | PASS |

## 4. Cadence ADE L / ViVA Result Graphs & Simulated Waveforms

Direct electrical verification graphs exported from Cadence Virtuoso ADE L / ViVA XL and live Spectre PSF data (including multi-corner PVT overlays where simulated).

### Figure 6: Cadence Virtuoso ADE L / ViVA Result Graph
*Authentic waveform graph exported directly from Cadence Virtuoso ADE L / ViVA XL (vb_adel_viva_miller_bode.png).*

![Figure 6: Cadence Virtuoso ADE L / ViVA Result Graph](figures/vb_adel_viva_miller_bode.png)

### Figure 7: Multi-Corner PVT Spectre AC Bode Overlay (tt / 27C (+aps), ss / 85C, ff / -40C)
*Measured directly from live Spectre PSF ASCII AC simulation data with specification target lines.*

![Figure 7: Multi-Corner PVT Spectre AC Bode Overlay (tt / 27C (+aps), ss / 85C, ff / -40C)](figures/bode_response.png)


## 5. Transistor Operating Points, Headroom & Manufacturability

Worst Pelgrom sigma_Vth: 0.8 mV | Worst Current Mismatch: 1.08% | Est. Input-Referred Thermal Noise: 7.29 nV/sqrt(Hz)

| Device | Module | Region | Id | gm | gm/Id | gm*ro | Vds - Vdsat | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `MN_INP` | `I_DIFF_IN` | subthreshold | 42.4 uA | 835.3 uS | 19.7 1/V | 78.0 | 394.0 mV | SAT OK |
| `MN_INN` | `I_DIFF_IN` | subthreshold | 42.4 uA | 835.4 uS | 19.7 1/V | 78.0 | 394.6 mV | SAT OK |
| `MP_LD1` | `I_DIFF_IN` | saturation | 42.3 uA | 381.3 uS | 9.0 1/V | 55.1 | 299.6 mV | SAT OK |
| `MP_LD2` | `I_DIFF_IN` | saturation | 42.3 uA | 381.3 uS | 9.0 1/V | 55.0 | 298.9 mV | SAT OK |
| `MN_TAIL` | `I_DIFF_IN` | saturation | 84.7 uA | 1045.6 uS | 12.3 1/V | 36.6 | 118.2 mV | SAT OK |
| `MP_OUT` | `I_CS_OUT` | saturation | 121.2 uA | 1098.2 uS | 9.1 1/V | 47.7 | 217.6 mV | SAT OK |
| `MN_OUT` | `I_CS_OUT` | saturation | 121.2 uA | 1476.2 uS | 12.2 1/V | 83.0 | 669.0 mV | SAT OK |

### Figure 8: MOSFET Saturation Headroom (Vds - Vdsat) & gm/Id Dashboard
*Device-by-device saturation margin vs. spec threshold alongside inversion regime (gm/Id) and intrinsic gain (gm*ro).*

![Figure 8: MOSFET Saturation Headroom (Vds - Vdsat) & gm/Id Dashboard](figures/op_headroom.png)

## 6. Winning Device Sizing, Bound Audit & Next Engineering Actions

| Parameter | Initial | Winning Final | Change (%) | Bounds | Bound Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `w_in` | `12u` | **30.6u** | +155.0% | [400n, 100u] | INTERIOR |
| `l_in` | `180n` | **620n** | +244.4% | [60n, 2u] | INTERIOR |
| `w_load` | `10u` | **9.9u** | -1.0% | [400n, 100u] | INTERIOR |
| `l_load` | `250n` | **580n** | +132.0% | [60n, 2u] | INTERIOR |
| `w_tail` | `14u` | **13.85u** | -1.1% | [400n, 100u] | INTERIOR |
| `w_out_p` | `24u` | **29.4u** | +22.5% | [400n, 120u] | INTERIOR |
| `w_out_n` | `18u` | **17.65u** | -1.9% | [400n, 120u] | INTERIOR |
| `c_c` | `1p` | **1.48p** | +48.0% | [100f, 10p] | INTERIOR |
| `r_z` | `1.5k` | **1.85k** | +23.3% | [100, 20k] | INTERIOR |
| `v_bn` | `550m` | **425m** | -22.7% | [250m, 900m] | INTERIOR |

### Recommended Engineering Next Actions
- Tight nominal margin on `gain_db` (+3.1% headroom) — consider corner-aware re-centering before layout freeze.
- All 3/3 verified PVT corners PASSED — ready for post-layout parasitic extraction (PEX) & Monte Carlo mismatch signoff.
