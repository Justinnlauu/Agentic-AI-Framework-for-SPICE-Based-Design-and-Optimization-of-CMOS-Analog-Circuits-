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

---

# suite_11_subthreshold_2t_ref — Iteration Log & Engineering Rationale

Total Optimization Iterations: 7 | Accepted Improvements: 5 (71%) | Post-Signoff Probes: 2 | Best Iteration: #7 (SVS = 0.0000)

## 1. Convergence & Parameter Evolution Overview

### Figure 1: Optimization SVS Convergence & Spec Compliance Margins
*Closed-loop trajectory across 7 evaluations and final hard specification margins.*

![Figure 1: Optimization SVS Convergence & Spec Compliance Margins](figures/svs_convergence.png)

### Figure 2: Design Parameter Evolution Across Iterations
*Normalized trajectory (% of parameter bounds) of the top varied sizing and bias variables across closed-loop optimization.*

![Figure 2: Design Parameter Evolution Across Iterations](figures/param_trajectory.png)

### Phase-by-Phase Strategy Efficiency

| Phase | Evals | Accepted (Best) | Best SVS Reached |
| :--- | :--- | :--- | :--- |
| `smoke` | 1 | 1 | 2.7972 |
| `physics` | 6 | 4 | 0.0000 |
| `signoff` | 2 | 1 | 0.0000 |

## 2. Complete Iteration-by-Iteration Change Table

| Iter | Phase | Targeted Metric | Parameter Changes | SVS | Delta SVS | Status | Engineering Rationale |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `smoke` | `fom_tc_ppm` | `l_bot=3u; l_top=3u; w_bot=4.5u; w_top=2.4u` | 2.7972 | baseline | **BEST** | Initial nominal baseline evaluation |
| 2 | `physics` | `temp_tc_ppm` | `w_bot: 4.5u -> 3.735u; w_top: 2.4u -> 2.89u` | 1.4193 | -1.3779 | **BEST** | CMOS reference skill: area-neutral symmetric Zero-TC ratio shift (octave-up, K*1.45x) |
| 3 | `physics` | `temp_tc_ppm` | `w_bot: 3.735u -> 3.1u; w_top: 2.89u -> 3.48u` | 0.0318 | -1.3875 | **BEST** | CMOS reference skill: area-neutral symmetric Zero-TC ratio shift (octave-up, K*1.45x) |
| 4 | `physics` | `temp_tc_ppm` | `w_bot: 3.1u -> 2.575u; w_top: 3.48u -> 4.19u` | 0.0000 | -0.0318 | **BEST** | CMOS reference skill: area-neutral symmetric Zero-TC ratio shift (octave-up, K*1.45x) |
| 5 | `physics` | `fom_tc_ppm` | `w_top: 4.19u -> 3.435u` | 0.0000 | +0.0000 | **BEST** | FoM/Area Pareto polish on w_top (4.19u -> 3.435u) |
| 6 | `physics` | `fom_tc_ppm` | `w_top: 3.435u -> 2.815u` | 0.0000 | +0.0000 | **rejected** | FoM/Area Pareto polish on w_top (3.435u -> 2.815u) |
| 7 | `physics` | `fom_tc_ppm` | `w_bot: 2.575u -> 2.11u` | 0.0000 | +0.0000 | **rejected** | FoM/Area Pareto polish on w_bot (2.575u -> 2.11u) |
| 8 | `signoff` | `nominal_signoff_retention` | `w_bot: 2.575u -> 2.705u; w_top: 3.435u -> 3.605u` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_+5pct |
| 9 | `signoff` | `nominal_signoff_retention` | `w_bot: 2.575u -> 2.445u; w_top: 3.435u -> 3.265u` | 0.0000 | +0.0000 | **BEST** | signoff_sensitivity_-5pct |

## 3. Accepted Milestone Engineering Walkthrough

### Iteration 1 (SVS = 2.7972, Hard Specs Passed: 4/5)
- **Targeted Metric:** `fom_tc_ppm`
- **Parameter Update:** `l_bot`: `init` -> `3u`, `l_top`: `init` -> `3u`, `w_bot`: `init` -> `4.5u`, `w_top`: `init` -> `2.4u`
- **Rationale:** Initial nominal baseline evaluation
- **Remaining Gaps:** `temp_tc_ppm` (227.8 ppm/C vs <= 60 ppm/C)

### Iteration 2 (SVS = 1.4193, Hard Specs Passed: 4/5)
- **Targeted Metric:** `temp_tc_ppm`
- **Parameter Update:** `w_bot`: `4.5u` -> `3.735u`, `w_top`: `2.4u` -> `2.89u`
- **Rationale:** CMOS reference skill: area-neutral symmetric Zero-TC ratio shift (octave-up, K*1.45x)
- **Remaining Gaps:** `temp_tc_ppm` (145.2 ppm/C vs <= 60 ppm/C)

### Iteration 3 (SVS = 0.0318, Hard Specs Passed: 4/5)
- **Targeted Metric:** `temp_tc_ppm`
- **Parameter Update:** `w_bot`: `3.735u` -> `3.1u`, `w_top`: `2.89u` -> `3.48u`
- **Rationale:** CMOS reference skill: area-neutral symmetric Zero-TC ratio shift (octave-up, K*1.45x)
- **Remaining Gaps:** `temp_tc_ppm` (61.91 ppm/C vs <= 60 ppm/C)

### Iteration 4 (SVS = 0.0000, Hard Specs Passed: 5/5)
- **Targeted Metric:** `temp_tc_ppm`
- **Parameter Update:** `w_bot`: `3.1u` -> `2.575u`, `w_top`: `3.48u` -> `4.19u`
- **Rationale:** CMOS reference skill: area-neutral symmetric Zero-TC ratio shift (octave-up, K*1.45x)
- **Remaining Gaps:** None — all hard specifications met!

### Iteration 5 (SVS = 0.0000, Hard Specs Passed: 5/5)
- **Targeted Metric:** `fom_tc_ppm`
- **Parameter Update:** `w_top`: `4.19u` -> `3.435u`
- **Rationale:** FoM/Area Pareto polish on w_top (4.19u -> 3.435u)
- **Remaining Gaps:** None — all hard specifications met!

## 4. Key Trade-Offs Observed in Rejected Probes

- **Iter 6 (`fom_tc_ppm`):** Moving `w_top` (3.435u -> 2.815u) regressed SVS to 0.0000 — FoM/Area Pareto polish on w_top (3.435u -> 2.815u)
- **Iter 7 (`fom_tc_ppm`):** Moving `w_bot` (2.575u -> 2.11u) regressed SVS to 0.0000 — FoM/Area Pareto polish on w_bot (2.575u -> 2.11u)
