# suite_10_folded_cascode — Circuit Summary & Verification Report

Status: NEAR-PASS / PARTIAL (SVS = 0.1494) | Topology: folded_cascode_ota (tier2, D = 12) | Process: 65 nm CMOS GP | Generated: 2026-12-21 11:42 UTC

## 1. Executive Verification & Figure-of-Merit Scorecard

| Key Performance Indicator | Value |
| :--- | :--- |
| Nominal Spec Signoff | NEAR-PASS / PARTIAL (SVS = 0.1494) |
| Evaluations to Best Design | Iteration #16 / 18 total evaluations |
| SVS Convergence (Init -> Best) | 2.2189 -> 0.1494 |
| Worst-Case Saturation Margin (Vds - Vdsat) | 44.6 mV |
| Total Active Gate Area (W*L) | 36.80 um^2 |
| Multi-Corner PVT Verification | Not run |
| Post-Signoff +/-5% Width Sensitivity Retention | 0% |
| Small-Signal FoM (FoM_S = UGBW*CL/IDD) | 355.3 MHz*pF/mA (at CL=1 pF) |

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
| `I_DIFF_IN` | NMOS Differential Input & Tail | `input_stage` | MN_INP, MN_INN, MN_TAIL | VINP, VINN, VBN -> N_F1, N_F2 | 3 MOS (max Id = 324.9 uA) |
| `I_FOLD_CAS` | PMOS Folding & Cascode Current Mirrors | `cascode_stage` | MP_FOLD1, MP_FOLD2, MP_CAS1, MP_CAS2 | N_F1, N_F2, VBPFOLD, VBPCAS -> N_MIR, VOUT | 4 MOS (max Id = 271.8 uA) |
| `I_NMOS_LOAD` | Cascode NMOS Active Load Mirror | `bias_mirror` | MN_CS1, MN_CS2, MN_MIR1, MN_MIR2 | N_MIR, VBNCAS -> VOUT | 4 MOS (max Id = 109.3 uA) |

Key Inter-Stage Signal & Feedback Buses:
- `I_DIFF_IN` -> `I_FOLD_CAS` via `N_F1 / N_F2`
- `I_FOLD_CAS` -> `I_NMOS_LOAD` via `N_MIR / VOUT`

### 2.1 Module `I_DIFF_IN` — NMOS Differential Input & Tail
- **Role & Function:** `input_stage` — High-gm input transconductor injecting differential current into folding nodes.
- **Port Interface:** Inputs: `VINP, VINN, VBN` | Outputs: `N_F1, N_F2` | Supplies: `VDD, VSS`
- **Devices:** MN_INP, MN_INN, MN_TAIL
- **Stage Operating Summary:** 3 active MOSFETs | Min Vds-Vdsat = 56.4 mV | Avg gm/Id = 15.6 1/V

### Figure 3: Module I_DIFF_IN Virtuoso Schematic — NMOS Differential Input & Tail (c10_folded_diff_in)
*Live Cadence Virtuoso schematic of `c10_folded_diff_in` (MN_INP, MN_INN, MN_TAIL, 0 schCheck errors).*

![Figure 3: Module I_DIFF_IN Virtuoso Schematic — NMOS Differential Input & Tail (c10_folded_diff_in)](figures/c10_folded_diff_in.png)

### 2.2 Module `I_FOLD_CAS` — PMOS Folding & Cascode Current Mirrors
- **Role & Function:** `cascode_stage` — PMOS bias folding sources and high-ro cascode transistors.
- **Port Interface:** Inputs: `N_F1, N_F2, VBPFOLD, VBPCAS` | Outputs: `N_MIR, VOUT` | Supplies: `VDD, VSS`
- **Devices:** MP_FOLD1, MP_FOLD2, MP_CAS1, MP_CAS2
- **Stage Operating Summary:** 4 active MOSFETs | Min Vds-Vdsat = 44.7 mV | Avg gm/Id = 9.0 1/V

### Figure 4: Module I_FOLD_CAS Virtuoso Schematic — PMOS Folding & Cascode Current Mirrors (c10_folded_fold_cas)
*Live Cadence Virtuoso schematic of `c10_folded_fold_cas` (MP_FOLD1, MP_FOLD2, MP_CAS1, MP_CAS2, 0 schCheck errors).*

