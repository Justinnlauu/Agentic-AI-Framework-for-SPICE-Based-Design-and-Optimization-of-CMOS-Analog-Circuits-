# suite_09_telescopic_cascode — Circuit Summary & Verification Report

Status: NEAR-PASS / PARTIAL (SVS = 0.0581) | Topology: telescopic_cascode_ota (tier2, D = 11) | Process: 65 nm CMOS GP | Generated: 2026-12-21 11:40 UTC

## 1. Executive Verification & Figure-of-Merit Scorecard

| Key Performance Indicator | Value |
| :--- | :--- |
| Nominal Spec Signoff | NEAR-PASS / PARTIAL (SVS = 0.0581) |
| Evaluations to Best Design | Iteration #14 / 18 total evaluations |
| SVS Convergence (Init -> Best) | 4.8721 -> 0.0581 |
| Worst-Case Saturation Margin (Vds - Vdsat) | 40.5 mV |
| Total Active Gate Area (W*L) | 44.69 um^2 |
| Multi-Corner PVT Verification | Not run |
| Post-Signoff +/-5% Width Sensitivity Retention | 0% |
| Small-Signal FoM (FoM_S = UGBW*CL/IDD) | 966.4 MHz*pF/mA (at CL=1 pF) |

## 2. Modular Circuit Architecture & Per-Module Schematic Breakdown

Architecture: Telescopic Cascode OTA (3-Module Hierarchical Architecture)
Modularity Gate: Recommended modular hierarchy (tier2, 9 devices, D=11): separating into functional stages improves schematic readability, per-stage debugging, and reuse.

### Figure 1: Modular Circuit Architecture & Signal Flow
*Telescopic Cascode OTA (3-Module Hierarchical Architecture) decomposed into 3 functional block(s).*

![Figure 1: Modular Circuit Architecture & Signal Flow](figures/topology_diagram.png)

### Figure 2: Virtuoso Top-Level Hierarchical Schematic (c09_telescopic_top)
*Live Cadence Virtuoso top-level schematic instantiating all 3 modular sub-blocks left-to-right (0 schCheck errors).*

![Figure 2: Virtuoso Top-Level Hierarchical Schematic (c09_telescopic_top)](figures/c09_telescopic_top.png)

| Module Instance | Functional Block | Role | Devices | Interface (In -> Out) | Active Devices / Bias Current |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `I_DIFF_TAIL` | Input Pair & Tail Source | `input_stage` | MN_INP, MN_INN, MN_TAIL | VINP, VINN, VBN -> N_SP, N_SN | 3 MOS (max Id = 220.5 uA) |
| `I_CAS_STACK` | NMOS/PMOS Cascode Shielding Stack | `cascode_stage` | MN_CASP, MN_CASN, MP_CAS1, MP_CAS2 | N_SP, N_SN, VBNCAS, VBPCAS -> N_MIR, VOUT | 4 MOS (max Id = 110.2 uA) |
| `I_PMOS_MIR` | Wide-Swing PMOS Active Load | `bias_mirror` | MP_LD1, MP_LD2, R_BP_BLEED | N_MIR, VBP -> N_P1, N_P2 | 2 MOS (max Id = 110.2 uA) |

Key Inter-Stage Signal & Feedback Buses:
- `I_DIFF_TAIL` -> `I_CAS_STACK` via `N_SP / N_SN`
- `I_CAS_STACK` -> `I_PMOS_MIR` via `N_MIR / N_P1 / N_P2`

### 2.1 Module `I_DIFF_TAIL` — Input Pair & Tail Source
- **Role & Function:** `input_stage` — Input differential pair stacked on NMOS tail current source.
- **Port Interface:** Inputs: `VINP, VINN, VBN` | Outputs: `N_SP, N_SN` | Supplies: `VDD, VSS`
- **Devices:** MN_INP, MN_INN, MN_TAIL
- **Stage Operating Summary:** 3 active MOSFETs | Min Vds-Vdsat = 45.0 mV | Avg gm/Id = 16.9 1/V

