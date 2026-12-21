# suite_03_source_follower — Circuit Summary & Verification Report

Status: CONVERGED (ALL HARD SPECS PASSED) | Topology: source_follower (tier1, D = 5) | Process: 65 nm CMOS GP | Generated: 2026-12-21 08:10 UTC

## 1. Executive Verification & Figure-of-Merit Scorecard

| Key Performance Indicator | Value |
| :--- | :--- |
| Nominal Spec Signoff | CONVERGED (ALL HARD SPECS PASSED) |
| Evaluations to Best Design | Iteration #3 / 1 total evaluations |
| SVS Convergence (Init -> Best) | 0.0000 -> 0.0000 |
| Worst-Case Saturation Margin (Vds - Vdsat) | 358.0 mV |
| Total Active Gate Area (W*L) | 5.61 um^2 |
| Multi-Corner PVT Verification | Not run |
| Post-Signoff +/-5% Width Sensitivity Retention | 100% |

## 2. Modular Circuit Architecture & Per-Module Schematic Breakdown

Architecture: suite_03_source_follower (source_follower)
Modularity Gate: Single-stage primitive (tier1, 2 devices): a flat TopologySchematicBuilder sheet is sufficient.

### Figure 1: Modular Circuit Architecture & Signal Flow
*suite_03_source_follower (source_follower) decomposed into 1 functional block(s).*

![Figure 1: Modular Circuit Architecture & Signal Flow](figures/topology_diagram.png)

| Module Instance | Functional Block | Role | Devices | Interface (In -> Out) | Active Devices / Bias Current |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `I_CORE` | Core Stage (source_follower) | `input_stage` | MN_SF, MN_BIAS | VIN / IREF -> VOUT / IOUT | 2 MOS (max Id = 256.5 uA) |

### 2.1 Module `I_CORE` — Core Stage (source_follower)
- **Role & Function:** `input_stage` — Single-stage CMOS source_follower core (2 active devices).
- **Port Interface:** Inputs: `VIN / IREF` | Outputs: `VOUT / IOUT` | Supplies: `VDD, VSS`
- **Devices:** MN_SF, MN_BIAS
- **Stage Operating Summary:** 2 active MOSFETs | Min Vds-Vdsat = 358.0 mV | Avg gm/Id = 14.2 1/V

### Figure 2: Module I_CORE Virtuoso Schematic — Core Stage (source_follower) (c03_source_follower)
*Live Cadence Virtuoso schematic of `c03_source_follower` (MN_SF, MN_BIAS, 0 schCheck errors).*

![Figure 2: Module I_CORE Virtuoso Schematic — Core Stage (source_follower) (c03_source_follower)](figures/c03_source_follower.png)

## 3. Target vs. Achieved Specifications & Multi-Corner Signoff

| Metric | Target | Achieved | Abs. Margin | Margin (%) | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `gain_db` | >= -2.5 dB | **-1.415 dB** | 1.085 dB | +43.4% | PASS |
| `bw_3db_hz` | >= 500.00 MHz | **2.43 GHz** | 1.93 GHz | +385.4% | PASS |
| `p_dc_w` | <= 400.0 uW | **307.4 uW** | 92.6 uW | +23.2% | PASS |
| `min_sat_margin_v` | >= 50.0 mV | **0.358 V** | 0.308 V | +616.0% | PASS |

## 4. Cadence ADE L / ViVA Result Graphs & Simulated Waveforms

Direct electrical verification graphs exported from Cadence Virtuoso ADE L / ViVA XL and live Spectre PSF data (including multi-corner PVT overlays where simulated).

### Figure 3: Cadence Virtuoso ADE L / ViVA Result Graph
*Authentic waveform graph exported directly from Cadence Virtuoso ADE L / ViVA XL (vb_adel_viva_03_source_follower.png).*

![Figure 3: Cadence Virtuoso ADE L / ViVA Result Graph](figures/vb_adel_viva_03_source_follower.png)

### Figure 4: Spectre AC Bode Magnitude & Phase Response
*Measured directly from live Spectre PSF ASCII AC simulation data with specification target lines.*

![Figure 4: Spectre AC Bode Magnitude & Phase Response](figures/bode_response.png)