![Figure 4: Module I_FOLD_CAS Virtuoso Schematic — PMOS Folding & Cascode Current Mirrors (c10_folded_fold_cas)](figures/c10_folded_fold_cas.png)

### 2.3 Module `I_NMOS_LOAD` — Cascode NMOS Active Load Mirror
- **Role & Function:** `bias_mirror` — Cascode NMOS current mirror converting differential folded current to single-ended output.
- **Port Interface:** Inputs: `N_MIR, VBNCAS` | Outputs: `VOUT` | Supplies: `VDD, VSS`
- **Devices:** MN_CS1, MN_CS2, MN_MIR1, MN_MIR2
- **Stage Operating Summary:** 4 active MOSFETs | Min Vds-Vdsat = 44.6 mV | Avg gm/Id = 14.5 1/V

### Figure 5: Module I_NMOS_LOAD Virtuoso Schematic — Cascode NMOS Active Load Mirror (c10_folded_nmos_load)
*Live Cadence Virtuoso schematic of `c10_folded_nmos_load` (MN_CS1, MN_CS2, MN_MIR1, MN_MIR2, 0 schCheck errors).*

![Figure 5: Module I_NMOS_LOAD Virtuoso Schematic — Cascode NMOS Active Load Mirror (c10_folded_nmos_load)](figures/c10_folded_nmos_load.png)

## 3. Target vs. Achieved Specifications & Multi-Corner Signoff

| Metric | Target | Achieved | Abs. Margin | Margin (%) | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `gain_db` | >= 58 dB | **49.55 dB** | -8.453 dB | -14.6% | FAIL |
| `ugbw_hz` | >= 60.00 MHz | **193.18 MHz** | 133.18 MHz | +222.0% | PASS |
| `phase_margin_deg` | >= 60 deg | **85.63 deg** | 25.63 deg | +42.7% | PASS |
| `p_dc_w` | <= 650.0 uW | **652.4 uW** | -2.4 uW | -0.4% | FAIL |
| `v_swing_v` | >= 0.55 V | **0.8002 V** | 0.2502 V | +45.5% | PASS |
| `min_sat_margin_v` | >= 40.0 mV | **44.6 mV** | 4.6 mV | +11.5% | PASS |

## 4. Cadence ADE L / ViVA Result Graphs & Simulated Waveforms

Direct electrical verification graphs exported from Cadence Virtuoso ADE L / ViVA XL and live Spectre PSF data (including multi-corner PVT overlays where simulated).

### Figure 6: Cadence Virtuoso ADE L / ViVA Result Graph
*Authentic waveform graph exported directly from Cadence Virtuoso ADE L / ViVA XL (vb_adel_viva_10_folded_cascode.png).*

![Figure 6: Cadence Virtuoso ADE L / ViVA Result Graph](figures/vb_adel_viva_10_folded_cascode.png)

### Figure 7: Spectre AC Bode Magnitude & Phase Response
*Measured directly from live Spectre PSF ASCII AC simulation data with specification target lines.*

![Figure 7: Spectre AC Bode Magnitude & Phase Response](figures/bode_response.png)


## 5. Transistor Operating Points, Headroom & Manufacturability

Worst Pelgrom sigma_Vth: N/A mV | Worst Current Mismatch: N/A% | Est. Input-Referred Thermal Noise: N/A nV/sqrt(Hz)

