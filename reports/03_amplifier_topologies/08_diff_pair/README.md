# suite_08_diff_pair — Circuit Summary & Verification Report

Status: CONVERGED (ALL HARD SPECS PASSED) | Topology: diff_pair_5t (tier1, D = 7) | Process: 65 nm CMOS GP | Generated: 2026-12-23 12:05 UTC

## 1. Executive Verification & Figure-of-Merit Scorecard

| Key Performance Indicator | Value |
| :--- | :--- |
| Nominal Spec Signoff | CONVERGED (ALL HARD SPECS PASSED) |
| Evaluations to Best Design | Iteration #8 / 8 total evaluations |
| SVS Convergence (Init -> Best) | 3.0789 -> 0.0000 |
| Worst-Case Saturation Margin (Vds - Vdsat) | 101.7 mV |
| Total Active Gate Area (W*L) | 11.23 um^2 |
| Multi-Corner PVT Verification | Not run |
| Holistic Design Health Score (DHS) | **95.3 / 100 (Grade A+)** — Headroom 100, Area 97, Power 100, Bounds 100 |
| Post-Signoff +/-5% Width Sensitivity Retention | 100% |
| Small-Signal FoM (FoM_S = UGBW*CL/IDD) | 1429.5 MHz*pF/mA (at CL=1 pF) |

## 2. Modular Circuit Architecture & Per-Module Schematic Breakdown

Architecture: suite_08_diff_pair (diff_pair_5t)
Modularity Gate: Single-stage primitive (tier1, 5 devices): a flat TopologySchematicBuilder sheet is sufficient.

### Figure 1: Modular Circuit Architecture & Signal Flow
*suite_08_diff_pair (diff_pair_5t) decomposed into 1 functional block(s).*

![Figure 1: Modular Circuit Architecture & Signal Flow](figures/topology_diagram.png)

| Module Instance | Functional Block | Role | Devices | Interface (In -> Out) | Active Devices / Bias Current |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `I_CORE` | Core Stage (diff_pair_5t) | `input_stage` | MN_INP, MN_INN, MP_LD1, MP_LD2, MN_TAIL | VIN / IREF -> VOUT / IOUT | 5 MOS (max Id = 121.5 uA) |

### 2.1 Module `I_CORE` — Core Stage (diff_pair_5t)
- **Role & Function:** `input_stage` — Single-stage CMOS diff_pair_5t core (5 active devices).
- **Port Interface:** Inputs: `VIN / IREF` | Outputs: `VOUT / IOUT` | Supplies: `VDD, VSS`
- **Devices:** MN_INP, MN_INN, MP_LD1, MP_LD2, MN_TAIL
- **Stage Operating Summary:** 5 active MOSFETs | Min Vds-Vdsat = 101.7 mV | Avg gm/Id = 14.1 1/V

### Figure 2: Module I_CORE Virtuoso Schematic — Core Stage (diff_pair_5t) (c08_diff_pair)
*Live Cadence Virtuoso schematic of `c08_diff_pair` (MN_INP, MN_INN, MP_LD1, MP_LD2, MN_TAIL, 0 schCheck errors).*

![Figure 2: Module I_CORE Virtuoso Schematic — Core Stage (diff_pair_5t) (c08_diff_pair)](figures/c08_diff_pair.png)

## 3. Target vs. Achieved Specifications & Multi-Corner Signoff

| Metric | Target | Achieved | Abs. Margin | Margin (%) | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `gain_db` | >= 28 dB | **28.6 dB** | 0.5956 dB | +2.1% | PASS |
| `ugbw_hz` | >= 40.00 MHz | **173.67 MHz** | 133.67 MHz | +334.2% | PASS |
| `phase_margin_deg` | >= 60 deg | **89.29 deg** | 29.29 deg | +48.8% | PASS |
| `p_dc_w` | <= 300.0 uW | **145.8 uW** | 154.2 uW | +51.4% | PASS |
| `v_swing_v` | >= 0.5 V | **0.977 V** | 0.477 V | +95.4% | PASS |
| `min_sat_margin_v` | >= 50.0 mV | **101.7 mV** | 51.7 mV | +103.3% | PASS |

