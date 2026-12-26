# suite_08_diff_pair — Circuit Summary & Verification Report

Status: CONVERGED (ALL HARD SPECS PASSED) | Topology: diff_pair_5t (tier1, D = 7) | Process: 65 nm CMOS GP | Generated: 2026-12-26 06:41 UTC

## 1. Executive Verification & Figure-of-Merit Scorecard

| Key Performance Indicator | Value |
| :--- | :--- |
| Nominal Spec Signoff | CONVERGED (ALL HARD SPECS PASSED) |
| Evaluations to Best Design | Iteration #8 / 8 total evaluations |
| SVS Convergence (Init -> Best) | 3.0789 -> 0.0000 |
| Worst-Case Saturation Margin (Vds - Vdsat) | 101.7 mV |
| Total Active Gate Area (W*L) | 11.23 um^2 |
| Multi-Corner PVT Verification | Not run |
| Holistic Design Health Score (DHS) | **95.3 / 100 (Grade A+)** — Headroom 100, Area 97, Power 100, Bounds 100 |
| Post-Signoff +/-5% Width Sensitivity Retention | 100% |
| Small-Signal FoM (FoM_S = UGBW*CL/IDD) | 1429.5 MHz*pF/mA (at CL=1 pF) |

## 2. Modular Circuit Architecture & Per-Module Schematic Breakdown

Architecture: suite_08_diff_pair (diff_pair_5t)
Modularity Gate: Single-stage primitive (tier1, 5 devices): a flat TopologySchematicBuilder sheet is sufficient.

### Figure 1: Modular Circuit Architecture & Signal Flow
*suite_08_diff_pair (diff_pair_5t) decomposed into 1 functional block(s).*

![Figure 1: Modular Circuit Architecture & Signal Flow](figures/topology_diagram.png)

| Module Instance | Functional Block | Role | Devices | Interface (In -> Out) | Active Devices / Bias Current |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `I_CORE` | Core Stage (diff_pair_5t) | `input_stage` | MN_INP, MN_INN, MP_LD1, MP_LD2, MN_TAIL | VIN / IREF -> VOUT / IOUT | 5 MOS (max Id = 121.5 uA) |

### 2.1 Module `I_CORE` — Core Stage (diff_pair_5t)
- **Role & Function:** `input_stage` — Single-stage CMOS diff_pair_5t core (5 active devices).
- **Port Interface:** Inputs: `VIN / IREF` | Outputs: `VOUT / IOUT` | Supplies: `VDD, VSS`
- **Devices:** MN_INP, MN_INN, MP_LD1, MP_LD2, MN_TAIL
- **Stage Operating Summary:** 5 active MOSFETs | Min Vds-Vdsat = 101.7 mV | Avg gm/Id = 14.1 1/V

### Figure 2: Module I_CORE Virtuoso Schematic — Core Stage (diff_pair_5t) (c08_diff_pair)
*Live Cadence Virtuoso schematic of `c08_diff_pair` (MN_INP, MN_INN, MP_LD1, MP_LD2, MN_TAIL, 0 schCheck errors).*

![Figure 2: Module I_CORE Virtuoso Schematic — Core Stage (diff_pair_5t) (c08_diff_pair)](figures/c08_diff_pair.png)

## 3. Target vs. Achieved Specifications & Multi-Corner Signoff

| Metric | Target | Achieved | Abs. Margin | Margin (%) | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `gain_db` | >= 28 dB | **28.6 dB** | 0.5956 dB | +2.1% | PASS |
| `ugbw_hz` | >= 40.00 MHz | **173.67 MHz** | 133.67 MHz | +334.2% | PASS |
| `phase_margin_deg` | >= 60 deg | **89.29 deg** | 29.29 deg | +48.8% | PASS |
| `p_dc_w` | <= 300.0 uW | **145.8 uW** | 154.2 uW | +51.4% | PASS |
| `v_swing_v` | >= 0.5 V | **0.977 V** | 0.477 V | +95.4% | PASS |
| `min_sat_margin_v` | >= 50.0 mV | **101.7 mV** | 51.7 mV | +103.3% | PASS |

## 4. Cadence ADE L / ViVA Result Graphs & Simulated Waveforms

Direct electrical verification graphs exported from Cadence Virtuoso ADE L / ViVA XL and live Spectre PSF data (including multi-corner PVT overlays where simulated).

### Figure 3: Cadence Virtuoso ADE L / ViVA Result Graph
*Authentic waveform graph exported directly from Cadence Virtuoso ADE L / ViVA XL (vb_adel_viva_08_diff_pair.png).*

![Figure 3: Cadence Virtuoso ADE L / ViVA Result Graph](figures/vb_adel_viva_08_diff_pair.png)

### Figure 4: Spectre AC Bode Magnitude & Phase Response
*Measured directly from live Spectre PSF ASCII AC simulation data with specification target lines.*

![Figure 4: Spectre AC Bode Magnitude & Phase Response](figures/bode_response.png)


## 5. Transistor Operating Points, Headroom & Manufacturability

Worst Pelgrom sigma_Vth: 2.33 mV | Worst Current Mismatch: 3.14% | Est. Input-Referred Thermal Noise: 9.48 nV/sqrt(Hz)

| Device | Module | Region | Id | gm | gm/Id | gm*ro | Vds - Vdsat | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `MN_INP` | `I_CORE` | subthreshold | 60.8 uA | 1151.9 uS | 19.0 1/V | 45.8 | 415.2 mV | SAT OK |
| `MN_INN` | `I_CORE` | subthreshold | 60.7 uA | 1151.8 uS | 19.0 1/V | 45.8 | 415.0 mV | SAT OK |
| `MP_LD1` | `I_CORE` | saturation | 60.7 uA | 572.7 uS | 9.4 1/V | 33.4 | 306.3 mV | SAT OK |
| `MP_LD2` | `I_CORE` | saturation | 60.7 uA | 572.7 uS | 9.4 1/V | 33.5 | 306.5 mV | SAT OK |
| `MN_TAIL` | `I_CORE` | saturation | 121.5 uA | 1660.6 uS | 13.7 1/V | 25.4 | 101.7 mV | SAT OK |

### Figure 5: MOSFET Saturation Headroom (Vds - Vdsat) & gm/Id Dashboard
*Device-by-device saturation margin vs. spec threshold alongside inversion regime (gm/Id) and intrinsic gain (gm*ro).*

![Figure 5: MOSFET Saturation Headroom (Vds - Vdsat) & gm/Id Dashboard](figures/op_headroom.png)

## 6. Winning Device Sizing, Bound Audit & Next Engineering Actions

| Parameter | Initial | Winning Final | Change (%) | Bounds | Bound Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `w_in` | `10u` | **11.25u** | +12.5% | [400n, 100u] | INTERIOR |
| `l_in` | `180n` | **200n** | +11.1% | [60n, 2u] | INTERIOR |
| `w_load` | `8u` | **7.2u** | -10.0% | [400n, 100u] | INTERIOR |
| `l_load` | `250n` | **280n** | +12.0% | [60n, 2u] | INTERIOR |
| `w_tail` | `12u` | **10.8u** | -10.0% | [400n, 100u] | INTERIOR |
| `l_tail` | `250n` | **250n** | +0.0% | [60n, 2u] | INTERIOR |
| `v_bn` | `550m` | **415m** | -24.5% | [250m, 900m] | INTERIOR |

### Recommended Engineering Next Actions
- Tight nominal margin on `gain_db` (+2.1% headroom) — consider corner-aware re-centering before layout freeze.
