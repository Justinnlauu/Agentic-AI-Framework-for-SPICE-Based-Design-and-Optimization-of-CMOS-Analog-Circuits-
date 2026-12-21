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
