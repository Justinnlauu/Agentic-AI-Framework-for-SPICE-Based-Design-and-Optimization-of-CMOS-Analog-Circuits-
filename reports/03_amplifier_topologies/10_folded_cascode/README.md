# suite_10_folded_cascode — Circuit Summary & Verification Report

Status: CONVERGED (ALL HARD SPECS PASSED) | Topology: folded_cascode_ota (tier2, D = 12) | Process: 65 nm CMOS GP | Generated: 2026-12-23 12:07 UTC

## 1. Executive Verification & Figure-of-Merit Scorecard

| Key Performance Indicator | Value |
| :--- | :--- |
| Nominal Spec Signoff | CONVERGED (ALL HARD SPECS PASSED) |
| Evaluations to Best Design | Iteration #1 / 6 total evaluations |
| SVS Convergence (Init -> Best) | 0.0000 -> 0.0000 |
| Worst-Case Saturation Margin (Vds - Vdsat) | 66.7 mV |
| Total Active Gate Area (W*L) | 77.52 um^2 |
| Multi-Corner PVT Verification | Not run |
| Holistic Design Health Score (DHS) | **90.5 / 100 (Grade A)** — Headroom 83, Area 95, Power 100, Bounds 100 |
| Post-Signoff +/-5% Width Sensitivity Retention | 100% |
| Small-Signal FoM (FoM_S = UGBW*CL/IDD) | 368.4 MHz*pF/mA (at CL=1 pF) |

## 2. Modular Circuit Architecture & Per-Module Schematic Breakdown

Architecture: Folded-Cascode OTA (3-Module Hierarchical Architecture)
Modularity Gate: Recommended modular hierarchy (tier2, 11 devices, D=12): separating into functional stages improves schematic readability, per-stage debugging, and reuse.

### Figure 1: Modular Circuit Architecture & Signal Flow
*Folded-Cascode OTA (3-Module Hierarchical Architecture) decomposed into 3 functional block(s).*

![Figure 1: Modular Circuit Architecture & Signal Flow](figures/topology_diagram.png)

### Figure 2: Virtuoso Top-Level Hierarchical Schematic (c10_folded_top)
*Live Cadence Virtuoso top-level schematic instantiating all 3 modular sub-blocks left-to-right (0 schCheck errors).*

![Figure 2: Virtuoso Top-Level Hierarchical Schematic (c10_folded_top)](figures/c10_folded_top.png)

| Module Instance | Functional Block | Role | Devices | Interface (In -> Out) | Active Devices / Bias Current |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `I_DIFF_IN` | NMOS Differential Input & Tail | `input_stage` | MN_INP, MN_INN, MN_TAIL | VINP, VINN, VBN -> N_F1, N_F2 | 3 MOS (max Id = 151.9 uA) |
| `I_FOLD_CAS` | PMOS Folding & Cascode Current Mirrors | `cascode_stage` | MP_FOLD1, MP_FOLD2, MP_CAS1, MP_CAS2 | N_F1, N_F2, VBPFOLD, VBPCAS -> N_MIR, VOUT | 4 MOS (max Id = 124.8 uA) |
| `I_NMOS_LOAD` | Cascode NMOS Active Load Mirror | `bias_mirror` | MN_CS1, MN_CS2, MN_MIR1, MN_MIR2 | N_MIR, VBNCAS -> VOUT | 4 MOS (max Id = 48.8 uA) |

Key Inter-Stage Signal & Feedback Buses:
- `I_DIFF_IN` -> `I_FOLD_CAS` via `N_F1 / N_F2`
- `I_FOLD_CAS` -> `I_NMOS_LOAD` via `N_MIR / VOUT`

### 2.1 Module `I_DIFF_IN` — NMOS Differential Input & Tail
- **Role & Function:** `input_stage` — High-gm input transconductor injecting differential current into folding nodes.
- **Port Interface:** Inputs: `VINP, VINN, VBN` | Outputs: `N_F1, N_F2` | Supplies: `VDD, VSS`
- **Devices:** MN_INP, MN_INN, MN_TAIL
- **Stage Operating Summary:** 3 active MOSFETs | Min Vds-Vdsat = 66.7 mV | Avg gm/Id = 14.8 1/V

