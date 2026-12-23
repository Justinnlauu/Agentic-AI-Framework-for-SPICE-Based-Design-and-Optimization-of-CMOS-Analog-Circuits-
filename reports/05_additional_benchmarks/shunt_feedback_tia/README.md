# tier3_shunt_feedback_tia — Circuit Summary & Verification Report

Status: CONVERGED (ALL HARD SPECS PASSED) | Topology: shunt_feedback_tia (tier3, D = 9) | Process: 65 nm CMOS GP | Generated: 2026-12-23 12:03 UTC

## 1. Executive Verification & Figure-of-Merit Scorecard

| Key Performance Indicator | Value |
| :--- | :--- |
| Nominal Spec Signoff | CONVERGED (ALL HARD SPECS PASSED) |
| Evaluations to Best Design | Iteration #18 / 18 total evaluations |
| SVS Convergence (Init -> Best) | 2.4723 -> 0.0000 |
| Worst-Case Saturation Margin (Vds - Vdsat) | 125.9 mV |
| Total Active Gate Area (W*L) | 6.55 um^2 |
| Multi-Corner PVT Verification | 3 / 3 PVT corners PASS |
| Holistic Design Health Score (DHS) | **89.9 / 100 (Grade A)** — Headroom 100, Area 98, Power 100, Bounds 64 |
| Post-Signoff +/-5% Width Sensitivity Retention | 100% |
| TIA Gain-BW Efficiency (ZT*BW/Pdc) | 1.77 kOhm*GHz/mW |

## 2. Modular Circuit Architecture & Per-Module Schematic Breakdown

Architecture: Shunt-Feedback Broadband TIA (3-Module Hierarchical Architecture)
Modularity Gate: Recommended modular hierarchy (tier3, 4 devices, D=9): separating into functional stages improves schematic readability, per-stage debugging, and reuse.

### Figure 1: Modular Circuit Architecture & Signal Flow
*Shunt-Feedback Broadband TIA (3-Module Hierarchical Architecture) decomposed into 3 functional block(s).*

![Figure 1: Modular Circuit Architecture & Signal Flow](figures/topology_diagram.png)

### Figure 2: Virtuoso Top-Level Hierarchical Schematic (vb_mod_tia_top)
*Live Cadence Virtuoso top-level schematic instantiating all 3 modular sub-blocks left-to-right (0 schCheck errors).*

![Figure 2: Virtuoso Top-Level Hierarchical Schematic (vb_mod_tia_top)](figures/vb_mod_tia_top.png)

| Module Instance | Functional Block | Role | Devices | Interface (In -> Out) | Active Devices / Bias Current |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `I_CORE_AMP` | Stage 1: Inverting CMOS Push-Pull Core | `input_stage` | MN_CORE, MP_CORE | IIN -> N_CORE | 2 MOS (max Id = 1502.8 uA) |
| `I_FB_PEAK` | Shunt Feedback & Inductive Peaking Network | `compensation` | R_FB, L_PK | IN_FB -> OUT_FB | Passive (2 elems) |
| `I_OUT_BUF` | Stage 2: Source-Follower Output Buffer | `gain_stage` | MN_BUF, MN_BSINK | VIN_BUF, VBBUF -> VOUT | 2 MOS (max Id = 477.1 uA) |

Key Inter-Stage Signal & Feedback Buses:
- `I_CORE_AMP` -> `I_OUT_BUF` via `N_CORE`
- `I_CORE_AMP` -> `I_FB_PEAK` via `IIN / N_CORE (Shunt FB)`

### 2.1 Module `I_CORE_AMP` — Stage 1: Inverting CMOS Push-Pull Core
- **Role & Function:** `input_stage` — High-ft push-pull CMOS transconductance core driving wideband intermediate node N_CORE.
- **Port Interface:** Inputs: `IIN` | Outputs: `N_CORE` | Supplies: `VDD, VSS`
- **Devices:** MN_CORE, MP_CORE
- **Stage Operating Summary:** 2 active MOSFETs | Min Vds-Vdsat = 363.7 mV | Avg gm/Id = 6.6 1/V

