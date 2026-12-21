# suite_11_subthreshold_2t_ref — Circuit Summary & Verification Report

Status: NEAR-PASS / PARTIAL (SVS = 5.4987) | Topology: subthreshold_2t_ref (tier3, D = 4) | Process: 65 nm CMOS GP | Generated: 2026-12-21 11:36 UTC

## 1. Executive Verification & Figure-of-Merit Scorecard

| Key Performance Indicator | Value |
| :--- | :--- |
| Nominal Spec Signoff | NEAR-PASS / PARTIAL (SVS = 5.4987) |
| Evaluations to Best Design | Iteration #17 / 18 total evaluations |
| SVS Convergence (Init -> Best) | 8.5202 -> 5.4987 |
| Worst-Case Saturation Margin (Vds - Vdsat) | 202.2 mV |
| Total Active Gate Area (W*L) | 82.10 um^2 |
| Multi-Corner PVT Verification | Not run |
| Post-Signoff +/-5% Width Sensitivity Retention | 0% |

## 2. Modular Circuit Architecture & Per-Module Schematic Breakdown

Architecture: suite_11_subthreshold_2t_ref (subthreshold_2t_ref)
Modularity Gate: Recommended modular hierarchy (tier3, 2 devices, D=4): separating into functional stages improves schematic readability, per-stage debugging, and reuse.

### Figure 1: Modular Circuit Architecture & Signal Flow
*suite_11_subthreshold_2t_ref (subthreshold_2t_ref) decomposed into 1 functional block(s).*

![Figure 1: Modular Circuit Architecture & Signal Flow](figures/topology_diagram.png)

| Module Instance | Functional Block | Role | Devices | Interface (In -> Out) | Active Devices / Bias Current |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `I_CORE` | Core Stage (subthreshold_2t_ref) | `input_stage` | M_TOP, M_BOT | VIN / IREF -> VOUT / IOUT | 2 MOS (max Id = 0.0 uA) |

### 2.1 Module `I_CORE` — Core Stage (subthreshold_2t_ref)
- **Role & Function:** `input_stage` — Single-stage CMOS subthreshold_2t_ref core (2 active devices).
- **Port Interface:** Inputs: `VIN / IREF` | Outputs: `VOUT / IOUT` | Supplies: `VDD, VSS`
- **Devices:** M_TOP, M_BOT
- **Stage Operating Summary:** 2 active MOSFETs | Min Vds-Vdsat = 202.2 mV | Avg gm/Id = 29.0 1/V

### Figure 2: Module I_CORE Virtuoso Schematic — Core Stage (subthreshold_2t_ref) (c11_subthreshold_2t_ref)
*Live Cadence Virtuoso schematic of `c11_subthreshold_2t_ref` (M_TOP, M_BOT, 0 schCheck errors).*

![Figure 2: Module I_CORE Virtuoso Schematic — Core Stage (subthreshold_2t_ref) (c11_subthreshold_2t_ref)](figures/c11_subthreshold_2t_ref.png)

## 3. Target vs. Achieved Specifications & Multi-Corner Signoff

| Metric | Target | Achieved | Abs. Margin | Margin (%) | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `v_ref_v` | >= 200.0 mV | **236.0 mV** | 36.0 mV | +18.0% | PASS |
| `temp_tc_ppm` | <= 60 ppm/C | **342.3 ppm/C** | -282.3 ppm/C | -470.4% | FAIL |
| `line_reg_mv_v` | <= 15 mV/V | **26.92 mV/V** | -11.92 mV/V | -79.4% | FAIL |
| `p_dc_w` | <= 5.0 uW | **0.0 uW** | 5.0 uW | +99.4% | PASS |
| `min_sat_margin_v` | >= 100.0 mV | **202.2 mV** | 102.2 mV | +102.2% | PASS |

## 4. Cadence ADE L / ViVA Result Graphs & Simulated Waveforms

Direct electrical verification graphs exported from Cadence Virtuoso ADE L / ViVA XL and live Spectre PSF data (including multi-corner PVT overlays where simulated).

### Figure 3: Cadence Virtuoso ADE L / ViVA Result Graph
*Authentic waveform graph exported directly from Cadence Virtuoso ADE L / ViVA XL (vb_adel_viva_11_subthreshold_2t_ref.png).*

![Figure 3: Cadence Virtuoso ADE L / ViVA Result Graph](figures/vb_adel_viva_11_subthreshold_2t_ref.png)

### Figure 4: Spectre DC Sweep Characteristic
*Measured directly from winning iteration PSF ASCII DC sweep simulation data.*

![Figure 4: Spectre DC Sweep Characteristic](figures/dc_sweep.png)


## 5. Transistor Operating Points, Headroom & Manufacturability

Worst Pelgrom sigma_Vth: N/A mV | Worst Current Mismatch: N/A% | Est. Input-Referred Thermal Noise: N/A nV/sqrt(Hz)

| Device | Module | Region | Id | gm | gm/Id | gm*ro | Vds - Vdsat | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `M_TOP` | `I_CORE` | subthreshold | 0.0 uA | 0.6 uS | 30.2 1/V | 51.3 | 935.5 mV | SAT OK |
| `M_BOT` | `I_CORE` | subthreshold | 0.0 uA | 0.7 uS | 27.9 1/V | 388.2 | 202.2 mV | SAT OK |

### Figure 5: MOSFET Saturation Headroom (Vds - Vdsat) & gm/Id Dashboard
*Device-by-device saturation margin vs. spec threshold alongside inversion regime (gm/Id) and intrinsic gain (gm*ro).*

![Figure 5: MOSFET Saturation Headroom (Vds - Vdsat) & gm/Id Dashboard](figures/op_headroom.png)

## 6. Winning Device Sizing, Bound Audit & Next Engineering Actions

| Parameter | Initial | Winning Final | Change (%) | Bounds | Bound Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `w_top` | `2u` | **2.11u** | +5.5% | [400n, 40u] | INTERIOR |
| `l_top` | `4u` | **10u** | +150.0% | [500n, 10u] | NEAR UPPER |
| `w_bot` | `20u` | **20u** | +0.0% | [400n, 80u] | INTERIOR |
| `l_bot` | `1u` | **3.05u** | +205.0% | [500n, 10u] | INTERIOR |

### Recommended Engineering Next Actions
- Close nominal hard-spec gap on `temp_tc_ppm` (achieved 342.3 ppm/C vs. target <= 60 ppm/C).
- Close nominal hard-spec gap on `line_reg_mv_v` (achieved 26.92 mV/V vs. target <= 15 mV/V).
- Parameter `l_top` is near its upper bound (10u vs max 10u); expanding this bound may unlock extra margin.