### 2.2 Module `I_CAS_STACK` — NMOS/PMOS Cascode Shielding Stack
- **Role & Function:** `cascode_stage` — Dual NMOS/PMOS cascodes multiplying output impedance by gm*ro.
- **Port Interface:** Inputs: `N_SP, N_SN, VBNCAS, VBPCAS` | Outputs: `N_MIR, VOUT` | Supplies: `VDD, VSS`
- **Devices:** MN_CASP, MN_CASN, MP_CAS1, MP_CAS2
- **Stage Operating Summary:** 4 active MOSFETs | Min Vds-Vdsat = 66.0 mV | Avg gm/Id = 12.9 1/V

### 2.3 Module `I_PMOS_MIR` — Wide-Swing PMOS Active Load
- **Role & Function:** `bias_mirror` — Matched PMOS load mirror converting differential current to single-ended output.
- **Port Interface:** Inputs: `N_MIR, VBP` | Outputs: `N_P1, N_P2` | Supplies: `VDD, VSS`
- **Devices:** MP_LD1, MP_LD2, R_BP_BLEED
- **Stage Operating Summary:** 2 active MOSFETs | Min Vds-Vdsat = 40.5 mV | Avg gm/Id = 9.5 1/V

## 3. Target vs. Achieved Specifications & Multi-Corner Signoff

| Metric | Target | Achieved | Abs. Margin | Margin (%) | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `gain_db` | >= 55 dB | **51.8 dB** | -3.198 dB | -5.8% | FAIL |
| `ugbw_hz` | >= 80.00 MHz | **213.07 MHz** | 133.07 MHz | +166.3% | PASS |
| `phase_margin_deg` | >= 65 deg | **82.11 deg** | 17.11 deg | +26.3% | PASS |
| `p_dc_w` | <= 450.0 uW | **264.6 uW** | 185.4 uW | +41.2% | PASS |
| `v_swing_v` | >= 0.35 V | **0.9769 V** | 0.6269 V | +179.1% | PASS |
| `min_sat_margin_v` | >= 40.0 mV | **40.5 mV** | 0.5 mV | +1.2% | PASS |

## 4. Cadence ADE L / ViVA Result Graphs & Simulated Waveforms

Direct electrical verification graphs exported from Cadence Virtuoso ADE L / ViVA XL and live Spectre PSF data (including multi-corner PVT overlays where simulated).

### Figure 3: Cadence Virtuoso ADE L / ViVA Result Graph
*Authentic waveform graph exported directly from Cadence Virtuoso ADE L / ViVA XL (vb_adel_viva_09_telescopic_cascode.png).*

![Figure 3: Cadence Virtuoso ADE L / ViVA Result Graph](figures/vb_adel_viva_09_telescopic_cascode.png)

### Figure 4: Spectre AC Bode Magnitude & Phase Response
*Measured directly from live Spectre PSF ASCII AC simulation data with specification target lines.*

![Figure 4: Spectre AC Bode Magnitude & Phase Response](figures/bode_response.png)


## 5. Transistor Operating Points, Headroom & Manufacturability

Worst Pelgrom sigma_Vth: N/A mV | Worst Current Mismatch: N/A% | Est. Input-Referred Thermal Noise: N/A nV/sqrt(Hz)

| Device | Module | Region | Id | gm | gm/Id | gm*ro | Vds - Vdsat | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `MN_INP` | `I_DIFF_TAIL` | subthreshold | 110.2 uA | 2137.2 uS | 19.4 1/V | 29.1 | 103.3 mV | SAT OK |
| `MN_INN` | `I_DIFF_TAIL` | subthreshold | 110.2 uA | 2137.1 uS | 19.4 1/V | 29.1 | 103.2 mV | SAT OK |
| `MN_CASP` | `I_CAS_STACK` | saturation | 110.2 uA | 1882.4 uS | 17.1 1/V | 39.0 | 264.7 mV | SAT OK |
| `MN_CASN` | `I_CAS_STACK` | saturation | 110.2 uA | 1881.8 uS | 17.1 1/V | 38.8 | 260.0 mV | SAT OK |
| `MP_LD1` | `I_PMOS_MIR` | saturation | 110.2 uA | 1042.7 uS | 9.5 1/V | 12.8 | 40.5 mV | SAT OK |
| `MP_LD2` | `I_PMOS_MIR` | saturation | 110.2 uA | 1043.0 uS | 9.5 1/V | 12.8 | 40.7 mV | SAT OK |
| `MP_CAS1` | `I_CAS_STACK` | saturation | 110.2 uA | 961.9 uS | 8.7 1/V | 16.7 | 66.0 mV | SAT OK |
| `MP_CAS2` | `I_CAS_STACK` | saturation | 110.2 uA | 964.2 uS | 8.7 1/V | 17.5 | 70.7 mV | SAT OK |
| `MN_TAIL` | `I_DIFF_TAIL` | saturation | 220.5 uA | 2598.8 uS | 11.8 1/V | 14.6 | 45.0 mV | SAT OK |