### Figure 3: Module I_CORE_AMP Virtuoso Schematic — Stage 1: Inverting CMOS Push-Pull Core (vb_mod_tia_core_amp)
*Live Cadence Virtuoso schematic of `vb_mod_tia_core_amp` (MN_CORE, MP_CORE, 0 schCheck errors).*

![Figure 3: Module I_CORE_AMP Virtuoso Schematic — Stage 1: Inverting CMOS Push-Pull Core (vb_mod_tia_core_amp)](figures/vb_mod_tia_core_amp.png)

### 2.2 Module `I_FB_PEAK` — Shunt Feedback & Inductive Peaking Network
- **Role & Function:** `compensation` — Transimpedance feedback resistor R_fb + series peaking inductor L_pk extending bandwidth > 5 GHz.
- **Port Interface:** Inputs: `IN_FB` | Outputs: `OUT_FB` | Supplies: `None (passive)`
- **Devices:** R_FB, L_PK

### Figure 4: Module I_FB_PEAK Virtuoso Schematic — Shunt Feedback & Inductive Peaking Network (vb_mod_tia_fb_peak)
*Live Cadence Virtuoso schematic of `vb_mod_tia_fb_peak` (R_FB, L_PK, 0 schCheck errors).*

![Figure 4: Module I_FB_PEAK Virtuoso Schematic — Shunt Feedback & Inductive Peaking Network (vb_mod_tia_fb_peak)](figures/vb_mod_tia_fb_peak.png)

### 2.3 Module `I_OUT_BUF` — Stage 2: Source-Follower Output Buffer
- **Role & Function:** `gain_stage` — Low-Z NMOS source-follower output buffer isolating capacitive load from core TIA pole.
- **Port Interface:** Inputs: `VIN_BUF, VBBUF` | Outputs: `VOUT` | Supplies: `VDD, VSS`
- **Devices:** MN_BUF, MN_BSINK
- **Stage Operating Summary:** 2 active MOSFETs | Min Vds-Vdsat = 125.9 mV | Avg gm/Id = 13.8 1/V

### Figure 5: Module I_OUT_BUF Virtuoso Schematic — Stage 2: Source-Follower Output Buffer (vb_mod_tia_out_buf)
*Live Cadence Virtuoso schematic of `vb_mod_tia_out_buf` (MN_BUF, MN_BSINK, 0 schCheck errors).*

![Figure 5: Module I_OUT_BUF Virtuoso Schematic — Stage 2: Source-Follower Output Buffer (vb_mod_tia_out_buf)](figures/vb_mod_tia_out_buf.png)

## 3. Target vs. Achieved Specifications & Multi-Corner Signoff

| Metric | Target | Achieved | Abs. Margin | Margin (%) | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `zt_db_ohm` | >= 58 dBOhm | **58.27 dBOhm** | 0.2735 dBOhm | +0.5% | PASS |
| `bw_3db_hz` | >= 5.00 GHz | **5.13 GHz** | 130.58 MHz | +2.6% | PASS |
| `peaking_db` | <= 1.5 dB | **0 dB** | 1.5 dB | +100.0% | PASS |
| `p_dc_w` | <= 6.000 mW | **2.376 mW** | 3.624 mW | +60.4% | PASS |
| `min_sat_margin_v` | >= 40.0 mV | **125.9 mV** | 85.9 mV | +214.8% | PASS |

### Multi-Corner & Golden +aps Electrical Verification Matrix

| Corner / Mode | zt_db_ohm | bw_3db_hz | p_dc_w | Min Vds-Vdsat | SVS | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `tt_aps` | 58.27 dBOhm | 5.13 GHz | 2.400 mW | 125.9 mV | 0.0000 | PASS |
| `ss_85C` | 58.12 dBOhm | 5.19 GHz | 1.900 mW | 112.9 mV | 0.0000 | PASS |
| `ff_m40C` | 58.54 dBOhm | 5.21 GHz | 2.900 mW | 140.5 mV | 0.0000 | PASS |

## 4. Cadence ADE L / ViVA Result Graphs & Simulated Waveforms

Direct electrical verification graphs exported from Cadence Virtuoso ADE L / ViVA XL and live Spectre PSF data (including multi-corner PVT overlays where simulated).

