# tier2_miller_opamp — Circuit Summary & Verification Report

Status: NEAR-PASS / PARTIAL (SVS = 0.0116) | Topology: miller_opamp_2stage (tier2, D = 10) | Process: 65 nm CMOS GP | Generated: 2026-12-21 11:43 UTC

## 1. Executive Verification & Figure-of-Merit Scorecard

| Key Performance Indicator | Value |
| :--- | :--- |
| Nominal Spec Signoff | NEAR-PASS / PARTIAL (SVS = 0.0116) |
| Evaluations to Best Design | Iteration #13 / 25 total evaluations |
| SVS Convergence (Init -> Best) | 4.6815 -> 0.0116 |
| Worst-Case Saturation Margin (Vds - Vdsat) | 75.6 mV |
| Total Active Gate Area (W*L) | 51.67 um^2 |
| Multi-Corner PVT Verification | 1 / 3 PVT corners PASS |
| Small-Signal FoM (FoM_S = UGBW*CL/IDD) | 355.6 MHz*pF/mA (at CL=1 pF) |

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
| `I_DIFF_IN` | Stage 1: Differential Input & Active Mirror | `input_stage` | MN_INP, MN_INN, MP_LD1, MP_LD2, MN_TAIL | VINP, VINN, VBN -> VOUT1 | 5 MOS (max Id = 94.4 uA) |
| `I_COMP` | Miller RC Compensation Network | `compensation` | C_C, R_Z | IN_COMP -> OUT_COMP | Passive (2 elems) |
| `I_CS_OUT` | Stage 2: Class-A CS Output Stage | `gain_stage` | MP_OUT, MN_OUT | VIN_STG2, VBN -> VOUT | 2 MOS (max Id = 138.5 uA) |

Key Inter-Stage Signal & Feedback Buses:
- `I_DIFF_IN` -> `I_CS_OUT` via `N_STG1`
- `I_DIFF_IN` -> `I_COMP` via `N_STG1`
- `I_COMP` -> `I_CS_OUT` via `VOUT (Miller fb)`

### 2.1 Module `I_DIFF_IN` — Stage 1: Differential Input & Active Mirror
- **Role & Function:** `input_stage` — High-gm NMOS differential pair with PMOS current-mirror load and tail current source.
- **Port Interface:** Inputs: `VINP, VINN, VBN` | Outputs: `VOUT1` | Supplies: `VDD, VSS`
- **Devices:** MN_INP, MN_INN, MP_LD1, MP_LD2, MN_TAIL
- **Stage Operating Summary:** 5 active MOSFETs | Min Vds-Vdsat = 75.6 mV | Avg gm/Id = 12.4 1/V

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
- **Stage Operating Summary:** 2 active MOSFETs | Min Vds-Vdsat = 300.7 mV | Avg gm/Id = 11.1 1/V

### Figure 5: Module I_CS_OUT Virtuoso Schematic — Stage 2: Class-A CS Output Stage (vb_mod_miller_cs_out)
*Live Cadence Virtuoso schematic of `vb_mod_miller_cs_out` (MP_OUT, MN_OUT, 0 schCheck errors).*

![Figure 5: Module I_CS_OUT Virtuoso Schematic — Stage 2: Class-A CS Output Stage (vb_mod_miller_cs_out)](figures/vb_mod_miller_cs_out.png)

## 3. Target vs. Achieved Specifications & Multi-Corner Signoff

| Metric | Target | Achieved | Abs. Margin | Margin (%) | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `gain_db` | >= 60 dB | **59.3 dB** | -0.6971 dB | -1.2% | FAIL |
| `ugbw_hz` | >= 50.00 MHz | **82.84 MHz** | 32.84 MHz | +65.7% | PASS |
| `phase_margin_deg` | >= 60 deg | **60.75 deg** | 0.7518 deg | +1.3% | PASS |
| `p_dc_w` | <= 600.0 uW | **279.5 uW** | 320.5 uW | +53.4% | PASS |
| `v_swing_v` | >= 0.7 V | **0.9632 V** | 0.2632 V | +37.6% | PASS |
| `min_sat_margin_v` | >= 50.0 mV | **75.6 mV** | 25.6 mV | +51.3% | PASS |

### Multi-Corner & Golden +aps Electrical Verification Matrix

| Corner / Mode | gain_db | ugbw_hz | phase_margin_deg | p_dc_w | Min Vds-Vdsat | SVS | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `tt_aps` | 59.3 dB | 82.84 MHz | 60.75 deg | 300.0 uW | 75.6 mV | 0.0116 | FAIL |
| `ss_85C` | 58.3 dB | 64.65 MHz | 55.16 deg | 200.0 uW | 59.7 mV | 0.1090 | FAIL |
| `ff_m40C` | 60.37 dB | 111.53 MHz | 67.14 deg | 300.0 uW | 98.3 mV | 0.0000 | PASS |