### Figure 5: MOSFET Saturation Headroom (Vds - Vdsat) & gm/Id Dashboard
*Device-by-device saturation margin vs. spec threshold alongside inversion regime (gm/Id) and intrinsic gain (gm*ro).*

![Figure 5: MOSFET Saturation Headroom (Vds - Vdsat) & gm/Id Dashboard](figures/op_headroom.png)

## 6. Winning Device Sizing, Bound Audit & Next Engineering Actions

| Parameter | Initial | Winning Final | Change (%) | Bounds | Bound Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `w_in` | `16u` | **26.61u** | +66.3% | [400n, 100u] | INTERIOR |
| `l_in` | `180n` | **225n** | +25.0% | [60n, 2u] | INTERIOR |
| `w_ncas` | `16u` | **16u** | +0.0% | [400n, 100u] | INTERIOR |
| `w_pload` | `14u` | **17.5u** | +25.0% | [400n, 100u] | INTERIOR |
| `l_pload` | `250n` | **315n** | +26.0% | [60n, 2u] | INTERIOR |
| `w_pcas` | `14u` | **14u** | +0.0% | [400n, 100u] | INTERIOR |
| `w_tail` | `18u` | **18u** | +0.0% | [400n, 100u] | INTERIOR |
| `v_bn` | `520m` | **440m** | -15.4% | [250m, 850m] | INTERIOR |
| `v_bncas` | `780m` | **780m** | +0.0% | [450m, 1.05] | INTERIOR |
| `v_bpcas` | `450m` | **450m** | +0.0% | [200m, 800m] | INTERIOR |
| `v_bp` | `680m` | **680m** | +0.0% | [350m, 950m] | INTERIOR |

### Recommended Engineering Next Actions
- Close nominal hard-spec gap on `gain_db` (achieved 51.8 dB vs. target >= 55 dB).
- Tight nominal margin on `min_sat_margin_v` (+1.2% headroom) — consider corner-aware re-centering before layout freeze.

### Figure 6: Virtuoso Schematic Capture (c09_telescopic_cascode)
*Live Cadence Virtuoso schematic view of `c09_telescopic_cascode` (0 schCheck errors).*

![Figure 6: Virtuoso Schematic Capture (c09_telescopic_cascode)](figures/c09_telescopic_cascode.png)

### Figure 7: Virtuoso Schematic Capture (c09_telescopic_diff_in)
*Live Cadence Virtuoso schematic view of `c09_telescopic_diff_in` (0 schCheck errors).*

![Figure 7: Virtuoso Schematic Capture (c09_telescopic_diff_in)](figures/c09_telescopic_diff_in.png)

### Figure 8: Virtuoso Schematic Capture (c09_telescopic_pmos_load)
*Live Cadence Virtuoso schematic view of `c09_telescopic_pmos_load` (0 schCheck errors).*

![Figure 8: Virtuoso Schematic Capture (c09_telescopic_pmos_load)](figures/c09_telescopic_pmos_load.png)

---

# suite_09_telescopic_cascode — Iteration Log & Engineering Rationale

Total Optimization Iterations: 18 | Accepted Improvements: 8 (44%) | Post-Signoff Probes: 0 | Best Iteration: #14 (SVS = 0.0581)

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
| `smoke` | 1 | 1 | 4.8721 |
| `physics` | 17 | 7 | 0.0581 |

## 2. Complete Iteration-by-Iteration Change Table