### Figure 3: Module I_DIFF_IN Virtuoso Schematic — NMOS Differential Input & Tail (c10_folded_diff_in)
*Live Cadence Virtuoso schematic of `c10_folded_diff_in` (MN_INP, MN_INN, MN_TAIL, 0 schCheck errors).*

![Figure 3: Module I_DIFF_IN Virtuoso Schematic — NMOS Differential Input & Tail (c10_folded_diff_in)](figures/c10_folded_diff_in.png)

### 2.2 Module `I_FOLD_CAS` — PMOS Folding & Cascode Current Mirrors
- **Role & Function:** `cascode_stage` — PMOS bias folding sources and high-ro cascode transistors.
- **Port Interface:** Inputs: `N_F1, N_F2, VBPFOLD, VBPCAS` | Outputs: `N_MIR, VOUT` | Supplies: `VDD, VSS`
- **Devices:** MP_FOLD1, MP_FOLD2, MP_CAS1, MP_CAS2
- **Stage Operating Summary:** 4 active MOSFETs | Min Vds-Vdsat = 121.0 mV | Avg gm/Id = 9.6 1/V

### Figure 4: Module I_FOLD_CAS Virtuoso Schematic — PMOS Folding & Cascode Current Mirrors (c10_folded_fold_cas)
*Live Cadence Virtuoso schematic of `c10_folded_fold_cas` (MP_FOLD1, MP_FOLD2, MP_CAS1, MP_CAS2, 0 schCheck errors).*

![Figure 4: Module I_FOLD_CAS Virtuoso Schematic — PMOS Folding & Cascode Current Mirrors (c10_folded_fold_cas)](figures/c10_folded_fold_cas.png)

### 2.3 Module `I_NMOS_LOAD` — Cascode NMOS Active Load Mirror
- **Role & Function:** `bias_mirror` — Cascode NMOS current mirror converting differential folded current to single-ended output.
- **Port Interface:** Inputs: `N_MIR, VBNCAS` | Outputs: `VOUT` | Supplies: `VDD, VSS`
- **Devices:** MN_CS1, MN_CS2, MN_MIR1, MN_MIR2
- **Stage Operating Summary:** 4 active MOSFETs | Min Vds-Vdsat = 72.9 mV | Avg gm/Id = 14.9 1/V

### Figure 5: Module I_NMOS_LOAD Virtuoso Schematic — Cascode NMOS Active Load Mirror (c10_folded_nmos_load)
*Live Cadence Virtuoso schematic of `c10_folded_nmos_load` (MN_CS1, MN_CS2, MN_MIR1, MN_MIR2, 0 schCheck errors).*

![Figure 5: Module I_NMOS_LOAD Virtuoso Schematic — Cascode NMOS Active Load Mirror (c10_folded_nmos_load)](figures/c10_folded_nmos_load.png)

## 3. Target vs. Achieved Specifications & Multi-Corner Signoff

| Metric | Target | Achieved | Abs. Margin | Margin (%) | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `gain_db` | >= 58 dB | **58.97 dB** | 0.9672 dB | +1.7% | PASS |
| `ugbw_hz` | >= 60.00 MHz | **91.93 MHz** | 31.93 MHz | +53.2% | PASS |
| `phase_margin_deg` | >= 60 deg | **82.02 deg** | 22.02 deg | +36.7% | PASS |
| `p_dc_w` | <= 650.0 uW | **299.5 uW** | 350.5 uW | +53.9% | PASS |
| `v_swing_v` | >= 0.55 V | **0.798 V** | 248.0 mV | +45.1% | PASS |
| `min_sat_margin_v` | >= 40.0 mV | **66.7 mV** | 26.7 mV | +66.8% | PASS |

## 4. Cadence ADE L / ViVA Result Graphs & Simulated Waveforms

Direct electrical verification graphs exported from Cadence Virtuoso ADE L / ViVA XL and live Spectre PSF data (including multi-corner PVT overlays where simulated).

### Figure 6: Cadence Virtuoso ADE L / ViVA Result Graph
*Authentic waveform graph exported directly from Cadence Virtuoso ADE L / ViVA XL (vb_adel_viva_10_folded_cascode.png).*