## 4. Cadence ADE L / ViVA Result Graphs & Simulated Waveforms

Direct electrical verification graphs exported from Cadence Virtuoso ADE L / ViVA XL and live Spectre PSF data (including multi-corner PVT overlays where simulated).

### Figure 6: Cadence Virtuoso ADE L / ViVA Result Graph
*Authentic waveform graph exported directly from Cadence Virtuoso ADE L / ViVA XL (vb_adel_viva_miller_bode.png).*

![Figure 6: Cadence Virtuoso ADE L / ViVA Result Graph](figures/vb_adel_viva_miller_bode.png)

### Figure 7: Multi-Corner PVT Spectre AC Bode Overlay (tt / 27C (+aps), ss / 85C, ff / -40C)
*Measured directly from live Spectre PSF ASCII AC simulation data with specification target lines.*

![Figure 7: Multi-Corner PVT Spectre AC Bode Overlay (tt / 27C (+aps), ss / 85C, ff / -40C)](figures/bode_response.png)


## 5. Transistor Operating Points, Headroom & Manufacturability

Worst Pelgrom sigma_Vth: N/A mV | Worst Current Mismatch: N/A% | Est. Input-Referred Thermal Noise: N/A nV/sqrt(Hz)

| Device | Module | Region | Id | gm | gm/Id | gm*ro | Vds - Vdsat | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `MN_INP` | `I_DIFF_IN` | saturation | 47.2 uA | 717.8 uS | 15.2 1/V | 66.9 | 424.3 mV | SAT OK |
| `MN_INN` | `I_DIFF_IN` | saturation | 47.2 uA | 717.9 uS | 15.2 1/V | 66.9 | 424.8 mV | SAT OK |
| `MP_LD1` | `I_DIFF_IN` | saturation | 47.2 uA | 447.0 uS | 9.5 1/V | 49.4 | 298.7 mV | SAT OK |
| `MP_LD2` | `I_DIFF_IN` | saturation | 47.2 uA | 447.0 uS | 9.5 1/V | 49.3 | 298.2 mV | SAT OK |
| `MN_TAIL` | `I_DIFF_IN` | saturation | 94.4 uA | 1201.4 uS | 12.7 1/V | 25.7 | 75.6 mV | SAT OK |
| `MP_OUT` | `I_CS_OUT` | saturation | 138.5 uA | 1318.2 uS | 9.5 1/V | 50.3 | 300.7 mV | SAT OK |
| `MN_OUT` | `I_CS_OUT` | saturation | 138.5 uA | 1745.2 uS | 12.6 1/V | 71.2 | 598.2 mV | SAT OK |

### Figure 8: MOSFET Saturation Headroom (Vds - Vdsat) & gm/Id Dashboard
*Device-by-device saturation margin vs. spec threshold alongside inversion regime (gm/Id) and intrinsic gain (gm*ro).*

![Figure 8: MOSFET Saturation Headroom (Vds - Vdsat) & gm/Id Dashboard](figures/op_headroom.png)

## 6. Winning Device Sizing, Bound Audit & Next Engineering Actions

| Parameter | Initial | Winning Final | Change (%) | Bounds | Bound Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `w_in` | `12u` | **12u** | +0.0% | [400n, 100u] | INTERIOR |
| `l_in` | `180n` | **530n** | +194.4% | [60n, 2u] | INTERIOR |
| `w_load` | `10u` | **10u** | +0.0% | [400n, 100u] | INTERIOR |
| `l_load` | `250n` | **475n** | +90.0% | [60n, 2u] | INTERIOR |
| `w_tail` | `14u` | **14u** | +0.0% | [400n, 100u] | INTERIOR |
| `w_out_p` | `24u` | **30u** | +25.0% | [400n, 120u] | INTERIOR |
| `w_out_n` | `18u` | **18u** | +0.0% | [400n, 120u] | INTERIOR |
| `c_c` | `1p` | **1p** | +0.0% | [100f, 10p] | INTERIOR |
| `r_z` | `1.5k` | **1.5k** | +0.0% | [100, 20k] | INTERIOR |
| `v_bn` | `550m` | **420m** | -23.6% | [250m, 900m] | INTERIOR |

### Recommended Engineering Next Actions
- Close nominal hard-spec gap on `gain_db` (achieved 59.3 dB vs. target >= 60 dB).
- Tight nominal margin on `phase_margin_deg` (+1.3% headroom) — consider corner-aware re-centering before layout freeze.
- PVT corner tightening needed on `tt_aps` (SVS=0.0116), `ss_85C` (SVS=0.1090); run corner-aware optimization targeting worst-case slow/hot (`ss/85C`) gain & phase margin.
