# suite_11_subthreshold_2t_ref — Circuit Summary & Verification Report

Status: CONVERGED (ALL HARD SPECS PASSED) | Topology: subthreshold_2t_ref (tier3, D = 4) | Process: 65 nm CMOS GP | Generated: 2026-12-23 12:07 UTC

## 1. Executive Verification & Figure-of-Merit Scorecard

| Key Performance Indicator | Value |
| :--- | :--- |
| Nominal Spec Signoff | CONVERGED (ALL HARD SPECS PASSED) |
| Evaluations to Best Design | Iteration #7 / 7 total evaluations |
| SVS Convergence (Init -> Best) | 2.7972 -> 0.0000 |
| Worst-Case Saturation Margin (Vds - Vdsat) | 285.0 mV |
| Total Active Gate Area (W*L) | 16.64 um^2 |
| Multi-Corner PVT Verification | Not run |
| Holistic Design Health Score (DHS) | **99.3 / 100 (Grade A+)** — Headroom 100, Area 97, Power 100, Bounds 100 |
| Post-Signoff +/-5% Width Sensitivity Retention | 100% |

## 2. Modular Circuit Architecture & Per-Module Schematic Breakdown

Architecture: suite_11_subthreshold_2t_ref (subthreshold_2t_ref)
Modularity Gate: Recommended modular hierarchy (tier3, 2 devices, D=4): separating into functional stages improves schematic readability, per-stage debugging, and reuse.

### Figure 1: Modular Circuit Architecture & Signal Flow
*suite_11_subthreshold_2t_ref (subthreshold_2t_ref) decomposed into 1 functional block(s).*

![Figure 1: Modular Circuit Architecture & Signal Flow](figures/topology_diagram.png)

| Module Instance | Functional Block | Role | Devices | Interface (In -> Out) | Active Devices / Bias Current |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `I_CORE` | Core Stage (subthreshold_2t_ref) | `input_stage` | M_TOP, M_BOT | VIN / IREF -> VOUT / IOUT | 2 MOS (max Id = 0.47 nA) |

### 2.1 Module `I_CORE` — Core Stage (subthreshold_2t_ref)
- **Role & Function:** `input_stage` — Single-stage CMOS subthreshold_2t_ref core (2 active devices).
- **Port Interface:** Inputs: `VIN / IREF` | Outputs: `VOUT / IOUT` | Supplies: `VDD, VSS`
- **Devices:** M_TOP, M_BOT
- **Stage Operating Summary:** 2 active MOSFETs | Min Vds-Vdsat = 285.0 mV | Avg gm/Id = 29.4 1/V

### Figure 2: Module I_CORE Virtuoso Schematic — Core Stage (subthreshold_2t_ref) (c11_subthreshold_2t_ref)
*Live Cadence Virtuoso schematic of `c11_subthreshold_2t_ref` (M_TOP, M_BOT, 0 schCheck errors).*

![Figure 2: Module I_CORE Virtuoso Schematic — Core Stage (subthreshold_2t_ref) (c11_subthreshold_2t_ref)](figures/c11_subthreshold_2t_ref.png)

## 3. Target vs. Achieved Specifications & Multi-Corner Signoff

| Metric | Target | Achieved | Abs. Margin | Margin (%) | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `v_ref_v` | >= 200.0 mV | **0.3214 V** | 121.4 mV | +60.7% | PASS |
| `temp_tc_ppm` | <= 60 ppm/C | **41.85 ppm/C** | 18.15 ppm/C | +30.2% | PASS |
| `line_reg_mv_v` | <= 15 mV/V | **0.9553 mV/V** | 14.04 mV/V | +93.6% | PASS |
| `p_dc_w` | <= 5.0 uW | **0.57 nW** | 5.0 uW | +100.0% | PASS |
| `min_sat_margin_v` | >= 100.0 mV | **0.285 V** | 185.0 mV | +185.0% | PASS |

## 4. Cadence ADE L / ViVA Result Graphs & Simulated Waveforms

Direct electrical verification graphs exported from Cadence Virtuoso ADE L / ViVA XL and live Spectre PSF data (including multi-corner PVT overlays where simulated).

### Figure 3: Cadence Virtuoso ADE L / ViVA Result Graph
*Authentic waveform graph exported directly from Cadence Virtuoso ADE L / ViVA XL (vb_adel_viva_11_subthreshold_2t_ref.png).*

![Figure 3: Cadence Virtuoso ADE L / ViVA Result Graph](figures/vb_adel_viva_11_subthreshold_2t_ref.png)

### Figure 4: Spectre DC Sweep Characteristic
*Measured directly from winning iteration PSF ASCII DC sweep simulation data.*

![Figure 4: Spectre DC Sweep Characteristic](figures/dc_sweep.png)


## 5. Transistor Operating Points, Headroom & Manufacturability

Worst Pelgrom sigma_Vth: 1.09 mV | Worst Current Mismatch: 1.47% | Est. Input-Referred Thermal Noise: 50.5 nV/sqrt(Hz)

| Device | Module | Region | Id | gm | gm/Id | gm*ro | Vds - Vdsat | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `M_TOP` | `I_CORE` | cutoff | 0.47 nA | 0.0 uS | 29.8 1/V | 555.8 | 829.8 mV | SAT OK |
| `M_BOT` | `I_CORE` | subthreshold | 0.47 nA | 0.0 uS | 29.1 1/V | 109.4 | 285.0 mV | SAT OK |

### Figure 5: MOSFET Saturation Headroom (Vds - Vdsat) & gm/Id Dashboard
*Device-by-device saturation margin vs. spec threshold alongside inversion regime (gm/Id) and intrinsic gain (gm*ro).*

![Figure 5: MOSFET Saturation Headroom (Vds - Vdsat) & gm/Id Dashboard](figures/op_headroom.png)

## 6. Winning Device Sizing, Bound Audit & Next Engineering Actions

| Parameter | Initial | Winning Final | Change (%) | Bounds | Bound Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `w_top` | `2.4u` | **3.435u** | +43.1% | [800n, 30u] | INTERIOR |
| `l_top` | `3u` | **3u** | +0.0% | [500n, 10u] | INTERIOR |
| `w_bot` | `4.5u` | **2.11u** | -53.1% | [800n, 30u] | INTERIOR |
| `l_bot` | `3u` | **3u** | +0.0% | [500n, 10u] | INTERIOR |

### Recommended Engineering Next Actions
- All nominal hard specifications pass with comfortable margin — proceed to PVT corner sweep, Virtuoso layout/PEX, and Monte Carlo mismatch signoff.