## 4. Cadence ADE L / ViVA Result Graphs & Simulated Waveforms

Direct electrical verification graphs exported from Cadence Virtuoso ADE L / ViVA XL and live Spectre PSF data (including multi-corner PVT overlays where simulated).

### Figure 3: Cadence Virtuoso ADE L / ViVA Result Graph
*Authentic waveform graph exported directly from Cadence Virtuoso ADE L / ViVA XL (vb_adel_viva_08_diff_pair.png).*

![Figure 3: Cadence Virtuoso ADE L / ViVA Result Graph](figures/vb_adel_viva_08_diff_pair.png)

### Figure 4: Spectre AC Bode Magnitude & Phase Response
*Measured directly from live Spectre PSF ASCII AC simulation data with specification target lines.*

![Figure 4: Spectre AC Bode Magnitude & Phase Response](figures/bode_response.png)


## 5. Transistor Operating Points, Headroom & Manufacturability

Worst Pelgrom sigma_Vth: 2.33 mV | Worst Current Mismatch: 3.14% | Est. Input-Referred Thermal Noise: 9.48 nV/sqrt(Hz)

| Device | Module | Region | Id | gm | gm/Id | gm*ro | Vds - Vdsat | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `MN_INP` | `I_CORE` | subthreshold | 60.8 uA | 1151.9 uS | 19.0 1/V | 45.8 | 415.2 mV | SAT OK |
| `MN_INN` | `I_CORE` | subthreshold | 60.7 uA | 1151.8 uS | 19.0 1/V | 45.8 | 415.0 mV | SAT OK |
| `MP_LD1` | `I_CORE` | saturation | 60.7 uA | 572.7 uS | 9.4 1/V | 33.4 | 306.3 mV | SAT OK |
| `MP_LD2` | `I_CORE` | saturation | 60.7 uA | 572.7 uS | 9.4 1/V | 33.5 | 306.5 mV | SAT OK |
| `MN_TAIL` | `I_CORE` | saturation | 121.5 uA | 1660.6 uS | 13.7 1/V | 25.4 | 101.7 mV | SAT OK |

### Figure 5: MOSFET Saturation Headroom (Vds - Vdsat) & gm/Id Dashboard
*Device-by-device saturation margin vs. spec threshold alongside inversion regime (gm/Id) and intrinsic gain (gm*ro).*

![Figure 5: MOSFET Saturation Headroom (Vds - Vdsat) & gm/Id Dashboard](figures/op_headroom.png)

## 6. Winning Device Sizing, Bound Audit & Next Engineering Actions

| Parameter | Initial | Winning Final | Change (%) | Bounds | Bound Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `w_in` | `10u` | **11.25u** | +12.5% | [400n, 100u] | INTERIOR |
| `l_in` | `180n` | **200n** | +11.1% | [60n, 2u] | INTERIOR |
| `w_load` | `8u` | **7.2u** | -10.0% | [400n, 100u] | INTERIOR |
| `l_load` | `250n` | **280n** | +12.0% | [60n, 2u] | INTERIOR |
| `w_tail` | `12u` | **10.8u** | -10.0% | [400n, 100u] | INTERIOR |
| `l_tail` | `250n` | **250n** | +0.0% | [60n, 2u] | INTERIOR |
| `v_bn` | `550m` | **415m** | -24.5% | [250m, 900m] | INTERIOR |

### Recommended Engineering Next Actions
- Tight nominal margin on `gain_db` (+2.1% headroom) — consider corner-aware re-centering before layout freeze.

---

# suite_08_diff_pair — Iteration Log & Engineering Rationale

Total Optimization Iterations: 8 | Accepted Improvements: 8 (100%) | Post-Signoff Probes: 2 | Best Iteration: #8 (SVS = 0.0000)

## 1. Convergence & Parameter Evolution Overview

### Figure 1: Optimization SVS Convergence & Spec Compliance Margins
*Closed-loop trajectory across 8 evaluations and final hard specification margins.*

![Figure 1: Optimization SVS Convergence & Spec Compliance Margins](figures/svs_convergence.png)