| Device | Module | Region | Id | gm | gm/Id | gm*ro | Vds - Vdsat | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `MN_INP` | `I_DIFF_IN` | subthreshold | 162.5 uA | 2946.9 uS | 18.1 1/V | 32.7 | 657.4 mV | SAT OK |
| `MN_INN` | `I_DIFF_IN` | subthreshold | 162.5 uA | 2947.0 uS | 18.1 1/V | 32.7 | 657.4 mV | SAT OK |
| `MN_TAIL` | `I_DIFF_IN` | saturation | 324.9 uA | 3425.0 uS | 10.5 1/V | 15.0 | 56.4 mV | SAT OK |
| `MP_FOLD1` | `I_FOLD_CAS` | saturation | 271.8 uA | 1961.8 uS | 7.2 1/V | 11.1 | 44.7 mV | SAT OK |
| `MP_FOLD2` | `I_FOLD_CAS` | saturation | 271.8 uA | 1961.8 uS | 7.2 1/V | 11.1 | 44.7 mV | SAT OK |
| `MP_CAS1` | `I_FOLD_CAS` | saturation | 109.3 uA | 1171.0 uS | 10.7 1/V | 36.4 | 367.1 mV | SAT OK |
| `MP_CAS2` | `I_FOLD_CAS` | saturation | 109.3 uA | 1170.9 uS | 10.7 1/V | 36.3 | 366.1 mV | SAT OK |
| `MN_CS1` | `I_NMOS_LOAD` | saturation | 109.3 uA | 1566.6 uS | 14.3 1/V | 14.8 | 44.6 mV | SAT OK |
| `MN_CS2` | `I_NMOS_LOAD` | saturation | 109.3 uA | 1567.7 uS | 14.3 1/V | 15.0 | 45.6 mV | SAT OK |
| `MN_MIR1` | `I_NMOS_LOAD` | saturation | 109.3 uA | 1610.5 uS | 14.7 1/V | 31.0 | 139.0 mV | SAT OK |
| `MN_MIR2` | `I_NMOS_LOAD` | saturation | 109.3 uA | 1610.5 uS | 14.7 1/V | 31.0 | 139.1 mV | SAT OK |

### Figure 8: MOSFET Saturation Headroom (Vds - Vdsat) & gm/Id Dashboard
*Device-by-device saturation margin vs. spec threshold alongside inversion regime (gm/Id) and intrinsic gain (gm*ro).*

![Figure 8: MOSFET Saturation Headroom (Vds - Vdsat) & gm/Id Dashboard](figures/op_headroom.png)

## 6. Winning Device Sizing, Bound Audit & Next Engineering Actions

| Parameter | Initial | Winning Final | Change (%) | Bounds | Bound Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `w_in` | `14u` | **14u** | +0.0% | [400n, 120u] | INTERIOR |
| `l_in` | `180n` | **100n** | -44.4% | [60n, 2u] | NEAR LOWER |
| `w_tail` | `16u` | **16u** | +0.0% | [400n, 120u] | INTERIOR |
| `w_pfold` | `20u` | **20u** | +0.0% | [400n, 120u] | INTERIOR |
| `w_pcas` | `16u` | **16u** | +0.0% | [400n, 120u] | INTERIOR |
| `w_ncas` | `12u` | **12u** | +0.0% | [400n, 120u] | INTERIOR |
| `w_nmir` | `12u` | **12u** | +0.0% | [400n, 120u] | INTERIOR |
| `l_mir` | `250n` | **250n** | +0.0% | [60n, 2u] | INTERIOR |
| `v_bn` | `520m` | **465m** | -10.6% | [250m, 850m] | INTERIOR |
| `v_bpfold` | `650m` | **650m** | +0.0% | [300m, 900m] | INTERIOR |
| `v_bpcas` | `400m` | **435m** | +8.7% | [150m, 750m] | INTERIOR |
| `v_bncas` | `680m` | **680m** | +0.0% | [400m, 950m] | INTERIOR |

### Recommended Engineering Next Actions
- Close nominal hard-spec gap on `gain_db` (achieved 49.55 dB vs. target >= 58 dB).
- Close nominal hard-spec gap on `p_dc_w` (achieved 652.4 uW vs. target <= 650.0 uW).
- Parameter `l_in` is near its lower bound (100n vs min 60n); verify minimum PDK L/W DRC & matching rules.

---

# suite_10_folded_cascode — Iteration Log & Engineering Rationale

Total Optimization Iterations: 18 | Accepted Improvements: 6 (33%) | Post-Signoff Probes: 0 | Best Iteration: #16 (SVS = 0.1494)

## 1. Convergence & Parameter Evolution Overview

### Figure 1: Optimization SVS Convergence & Spec Compliance Margins
*Closed-loop trajectory across 18 evaluations and final hard specification margins.*

