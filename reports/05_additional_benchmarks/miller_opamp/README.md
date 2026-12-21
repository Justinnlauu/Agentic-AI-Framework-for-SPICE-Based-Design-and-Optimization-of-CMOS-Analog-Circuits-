# tier2_miller_opamp — Circuit Summary & Verification Report

Status: NEAR-PASS / PARTIAL (SVS = 0.0116) | Topology: miller_opamp_2stage (tier2, D = 10) | Process: 65 nm CMOS GP | Generated: 2026-12-21 11:43 UTC

## 1. Executive Verification & Figure-of-Merit Scorecard

| Key Performance Indicator | Value |
| :--- | :--- |
| Nominal Spec Signoff | NEAR-PASS / PARTIAL (SVS = 0.0116) |
| Evaluations to Best Design | Iteration #13 / 25 total evaluations |
| SVS Convergence (Init -> Best) | 4.6815 -> 0.0116 |
| Worst-Case Saturation Margin (Vds - Vdsat) | 75.6 mV |
| Total Active Gate Area (W*L) | 51.67 um^2 |
| Multi-Corner PVT Verification | 1 / 3 PVT corners PASS |
| Small-Signal FoM (FoM_S = UGBW*CL/IDD) | 355.6 MHz*pF/mA (at CL=1 pF) |

## 2. Modular Circuit Architecture & Per-Module Schematic Breakdown

Architecture: Two-Stage Miller Op-Amp (3-Module Hierarchical Architecture)
Modularity Gate: Recommended modular hierarchy (tier2, 7 devices, D=10): separating into functional stages improves schematic readability, per-stage debugging, and reuse.

### Figure 1: Modular Circuit Architecture & Signal Flow
*Two-Stage Miller Op-Amp (3-Module Hierarchical Architecture) decomposed into 3 functional block(s).*

![Figure 1: Modular Circuit Architecture & Signal Flow](figures/topology_diagram.png)

### Figure 2: Virtuoso Top-Level Hierarchical Schematic (vb_mod_miller_top)
*Live Cadence Virtuoso top-level schematic instantiating all 3 modular sub-blocks left-to-right (0 schCheck errors).*

![Figure 2: Virtuoso Top-Level Hierarchical Schematic (vb_mod_miller_top)](figures/vb_mod_miller_top.png)

| Module Instance | Functional Block | Role | Devices | Interface (In -> Out) | Active Devices / Bias Current |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `I_DIFF_IN` | Stage 1: Differential Input & Active Mirror | `input_stage` | MN_INP, MN_INN, MP_LD1, MP_LD2, MN_TAIL | VINP, VINN, VBN -> VOUT1 | 5 MOS (max Id = 94.4 uA) |
| `I_COMP` | Miller RC Compensation Network | `compensation` | C_C, R_Z | IN_COMP -> OUT_COMP | Passive (2 elems) |
| `I_CS_OUT` | Stage 2: Class-A CS Output Stage | `gain_stage` | MP_OUT, MN_OUT | VIN_STG2, VBN -> VOUT | 2 MOS (max Id = 138.5 uA) |

Key Inter-Stage Signal & Feedback Buses:
- `I_DIFF_IN` -> `I_CS_OUT` via `N_STG1`
- `I_DIFF_IN` -> `I_COMP` via `N_STG1`
- `I_COMP` -> `I_CS_OUT` via `VOUT (Miller fb)`

### 2.1 Module `I_DIFF_IN` — Stage 1: Differential Input & Active Mirror
- **Role & Function:** `input_stage` — High-gm NMOS differential pair with PMOS current-mirror load and tail current source.
- **Port Interface:** Inputs: `VINP, VINN, VBN` | Outputs: `VOUT1` | Supplies: `VDD, VSS`
- **Devices:** MN_INP, MN_INN, MP_LD1, MP_LD2, MN_TAIL
- **Stage Operating Summary:** 5 active MOSFETs | Min Vds-Vdsat = 75.6 mV | Avg gm/Id = 12.4 1/V