### Figure 6: Cadence Virtuoso ADE L / ViVA Result Graph
*Authentic waveform graph exported directly from Cadence Virtuoso ADE L / ViVA XL (vb_adel_viva_tia_bode.png).*

![Figure 6: Cadence Virtuoso ADE L / ViVA Result Graph](figures/vb_adel_viva_tia_bode.png)

### Figure 7: Multi-Corner PVT Spectre AC Bode Overlay (tt / 27C (+aps), ss / 85C, ff / -40C)
*Measured directly from live Spectre PSF ASCII AC simulation data with specification target lines.*

![Figure 7: Multi-Corner PVT Spectre AC Bode Overlay (tt / 27C (+aps), ss / 85C, ff / -40C)](figures/bode_response.png)


## 5. Transistor Operating Points, Headroom & Manufacturability

Worst Pelgrom sigma_Vth: 5.32 mV | Worst Current Mismatch: 7.15% | Est. Input-Referred Thermal Noise: 1.13 nV/sqrt(Hz)

| Device | Module | Region | Id | gm | gm/Id | gm*ro | Vds - Vdsat | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `MN_CORE` | `I_CORE_AMP` | saturation | 1502.8 uA | 7408.2 uS | 4.9 1/V | 9.7 | 491.7 mV | SAT OK |
| `MP_CORE` | `I_CORE_AMP` | saturation | 1502.8 uA | 12375.4 uS | 8.2 1/V | 7.2 | 363.7 mV | SAT OK |
| `MN_BUF` | `I_OUT_BUF` | saturation | 477.1 uA | 7171.9 uS | 15.0 1/V | 35.4 | 887.6 mV | SAT OK |
| `MN_BSINK` | `I_OUT_BUF` | saturation | 477.1 uA | 6024.4 uS | 12.6 1/V | 13.3 | 125.9 mV | SAT OK |

### Figure 8: MOSFET Saturation Headroom (Vds - Vdsat) & gm/Id Dashboard
*Device-by-device saturation margin vs. spec threshold alongside inversion regime (gm/Id) and intrinsic gain (gm*ro).*

![Figure 8: MOSFET Saturation Headroom (Vds - Vdsat) & gm/Id Dashboard](figures/op_headroom.png)

## 6. Winning Device Sizing, Bound Audit & Next Engineering Actions

| Parameter | Initial | Winning Final | Change (%) | Bounds | Bound Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `w_n_core` | `24u` | **6.19u** | -74.2% | [400n, 120u] | INTERIOR |
| `w_p_core` | `36u` | **36u** | +0.0% | [400n, 120u] | INTERIOR |
| `l_core` | `65n` | **70n** | +7.7% | [60n, 500n] | NEAR LOWER |
| `r_fb` | `1.2k` | **1.2k** | +0.0% | [100, 20k] | INTERIOR |
| `l_pk` | `1.5n` | **10n** | +566.7% | [100p, 10n] | NEAR UPPER |
| `w_buf` | `20u` | **20u** | +0.0% | [400n, 100u] | INTERIOR |
| `w_bsink` | `16u` | **16u** | +0.0% | [400n, 100u] | INTERIOR |
| `l_buf` | `100n` | **100n** | +0.0% | [60n, 1u] | INTERIOR |
| `v_bbuf` | `550m` | **450m** | -18.2% | [250m, 900m] | INTERIOR |

### Recommended Engineering Next Actions
- Tight nominal margin on `zt_db_ohm` (+0.5% headroom) — consider corner-aware re-centering before layout freeze.
- Tight nominal margin on `bw_3db_hz` (+2.6% headroom) — consider corner-aware re-centering before layout freeze.
- Parameter `l_core` is near its lower bound (70n vs min 60n); verify minimum PDK L/W DRC & matching rules.
- Parameter `l_pk` is near its upper bound (10n vs max 10n); expanding this bound may unlock extra margin.
- All 3/3 verified PVT corners PASSED — ready for post-layout parasitic extraction (PEX) & Monte Carlo mismatch signoff.

---

# tier3_shunt_feedback_tia — Iteration Log & Engineering Rationale

