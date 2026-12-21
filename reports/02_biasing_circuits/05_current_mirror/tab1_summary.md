# suite_05_current_mirror — Circuit Summary & Verification Report

Status: CONVERGED (ALL HARD SPECS PASSED) | Topology: current_mirror_2t (tier1, D = 4) | Process: 65 nm CMOS GP | Generated: 2026-12-21 08:11 UTC

## 1. Executive Verification & Figure-of-Merit Scorecard

| Key Performance Indicator | Value |
| :--- | :--- |
| Nominal Spec Signoff | CONVERGED (ALL HARD SPECS PASSED) |
| Evaluations to Best Design | Iteration #11 / 10 total evaluations |
| SVS Convergence (Init -> Best) | 3.3225 -> 0.0000 |
| Worst-Case Saturation Margin (Vds - Vdsat) | 324.4 mV |
| Total Active Gate Area (W*L) | 15.10 um^2 |
| Multi-Corner PVT Verification | Not run |
| Post-Signoff +/-5% Width Sensitivity Retention | 100% |
| Output Impedance / Power | 1265.4 kOhm/mW |

## 2. Modular Circuit Architecture & Per-Module Schematic Breakdown

Architecture: suite_05_current_mirror (current_mirror_2t)
Modularity Gate: Single-stage primitive (tier1, 2 devices): a flat TopologySchematicBuilder sheet is sufficient.

### Figure 1: Modular Circuit Architecture & Signal Flow
*suite_05_current_mirror (current_mirror_2t) decomposed into 1 functional block(s).*

![Figure 1: Modular Circuit Architecture & Signal Flow](figures/topology_diagram.png)

| Module Instance | Functional Block | Role | Devices | Interface (In -> Out) | Active Devices / Bias Current |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `I_CORE` | Core Stage (current_mirror_2t) | `input_stage` | M_REF, M_OUT | VIN / IREF -> VOUT / IOUT | 2 MOS (max Id = 50.7 uA) |

### 2.1 Module `I_CORE` — Core Stage (current_mirror_2t)
- **Role & Function:** `input_stage` — Single-stage CMOS current_mirror_2t core (2 active devices).
- **Port Interface:** Inputs: `VIN / IREF` | Outputs: `VOUT / IOUT` | Supplies: `VDD, VSS`
- **Devices:** M_REF, M_OUT
- **Stage Operating Summary:** 2 active MOSFETs | Min Vds-Vdsat = 324.4 mV | Avg gm/Id = 8.8 1/V

### Figure 2: Module I_CORE Virtuoso Schematic — Core Stage (current_mirror_2t) (c05_current_mirror)
*Live Cadence Virtuoso schematic of `c05_current_mirror` (M_REF, M_OUT, 0 schCheck errors).*

![Figure 2: Module I_CORE Virtuoso Schematic — Core Stage (current_mirror_2t) (c05_current_mirror)](figures/c05_current_mirror.png)

## 3. Target vs. Achieved Specifications & Multi-Corner Signoff

| Metric | Target | Achieved | Abs. Margin | Margin (%) | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `ratio_error_pct` | <= 2 % | **1.248 %** | 0.752 % | +37.6% | PASS |
| `r_out_dc_ohm` | >= 100.0 kOhm | **152.8 kOhm** | 52.8 kOhm | +52.8% | PASS |
| `v_out_min_v` | <= 0.3 V | **0.2978 V** | 2.2 mV | +0.7% | PASS |
| `p_dc_w` | <= 150.0 uW | **120.7 uW** | 29.3 uW | +19.5% | PASS |
| `min_sat_margin_v` | >= 50.0 mV | **0.3244 V** | 0.2744 V | +548.7% | PASS |

## 4. Cadence ADE L / ViVA Result Graphs & Simulated Waveforms

Direct electrical verification graphs exported from Cadence Virtuoso ADE L / ViVA XL and live Spectre PSF data (including multi-corner PVT overlays where simulated).

### Figure 3: Cadence Virtuoso ADE L / ViVA Result Graph
*Authentic waveform graph exported directly from Cadence Virtuoso ADE L / ViVA XL (vb_adel_viva_05_current_mirror.png).*

![Figure 3: Cadence Virtuoso ADE L / ViVA Result Graph](figures/vb_adel_viva_05_current_mirror.png)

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
| `M_REF` | `I_CORE` | saturation | 50.0 uA | 441.5 uS | 8.8 1/V | 58.9 | 324.4 mV | SAT OK |
| `M_OUT` | `I_CORE` | saturation | 50.7 uA | 447.3 uS | 8.8 1/V | 68.1 | 422.0 mV | SAT OK |

### Figure 6: MOSFET Saturation Headroom (Vds - Vdsat) & gm/Id Dashboard
*Device-by-device saturation margin vs. spec threshold alongside inversion regime (gm/Id) and intrinsic gain (gm*ro).*

![Figure 6: MOSFET Saturation Headroom (Vds - Vdsat) & gm/Id Dashboard](figures/op_headroom.png)

## 6. Winning Device Sizing, Bound Audit & Next Engineering Actions

| Parameter | Initial | Winning Final | Change (%) | Bounds | Bound Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `w_unit` | `2u` | **3.255u** | +62.8% | [200n, 40u] | INTERIOR |
| `l_mir` | `200n` | **1.16u** | +480.0% | [60n, 4u] | INTERIOR |
| `nf_ref` | `2` | **2** | +0.0% | [1, 32] | NEAR LOWER |
| `nf_out` | `2` | **2** | +0.0% | [1, 64] | NEAR LOWER |

### Recommended Engineering Next Actions
- Tight nominal margin on `v_out_min_v` (+0.7% headroom) — consider corner-aware re-centering before layout freeze.
- Parameter `nf_ref` is near its lower bound (2 vs min 1); verify minimum PDK L/W DRC & matching rules.
- Parameter `nf_out` is near its lower bound (2 vs min 1); verify minimum PDK L/W DRC & matching rules.