### Figure 3: Module I_DIFF_IN Virtuoso Schematic — Stage 1: Differential Input & Active Mirror (vb_mod_miller_diff_in)
*Live Cadence Virtuoso schematic of `vb_mod_miller_diff_in` (MN_INP, MN_INN, MP_LD1, MP_LD2, MN_TAIL, 0 schCheck errors).*

![Figure 3: Module I_DIFF_IN Virtuoso Schematic — Stage 1: Differential Input & Active Mirror (vb_mod_miller_diff_in)](figures/vb_mod_miller_diff_in.png)

### 2.2 Module `I_COMP` — Miller RC Compensation Network
- **Role & Function:** `compensation` — Pole-splitting capacitance Cc with RHP-zero nulling resistor Rz.
- **Port Interface:** Inputs: `IN_COMP` | Outputs: `OUT_COMP` | Supplies: `None (passive)`
- **Devices:** C_C, R_Z

### Figure 4: Module I_COMP Virtuoso Schematic — Miller RC Compensation Network (vb_mod_miller_comp)
*Live Cadence Virtuoso schematic of `vb_mod_miller_comp` (C_C, R_Z, 0 schCheck errors).*

![Figure 4: Module I_COMP Virtuoso Schematic — Miller RC Compensation Network (vb_mod_miller_comp)](figures/vb_mod_miller_comp.png)

### 2.3 Module `I_CS_OUT` — Stage 2: Class-A CS Output Stage
- **Role & Function:** `gain_stage` — PMOS common-source output gain stage with NMOS active bias sink for rail-to-rail swing.
- **Port Interface:** Inputs: `VIN_STG2, VBN` | Outputs: `VOUT` | Supplies: `VDD, VSS`
- **Devices:** MP_OUT, MN_OUT
- **Stage Operating Summary:** 2 active MOSFETs | Min Vds-Vdsat = 300.7 mV | Avg gm/Id = 11.1 1/V

### Figure 5: Module I_CS_OUT Virtuoso Schematic — Stage 2: Class-A CS Output Stage (vb_mod_miller_cs_out)
*Live Cadence Virtuoso schematic of `vb_mod_miller_cs_out` (MP_OUT, MN_OUT, 0 schCheck errors).*

![Figure 5: Module I_CS_OUT Virtuoso Schematic — Stage 2: Class-A CS Output Stage (vb_mod_miller_cs_out)](figures/vb_mod_miller_cs_out.png)

## 3. Target vs. Achieved Specifications & Multi-Corner Signoff

| Metric | Target | Achieved | Abs. Margin | Margin (%) | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `gain_db` | >= 60 dB | **59.3 dB** | -0.6971 dB | -1.2% | FAIL |
| `ugbw_hz` | >= 50.00 MHz | **82.84 MHz** | 32.84 MHz | +65.7% | PASS |
| `phase_margin_deg` | >= 60 deg | **60.75 deg** | 0.7518 deg | +1.3% | PASS |
| `p_dc_w` | <= 600.0 uW | **279.5 uW** | 320.5 uW | +53.4% | PASS |
| `v_swing_v` | >= 0.7 V | **0.9632 V** | 0.2632 V | +37.6% | PASS |
| `min_sat_margin_v` | >= 50.0 mV | **75.6 mV** | 25.6 mV | +51.3% | PASS |

### Multi-Corner & Golden +aps Electrical Verification Matrix

| Corner / Mode | gain_db | ugbw_hz | phase_margin_deg | p_dc_w | Min Vds-Vdsat | SVS | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `tt_aps` | 59.3 dB | 82.84 MHz | 60.75 deg | 300.0 uW | 75.6 mV | 0.0116 | FAIL |
| `ss_85C` | 58.3 dB | 64.65 MHz | 55.16 deg | 200.0 uW | 59.7 mV | 0.1090 | FAIL |
| `ff_m40C` | 60.37 dB | 111.53 MHz | 67.14 deg | 300.0 uW | 98.3 mV | 0.0000 | PASS |

