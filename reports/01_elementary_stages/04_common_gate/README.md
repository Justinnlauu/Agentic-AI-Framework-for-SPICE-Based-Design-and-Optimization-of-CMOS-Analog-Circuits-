# suite_04_common_gate — Circuit Summary & Verification Report

Status: CONVERGED (ALL HARD SPECS PASSED) | Topology: common_gate (tier1, D = 6) | Process: 65 nm CMOS GP | Generated: 2026-12-26 06:40 UTC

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

---

# suite_04_common_gate — Iteration Log & Engineering Rationale

Total Optimization Iterations: 4 | Accepted Improvements: 2 (50%) | Post-Signoff Probes: 2 | Best Iteration: #4 (SVS = 0.0000)

## 1. Convergence & Parameter Evolution Overview

### Figure 1: Optimization SVS Convergence & Spec Compliance Margins
*Closed-loop trajectory across 4 evaluations and final hard specification margins.*

![Figure 1: Optimization SVS Convergence & Spec Compliance Margins](figures/svs_convergence.png)

### Figure 2: Design Parameter Evolution Across Iterations
*Normalized trajectory (% of parameter bounds) of the top varied sizing and bias variables across closed-loop optimization.*

![Figure 2: Design Parameter Evolution Across Iterations](figures/param_trajectory.png)

### Phase-by-Phase Strategy Efficiency

| Phase | Evals | Accepted (Best) | Best SVS Reached |
| :--- | :--- | :--- | :--- |
| `smoke` | 1 | 1 | 2.7813 |
| `physics` | 3 | 1 | 0.0000 |
| `signoff` | 2 | 1 | 0.0000 |

## 2. Complete Iteration-by-Iteration Change Table

| Iter | Phase | Targeted Metric | Parameter Changes | SVS | Delta SVS | Status | Engineering Rationale |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `smoke` | `fom_gbw_per_mw` | `l_cg=150n; l_ld=250n; v_bg=680m; v_bp=680m ...` | 2.7813 | baseline | **BEST** | Initial nominal baseline evaluation |
| 2 | `physics` | `min_sat_margin_v` | `v_bg: 680m -> 715m` | 3.7343 | +0.9530 | **rejected** | MN_CG violates saturation (MN_CG left saturation: in triode (region=1, Vds=0.0600, Vdsat=0.1185).): relieve excess stack current (lower v... |
| 3 | `physics` | `min_sat_margin_v` | `v_bp: 680m -> 715m` | 3.4855 | +0.7042 | **rejected** | MN_CG violates saturation (MN_CG left saturation: in triode (region=1, Vds=0.0600, Vdsat=0.1185).): relieve excess stack current (lower v... |
| 4 | `physics` | `min_sat_margin_v` | `v_bg: 680m -> 620m` | 0.0000 | -2.7813 | **BEST** | MN_CG violates saturation (MN_CG left saturation: in triode (region=1, Vds=0.0600, Vdsat=0.1185).): relieve excess stack current (lower v... |
| 5 | `signoff` | `nominal_signoff_retention` | `w_cg: 14u -> 14.7u; w_ld: 16u -> 16.8u` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_+5pct |
| 6 | `signoff` | `nominal_signoff_retention` | `w_cg: 14u -> 13.3u; w_ld: 16u -> 15.2u` | 0.0000 | +0.0000 | **BEST** | signoff_sensitivity_-5pct |

## 3. Accepted Milestone Engineering Walkthrough

### Iteration 1 (SVS = 2.7813, Hard Specs Passed: 2/4)
- **Targeted Metric:** `fom_gbw_per_mw`
- **Parameter Update:** `l_cg`: `init` -> `150n`, `l_ld`: `init` -> `250n`, `v_bg`: `init` -> `680m`, `v_bp`: `init` -> `680m`, `w_cg`: `init` -> `14u`, `w_ld`: `init` -> `16u`
- **Rationale:** Initial nominal baseline evaluation
- **Remaining Gaps:** `gain_db` (5.809 dB vs >= 15 dB), `min_sat_margin_v` (-58.4 mV vs >= 50.0 mV)

### Iteration 4 (SVS = 0.0000, Hard Specs Passed: 4/4)
- **Targeted Metric:** `min_sat_margin_v`
- **Parameter Update:** `v_bg`: `680m` -> `620m`
- **Rationale:** MN_CG violates saturation (MN_CG left saturation: in triode (region=1, Vds=0.0600, Vdsat=0.1185).): relieve excess stack current (lower v_bn) or widen headroom-limited device to restore Vds - Vdsat >= 50 mV. (v_bg: 680m -> 620m)
- **Remaining Gaps:** None — all hard specifications met!

## 4. Key Trade-Offs Observed in Rejected Probes

- **Iter 2 (`min_sat_margin_v`):** Moving `v_bg` (680m -> 715m) regressed SVS to 3.7343 — MN_CG violates saturation (MN_CG left saturation: in triode (region=1, Vds=0.0600, Vdsat=0.1185).): relieve excess stack current (lower v...
- **Iter 3 (`min_sat_margin_v`):** Moving `v_bp` (680m -> 715m) regressed SVS to 3.4855 — MN_CG violates saturation (MN_CG left saturation: in triode (region=1, Vds=0.0600, Vdsat=0.1185).): relieve excess stack current (lower v...