Total Optimization Iterations: 18 | Accepted Improvements: 13 (72%) | Post-Signoff Probes: 2 | Best Iteration: #18 (SVS = 0.0000)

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
| `smoke` | 1 | 1 | 2.4723 |
| `physics` | 17 | 12 | 0.0000 |
| `signoff` | 2 | 1 | 0.0000 |

## 2. Complete Iteration-by-Iteration Change Table

| Iter | Phase | Targeted Metric | Parameter Changes | SVS | Delta SVS | Status | Engineering Rationale |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `smoke` | `fom_tia_gbw_per_mw` | `l_buf=100n; l_core=65n; l_pk=1.5n; r_fb=1.2k ...` | 2.4723 | baseline | **BEST** | Initial nominal baseline evaluation |
| 2 | `physics` | `min_sat_margin_v` | `v_bbuf: 550m -> 585m` | 3.1016 | +0.6293 | **rejected** | MN_BSINK violates saturation (MN_BSINK left saturation: in triode (region=1, Vds=0.0959, Vdsat=0.1429).): relieve excess stack current (l... |
| 3 | `physics` | `min_sat_margin_v` | `w_n_core: 24u -> 30u` | 2.7494 | +0.2770 | **rejected** | MN_BSINK violates saturation (MN_BSINK left saturation: in triode (region=1, Vds=0.0959, Vdsat=0.1429).): relieve excess stack current (l... |
| 4 | `physics` | `min_sat_margin_v` | `v_bbuf: 550m -> 490m` | 1.2027 | -1.2696 | **BEST** | MN_BSINK violates saturation (MN_BSINK left saturation: in triode (region=1, Vds=0.0959, Vdsat=0.1429).): relieve excess stack current (l... |
| 5 | `physics` | `min_sat_margin_v` | `v_bbuf: 490m -> 450m` | 0.3127 | -0.8900 | **BEST** | MN_BSINK violates saturation (MN_BSINK left saturation: in triode (region=1, Vds=0.1209, Vdsat=0.1173).): relieve excess stack current (l... |
| 6 | `physics` | `bw_3db_hz` | `l_pk: 1.5n -> 1.85n` | 0.3085 | -0.0042 | **BEST** | bw_3db_hz below target (3436610998.6 vs 5000000000.0): increase gm (widen input/core or raise bias current) or shorten L / reduce compens... |
| 7 | `physics` | `bw_3db_hz` | `l_pk: 1.85n -> 2.85n` | 0.2956 | -0.0129 | **BEST** | bw_3db_hz below target (3457822420.3 vs 5000000000.0): increase gm (widen input/core or raise bias current) or shorten L / reduce compens... |
| 8 | `physics` | `bw_3db_hz` | `l_pk: 2.85n -> 4.4n` | 0.2730 | -0.0226 | **BEST** | bw_3db_hz below target (3522456584.2 vs 5000000000.0): increase gm (widen input/core or raise bias current) or shorten L / reduce compens... |
| 9 | `physics` | `bw_3db_hz` | `l_pk: 4.4n -> 6.8n` | 0.2348 | -0.0382 | **BEST** | bw_3db_hz below target (3635437351.8 vs 5000000000.0): increase gm (widen input/core or raise bias current) or shorten L / reduce compens... |
| 10 | `physics` | `bw_3db_hz` | `l_pk: 6.8n -> 10n` | 0.1713 | -0.0635 | **BEST** | bw_3db_hz below target (3826336482.2 vs 5000000000.0): increase gm (widen input/core or raise bias current) or shorten L / reduce compens... |
| 11 | `physics` | `bw_3db_hz` | `w_n_core: 24u -> 13.2u` | 0.1097 | -0.0616 | **BEST** | bw_3db_hz below target (4143659941.6 vs 5000000000.0): increase gm (widen input/core or raise bias current) or shorten L / reduce compens... |
| 12 | `physics` | `bw_3db_hz` | `w_n_core: 13.2u -> 7.26u` | 0.0685 | -0.0411 | **BEST** | bw_3db_hz below target (4451580297.5 vs 5000000000.0): increase gm (widen input/core or raise bias current) or shorten L / reduce compens... |
| 13 | `physics` | `bw_3db_hz` | `w_n_core: 7.26u -> 3.995u` | 0.0660 | -0.0025 | **BEST** | bw_3db_hz below target (4657307939.8 vs 5000000000.0): increase gm (widen input/core or raise bias current) or shorten L / reduce compens... |
| 14 | `physics` | `bw_3db_hz` | `w_n_core: 3.995u -> 2.195u` | 0.0952 | +0.0292 | **rejected** | bw_3db_hz below target (4669934783.2 vs 5000000000.0): increase gm (widen input/core or raise bias current) or shorten L / reduce compens... |
| 15 | `physics` | `bw_3db_hz` | `l_core: 65n -> 60n` | 0.1636 | +0.0976 | **rejected** | bw_3db_hz below target (4669934783.2 vs 5000000000.0): increase gm (widen input/core or raise bias current) or shorten L / reduce compens... |
| 16 | `physics` | `bw_3db_hz` | `w_n_core: 3.995u -> 6.19u` | 0.0653 | -0.0007 | **BEST** | bw_3db_hz below target (4669934783.2 vs 5000000000.0): increase gm (widen input/core or raise bias current) or shorten L / reduce compens... |
| 17 | `physics` | `bw_3db_hz` | `w_n_core: 6.19u -> 9.595u` | 0.0846 | +0.0192 | **rejected** | bw_3db_hz below target (4673269959.2 vs 5000000000.0): increase gm (widen input/core or raise bias current) or shorten L / reduce compens... |
| 18 | `physics` | `bw_3db_hz` | `l_core: 65n -> 70n` | 0.0000 | -0.0653 | **BEST** | bw_3db_hz below target (4673269959.2 vs 5000000000.0): increase gm (widen input/core or raise bias current) or shorten L / reduce compens... |
| 19 | `signoff` | `nominal_signoff_retention` | `w_bsink: 16u -> 16.8u; w_buf: 20u -> 21u; w_n_core: 6.19u -> 6.5u; w_p_core: 36u -> 37.8u` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_+5pct |
| 20 | `signoff` | `nominal_signoff_retention` | `w_bsink: 16u -> 15.2u; w_buf: 20u -> 19u; w_n_core: 6.19u -> 5.88u; w_p_core: 36u -> 34.2u` | 0.0000 | +0.0000 | **BEST** | signoff_sensitivity_-5pct |

## 3. Accepted Milestone Engineering Walkthrough

### Iteration 1 (SVS = 2.4723, Hard Specs Passed: 2/5)
- **Targeted Metric:** `fom_tia_gbw_per_mw`
- **Parameter Update:** `l_buf`: `init` -> `100n`, `l_core`: `init` -> `65n`, `l_pk`: `init` -> `1.5n`, `r_fb`: `init` -> `1.2k`, `v_bbuf`: `init` -> `550m`, `w_bsink`: `init` -> `16u`
- **Rationale:** Initial nominal baseline evaluation
- **Remaining Gaps:** `zt_db_ohm` (55.56 dBOhm vs >= 58 dBOhm), `bw_3db_hz` (3.72 GHz vs >= 5.00 GHz), `min_sat_margin_v` (-47.0 mV vs >= 40.0 mV)

### Iteration 4 (SVS = 1.2027, Hard Specs Passed: 2/5)
- **Targeted Metric:** `min_sat_margin_v`
- **Parameter Update:** `v_bbuf`: `550m` -> `490m`
- **Rationale:** MN_BSINK violates saturation (MN_BSINK left saturation: in triode (region=1, Vds=0.0959, Vdsat=0.1429).): relieve excess stack current (lower v_bn) or widen headroom-limited device to restore Vds - Vdsat >= 50 mV. (v_bbuf: 550m -> 490m)
- **Remaining Gaps:** `zt_db_ohm` (57.29 dBOhm vs >= 58 dBOhm), `bw_3db_hz` (3.60 GHz vs >= 5.00 GHz), `min_sat_margin_v` (3.6 mV vs >= 40.0 mV)

### Iteration 5 (SVS = 0.3127, Hard Specs Passed: 3/5)
- **Targeted Metric:** `min_sat_margin_v`
- **Parameter Update:** `v_bbuf`: `490m` -> `450m`
- **Rationale:** MN_BSINK violates saturation (MN_BSINK left saturation: in triode (region=1, Vds=0.1209, Vdsat=0.1173).): relieve excess stack current (lower v_bn) or widen headroom-limited device to restore Vds - Vdsat >= 50 mV. (v_bbuf: 490m -> 450m)
- **Remaining Gaps:** `zt_db_ohm` (58 dBOhm vs >= 58 dBOhm), `bw_3db_hz` (3.44 GHz vs >= 5.00 GHz)

### Iteration 6 (SVS = 0.3085, Hard Specs Passed: 3/5)
- **Targeted Metric:** `bw_3db_hz`
- **Parameter Update:** `l_pk`: `1.5n` -> `1.85n`
- **Rationale:** bw_3db_hz below target (3436610998.6 vs 5000000000.0): increase gm (widen input/core or raise bias current) or shorten L / reduce compensation capacitance Cc to push dominant pole higher. (l_pk: 1.5n -> 1.85n)
- **Remaining Gaps:** `zt_db_ohm` (58 dBOhm vs >= 58 dBOhm), `bw_3db_hz` (3.46 GHz vs >= 5.00 GHz)

### Iteration 7 (SVS = 0.2956, Hard Specs Passed: 3/5)
- **Targeted Metric:** `bw_3db_hz`
- **Parameter Update:** `l_pk`: `1.85n` -> `2.85n`
- **Rationale:** bw_3db_hz below target (3457822420.3 vs 5000000000.0): increase gm (widen input/core or raise bias current) or shorten L / reduce compensation capacitance Cc to push dominant pole higher. (l_pk: 1.85n -> 2.85n)
- **Remaining Gaps:** `zt_db_ohm` (58 dBOhm vs >= 58 dBOhm), `bw_3db_hz` (3.52 GHz vs >= 5.00 GHz)

### Iteration 8 (SVS = 0.2730, Hard Specs Passed: 3/5)
- **Targeted Metric:** `bw_3db_hz`
- **Parameter Update:** `l_pk`: `2.85n` -> `4.4n`
- **Rationale:** bw_3db_hz below target (3522456584.2 vs 5000000000.0): increase gm (widen input/core or raise bias current) or shorten L / reduce compensation capacitance Cc to push dominant pole higher. (l_pk: 2.85n -> 4.4n)
- **Remaining Gaps:** `zt_db_ohm` (58 dBOhm vs >= 58 dBOhm), `bw_3db_hz` (3.64 GHz vs >= 5.00 GHz)

### Iteration 9 (SVS = 0.2348, Hard Specs Passed: 3/5)
- **Targeted Metric:** `bw_3db_hz`
- **Parameter Update:** `l_pk`: `4.4n` -> `6.8n`
- **Rationale:** bw_3db_hz below target (3635437351.8 vs 5000000000.0): increase gm (widen input/core or raise bias current) or shorten L / reduce compensation capacitance Cc to push dominant pole higher. (l_pk: 4.4n -> 6.8n)
- **Remaining Gaps:** `zt_db_ohm` (58 dBOhm vs >= 58 dBOhm), `bw_3db_hz` (3.83 GHz vs >= 5.00 GHz)

### Iteration 10 (SVS = 0.1713, Hard Specs Passed: 3/5)
- **Targeted Metric:** `bw_3db_hz`
- **Parameter Update:** `l_pk`: `6.8n` -> `10n`
- **Rationale:** bw_3db_hz below target (3826336482.2 vs 5000000000.0): increase gm (widen input/core or raise bias current) or shorten L / reduce compensation capacitance Cc to push dominant pole higher. (l_pk: 6.8n -> 10n)
- **Remaining Gaps:** `zt_db_ohm` (58 dBOhm vs >= 58 dBOhm), `bw_3db_hz` (4.14 GHz vs >= 5.00 GHz)

### Iteration 11 (SVS = 0.1097, Hard Specs Passed: 4/5)
- **Targeted Metric:** `bw_3db_hz`
- **Parameter Update:** `w_n_core`: `24u` -> `13.2u`
- **Rationale:** bw_3db_hz below target (4143659941.6 vs 5000000000.0): increase gm (widen input/core or raise bias current) or shorten L / reduce compensation capacitance Cc to push dominant pole higher. (w_n_core: 24u -> 13.2u)
- **Remaining Gaps:** `bw_3db_hz` (4.45 GHz vs >= 5.00 GHz)

### Iteration 12 (SVS = 0.0685, Hard Specs Passed: 4/5)
- **Targeted Metric:** `bw_3db_hz`
- **Parameter Update:** `w_n_core`: `13.2u` -> `7.26u`
- **Rationale:** bw_3db_hz below target (4451580297.5 vs 5000000000.0): increase gm (widen input/core or raise bias current) or shorten L / reduce compensation capacitance Cc to push dominant pole higher. (w_n_core: 13.2u -> 7.26u)
- **Remaining Gaps:** `bw_3db_hz` (4.66 GHz vs >= 5.00 GHz)

### Iteration 13 (SVS = 0.0660, Hard Specs Passed: 4/5)
- **Targeted Metric:** `bw_3db_hz`
- **Parameter Update:** `w_n_core`: `7.26u` -> `3.995u`
- **Rationale:** bw_3db_hz below target (4657307939.8 vs 5000000000.0): increase gm (widen input/core or raise bias current) or shorten L / reduce compensation capacitance Cc to push dominant pole higher. (w_n_core: 7.26u -> 3.995u)
- **Remaining Gaps:** `bw_3db_hz` (4.67 GHz vs >= 5.00 GHz)

### Iteration 16 (SVS = 0.0653, Hard Specs Passed: 4/5)
- **Targeted Metric:** `bw_3db_hz`
- **Parameter Update:** `w_n_core`: `3.995u` -> `6.19u`
- **Rationale:** bw_3db_hz below target (4669934783.2 vs 5000000000.0): increase gm (widen input/core or raise bias current) or shorten L / reduce compensation capacitance Cc to push dominant pole higher. (w_n_core: 3.995u -> 6.19u)
- **Remaining Gaps:** `bw_3db_hz` (4.67 GHz vs >= 5.00 GHz)

### Iteration 18 (SVS = 0.0000, Hard Specs Passed: 5/5)
- **Targeted Metric:** `bw_3db_hz`
- **Parameter Update:** `l_core`: `65n` -> `70n`
- **Rationale:** bw_3db_hz below target (4673269959.2 vs 5000000000.0): increase gm (widen input/core or raise bias current) or shorten L / reduce compensation capacitance Cc to push dominant pole higher. (l_core: 65n -> 70n)
- **Remaining Gaps:** None — all hard specifications met!

## 4. Key Trade-Offs Observed in Rejected Probes

- **Iter 2 (`min_sat_margin_v`):** Moving `v_bbuf` (550m -> 585m) regressed SVS to 3.1016 — MN_BSINK violates saturation (MN_BSINK left saturation: in triode (region=1, Vds=0.0959, Vdsat=0.1429).): relieve excess stack current (l...
- **Iter 3 (`min_sat_margin_v`):** Moving `w_n_core` (24u -> 30u) regressed SVS to 2.7494 — MN_BSINK violates saturation (MN_BSINK left saturation: in triode (region=1, Vds=0.0959, Vdsat=0.1429).): relieve excess stack current (l...
- **Iter 14 (`bw_3db_hz`):** Moving `w_n_core` (3.995u -> 2.195u) regressed SVS to 0.0952 — bw_3db_hz below target (4669934783.2 vs 5000000000.0): increase gm (widen input/core or raise bias current) or shorten L / reduce compens...
- **Iter 15 (`bw_3db_hz`):** Moving `l_core` (65n -> 60n) regressed SVS to 0.1636 — bw_3db_hz below target (4669934783.2 vs 5000000000.0): increase gm (widen input/core or raise bias current) or shorten L / reduce compens...
- **Iter 17 (`bw_3db_hz`):** Moving `w_n_core` (6.19u -> 9.595u) regressed SVS to 0.0846 — bw_3db_hz below target (4673269959.2 vs 5000000000.0): increase gm (widen input/core or raise bias current) or shorten L / reduce compens...