## 4. Cadence ADE L / ViVA Result Graphs & Simulated Waveforms

Direct electrical verification graphs exported from Cadence Virtuoso ADE L / ViVA XL and live Spectre PSF data (including multi-corner PVT overlays where simulated).

### Figure 6: Cadence Virtuoso ADE L / ViVA Result Graph
*Authentic waveform graph exported directly from Cadence Virtuoso ADE L / ViVA XL (vb_adel_viva_miller_bode.png).*

![Figure 6: Cadence Virtuoso ADE L / ViVA Result Graph](figures/vb_adel_viva_miller_bode.png)

### Figure 7: Multi-Corner PVT Spectre AC Bode Overlay (tt / 27C (+aps), ss / 85C, ff / -40C)
*Measured directly from live Spectre PSF ASCII AC simulation data with specification target lines.*

![Figure 7: Multi-Corner PVT Spectre AC Bode Overlay (tt / 27C (+aps), ss / 85C, ff / -40C)](figures/bode_response.png)


## 5. Transistor Operating Points, Headroom & Manufacturability

Worst Pelgrom sigma_Vth: N/A mV | Worst Current Mismatch: N/A% | Est. Input-Referred Thermal Noise: N/A nV/sqrt(Hz)

| Device | Module | Region | Id | gm | gm/Id | gm*ro | Vds - Vdsat | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `MN_INP` | `I_DIFF_IN` | saturation | 47.2 uA | 717.8 uS | 15.2 1/V | 66.9 | 424.3 mV | SAT OK |
| `MN_INN` | `I_DIFF_IN` | saturation | 47.2 uA | 717.9 uS | 15.2 1/V | 66.9 | 424.8 mV | SAT OK |
| `MP_LD1` | `I_DIFF_IN` | saturation | 47.2 uA | 447.0 uS | 9.5 1/V | 49.4 | 298.7 mV | SAT OK |
| `MP_LD2` | `I_DIFF_IN` | saturation | 47.2 uA | 447.0 uS | 9.5 1/V | 49.3 | 298.2 mV | SAT OK |
| `MN_TAIL` | `I_DIFF_IN` | saturation | 94.4 uA | 1201.4 uS | 12.7 1/V | 25.7 | 75.6 mV | SAT OK |
| `MP_OUT` | `I_CS_OUT` | saturation | 138.5 uA | 1318.2 uS | 9.5 1/V | 50.3 | 300.7 mV | SAT OK |
| `MN_OUT` | `I_CS_OUT` | saturation | 138.5 uA | 1745.2 uS | 12.6 1/V | 71.2 | 598.2 mV | SAT OK |

### Figure 8: MOSFET Saturation Headroom (Vds - Vdsat) & gm/Id Dashboard
*Device-by-device saturation margin vs. spec threshold alongside inversion regime (gm/Id) and intrinsic gain (gm*ro).*

![Figure 8: MOSFET Saturation Headroom (Vds - Vdsat) & gm/Id Dashboard](figures/op_headroom.png)

## 6. Winning Device Sizing, Bound Audit & Next Engineering Actions

| Parameter | Initial | Winning Final | Change (%) | Bounds | Bound Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `w_in` | `12u` | **12u** | +0.0% | [400n, 100u] | INTERIOR |
| `l_in` | `180n` | **530n** | +194.4% | [60n, 2u] | INTERIOR |
| `w_load` | `10u` | **10u** | +0.0% | [400n, 100u] | INTERIOR |
| `l_load` | `250n` | **475n** | +90.0% | [60n, 2u] | INTERIOR |
| `w_tail` | `14u` | **14u** | +0.0% | [400n, 100u] | INTERIOR |
| `w_out_p` | `24u` | **30u** | +25.0% | [400n, 120u] | INTERIOR |
| `w_out_n` | `18u` | **18u** | +0.0% | [400n, 120u] | INTERIOR |
| `c_c` | `1p` | **1p** | +0.0% | [100f, 10p] | INTERIOR |
| `r_z` | `1.5k` | **1.5k** | +0.0% | [100, 20k] | INTERIOR |
| `v_bn` | `550m` | **420m** | -23.6% | [250m, 900m] | INTERIOR |