## 5. Transistor Operating Points, Headroom & Manufacturability

Worst Pelgrom sigma_Vth: N/A mV | Worst Current Mismatch: N/A% | Est. Input-Referred Thermal Noise: N/A nV/sqrt(Hz)

| Device | Module | Region | Id | gm | gm/Id | gm*ro | Vds - Vdsat | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `MN_SF` | `I_CORE` | subthreshold | 256.5 uA | 4337.1 uS | 16.9 1/V | 38.4 | 624.0 mV | SAT OK |
| `MN_BIAS` | `I_CORE` | saturation | 256.2 uA | 2928.7 uS | 11.4 1/V | 38.8 | 358.0 mV | SAT OK |

### Figure 5: MOSFET Saturation Headroom (Vds - Vdsat) & gm/Id Dashboard
*Device-by-device saturation margin vs. spec threshold alongside inversion regime (gm/Id) and intrinsic gain (gm*ro).*

![Figure 5: MOSFET Saturation Headroom (Vds - Vdsat) & gm/Id Dashboard](figures/op_headroom.png)

## 6. Winning Device Sizing, Bound Audit & Next Engineering Actions

| Parameter | Initial | Winning Final | Change (%) | Bounds | Bound Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `w_sf` | `20u` | **19u** | -5.0% | [2u, 80u] | INTERIOR |
| `l_sf` | `120n` | **120n** | +0.0% | [65n, 500n] | INTERIOR |
| `w_bias` | `14u` | **13.3u** | -5.0% | [1u, 50u] | INTERIOR |
| `l_bias` | `250n` | **250n** | +0.0% | [100n, 1u] | INTERIOR |
| `v_bn` | `450m` | **450m** | +0.0% | [300m, 650m] | INTERIOR |

### Recommended Engineering Next Actions
- All nominal hard specifications pass with comfortable margin — proceed to PVT corner sweep, Virtuoso layout/PEX, and Monte Carlo mismatch signoff.

---

# suite_03_source_follower — Iteration Log & Engineering Rationale

Total Optimization Iterations: 1 | Accepted Improvements: 1 (100%) | Post-Signoff Probes: 2 | Best Iteration: #3 (SVS = 0.0000)

## 1. Convergence & Parameter Evolution Overview

### Figure 1: Optimization SVS Convergence & Spec Compliance Margins
*Closed-loop trajectory across 1 evaluations and final hard specification margins.*

![Figure 1: Optimization SVS Convergence & Spec Compliance Margins](figures/svs_convergence.png)

### Phase-by-Phase Strategy Efficiency

| Phase | Evals | Accepted (Best) | Best SVS Reached |
| :--- | :--- | :--- | :--- |
| `smoke` | 1 | 1 | 0.0000 |
| `signoff` | 2 | 1 | 0.0000 |

## 2. Complete Iteration-by-Iteration Change Table

| Iter | Phase | Targeted Metric | Parameter Changes | SVS | Delta SVS | Status | Engineering Rationale |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `smoke` | `fom_bw_per_mw` | `l_bias=250n; l_sf=120n; v_bn=450m; w_bias=14u ...` | 0.0000 | baseline | **BEST** | Initial nominal baseline evaluation |
| 2 | `signoff` | `nominal_signoff_retention` | `w_bias: 14u -> 14.7u; w_sf: 20u -> 21u` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_+5pct |
| 3 | `signoff` | `nominal_signoff_retention` | `w_bias: 14u -> 13.3u; w_sf: 20u -> 19u` | 0.0000 | +0.0000 | **BEST** | signoff_sensitivity_-5pct |

## 3. Accepted Milestone Engineering Walkthrough

### Iteration 1 (SVS = 0.0000, Hard Specs Passed: 4/4)
- **Targeted Metric:** `fom_bw_per_mw`
- **Parameter Update:** `l_bias`: `init` -> `250n`, `l_sf`: `init` -> `120n`, `v_bn`: `init` -> `450m`, `w_bias`: `init` -> `14u`, `w_sf`: `init` -> `20u`
- **Rationale:** Initial nominal baseline evaluation
- **Remaining Gaps:** None — all hard specifications met!
