# suite_04_common_gate — Circuit Summary & Verification Report

Status: CONVERGED (ALL HARD SPECS PASSED) | Topology: common_gate (tier1, D = 6) | Process: 65 nm CMOS GP | Generated: 2026-12-23 12:04 UTC

## 1. Executive Verification & Figure-of-Merit Scorecard

| Key Performance Indicator | Value |
| :--- | :--- |
| Nominal Spec Signoff | CONVERGED (ALL HARD SPECS PASSED) |
| Evaluations to Best Design | Iteration #4 / 4 total evaluations |
| SVS Convergence (Init -> Best) | 2.7813 -> 0.0000 |
| Worst-Case Saturation Margin (Vds - Vdsat) | 174.9 mV |
| Total Active Gate Area (W*L) | 6.10 um^2 |
| Multi-Corner PVT Verification | Not run |
| Holistic Design Health Score (DHS) | **99.2 / 100 (Grade A+)** — Headroom 100, Area 97, Power 100, Bounds 100 |
| Post-Signoff +/-5% Width Sensitivity Retention | 100% |
| Small-Signal FoM (FoM_S = UGBW*CL/IDD) | 6961.5 MHz*pF/mA (at CL=1 pF) |

## 2. Modular Circuit Architecture & Per-Module Schematic Breakdown

Architecture: suite_04_common_gate (common_gate)
Modularity Gate: Single-stage primitive (tier1, 2 devices): a flat TopologySchematicBuilder sheet is sufficient.

### Figure 1: Modular Circuit Architecture & Signal Flow
*suite_04_common_gate (common_gate) decomposed into 1 functional block(s).*

![Figure 1: Modular Circuit Architecture & Signal Flow](figures/topology_diagram.png)

| Module Instance | Functional Block | Role | Devices | Interface (In -> Out) | Active Devices / Bias Current |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `I_CORE` | Core Stage (common_gate) | `input_stage` | MN_CG, MP_LOAD | VIN / IREF -> VOUT / IOUT | 2 MOS (max Id = 182.1 uA) |

### 2.1 Module `I_CORE` — Core Stage (common_gate)
- **Role & Function:** `input_stage` — Single-stage CMOS common_gate core (2 active devices).
- **Port Interface:** Inputs: `VIN / IREF` | Outputs: `VOUT / IOUT` | Supplies: `VDD, VSS`
- **Devices:** MN_CG, MP_LOAD
- **Stage Operating Summary:** 2 active MOSFETs | Min Vds-Vdsat = 174.9 mV | Avg gm/Id = 12.2 1/V

### Figure 2: Module I_CORE Virtuoso Schematic — Core Stage (common_gate) (c04_common_gate)
*Live Cadence Virtuoso schematic of `c04_common_gate` (MN_CG, MP_LOAD, 0 schCheck errors).*

![Figure 2: Module I_CORE Virtuoso Schematic — Core Stage (common_gate) (c04_common_gate)](figures/c04_common_gate.png)

## 3. Target vs. Achieved Specifications & Multi-Corner Signoff

| Metric | Target | Achieved | Abs. Margin | Margin (%) | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `gain_db` | >= 15 dB | **26.71 dB** | 11.71 dB | +78.1% | PASS |
| `ugbw_hz` | >= 150.00 MHz | **1.27 GHz** | 1.12 GHz | +745.1% | PASS |
| `p_dc_w` | <= 350.0 uW | **218.5 uW** | 131.5 uW | +37.6% | PASS |
| `min_sat_margin_v` | >= 50.0 mV | **174.9 mV** | 124.9 mV | +249.8% | PASS |

## 4. Cadence ADE L / ViVA Result Graphs & Simulated Waveforms

Direct electrical verification graphs exported from Cadence Virtuoso ADE L / ViVA XL and live Spectre PSF data (including multi-corner PVT overlays where simulated).

### Figure 3: Cadence Virtuoso ADE L / ViVA Result Graph
*Authentic waveform graph exported directly from Cadence Virtuoso ADE L / ViVA XL (vb_adel_viva_04_common_gate.png).*

![Figure 3: Cadence Virtuoso ADE L / ViVA Result Graph](figures/vb_adel_viva_04_common_gate.png)

### Figure 4: Spectre AC Bode Magnitude & Phase Response
*Measured directly from live Spectre PSF ASCII AC simulation data with specification target lines.*

![Figure 4: Spectre AC Bode Magnitude & Phase Response](figures/bode_response.png)


## 5. Transistor Operating Points, Headroom & Manufacturability

Worst Pelgrom sigma_Vth: 2.42 mV | Worst Current Mismatch: 3.25% | Est. Input-Referred Thermal Noise: 3.74 nV/sqrt(Hz)

| Device | Module | Region | Id | gm | gm/Id | gm*ro | Vds - Vdsat | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `MN_CG` | `I_CORE` | saturation | 182.1 uA | 2898.9 uS | 15.9 1/V | 43.8 | 533.1 mV | SAT OK |
| `MP_LOAD` | `I_CORE` | saturation | 182.1 uA | 1527.6 uS | 8.4 1/V | 22.7 | 174.9 mV | SAT OK |

### Figure 5: MOSFET Saturation Headroom (Vds - Vdsat) & gm/Id Dashboard
*Device-by-device saturation margin vs. spec threshold alongside inversion regime (gm/Id) and intrinsic gain (gm*ro).*

![Figure 5: MOSFET Saturation Headroom (Vds - Vdsat) & gm/Id Dashboard](figures/op_headroom.png)

## 6. Winning Device Sizing, Bound Audit & Next Engineering Actions

| Parameter | Initial | Winning Final | Change (%) | Bounds | Bound Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `w_cg` | `14u` | **14u** | +0.0% | [1u, 60u] | INTERIOR |
| `l_cg` | `150n` | **150n** | +0.0% | [65n, 1u] | INTERIOR |
| `w_ld` | `16u` | **16u** | +0.0% | [1u, 60u] | INTERIOR |
| `l_ld` | `250n` | **250n** | +0.0% | [100n, 1.5u] | INTERIOR |
| `v_bg` | `680m` | **620m** | -8.8% | [450m, 900m] | INTERIOR |
| `v_bp` | `680m` | **680m** | +0.0% | [450m, 900m] | INTERIOR |

### Recommended Engineering Next Actions
- All nominal hard specifications pass with comfortable margin — proceed to PVT corner sweep, Virtuoso layout/PEX, and Monte Carlo mismatch signoff.