![Figure 6: Cadence Virtuoso ADE L / ViVA Result Graph](figures/vb_adel_viva_10_folded_cascode.png)

### Figure 7: Spectre AC Bode Magnitude & Phase Response
*Measured directly from live Spectre PSF ASCII AC simulation data with specification target lines.*

![Figure 7: Spectre AC Bode Magnitude & Phase Response](figures/bode_response.png)


## 5. Transistor Operating Points, Headroom & Manufacturability

Worst Pelgrom sigma_Vth: 1.34 mV | Worst Current Mismatch: 1.8% | Est. Input-Referred Thermal Noise: 6.62 nV/sqrt(Hz)

| Device | Module | Region | Id | gm | gm/Id | gm*ro | Vds - Vdsat | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `MN_INP` | `I_DIFF_IN` | saturation | 76.0 uA | 1272.2 uS | 16.8 1/V | 67.6 | 567.1 mV | SAT OK |
| `MN_INN` | `I_DIFF_IN` | saturation | 76.0 uA | 1272.2 uS | 16.8 1/V | 67.6 | 567.3 mV | SAT OK |
| `MN_TAIL` | `I_DIFF_IN` | saturation | 151.9 uA | 1641.2 uS | 10.8 1/V | 21.4 | 66.7 mV | SAT OK |
| `MP_FOLD1` | `I_FOLD_CAS` | saturation | 124.8 uA | 999.5 uS | 8.0 1/V | 29.5 | 121.2 mV | SAT OK |
| `MP_FOLD2` | `I_FOLD_CAS` | saturation | 124.8 uA | 999.4 uS | 8.0 1/V | 29.4 | 121.0 mV | SAT OK |
| `MP_CAS1` | `I_FOLD_CAS` | saturation | 48.8 uA | 550.9 uS | 11.3 1/V | 56.8 | 320.3 mV | SAT OK |
| `MP_CAS2` | `I_FOLD_CAS` | saturation | 48.8 uA | 550.5 uS | 11.3 1/V | 55.9 | 310.7 mV | SAT OK |
| `MN_CS1` | `I_NMOS_LOAD` | saturation | 48.8 uA | 736.4 uS | 15.1 1/V | 27.6 | 72.9 mV | SAT OK |
| `MN_CS2` | `I_NMOS_LOAD` | saturation | 48.8 uA | 738.5 uS | 15.1 1/V | 30.5 | 82.5 mV | SAT OK |
| `MN_MIR1` | `I_NMOS_LOAD` | saturation | 48.8 uA | 717.8 uS | 14.7 1/V | 37.1 | 112.6 mV | SAT OK |
| `MN_MIR2` | `I_NMOS_LOAD` | saturation | 48.8 uA | 717.9 uS | 14.7 1/V | 37.2 | 112.8 mV | SAT OK |

### Figure 8: MOSFET Saturation Headroom (Vds - Vdsat) & gm/Id Dashboard
*Device-by-device saturation margin vs. spec threshold alongside inversion regime (gm/Id) and intrinsic gain (gm*ro).*

![Figure 8: MOSFET Saturation Headroom (Vds - Vdsat) & gm/Id Dashboard](figures/op_headroom.png)

## 6. Winning Device Sizing, Bound Audit & Next Engineering Actions

| Parameter | Initial | Winning Final | Change (%) | Bounds | Bound Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `w_in` | `18u` | **18u** | +0.0% | [400n, 120u] | INTERIOR |
| `l_in` | `380n` | **380n** | +0.0% | [60n, 2u] | INTERIOR |
| `w_tail` | `15u` | **15u** | +0.0% | [400n, 120u] | INTERIOR |
| `w_pfold` | `20u` | **20u** | +0.0% | [400n, 120u] | INTERIOR |
| `w_pcas` | `16u` | **16u** | +0.0% | [400n, 120u] | INTERIOR |
| `w_ncas` | `12u` | **12u** | +0.0% | [400n, 120u] | INTERIOR |
| `w_nmir` | `11u` | **11u** | +0.0% | [400n, 120u] | INTERIOR |
| `l_mir` | `480n` | **480n** | +0.0% | [60n, 2u] | INTERIOR |
| `v_bn` | `455m` | **455m** | +0.0% | [250m, 850m] | INTERIOR |
| `v_bpfold` | `680m` | **680m** | +0.0% | [300m, 900m] | INTERIOR |
| `v_bpcas` | `385m` | **385m** | +0.0% | [150m, 750m] | INTERIOR |
| `v_bncas` | `625m` | **625m** | +0.0% | [400m, 950m] | INTERIOR |