### Recommended Engineering Next Actions
- Close nominal hard-spec gap on `gain_db` (achieved 59.3 dB vs. target >= 60 dB).
- Tight nominal margin on `phase_margin_deg` (+1.3% headroom) — consider corner-aware re-centering before layout freeze.
- PVT corner tightening needed on `tt_aps` (SVS=0.0116), `ss_85C` (SVS=0.1090); run corner-aware optimization targeting worst-case slow/hot (`ss/85C`) gain & phase margin.

---

# tier2_miller_opamp — Iteration Log & Engineering Rationale

Total Optimization Iterations: 25 | Accepted Improvements: 9 (36%) | Post-Signoff Probes: 0 | Best Iteration: #13 (SVS = 0.0116)

## 1. Convergence & Parameter Evolution Overview

### Figure 1: Optimization SVS Convergence & Spec Compliance Margins
*Closed-loop trajectory across 25 evaluations and final hard specification margins.*

![Figure 1: Optimization SVS Convergence & Spec Compliance Margins](figures/svs_convergence.png)

### Figure 2: Design Parameter Evolution Across Iterations
*Normalized trajectory (% of parameter bounds) of the top varied sizing and bias variables across closed-loop optimization.*

![Figure 2: Design Parameter Evolution Across Iterations](figures/param_trajectory.png)

### Phase-by-Phase Strategy Efficiency

| Phase | Evals | Accepted (Best) | Best SVS Reached |
| :--- | :--- | :--- | :--- |
| `smoke` | 1 | 1 | 4.6815 |
| `physics` | 24 | 8 | 0.0116 |

## 2. Complete Iteration-by-Iteration Change Table

