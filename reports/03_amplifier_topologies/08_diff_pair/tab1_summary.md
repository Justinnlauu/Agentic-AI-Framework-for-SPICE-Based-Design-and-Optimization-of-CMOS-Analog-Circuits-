# suite_08_diff_pair — Circuit Summary & Verification Report

Status: CONVERGED (ALL HARD SPECS PASSED) | Topology: diff_pair_5t (tier1, D = 7) | Process: 65 nm CMOS GP | Generated: 2026-12-21 11:32 UTC

## 1. Executive Verification & Figure-of-Merit Scorecard

| Key Performance Indicator | Value |
| :--- | :--- |
| Nominal Spec Signoff | CONVERGED (ALL HARD SPECS PASSED) |
| Evaluations to Best Design | Iteration #7 / 5 total evaluations |
| SVS Convergence (Init -> Best) | 3.0789 -> 0.0000 |
| Worst-Case Saturation Margin (Vds - Vdsat) | 53.2 mV |
| Total Active Gate Area (W*L) | 11.86 um^2 |
| Multi-Corner PVT Verification | Not run |
| Post-Signoff +/-5% Width Sensitivity Retention | 100% |
| Small-Signal FoM (FoM_S = UGBW*CL/IDD) | 1233.8 MHz*pF/mA (at CL=1 pF) |

## 2. Modular Circuit Architecture & Per-Module Schematic Breakdown

Architecture: suite_08_diff_pair (diff_pair_5t)
Modularity Gate: Single-stage primitive (tier1, 5 devices): a flat TopologySchematicBuilder sheet is sufficient.

### Figure 1: Modular Circuit Architecture & Signal Flow
*suite_08_diff_pair (diff_pair_5t) decomposed into 1 functional block(s).*

![Figure 1: Modular Circuit Architecture & Signal Flow](figures/topology_diagram.png)

| Module Instance | Functional Block | Role | Devices | Interface (In -> Out) | Active Devices / Bias Current |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `I_CORE` | Core Stage (diff_pair_5t) | `input_stage` | MN_INP, MN_INN, MP_LD1, MP_LD2, MN_TAIL | VIN / IREF -> VOUT / IOUT | 5 MOS (max Id = 206.2 uA) |

### 2.1 Module `I_CORE` — Core Stage (diff_pair_5t)
- **Role & Function:** `input_stage` — Single-stage CMOS diff_pair_5t core (5 active devices).
- **Port Interface:** Inputs: `VIN / IREF` | Outputs: `VOUT / IOUT` | Supplies: `VDD, VSS`
- **Devices:** MN_INP, MN_INN, MP_LD1, MP_LD2, MN_TAIL
- **Stage Operating Summary:** 5 active MOSFETs | Min Vds-Vdsat = 53.2 mV | Avg gm/Id = 11.8 1/V

### Figure 2: Module I_CORE Virtuoso Schematic — Core Stage (diff_pair_5t) (c08_diff_pair)
*Live Cadence Virtuoso schematic of `c08_diff_pair` (MN_INP, MN_INN, MP_LD1, MP_LD2, MN_TAIL, 0 schCheck errors).*

![Figure 2: Module I_CORE Virtuoso Schematic — Core Stage (diff_pair_5t) (c08_diff_pair)](figures/c08_diff_pair.png)

## 3. Target vs. Achieved Specifications & Multi-Corner Signoff

| Metric | Target | Achieved | Abs. Margin | Margin (%) | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `gain_db` | >= 28 dB | **28.12 dB** | 0.1185 dB | +0.4% | PASS |
| `ugbw_hz` | >= 40.00 MHz | **254.41 MHz** | 214.41 MHz | +536.0% | PASS |
| `phase_margin_deg` | >= 60 deg | **88.99 deg** | 28.99 deg | +48.3% | PASS |
| `p_dc_w` | <= 300.0 uW | **247.4 uW** | 52.6 uW | +17.5% | PASS |
| `v_swing_v` | >= 0.5 V | **1.089 V** | 0.5886 V | +117.7% | PASS |
| `min_sat_margin_v` | >= 50.0 mV | **53.2 mV** | 3.2 mV | +6.4% | PASS |