### Recommended Engineering Next Actions
- Tight nominal margin on `gain_db` (+1.7% headroom) — consider corner-aware re-centering before layout freeze.

---

# suite_10_folded_cascode — Iteration Log & Engineering Rationale

Total Optimization Iterations: 6 | Accepted Improvements: 4 (67%) | Post-Signoff Probes: 6 | Best Iteration: #1 (SVS = 0.0000)

## 1. Convergence & Parameter Evolution Overview

### Figure 1: Optimization SVS Convergence & Spec Compliance Margins
*Closed-loop trajectory across 6 evaluations and final hard specification margins.*

![Figure 1: Optimization SVS Convergence & Spec Compliance Margins](figures/svs_convergence.png)

### Figure 2: Design Parameter Evolution Across Iterations
*Normalized trajectory (% of parameter bounds) of the top varied sizing and bias variables across closed-loop optimization.*

![Figure 2: Design Parameter Evolution Across Iterations](figures/param_trajectory.png)

### Phase-by-Phase Strategy Efficiency

| Phase | Evals | Accepted (Best) | Best SVS Reached |
| :--- | :--- | :--- | :--- |
| `smoke` | 1 | 1 | 0.0000 |
| `physics` | 3 | 2 | 0.0000 |
| `signoff` | 6 | 1 | 0.0000 |
| `optimizer` | 2 | 1 | 0.0000 |

## 2. Complete Iteration-by-Iteration Change Table

| Iter | Phase | Targeted Metric | Parameter Changes | SVS | Delta SVS | Status | Engineering Rationale |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `smoke` | `fom_gbw_per_mw` | `l_in=380n; l_mir=480n; v_bn=455m; v_bncas=625m ...` | 0.0000 | baseline | **BEST** | Initial nominal baseline evaluation |
| 2 | `physics` | `min_sat_margin_v` | `v_bn: 455m -> 435m` | 0.0295 | +0.0295 | **rejected** | Holistic headroom polish: lower v_bn (-20 mV) to expand MN_TAIL Vds-Vdsat (66.7 mV) |
| 3 | `physics` | `min_sat_margin_v` | `w_tail: 15u -> 17.7u` | 0.0000 | +0.0000 | **BEST** | Holistic headroom polish: widen w_tail to lower MN_TAIL Vdsat |
| 4 | `physics` | `min_sat_margin_v` | `v_bncas: 625m -> 600m` | 0.0000 | +0.0000 | **BEST** | Holistic headroom polish: lower v_bncas (-25 mV) to rebalance MN_CS1/MN_MIR headroom |
| 5 | `signoff` | `nominal_signoff_retention` | `w_in: 18u -> 18.9u; w_ncas: 12u -> 12.6u; w_nmir: 11u -> 11.55u; w_pcas: 16u -> 16.8u ...` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_+5pct |
| 6 | `signoff` | `nominal_signoff_retention` | `w_in: 18u -> 17.1u; w_ncas: 12u -> 11.4u; w_nmir: 11u -> 10.45u; w_pcas: 16u -> 15.2u ...` | 0.0000 | +0.0000 | **BEST** | signoff_sensitivity_-5pct |
| 7 | `optimizer` | `fom_gbw_per_mw` | `l_in: 380n -> 440n; l_mir: 480n -> 530n; v_bn: 455m -> 430m; v_bncas: 625m -> 620m ...` | 0.1636 | +0.1636 | **rejected** | Holistic area & headroom polish: compress active gate area <= 52 um^2 while lifting Vds-Vdsat > 80 mV |
| 8 | `signoff` | `nominal_signoff_retention` | `w_in: 18u -> 18.9u; w_ncas: 12u -> 12.6u; w_nmir: 11u -> 11.55u; w_pcas: 16u -> 16.8u ...` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_+5pct |
| 9 | `signoff` | `nominal_signoff_retention` | `w_in: 18u -> 17.1u; w_ncas: 12u -> 11.4u; w_nmir: 11u -> 10.45u; w_pcas: 16u -> 15.2u ...` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_-5pct |
| 10 | `optimizer` | `min_sat_margin_v` | `l_in: 380n -> 400n; v_bncas: 625m -> 615m; v_bpcas: 385m -> 370m; w_in: 18u -> 16u ...` | 0.0000 | +0.0000 | **BEST** | Holistic headroom & area polish: rebalance v_bpcas/v_bncas for Vds > 80 mV & trim widths by 0.88x into Grade A |
| 11 | `signoff` | `nominal_signoff_retention` | `w_in: 16u -> 16.8u; w_ncas: 10.5u -> 11.03u; w_nmir: 9.5u -> 9.975u; w_pcas: 13.5u -> 14.18u ...` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_+5pct |
| 12 | `signoff` | `nominal_signoff_retention` | `w_in: 16u -> 15.2u; w_ncas: 10.5u -> 9.975u; w_nmir: 9.5u -> 9.025u; w_pcas: 13.5u -> 12.83u ...` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_-5pct |