### Figure 2: Design Parameter Evolution Across Iterations
*Normalized trajectory (% of parameter bounds) of the top varied sizing and bias variables across closed-loop optimization.*

![Figure 2: Design Parameter Evolution Across Iterations](figures/param_trajectory.png)

### Phase-by-Phase Strategy Efficiency

| Phase | Evals | Accepted (Best) | Best SVS Reached |
| :--- | :--- | :--- | :--- |
| `smoke` | 1 | 1 | 3.0789 |
| `physics` | 7 | 7 | 0.0000 |
| `signoff` | 2 | 1 | 0.0000 |

## 2. Complete Iteration-by-Iteration Change Table

| Iter | Phase | Targeted Metric | Parameter Changes | SVS | Delta SVS | Status | Engineering Rationale |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `smoke` | `fom_gbw_per_mw` | `l_in=180n; l_load=250n; l_tail=250n; v_bn=550m ...` | 3.0789 | baseline | **BEST** | Initial nominal baseline evaluation |
| 2 | `physics` | `min_sat_margin_v` | `v_bn: 550m -> 515m` | 2.0083 | -1.0706 | **BEST** | MN_TAIL violates saturation (MN_TAIL left saturation: in triode (region=1, Vds=0.1368, Vdsat=0.1998).): relieve excess stack current (low... |
| 3 | `physics` | `min_sat_margin_v` | `v_bn: 515m -> 455m` | 0.1305 | -1.8778 | **BEST** | MN_TAIL violates saturation (MN_TAIL left saturation: in triode (region=1, Vds=0.1510, Vdsat=0.1770).): relieve excess stack current (low... |
| 4 | `physics` | `min_sat_margin_v` | `w_in: 10u -> 12.5u` | 0.0074 | -0.1231 | **BEST** | MN_TAIL violates saturation (MN_TAIL saturation margin 44.5 mV < 50 mV.): relieve excess stack current (lower v_bn) or widen headroom-lim... |
| 5 | `physics` | `gain_db` | `l_in: 180n -> 200n; l_load: 250n -> 280n` | 0.0000 | -0.0074 | **BEST** | Coupled gain skill: co-lengthen (l_in, l_load) by 1.12x (+0.5 dB needed) to raise NMOS+PMOS ro |
| 6 | `physics` | `min_sat_margin_v` | `v_bn: 455m -> 435m` | 0.0000 | +0.0000 | **BEST** | Holistic headroom polish: lower v_bn (-20 mV) to expand MN_TAIL Vds-Vdsat (53.2 mV) |
| 7 | `physics` | `min_sat_margin_v` | `v_bn: 435m -> 415m` | 0.0000 | +0.0000 | **BEST** | Holistic headroom polish: lower v_bn (-20 mV) to expand MN_TAIL Vds-Vdsat (77.5 mV) |
| 8 | `physics` | `fom_gbw_per_mw` | `w_in: 12.5u -> 11.25u; w_load: 8u -> 7.2u; w_tail: 12u -> 10.8u` | 0.0000 | +0.0000 | **BEST** | Holistic area compression: co-scale widths by 0.90x to reduce active gate area (12.5 um^2) & parasitic Cgs |
| 9 | `signoff` | `nominal_signoff_retention` | `w_in: 11.25u -> 11.81u; w_load: 7.2u -> 7.56u; w_tail: 10.8u -> 11.34u` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_+5pct |
| 10 | `signoff` | `nominal_signoff_retention` | `w_in: 11.25u -> 10.69u; w_load: 7.2u -> 6.84u; w_tail: 10.8u -> 10.26u` | 0.0000 | +0.0000 | **BEST** | signoff_sensitivity_-5pct |

## 3. Accepted Milestone Engineering Walkthrough

### Iteration 1 (SVS = 3.0789, Hard Specs Passed: 3/6)
- **Targeted Metric:** `fom_gbw_per_mw`
- **Parameter Update:** `l_in`: `init` -> `180n`, `l_load`: `init` -> `250n`, `l_tail`: `init` -> `250n`, `v_bn`: `init` -> `550m`, `w_in`: `init` -> `10u`, `w_load`: `init` -> `8u`
- **Rationale:** Initial nominal baseline evaluation
- **Remaining Gaps:** `gain_db` (25.98 dB vs >= 28 dB), `p_dc_w` (524.4 uW vs <= 300.0 uW), `min_sat_margin_v` (-62.9 mV vs >= 50.0 mV)

### Iteration 2 (SVS = 2.0083, Hard Specs Passed: 3/6)
- **Targeted Metric:** `min_sat_margin_v`
- **Parameter Update:** `v_bn`: `550m` -> `515m`
- **Rationale:** MN_TAIL violates saturation (MN_TAIL left saturation: in triode (region=1, Vds=0.1368, Vdsat=0.1998).): relieve excess stack current (lower v_bn) or widen headroom-limited device to restore Vds - Vdsat >= 50 mV. (v_bn: 550m -> 515m)
- **Remaining Gaps:** `gain_db` (26.49 dB vs >= 28 dB), `p_dc_w` (430.8 uW vs <= 300.0 uW), `min_sat_margin_v` (-25.9 mV vs >= 50.0 mV)

### Iteration 3 (SVS = 0.1305, Hard Specs Passed: 4/6)
- **Targeted Metric:** `min_sat_margin_v`
- **Parameter Update:** `v_bn`: `515m` -> `455m`
- **Rationale:** MN_TAIL violates saturation (MN_TAIL left saturation: in triode (region=1, Vds=0.1510, Vdsat=0.1770).): relieve excess stack current (lower v_bn) or widen headroom-limited device to restore Vds - Vdsat >= 50 mV. (v_bn: 515m -> 455m)
- **Remaining Gaps:** `gain_db` (27.44 dB vs >= 28 dB), `min_sat_margin_v` (44.5 mV vs >= 50.0 mV)

### Iteration 4 (SVS = 0.0074, Hard Specs Passed: 5/6)
- **Targeted Metric:** `min_sat_margin_v`
- **Parameter Update:** `w_in`: `10u` -> `12.5u`
- **Rationale:** MN_TAIL violates saturation (MN_TAIL saturation margin 44.5 mV < 50 mV.): relieve excess stack current (lower v_bn) or widen headroom-limited device to restore Vds - Vdsat >= 50 mV. (w_in: 10u -> 12.5u)
- **Remaining Gaps:** `gain_db` (27.79 dB vs >= 28 dB)

### Iteration 5 (SVS = 0.0000, Hard Specs Passed: 6/6)
- **Targeted Metric:** `gain_db`
- **Parameter Update:** `l_in`: `180n` -> `200n`, `l_load`: `250n` -> `280n`
- **Rationale:** Coupled gain skill: co-lengthen (l_in, l_load) by 1.12x (+0.5 dB needed) to raise NMOS+PMOS ro
- **Remaining Gaps:** None — all hard specifications met!

### Iteration 6 (SVS = 0.0000, Hard Specs Passed: 6/6)
- **Targeted Metric:** `min_sat_margin_v`
- **Parameter Update:** `v_bn`: `455m` -> `435m`
- **Rationale:** Holistic headroom polish: lower v_bn (-20 mV) to expand MN_TAIL Vds-Vdsat (53.2 mV)
- **Remaining Gaps:** None — all hard specifications met!

### Iteration 7 (SVS = 0.0000, Hard Specs Passed: 6/6)
- **Targeted Metric:** `min_sat_margin_v`
- **Parameter Update:** `v_bn`: `435m` -> `415m`
- **Rationale:** Holistic headroom polish: lower v_bn (-20 mV) to expand MN_TAIL Vds-Vdsat (77.5 mV)
- **Remaining Gaps:** None — all hard specifications met!

### Iteration 8 (SVS = 0.0000, Hard Specs Passed: 6/6)
- **Targeted Metric:** `fom_gbw_per_mw`
- **Parameter Update:** `w_in`: `12.5u` -> `11.25u`, `w_load`: `8u` -> `7.2u`, `w_tail`: `12u` -> `10.8u`
- **Rationale:** Holistic area compression: co-scale widths by 0.90x to reduce active gate area (12.5 um^2) & parasitic Cgs
- **Remaining Gaps:** None — all hard specifications met!