## 4. Cadence ADE L / ViVA Result Graphs & Simulated Waveforms

Direct electrical verification graphs exported from Cadence Virtuoso ADE L / ViVA XL and live Spectre PSF data (including multi-corner PVT overlays where simulated).

### Figure 3: Cadence Virtuoso ADE L / ViVA Result Graph
*Authentic waveform graph exported directly from Cadence Virtuoso ADE L / ViVA XL (vb_adel_viva_08_diff_pair.png).*

![Figure 3: Cadence Virtuoso ADE L / ViVA Result Graph](figures/vb_adel_viva_08_diff_pair.png)

### Figure 4: Spectre AC Bode Magnitude & Phase Response
*Measured directly from live Spectre PSF ASCII AC simulation data with specification target lines.*

![Figure 4: Spectre AC Bode Magnitude & Phase Response](figures/bode_response.png)


## 5. Transistor Operating Points, Headroom & Manufacturability

Worst Pelgrom sigma_Vth: N/A mV | Worst Current Mismatch: N/A% | Est. Input-Referred Thermal Noise: N/A nV/sqrt(Hz)

| Device | Module | Region | Id | gm | gm/Id | gm*ro | Vds - Vdsat | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `MN_INP` | `I_CORE` | saturation | 103.2 uA | 1702.7 uS | 16.5 1/V | 42.3 | 371.1 mV | SAT OK |
| `MN_INN` | `I_CORE` | saturation | 103.2 uA | 1702.6 uS | 16.5 1/V | 42.3 | 370.9 mV | SAT OK |
| `MP_LD1` | `I_CORE` | saturation | 103.1 uA | 775.9 uS | 7.5 1/V | 30.2 | 317.7 mV | SAT OK |
| `MP_LD2` | `I_CORE` | saturation | 103.1 uA | 775.9 uS | 7.5 1/V | 30.2 | 317.9 mV | SAT OK |
| `MN_TAIL` | `I_CORE` | saturation | 206.2 uA | 2300.3 uS | 11.2 1/V | 14.8 | 53.2 mV | SAT OK |

### Figure 5: MOSFET Saturation Headroom (Vds - Vdsat) & gm/Id Dashboard
*Device-by-device saturation margin vs. spec threshold alongside inversion regime (gm/Id) and intrinsic gain (gm*ro).*

![Figure 5: MOSFET Saturation Headroom (Vds - Vdsat) & gm/Id Dashboard](figures/op_headroom.png)

## 6. Winning Device Sizing, Bound Audit & Next Engineering Actions

| Parameter | Initial | Winning Final | Change (%) | Bounds | Bound Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `w_in` | `10u` | **11.88u** | +18.7% | [400n, 100u] | INTERIOR |
| `l_in` | `180n` | **200n** | +11.1% | [60n, 2u] | INTERIOR |
| `w_load` | `8u` | **7.6u** | -5.0% | [400n, 100u] | INTERIOR |
| `l_load` | `250n` | **280n** | +12.0% | [60n, 2u] | INTERIOR |
| `w_tail` | `12u` | **11.4u** | -5.0% | [400n, 100u] | INTERIOR |
| `l_tail` | `250n` | **250n** | +0.0% | [60n, 2u] | INTERIOR |
| `v_bn` | `550m` | **455m** | -17.3% | [250m, 900m] | INTERIOR |

### Recommended Engineering Next Actions
- Tight nominal margin on `gain_db` (+0.4% headroom) — consider corner-aware re-centering before layout freeze.
- Tight nominal margin on `min_sat_margin_v` (+6.4% headroom) — consider corner-aware re-centering before layout freeze.