| Iter | Phase | Targeted Metric | Parameter Changes | SVS | Delta SVS | Status | Engineering Rationale |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `smoke` | `fom_gbw_per_mw` | `l_in=180n; l_pload=250n; v_bn=520m; v_bncas=780m ...` | 4.8721 | baseline | **BEST** | Initial nominal baseline evaluation |
| 2 | `physics` | `min_sat_margin_v` | `v_bn: 520m -> 535m; v_bncas: 780m -> 885m; v_bp: 680m -> 685m; v_bpcas: 450m -> 435m` | 5.3307 | +0.4586 | **rejected** | Cascode stability/headroom skill: measured-Vth (Vtn=0.40V, Vtp=0.33V) bias stack centering |
| 3 | `physics` | `min_sat_margin_v` | `v_bn: 520m -> 485m` | 2.7797 | -2.0923 | **BEST** | MP_LD1 violates saturation (MP_LD1 left saturation: in triode (region=1, Vds=-0.1587, Vdsat=-0.2913).): relieve excess stack current (low... |
| 4 | `physics` | `min_sat_margin_v` | `v_bn: 485m -> 520m; v_bncas: 780m -> 885m; v_bp: 680m -> 685m; v_bpcas: 450m -> 435m` | 4.4549 | +1.6751 | **rejected** | Cascode stability/headroom skill: measured-Vth (Vtn=0.40V, Vtp=0.33V) bias stack centering |
| 5 | `physics` | `min_sat_margin_v` | `v_bn: 485m -> 440m` | 0.6520 | -2.1277 | **BEST** | MP_LD1 violates saturation (MP_LD1 left saturation: in triode (region=1, Vds=-0.1818, Vdsat=-0.2426).): relieve excess stack current (low... |
| 6 | `physics` | `min_sat_margin_v` | `v_bn: 440m -> 510m; v_bncas: 780m -> 885m; v_bpcas: 450m -> 430m` | 3.7108 | +3.0587 | **rejected** | Cascode stability/headroom skill: measured-Vth (Vtn=0.40V, Vtp=0.34V) bias stack centering |
| 7 | `physics` | `min_sat_margin_v` | `w_pload: 14u -> 17.5u` | 0.6511 | -0.0010 | **BEST** | MP_LD1 violates saturation (MP_LD1 saturation margin 29.6 mV < 40 mV.): relieve excess stack current (lower v_bn) or widen headroom-limit... |
| 8 | `physics` | `min_sat_margin_v` | `v_bn: 440m -> 510m; v_bncas: 780m -> 885m; v_bpcas: 450m -> 430m` | 2.9348 | +2.2838 | **rejected** | Cascode stability/headroom skill: measured-Vth (Vtn=0.40V, Vtp=0.34V) bias stack centering |
| 9 | `physics` | `min_sat_margin_v` | `w_in: 16u -> 20u` | 0.3873 | -0.2638 | **BEST** | MN_TAIL violates saturation (MN_TAIL saturation margin 17.8 mV < 40 mV.): relieve excess stack current (lower v_bn) or widen headroom-lim... |
| 10 | `physics` | `min_sat_margin_v` | `v_bn: 440m -> 510m; v_bncas: 780m -> 890m; v_bpcas: 450m -> 430m` | 3.3190 | +2.9317 | **rejected** | Cascode stability/headroom skill: measured-Vth (Vtn=0.41V, Vtp=0.34V) bias stack centering |
| 11 | `physics` | `min_sat_margin_v` | `w_in: 20u -> 24.58u` | 0.1546 | -0.2327 | **BEST** | MN_TAIL violates saturation (MN_TAIL saturation margin 28.1 mV < 40 mV.): relieve excess stack current (lower v_bn) or widen headroom-lim... |
| 12 | `physics` | `min_sat_margin_v` | `v_bn: 440m -> 510m; v_bncas: 780m -> 890m; v_bpcas: 450m -> 430m` | 3.6206 | +3.4660 | **rejected** | Cascode stability/headroom skill: measured-Vth (Vtn=0.41V, Vtp=0.34V) bias stack centering |
| 13 | `physics` | `min_sat_margin_v` | `w_in: 24.58u -> 26.61u` | 0.0837 | -0.0709 | **BEST** | MN_TAIL violates saturation (MN_TAIL saturation margin 37.2 mV < 40 mV.): relieve excess stack current (lower v_bn) or widen headroom-lim... |
| 14 | `physics` | `gain_db` | `l_in: 180n -> 225n; l_pload: 250n -> 315n` | 0.0581 | -0.0256 | **BEST** | Coupled gain skill: co-lengthen (l_in, l_pload) by 1.25x (+4.6 dB needed) to raise NMOS+PMOS ro |
| 15 | `physics` | `gain_db` | `l_in: 225n -> 265n; l_pload: 315n -> 370n` | 0.0608 | +0.0027 | **rejected** | Coupled gain skill: co-lengthen (l_in, l_pload) by 1.18x (+3.2 dB needed) to raise NMOS+PMOS ro |
| 16 | `physics` | `gain_db` | `l_pload: 315n -> 365n` | 0.0729 | +0.0147 | **rejected** | Coupled gain skill: lengthen load l_pload to boost gain without increasing input capacitance |
| 17 | `physics` | `gain_db` | `l_in: 225n -> 280n` | 0.0910 | +0.0329 | **rejected** | gain_db below target (51.80 vs 55.0): increase channel length L to boost output resistance ro = 1/gds (intrinsic gain gm/gds), or widen i... |
| 18 | `physics` | `gain_db` | `l_in: 225n -> 125n` | 0.0924 | +0.0342 | **rejected** | gain_db below target (51.80 vs 55.0): increase channel length L to boost output resistance ro = 1/gds (intrinsic gain gm/gds), or widen i... |

## 3. Accepted Milestone Engineering Walkthrough

### Iteration 1 (SVS = 4.8721, Hard Specs Passed: 3/6)
- **Targeted Metric:** `fom_gbw_per_mw`
- **Parameter Update:** `l_in`: `init` -> `180n`, `l_pload`: `init` -> `250n`, `v_bn`: `init` -> `520m`, `v_bncas`: `init` -> `780m`, `v_bp`: `init` -> `680m`, `v_bpcas`: `init` -> `450m`
- **Rationale:** Initial nominal baseline evaluation
- **Remaining Gaps:** `gain_db` (40.28 dB vs >= 55 dB), `p_dc_w` (581.1 uW vs <= 450.0 uW), `min_sat_margin_v` (-132.5 mV vs >= 40.0 mV)

### Iteration 3 (SVS = 2.7797, Hard Specs Passed: 3/6)
- **Targeted Metric:** `min_sat_margin_v`
- **Parameter Update:** `v_bn`: `520m` -> `485m`
- **Rationale:** MP_LD1 violates saturation (MP_LD1 left saturation: in triode (region=1, Vds=-0.1587, Vdsat=-0.2913).): relieve excess stack current (lower v_bn) or widen headroom-limited device to restore Vds - Vdsat >= 50 mV. (v_bn: 520m -> 485m)
- **Remaining Gaps:** `gain_db` (43.09 dB vs >= 55 dB), `p_dc_w` (470.5 uW vs <= 450.0 uW), `min_sat_margin_v` (-60.7 mV vs >= 40.0 mV)

### Iteration 5 (SVS = 0.6520, Hard Specs Passed: 4/6)
- **Targeted Metric:** `min_sat_margin_v`
- **Parameter Update:** `v_bn`: `485m` -> `440m`
- **Rationale:** MP_LD1 violates saturation (MP_LD1 left saturation: in triode (region=1, Vds=-0.1818, Vdsat=-0.2426).): relieve excess stack current (lower v_bn) or widen headroom-limited device to restore Vds - Vdsat >= 50 mV. (v_bn: 485m -> 440m)
- **Remaining Gaps:** `gain_db` (49.71 dB vs >= 55 dB), `min_sat_margin_v` (17.8 mV vs >= 40.0 mV)

### Iteration 7 (SVS = 0.6511, Hard Specs Passed: 4/6)
- **Targeted Metric:** `min_sat_margin_v`
- **Parameter Update:** `w_pload`: `14u` -> `17.5u`
- **Rationale:** MP_LD1 violates saturation (MP_LD1 saturation margin 29.6 mV < 40 mV.): relieve excess stack current (lower v_bn) or widen headroom-limited device to restore Vds - Vdsat >= 50 mV. (w_pload: 14u -> 17.5u)
- **Remaining Gaps:** `gain_db` (49.74 dB vs >= 55 dB), `min_sat_margin_v` (17.8 mV vs >= 40.0 mV)

### Iteration 9 (SVS = 0.3873, Hard Specs Passed: 4/6)
- **Targeted Metric:** `min_sat_margin_v`
- **Parameter Update:** `w_in`: `16u` -> `20u`
- **Rationale:** MN_TAIL violates saturation (MN_TAIL saturation margin 17.8 mV < 40 mV.): relieve excess stack current (lower v_bn) or widen headroom-limited device to restore Vds - Vdsat >= 50 mV. (w_in: 16u -> 20u)
- **Remaining Gaps:** `gain_db` (50.05 dB vs >= 55 dB), `min_sat_margin_v` (28.1 mV vs >= 40.0 mV)

### Iteration 11 (SVS = 0.1546, Hard Specs Passed: 4/6)
- **Targeted Metric:** `min_sat_margin_v`
- **Parameter Update:** `w_in`: `20u` -> `24.58u`
- **Rationale:** MN_TAIL violates saturation (MN_TAIL saturation margin 28.1 mV < 40 mV.): relieve excess stack current (lower v_bn) or widen headroom-limited device to restore Vds - Vdsat >= 50 mV. (w_in: 20u -> 24.58u)
- **Remaining Gaps:** `gain_db` (50.31 dB vs >= 55 dB), `min_sat_margin_v` (37.2 mV vs >= 40.0 mV)

### Iteration 13 (SVS = 0.0837, Hard Specs Passed: 5/6)
- **Targeted Metric:** `min_sat_margin_v`
- **Parameter Update:** `w_in`: `24.58u` -> `26.61u`
- **Rationale:** MN_TAIL violates saturation (MN_TAIL saturation margin 37.2 mV < 40 mV.): relieve excess stack current (lower v_bn) or widen headroom-limited device to restore Vds - Vdsat >= 50 mV. (w_in: 24.58u -> 26.61u)
- **Remaining Gaps:** `gain_db` (50.4 dB vs >= 55 dB)

### Iteration 14 (SVS = 0.0581, Hard Specs Passed: 5/6)
- **Targeted Metric:** `gain_db`
- **Parameter Update:** `l_in`: `180n` -> `225n`, `l_pload`: `250n` -> `315n`
- **Rationale:** Coupled gain skill: co-lengthen (l_in, l_pload) by 1.25x (+4.6 dB needed) to raise NMOS+PMOS ro
- **Remaining Gaps:** `gain_db` (51.8 dB vs >= 55 dB)

## 4. Key Trade-Offs Observed in Rejected Probes

- **Iter 2 (`min_sat_margin_v`):** Moving `v_bn` (520m -> 535m), `v_bncas` (780m -> 885m), `v_bp` (680m -> 685m) regressed SVS to 5.3307 — Cascode stability/headroom skill: measured-Vth (Vtn=0.40V, Vtp=0.33V) bias stack centering
- **Iter 4 (`min_sat_margin_v`):** Moving `v_bn` (485m -> 520m), `v_bncas` (780m -> 885m), `v_bp` (680m -> 685m) regressed SVS to 4.4549 — Cascode stability/headroom skill: measured-Vth (Vtn=0.40V, Vtp=0.33V) bias stack centering
- **Iter 6 (`min_sat_margin_v`):** Moving `v_bn` (440m -> 510m), `v_bncas` (780m -> 885m), `v_bpcas` (450m -> 430m) regressed SVS to 3.7108 — Cascode stability/headroom skill: measured-Vth (Vtn=0.40V, Vtp=0.34V) bias stack centering
- **Iter 8 (`min_sat_margin_v`):** Moving `v_bn` (440m -> 510m), `v_bncas` (780m -> 885m), `v_bpcas` (450m -> 430m) regressed SVS to 2.9348 — Cascode stability/headroom skill: measured-Vth (Vtn=0.40V, Vtp=0.34V) bias stack centering
- **Iter 10 (`min_sat_margin_v`):** Moving `v_bn` (440m -> 510m), `v_bncas` (780m -> 890m), `v_bpcas` (450m -> 430m) regressed SVS to 3.3190 — Cascode stability/headroom skill: measured-Vth (Vtn=0.41V, Vtp=0.34V) bias stack centering