![Figure 1: Optimization SVS Convergence & Spec Compliance Margins](figures/svs_convergence.png)

### Figure 2: Design Parameter Evolution Across Iterations
*Normalized trajectory (% of parameter bounds) of the top varied sizing and bias variables across closed-loop optimization.*

![Figure 2: Design Parameter Evolution Across Iterations](figures/param_trajectory.png)

### Phase-by-Phase Strategy Efficiency

| Phase | Evals | Accepted (Best) | Best SVS Reached |
| :--- | :--- | :--- | :--- |
| `smoke` | 1 | 1 | 2.2189 |
| `physics` | 17 | 5 | 0.1494 |

## 2. Complete Iteration-by-Iteration Change Table

| Iter | Phase | Targeted Metric | Parameter Changes | SVS | Delta SVS | Status | Engineering Rationale |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `smoke` | `fom_gbw_per_mw` | `l_in=180n; l_mir=250n; v_bn=520m; v_bncas=680m ...` | 2.2189 | baseline | **BEST** | Initial nominal baseline evaluation |
| 2 | `physics` | `min_sat_margin_v` | `v_bn: 520m -> 525m; v_bncas: 680m -> 725m; v_bpcas: 400m -> 385m; v_bpfold: 650m -> 655m` | 3.5152 | +1.2964 | **rejected** | Cascode stability/headroom skill: measured-Vth (Vtn=0.39V, Vtp=0.35V) bias stack centering |
| 3 | `physics` | `min_sat_margin_v` | `v_bn: 520m -> 485m` | 0.7520 | -1.4668 | **BEST** | MN_TAIL violates saturation (MN_TAIL left saturation: in triode (region=1, Vds=0.1558, Vdsat=0.1798).): relieve excess stack current (low... |
| 4 | `physics` | `min_sat_margin_v` | `v_bn: 485m -> 510m; v_bncas: 680m -> 725m; v_bpcas: 400m -> 385m; v_bpfold: 650m -> 655m` | 2.7998 | +2.0478 | **rejected** | Cascode stability/headroom skill: measured-Vth (Vtn=0.39V, Vtp=0.34V) bias stack centering |
| 5 | `physics` | `min_sat_margin_v` | `v_bn: 485m -> 470m` | 0.3132 | -0.4388 | **BEST** | MN_TAIL violates saturation (MN_TAIL saturation margin 16.0 mV < 40 mV.): relieve excess stack current (lower v_bn) or widen headroom-lim... |
| 6 | `physics` | `min_sat_margin_v` | `v_bn: 470m -> 505m; v_bncas: 680m -> 725m; v_bpcas: 400m -> 385m; v_bpfold: 650m -> 655m` | 2.5803 | +2.2671 | **rejected** | Cascode stability/headroom skill: measured-Vth (Vtn=0.39V, Vtp=0.34V) bias stack centering |
| 7 | `physics` | `min_sat_margin_v` | `v_bn: 470m -> 465m` | 0.1689 | -0.1443 | **BEST** | MN_TAIL violates saturation (MN_TAIL saturation margin 33.8 mV < 40 mV.): relieve excess stack current (lower v_bn) or widen headroom-lim... |
| 8 | `physics` | `min_sat_margin_v` | `v_bn: 465m -> 430m` | 0.2273 | +0.0584 | **rejected** | MN_TAIL violates saturation (MN_TAIL saturation margin 39.7 mV < 40 mV.): relieve excess stack current (lower v_bn) or widen headroom-lim... |
| 9 | `physics` | `min_sat_margin_v` | `v_bpfold: 650m -> 685m` | 1.4283 | +1.2594 | **rejected** | MN_TAIL violates saturation (MN_TAIL saturation margin 39.7 mV < 40 mV.): relieve excess stack current (lower v_bn) or widen headroom-lim... |
| 10 | `physics` | `min_sat_margin_v` | `v_bn: 465m -> 525m` | 2.5072 | +2.3383 | **rejected** | MN_TAIL violates saturation (MN_TAIL saturation margin 39.7 mV < 40 mV.): relieve excess stack current (lower v_bn) or widen headroom-lim... |
| 11 | `physics` | `min_sat_margin_v` | `v_bpfold: 650m -> 615m` | 1.4553 | +1.2864 | **rejected** | MN_TAIL violates saturation (MN_TAIL saturation margin 39.7 mV < 40 mV.): relieve excess stack current (lower v_bn) or widen headroom-lim... |
| 12 | `physics` | `min_sat_margin_v` | `v_bpcas: 400m -> 435m` | 0.1562 | -0.0127 | **BEST** | MN_TAIL violates saturation (MN_TAIL saturation margin 39.7 mV < 40 mV.): relieve excess stack current (lower v_bn) or widen headroom-lim... |
| 13 | `physics` | `gain_db` | `l_in: 180n -> 250n; l_mir: 250n -> 350n` | 0.2443 | +0.0881 | **rejected** | Coupled gain skill: co-lengthen (l_in, l_mir) by 1.40x (+8.9 dB needed) to raise NMOS+PMOS ro |
| 14 | `physics` | `gain_db` | `l_mir: 250n -> 325n` | 0.1944 | +0.0381 | **rejected** | Coupled gain skill: lengthen load l_mir to boost gain without increasing input capacitance |
| 15 | `physics` | `gain_db` | `l_in: 180n -> 225n` | 0.3177 | +0.1615 | **rejected** | gain_db below target (49.10 vs 58.0): increase channel length L to boost output resistance ro = 1/gds (intrinsic gain gm/gds), or widen i... |
| 16 | `physics` | `gain_db` | `l_in: 180n -> 100n` | 0.1494 | -0.0068 | **BEST** | gain_db below target (49.10 vs 58.0): increase channel length L to boost output resistance ro = 1/gds (intrinsic gain gm/gds), or widen i... |
| 17 | `physics` | `gain_db` | `l_in: 100n -> 140n; l_mir: 250n -> 350n` | 0.1998 | +0.0504 | **rejected** | Coupled gain skill: co-lengthen (l_in, l_mir) by 1.40x (+8.5 dB needed) to raise NMOS+PMOS ro |
| 18 | `physics` | `gain_db` | `l_mir: 250n -> 325n` | 0.1665 | +0.0171 | **rejected** | Coupled gain skill: lengthen load l_mir to boost gain without increasing input capacitance |

## 3. Accepted Milestone Engineering Walkthrough

### Iteration 1 (SVS = 2.2189, Hard Specs Passed: 3/6)
- **Targeted Metric:** `fom_gbw_per_mw`
- **Parameter Update:** `l_in`: `init` -> `180n`, `l_mir`: `init` -> `250n`, `v_bn`: `init` -> `520m`, `v_bncas`: `init` -> `680m`, `v_bpcas`: `init` -> `400m`, `v_bpfold`: `init` -> `650m`
- **Rationale:** Initial nominal baseline evaluation
- **Remaining Gaps:** `gain_db` (48.03 dB vs >= 58 dB), `p_dc_w` (686.2 uW vs <= 650.0 uW), `min_sat_margin_v` (-39.7 mV vs >= 40.0 mV)

### Iteration 3 (SVS = 0.7520, Hard Specs Passed: 3/6)
- **Targeted Metric:** `min_sat_margin_v`
- **Parameter Update:** `v_bn`: `520m` -> `485m`
- **Rationale:** MN_TAIL violates saturation (MN_TAIL left saturation: in triode (region=1, Vds=0.1558, Vdsat=0.1798).): relieve excess stack current (lower v_bn) or widen headroom-limited device to restore Vds - Vdsat >= 50 mV. (v_bn: 520m -> 485m)
- **Remaining Gaps:** `gain_db` (50.92 dB vs >= 58 dB), `p_dc_w` (669.9 uW vs <= 650.0 uW), `min_sat_margin_v` (16.0 mV vs >= 40.0 mV)

### Iteration 5 (SVS = 0.3132, Hard Specs Passed: 3/6)
- **Targeted Metric:** `min_sat_margin_v`
- **Parameter Update:** `v_bn`: `485m` -> `470m`
- **Rationale:** MN_TAIL violates saturation (MN_TAIL saturation margin 16.0 mV < 40 mV.): relieve excess stack current (lower v_bn) or widen headroom-limited device to restore Vds - Vdsat >= 50 mV. (v_bn: 485m -> 470m)
- **Remaining Gaps:** `gain_db` (50.15 dB vs >= 58 dB), `p_dc_w` (664.1 uW vs <= 650.0 uW), `min_sat_margin_v` (33.8 mV vs >= 40.0 mV)

### Iteration 7 (SVS = 0.1689, Hard Specs Passed: 3/6)
- **Targeted Metric:** `min_sat_margin_v`
- **Parameter Update:** `v_bn`: `470m` -> `465m`
- **Rationale:** MN_TAIL violates saturation (MN_TAIL saturation margin 33.8 mV < 40 mV.): relieve excess stack current (lower v_bn) or widen headroom-limited device to restore Vds - Vdsat >= 50 mV. (v_bn: 470m -> 465m)
- **Remaining Gaps:** `gain_db` (49.71 dB vs >= 58 dB), `p_dc_w` (662.2 uW vs <= 650.0 uW), `min_sat_margin_v` (39.7 mV vs >= 40.0 mV)

### Iteration 12 (SVS = 0.1562, Hard Specs Passed: 4/6)
- **Targeted Metric:** `min_sat_margin_v`
- **Parameter Update:** `v_bpcas`: `400m` -> `435m`
- **Rationale:** MN_TAIL violates saturation (MN_TAIL saturation margin 39.7 mV < 40 mV.): relieve excess stack current (lower v_bn) or widen headroom-limited device to restore Vds - Vdsat >= 50 mV. (v_bpcas: 400m -> 435m)
- **Remaining Gaps:** `gain_db` (49.1 dB vs >= 58 dB), `p_dc_w` (651.8 uW vs <= 650.0 uW)

### Iteration 16 (SVS = 0.1494, Hard Specs Passed: 4/6)
- **Targeted Metric:** `gain_db`
- **Parameter Update:** `l_in`: `180n` -> `100n`
- **Rationale:** gain_db below target (49.10 vs 58.0): increase channel length L to boost output resistance ro = 1/gds (intrinsic gain gm/gds), or widen input stage for higher gm. (l_in: 180n -> 100n)
- **Remaining Gaps:** `gain_db` (49.55 dB vs >= 58 dB), `p_dc_w` (652.4 uW vs <= 650.0 uW)

## 4. Key Trade-Offs Observed in Rejected Probes

- **Iter 2 (`min_sat_margin_v`):** Moving `v_bn` (520m -> 525m), `v_bncas` (680m -> 725m), `v_bpcas` (400m -> 385m) regressed SVS to 3.5152 — Cascode stability/headroom skill: measured-Vth (Vtn=0.39V, Vtp=0.35V) bias stack centering
- **Iter 4 (`min_sat_margin_v`):** Moving `v_bn` (485m -> 510m), `v_bncas` (680m -> 725m), `v_bpcas` (400m -> 385m) regressed SVS to 2.7998 — Cascode stability/headroom skill: measured-Vth (Vtn=0.39V, Vtp=0.34V) bias stack centering
- **Iter 6 (`min_sat_margin_v`):** Moving `v_bn` (470m -> 505m), `v_bncas` (680m -> 725m), `v_bpcas` (400m -> 385m) regressed SVS to 2.5803 — Cascode stability/headroom skill: measured-Vth (Vtn=0.39V, Vtp=0.34V) bias stack centering
- **Iter 8 (`min_sat_margin_v`):** Moving `v_bn` (465m -> 430m) regressed SVS to 0.2273 — MN_TAIL violates saturation (MN_TAIL saturation margin 39.7 mV < 40 mV.): relieve excess stack current (lower v_bn) or widen headroom-lim...
- **Iter 9 (`min_sat_margin_v`):** Moving `v_bpfold` (650m -> 685m) regressed SVS to 1.4283 — MN_TAIL violates saturation (MN_TAIL saturation margin 39.7 mV < 40 mV.): relieve excess stack current (lower v_bn) or widen headroom-lim...