| Iter | Phase | Targeted Metric | Parameter Changes | SVS | Delta SVS | Status | Engineering Rationale |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `smoke` | `fom_gbw_per_mw` | `c_c=1p; l_in=180n; l_load=250n; r_z=1.5k ...` | 4.6815 | baseline | **BEST** | Initial nominal baseline evaluation |
| 2 | `physics` | `min_sat_margin_v` | `v_bn: 550m -> 515m` | 3.3794 | -1.3021 | **BEST** | MN_TAIL violates saturation (MN_TAIL left saturation: in triode (region=1, Vds=0.1386, Vdsat=0.1996).): relieve excess stack current (low... |
| 3 | `physics` | `min_sat_margin_v` | `v_bn: 515m -> 455m` | 0.8269 | -2.5525 | **BEST** | MN_TAIL violates saturation (MN_TAIL left saturation: in triode (region=1, Vds=0.1529, Vdsat=0.1768).): relieve excess stack current (low... |
| 4 | `physics` | `min_sat_margin_v` | `v_bn: 455m -> 420m` | 0.3827 | -0.4442 | **BEST** | MN_TAIL violates saturation (MN_TAIL saturation margin 46.3 mV < 50 mV.): relieve excess stack current (lower v_bn) or widen headroom-lim... |
| 5 | `physics` | `gain_db` | `l_in: 180n -> 250n; l_load: 250n -> 350n` | 0.4462 | +0.0635 | **rejected** | Coupled gain skill: co-lengthen (l_in, l_load) by 1.40x (+8.3 dB needed) to raise NMOS+PMOS ro |
| 6 | `physics` | `gain_db` | `l_load: 250n -> 325n` | 0.4168 | +0.0341 | **rejected** | Coupled gain skill: lengthen load l_load to boost gain without increasing input capacitance |
| 7 | `physics` | `v_swing_v` | `w_out_p: 24u -> 30u` | 0.1180 | -0.2647 | **BEST** | v_swing_v missed target (0.5286 vs 0.7): widen output/mirror devices to lower Vov/Vdsat headroom, adjust L to balance ro vs Vdsat, and ce... |
| 8 | `physics` | `gain_db` | `l_in: 180n -> 250n; l_load: 250n -> 345n` | 0.0697 | -0.0483 | **BEST** | Coupled gain skill: co-lengthen (l_in, l_load) by 1.39x (+7.1 dB needed) to raise NMOS+PMOS ro |
| 9 | `physics` | `gain_db` | `l_in: 250n -> 305n; l_load: 345n -> 425n` | 0.0350 | -0.0347 | **BEST** | Coupled gain skill: co-lengthen (l_in, l_load) by 1.23x (+4.2 dB needed) to raise NMOS+PMOS ro |
| 10 | `physics` | `gain_db` | `l_in: 305n -> 340n; l_load: 425n -> 475n` | 0.0376 | +0.0027 | **rejected** | Coupled gain skill: co-lengthen (l_in, l_load) by 1.12x (+2.1 dB needed) to raise NMOS+PMOS ro |
| 11 | `physics` | `gain_db` | `l_load: 425n -> 475n` | 0.0475 | +0.0126 | **rejected** | Coupled gain skill: lengthen load l_load to boost gain without increasing input capacitance |
| 12 | `physics` | `gain_db` | `l_in: 305n -> 475n` | 0.0278 | -0.0071 | **BEST** | gain_db below target (57.90 vs 60.0): increase channel length L to boost output resistance ro = 1/gds (intrinsic gain gm/gds), or widen i... |
| 13 | `physics` | `gain_db` | `l_in: 475n -> 530n; l_load: 425n -> 475n` | 0.0116 | -0.0162 | **BEST** | Coupled gain skill: co-lengthen (l_in, l_load) by 1.12x (+1.7 dB needed) to raise NMOS+PMOS ro |
| 14 | `physics` | `gain_db` | `l_in: 530n -> 595n; l_load: 475n -> 530n` | 0.0625 | +0.0508 | **rejected** | Coupled gain skill: co-lengthen (l_in, l_load) by 1.12x (+0.7 dB needed) to raise NMOS+PMOS ro |
| 15 | `physics` | `gain_db` | `l_load: 475n -> 530n` | 0.0727 | +0.0611 | **rejected** | Coupled gain skill: lengthen load l_load to boost gain without increasing input capacitance |
| 16 | `physics` | `gain_db` | `l_in: 530n -> 820n` | 0.0131 | +0.0015 | **rejected** | gain_db below target (59.30 vs 60.0): increase channel length L to boost output resistance ro = 1/gds (intrinsic gain gm/gds), or widen i... |
| 17 | `physics` | `gain_db` | `l_in: 530n -> 290n` | 0.0522 | +0.0406 | **rejected** | gain_db below target (59.30 vs 60.0): increase channel length L to boost output resistance ro = 1/gds (intrinsic gain gm/gds), or widen i... |
| 18 | `physics` | `gain_db` | `l_load: 475n -> 675n` | 0.2575 | +0.2459 | **rejected** | gain_db below target (59.30 vs 60.0): increase channel length L to boost output resistance ro = 1/gds (intrinsic gain gm/gds), or widen i... |
| 19 | `physics` | `gain_db` | `l_load: 475n -> 725n` | 0.3108 | +0.2991 | **rejected** | gain_db below target (59.30 vs 60.0): increase channel length L to boost output resistance ro = 1/gds (intrinsic gain gm/gds), or widen i... |
| 20 | `physics` | `gain_db` | `l_load: 475n -> 735n` | 0.3209 | +0.3093 | **rejected** | gain_db below target (59.30 vs 60.0): increase channel length L to boost output resistance ro = 1/gds (intrinsic gain gm/gds), or widen i... |
| 21 | `physics` | `gain_db` | `w_in: 12u -> 15u` | 0.0132 | +0.0016 | **rejected** | gain_db below target (59.30 vs 60.0): increase channel length L to boost output resistance ro = 1/gds (intrinsic gain gm/gds), or widen i... |
| 22 | `physics` | `gain_db` | `w_in: 12u -> 18.6u` | 0.0269 | +0.0153 | **rejected** | gain_db below target (59.30 vs 60.0): increase channel length L to boost output resistance ro = 1/gds (intrinsic gain gm/gds), or widen i... |
| 23 | `physics` | `gain_db` | `v_bn: 420m -> 390m` | 0.0857 | +0.0741 | **rejected** | gain_db below target (59.30 vs 60.0): increase channel length L to boost output resistance ro = 1/gds (intrinsic gain gm/gds), or widen i... |
| 24 | `physics` | `gain_db` | `v_bn: 420m -> 360m` | 0.2995 | +0.2879 | **rejected** | gain_db below target (59.30 vs 60.0): increase channel length L to boost output resistance ro = 1/gds (intrinsic gain gm/gds), or widen i... |
| 25 | `physics` | `gain_db` | `l_in: 530n -> 450n` | 0.0129 | +0.0013 | **rejected** | Reverse probe on l_in: gain_db below target (59.30 vs 60.0): increase channel length L to boost output resistance ro = 1/gds (intrinsic g... |

## 3. Accepted Milestone Engineering Walkthrough

### Iteration 1 (SVS = 4.6815, Hard Specs Passed: 2/6)
- **Targeted Metric:** `fom_gbw_per_mw`
- **Parameter Update:** `c_c`: `init` -> `1p`, `l_in`: `init` -> `180n`, `l_load`: `init` -> `250n`, `r_z`: `init` -> `1.5k`, `v_bn`: `init` -> `550m`, `w_in`: `init` -> `12u`
- **Rationale:** Initial nominal baseline evaluation
- **Remaining Gaps:** `gain_db` (29.47 dB vs >= 60 dB), `p_dc_w` (1.411 mW vs <= 600.0 uW), `v_swing_v` (0.2791 V vs >= 0.7 V), `min_sat_margin_v` (-61.0 mV vs >= 50.0 mV)

### Iteration 2 (SVS = 3.3794, Hard Specs Passed: 2/6)
- **Targeted Metric:** `min_sat_margin_v`
- **Parameter Update:** `v_bn`: `550m` -> `515m`
- **Rationale:** MN_TAIL violates saturation (MN_TAIL left saturation: in triode (region=1, Vds=0.1386, Vdsat=0.1996).): relieve excess stack current (lower v_bn) or widen headroom-limited device to restore Vds - Vdsat >= 50 mV. (v_bn: 550m -> 515m)
- **Remaining Gaps:** `gain_db` (34.94 dB vs >= 60 dB), `p_dc_w` (1.160 mW vs <= 600.0 uW), `v_swing_v` (0.3137 V vs >= 0.7 V), `min_sat_margin_v` (-23.8 mV vs >= 50.0 mV)

### Iteration 3 (SVS = 0.8269, Hard Specs Passed: 2/6)
- **Targeted Metric:** `min_sat_margin_v`
- **Parameter Update:** `v_bn`: `515m` -> `455m`
- **Rationale:** MN_TAIL violates saturation (MN_TAIL left saturation: in triode (region=1, Vds=0.1529, Vdsat=0.1768).): relieve excess stack current (lower v_bn) or widen headroom-limited device to restore Vds - Vdsat >= 50 mV. (v_bn: 515m -> 455m)
- **Remaining Gaps:** `gain_db` (48.01 dB vs >= 60 dB), `p_dc_w` (699.1 uW vs <= 600.0 uW), `v_swing_v` (0.4292 V vs >= 0.7 V), `min_sat_margin_v` (46.3 mV vs >= 50.0 mV)

### Iteration 4 (SVS = 0.3827, Hard Specs Passed: 4/6)
- **Targeted Metric:** `min_sat_margin_v`
- **Parameter Update:** `v_bn`: `455m` -> `420m`
- **Rationale:** MN_TAIL violates saturation (MN_TAIL saturation margin 46.3 mV < 50 mV.): relieve excess stack current (lower v_bn) or widen headroom-limited device to restore Vds - Vdsat >= 50 mV. (v_bn: 455m -> 420m)
- **Remaining Gaps:** `gain_db` (51.73 dB vs >= 60 dB), `v_swing_v` (0.5286 V vs >= 0.7 V)

### Iteration 7 (SVS = 0.1180, Hard Specs Passed: 5/6)
- **Targeted Metric:** `v_swing_v`
- **Parameter Update:** `w_out_p`: `24u` -> `30u`
- **Rationale:** v_swing_v missed target (0.5286 vs 0.7): widen output/mirror devices to lower Vov/Vdsat headroom, adjust L to balance ro vs Vdsat, and center quiescent Vout near VDD/2. (w_out_p: 24u -> 30u)
- **Remaining Gaps:** `gain_db` (52.92 dB vs >= 60 dB)

### Iteration 8 (SVS = 0.0697, Hard Specs Passed: 5/6)
- **Targeted Metric:** `gain_db`
- **Parameter Update:** `l_in`: `180n` -> `250n`, `l_load`: `250n` -> `345n`
- **Rationale:** Coupled gain skill: co-lengthen (l_in, l_load) by 1.39x (+7.1 dB needed) to raise NMOS+PMOS ro
- **Remaining Gaps:** `gain_db` (55.82 dB vs >= 60 dB)

### Iteration 9 (SVS = 0.0350, Hard Specs Passed: 5/6)
- **Targeted Metric:** `gain_db`
- **Parameter Update:** `l_in`: `250n` -> `305n`, `l_load`: `345n` -> `425n`
- **Rationale:** Coupled gain skill: co-lengthen (l_in, l_load) by 1.23x (+4.2 dB needed) to raise NMOS+PMOS ro
- **Remaining Gaps:** `gain_db` (57.9 dB vs >= 60 dB)

### Iteration 12 (SVS = 0.0278, Hard Specs Passed: 5/6)
- **Targeted Metric:** `gain_db`
- **Parameter Update:** `l_in`: `305n` -> `475n`
- **Rationale:** gain_db below target (57.90 vs 60.0): increase channel length L to boost output resistance ro = 1/gds (intrinsic gain gm/gds), or widen input stage for higher gm. (l_in: 305n -> 475n)
- **Remaining Gaps:** `gain_db` (58.33 dB vs >= 60 dB)

### Iteration 13 (SVS = 0.0116, Hard Specs Passed: 5/6)
- **Targeted Metric:** `gain_db`
- **Parameter Update:** `l_in`: `475n` -> `530n`, `l_load`: `425n` -> `475n`
- **Rationale:** Coupled gain skill: co-lengthen (l_in, l_load) by 1.12x (+1.7 dB needed) to raise NMOS+PMOS ro
- **Remaining Gaps:** `gain_db` (59.3 dB vs >= 60 dB)

## 4. Key Trade-Offs Observed in Rejected Probes

- **Iter 5 (`gain_db`):** Moving `l_in` (180n -> 250n), `l_load` (250n -> 350n) regressed SVS to 0.4462 — Coupled gain skill: co-lengthen (l_in, l_load) by 1.40x (+8.3 dB needed) to raise NMOS+PMOS ro
- **Iter 6 (`gain_db`):** Moving `l_load` (250n -> 325n) regressed SVS to 0.4168 — Coupled gain skill: lengthen load l_load to boost gain without increasing input capacitance
- **Iter 10 (`gain_db`):** Moving `l_in` (305n -> 340n), `l_load` (425n -> 475n) regressed SVS to 0.0376 — Coupled gain skill: co-lengthen (l_in, l_load) by 1.12x (+2.1 dB needed) to raise NMOS+PMOS ro
- **Iter 11 (`gain_db`):** Moving `l_load` (425n -> 475n) regressed SVS to 0.0475 — Coupled gain skill: lengthen load l_load to boost gain without increasing input capacitance
- **Iter 14 (`gain_db`):** Moving `l_in` (530n -> 595n), `l_load` (475n -> 530n) regressed SVS to 0.0625 — Coupled gain skill: co-lengthen (l_in, l_load) by 1.12x (+0.7 dB needed) to raise NMOS+PMOS ro