## 3. Accepted Milestone Engineering Walkthrough

### Iteration 1 (SVS = 0.0000, Hard Specs Passed: 6/6)
- **Targeted Metric:** `fom_gbw_per_mw`
- **Parameter Update:** `l_in`: `init` -> `380n`, `l_mir`: `init` -> `480n`, `v_bn`: `init` -> `455m`, `v_bncas`: `init` -> `625m`, `v_bpcas`: `init` -> `385m`, `v_bpfold`: `init` -> `680m`
- **Rationale:** Initial nominal baseline evaluation
- **Remaining Gaps:** None — all hard specifications met!

### Iteration 3 (SVS = 0.0000, Hard Specs Passed: 6/6)
- **Targeted Metric:** `min_sat_margin_v`
- **Parameter Update:** `w_tail`: `15u` -> `17.7u`
- **Rationale:** Holistic headroom polish: widen w_tail to lower MN_TAIL Vdsat
- **Remaining Gaps:** None — all hard specifications met!

### Iteration 4 (SVS = 0.0000, Hard Specs Passed: 6/6)
- **Targeted Metric:** `min_sat_margin_v`
- **Parameter Update:** `v_bncas`: `625m` -> `600m`
- **Rationale:** Holistic headroom polish: lower v_bncas (-25 mV) to rebalance MN_CS1/MN_MIR headroom
- **Remaining Gaps:** None — all hard specifications met!

### Iteration 10 (SVS = 0.0000, Hard Specs Passed: 6/6)
- **Targeted Metric:** `min_sat_margin_v`
- **Parameter Update:** `l_in`: `380n` -> `400n`, `v_bncas`: `625m` -> `615m`, `v_bpcas`: `385m` -> `370m`, `w_in`: `18u` -> `16u`, `w_ncas`: `12u` -> `10.5u`, `w_nmir`: `11u` -> `9.5u`
- **Rationale:** Holistic headroom & area polish: rebalance v_bpcas/v_bncas for Vds > 80 mV & trim widths by 0.88x into Grade A
- **Remaining Gaps:** None — all hard specifications met!

## 4. Key Trade-Offs Observed in Rejected Probes

- **Iter 2 (`min_sat_margin_v`):** Moving `v_bn` (455m -> 435m) regressed SVS to 0.0295 — Holistic headroom polish: lower v_bn (-20 mV) to expand MN_TAIL Vds-Vdsat (66.7 mV)
- **Iter 7 (`fom_gbw_per_mw`):** Moving `l_in` (380n -> 440n), `l_mir` (480n -> 530n), `v_bn` (455m -> 430m) regressed SVS to 0.1636 — Holistic area & headroom polish: compress active gate area <= 52 um^2 while lifting Vds-Vdsat > 80 mV
