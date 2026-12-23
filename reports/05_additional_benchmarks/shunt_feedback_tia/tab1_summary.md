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
