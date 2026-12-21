# suite_04_common_gate — Circuit Summary & Verification Report

Status: CONVERGED (ALL HARD SPECS PASSED) | Topology: common_gate (tier1, D = 6) | Process: 65 nm CMOS GP | Generated: 2026-12-21 08:11 UTC

## 1. Executive Verification & Figure-of-Merit Scorecard

| Key Performance Indicator | Value |
| :--- | :--- |
| Nominal Spec Signoff | CONVERGED (ALL HARD SPECS PASSED) |
| Evaluations to Best Design | Iteration #6 / 4 total evaluations |
| SVS Convergence (Init -> Best) | 2.7813 -> 0.0000 |
| Worst-Case Saturation Margin (Vds - Vdsat) | 191.6 mV |
| Total Active Gate Area (W*L) | 5.79 um^2 |
| Multi-Corner PVT Verification | Not run |
| Post-Signoff +/-5% Width Sensitivity Retention | 100% |
| Small-Signal FoM (FoM_S = UGBW*CL/IDD) | 7036.0 MHz*pF/mA (at CL=1 pF) |

## 2. Modular Circuit Architecture & Per-Module Schematic Breakdown

Architecture: suite_04_common_gate (common_gate)
Modularity Gate: Single-stage primitive (tier1, 2 devices): a flat TopologySchematicBuilder sheet is sufficient.

### Figure 1: Modular Circuit Architecture & Signal Flow
*suite_04_common_gate (common_gate) decomposed into 1 functional block(s).*

![Figure 1: Modular Circuit Architecture & Signal Flow](figures/topology_diagram.png)

| Module Instance | Functional Block | Role | Devices | Interface (In -> Out) | Active Devices / Bias Current |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `I_CORE` | Core Stage (common_gate) | `input_stage` | MN_CG, MP_LOAD | VIN / IREF -> VOUT / IOUT | 2 MOS (max Id = 174.3 uA) |

### 2.1 Module `I_CORE` — Core Stage (common_gate)
- **Role & Function:** `input_stage` — Single-stage CMOS common_gate core (2 active devices).
- **Port Interface:** Inputs: `VIN / IREF` | Outputs: `VOUT / IOUT` | Supplies: `VDD, VSS`
- **Devices:** MN_CG, MP_LOAD
- **Stage Operating Summary:** 2 active MOSFETs | Min Vds-Vdsat = 191.6 mV | Avg gm/Id = 12.1 1/V

### Figure 2: Module I_CORE Virtuoso Schematic — Core Stage (common_gate) (c04_common_gate)
*Live Cadence Virtuoso schematic of `c04_common_gate` (MN_CG, MP_LOAD, 0 schCheck errors).*

![Figure 2: Module I_CORE Virtuoso Schematic — Core Stage (common_gate) (c04_common_gate)](figures/c04_common_gate.png)

## 3. Target vs. Achieved Specifications & Multi-Corner Signoff

| Metric | Target | Achieved | Abs. Margin | Margin (%) | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `gain_db` | >= 15 dB | **26.88 dB** | 11.88 dB | +79.2% | PASS |
| `ugbw_hz` | >= 150.00 MHz | **1.23 GHz** | 1.08 GHz | +717.8% | PASS |
| `p_dc_w` | <= 350.0 uW | **209.2 uW** | 140.8 uW | +40.2% | PASS |
| `min_sat_margin_v` | >= 50.0 mV | **191.6 mV** | 141.6 mV | +283.2% | PASS |

## 4. Cadence ADE L / ViVA Result Graphs & Simulated Waveforms

Direct electrical verification graphs exported from Cadence Virtuoso ADE L / ViVA XL and live Spectre PSF data (including multi-corner PVT overlays where simulated).

### Figure 3: Cadence Virtuoso ADE L / ViVA Result Graph
*Authentic waveform graph exported directly from Cadence Virtuoso ADE L / ViVA XL (vb_adel_viva_04_common_gate.png).*

![Figure 3: Cadence Virtuoso ADE L / ViVA Result Graph](figures/vb_adel_viva_04_common_gate.png)

### Figure 4: Spectre AC Bode Magnitude & Phase Response
*Measured directly from live Spectre PSF ASCII AC simulation data with specification target lines.*

![Figure 4: Spectre AC Bode Magnitude & Phase Response](figures/bode_response.png)


## 5. Transistor Operating Points, Headroom & Manufacturability

Worst Pelgrom sigma_Vth: N/A mV | Worst Current Mismatch: N/A% | Est. Input-Referred Thermal Noise: N/A nV/sqrt(Hz)

| Device | Module | Region | Id | gm | gm/Id | gm*ro | Vds - Vdsat | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `MN_CG` | `I_CORE` | saturation | 174.3 uA | 2765.6 uS | 15.9 1/V | 43.1 | 516.7 mV | SAT OK |
| `MP_LOAD` | `I_CORE` | saturation | 174.3 uA | 1462.1 uS | 8.4 1/V | 23.6 | 191.6 mV | SAT OK |

### Figure 5: MOSFET Saturation Headroom (Vds - Vdsat) & gm/Id Dashboard
*Device-by-device saturation margin vs. spec threshold alongside inversion regime (gm/Id) and intrinsic gain (gm*ro).*

![Figure 5: MOSFET Saturation Headroom (Vds - Vdsat) & gm/Id Dashboard](figures/op_headroom.png)

## 6. Winning Device Sizing, Bound Audit & Next Engineering Actions

| Parameter | Initial | Winning Final | Change (%) | Bounds | Bound Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `w_cg` | `14u` | **13.3u** | -5.0% | [1u, 60u] | INTERIOR |
| `l_cg` | `150n` | **150n** | +0.0% | [65n, 1u] | INTERIOR |
| `w_ld` | `16u` | **15.2u** | -5.0% | [1u, 60u] | INTERIOR |
| `l_ld` | `250n` | **250n** | +0.0% | [100n, 1.5u] | INTERIOR |
| `v_bg` | `680m` | **620m** | -8.8% | [450m, 900m] | INTERIOR |
| `v_bp` | `680m` | **680m** | +0.0% | [450m, 900m] | INTERIOR |

### Recommended Engineering Next Actions
- All nominal hard specifications pass with comfortable margin — proceed to PVT corner sweep, Virtuoso layout/PEX, and Monte Carlo mismatch signoff.
