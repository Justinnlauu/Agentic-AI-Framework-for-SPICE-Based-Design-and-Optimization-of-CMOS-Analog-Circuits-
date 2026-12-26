# suite_07_beta_multiplier — Circuit Summary & Verification Report

Status: CONVERGED (ALL HARD SPECS PASSED) | Topology: beta_multiplier (tier2, D = 5) | Process: 65 nm CMOS GP | Generated: 2026-12-26 06:41 UTC

## 1. Executive Verification & Figure-of-Merit Scorecard

| Key Performance Indicator | Value |
| :--- | :--- |
| Nominal Spec Signoff | CONVERGED (ALL HARD SPECS PASSED) |
| Evaluations to Best Design | Iteration #11 / 7 total evaluations |
| SVS Convergence (Init -> Best) | 3.1367 -> 0.0000 |
| Worst-Case Saturation Margin (Vds - Vdsat) | 79.7 mV |
| Total Active Gate Area (W*L) | 34.96 um^2 |
| Multi-Corner PVT Verification | Not run |
| Holistic Design Health Score (DHS) | **96.7 / 100 (Grade A+)** — Headroom 90, Area 96, Power 100, Bounds 100 |
| Post-Signoff +/-5% Width Sensitivity Retention | 100% |

## 2. Modular Circuit Architecture & Per-Module Schematic Breakdown

Architecture: Self-Biased Wide-Swing Cascode Beta-Multiplier (3-Module Architecture)
Modularity Gate: Recommended modular hierarchy (tier2, 5 devices, D=5): separating into functional stages improves schematic readability, per-stage debugging, and reuse.

### Figure 1: Modular Circuit Architecture & Signal Flow
*Self-Biased Wide-Swing Cascode Beta-Multiplier (3-Module Architecture) decomposed into 3 functional block(s).*

![Figure 1: Modular Circuit Architecture & Signal Flow](figures/topology_diagram.png)

### Figure 2: Virtuoso Top-Level Hierarchical Schematic (c07_bm_top)
*Live Cadence Virtuoso top-level schematic instantiating all 3 modular sub-blocks left-to-right (0 schCheck errors).*

![Figure 2: Virtuoso Top-Level Hierarchical Schematic (c07_bm_top)](figures/c07_bm_top.png)

| Module Instance | Functional Block | Role | Devices | Interface (In -> Out) | Active Devices / Bias Current |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `I_WS_BIAS` | Stage 1: Wide-Swing Cascode Bias Generators | `bias_mirror` | MP_BN, MN_BN, MP_BP, MN_BP | VBN, VBP -> V_NCAS, V_PCAS | 4 MOS (max Id = 10.2 uA) |
| `I_BM_CORE` | Stage 2: Self-Biased Constant-gm Cascode Core (K=4) | `reference_core` | MP_1, MP_2, MP_C1, MP_C2, MN_C1, MN_C2, MN_1, MN_2, R_BIAS | V_NCAS, V_PCAS -> VBN, VBP | 8 MOS (max Id = 19.2 uA) |
| `I_OUT_MIR` | Stage 3: Cascoded Reference Current Output | `gain_stage` | MP_O1, MP_OUT | VBP, V_PCAS -> IOUT_SENS | 2 MOS (max Id = 19.2 uA) |

Key Inter-Stage Signal & Feedback Buses:
- `I_BM_CORE` -> `I_WS_BIAS` via `VBN / VBP`
- `I_WS_BIAS` -> `I_BM_CORE` via `V_NCAS / V_PCAS`
- `I_BM_CORE` -> `I_OUT_MIR` via `VBP / V_PCAS`

### 2.1 Module `I_WS_BIAS` — Stage 1: Wide-Swing Cascode Bias Generators
- **Role & Function:** `bias_mirror` — Monotonic 1/12-aspect diode generators holding bottom mirrors 90+ mV above Vdsat across VDD.
- **Port Interface:** Inputs: `VBN, VBP` | Outputs: `V_NCAS, V_PCAS` | Supplies: `VDD, VSS`
- **Devices:** MP_BN, MN_BN, MP_BP, MN_BP
- **Stage Operating Summary:** 4 active MOSFETs | Min Vds-Vdsat = 335.5 mV | Avg gm/Id = 7.6 1/V

### Figure 3: Module I_WS_BIAS Virtuoso Schematic — Stage 1: Wide-Swing Cascode Bias Generators (c07_bm_ws_bias)
*Live Cadence Virtuoso schematic of `c07_bm_ws_bias` (MP_BN, MN_BN, MP_BP, MN_BP, 0 schCheck errors).*

![Figure 3: Module I_WS_BIAS Virtuoso Schematic — Stage 1: Wide-Swing Cascode Bias Generators (c07_bm_ws_bias)](figures/c07_bm_ws_bias.png)

### 2.2 Module `I_BM_CORE` — Stage 2: Self-Biased Constant-gm Cascode Core (K=4)
- **Role & Function:** `reference_core` — Dual wide-swing cascoded K=4 constant-gm regeneration loop with gm*ro supply shielding.
- **Port Interface:** Inputs: `V_NCAS, V_PCAS` | Outputs: `VBN, VBP` | Supplies: `VDD, VSS`
- **Devices:** MP_1, MP_2, MP_C1, MP_C2, MN_C1, MN_C2, MN_1, MN_2, R_BIAS
- **Stage Operating Summary:** 8 active MOSFETs | Min Vds-Vdsat = 79.7 mV | Avg gm/Id = 13.3 1/V

### Figure 4: Module I_BM_CORE Virtuoso Schematic — Stage 2: Self-Biased Constant-gm Cascode Core (K=4) (c07_bm_bm_core)
*Live Cadence Virtuoso schematic of `c07_bm_bm_core` (MP_1, MP_2, MP_C1, MP_C2, MN_C1, MN_C2, MN_1, MN_2, R_BIAS, 0 schCheck errors).*

![Figure 4: Module I_BM_CORE Virtuoso Schematic — Stage 2: Self-Biased Constant-gm Cascode Core (K=4) (c07_bm_bm_core)](figures/c07_bm_bm_core.png)

### 2.3 Module `I_OUT_MIR` — Stage 3: Cascoded Reference Current Output
- **Role & Function:** `gain_stage` — High-Rout cascoded PMOS output current source delivering supply-immune I_ref.
- **Port Interface:** Inputs: `VBP, V_PCAS` | Outputs: `IOUT_SENS` | Supplies: `VDD, VSS`
- **Devices:** MP_O1, MP_OUT
- **Stage Operating Summary:** 2 active MOSFETs | Min Vds-Vdsat = 83.9 mV | Avg gm/Id = 11.5 1/V

### Figure 5: Module I_OUT_MIR Virtuoso Schematic — Stage 3: Cascoded Reference Current Output (c07_bm_out_mir)
*Live Cadence Virtuoso schematic of `c07_bm_out_mir` (MP_O1, MP_OUT, 0 schCheck errors).*

![Figure 5: Module I_OUT_MIR Virtuoso Schematic — Stage 3: Cascoded Reference Current Output (c07_bm_out_mir)](figures/c07_bm_out_mir.png)

## 3. Target vs. Achieved Specifications & Multi-Corner Signoff

| Metric | Target | Achieved | Abs. Margin | Margin (%) | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `i_ref_err_pct` | <= 10 % | **4.224 %** | 5.776 % | +57.8% | PASS |
| `line_sens_pct_v` | <= 12 %/V | **2.283 %/V** | 9.717 %/V | +81.0% | PASS |
| `p_dc_w` | <= 150.0 uW | **93.5 uW** | 56.5 uW | +37.6% | PASS |
| `min_sat_margin_v` | >= 45.0 mV | **79.7 mV** | 34.7 mV | +77.0% | PASS |

## 4. Cadence ADE L / ViVA Result Graphs & Simulated Waveforms

Direct electrical verification graphs exported from Cadence Virtuoso ADE L / ViVA XL and live Spectre PSF data (including multi-corner PVT overlays where simulated).

### Figure 6: Cadence Virtuoso ADE L / ViVA Result Graph
*Authentic waveform graph exported directly from Cadence Virtuoso ADE L / ViVA XL (vb_adel_viva_07_beta_multiplier.png).*

![Figure 6: Cadence Virtuoso ADE L / ViVA Result Graph](figures/vb_adel_viva_07_beta_multiplier.png)

### Figure 7: Spectre DC Sweep Characteristic (Temp & Line Stability)
*Measured directly from winning iteration PSF ASCII DC sweep simulation data.*

![Figure 7: Spectre DC Sweep Characteristic (Temp & Line Stability)](figures/dc_sweep.png)


## 5. Transistor Operating Points, Headroom & Manufacturability

Worst Pelgrom sigma_Vth: 3.72 mV | Worst Current Mismatch: 5.0% | Est. Input-Referred Thermal Noise: 5.72 nV/sqrt(Hz)

| Device | Module | Region | Id | gm | gm/Id | gm*ro | Vds - Vdsat | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `MN_1` | `I_BM_CORE` | saturation | 19.2 uA | 214.7 uS | 11.2 1/V | 31.0 | 116.3 mV | SAT OK |
| `MN_2` | `I_BM_CORE` | saturation | 19.1 uA | 344.7 uS | 18.0 1/V | 34.7 | 91.0 mV | SAT OK |
| `MP_1` | `I_BM_CORE` | saturation | 19.2 uA | 178.4 uS | 9.3 1/V | 23.7 | 84.8 mV | SAT OK |
| `MP_2` | `I_BM_CORE` | saturation | 19.1 uA | 177.9 uS | 9.3 1/V | 22.7 | 79.7 mV | SAT OK |
| `MP_OUT` | `I_OUT_MIR` | saturation | 19.2 uA | 262.5 uS | 13.7 1/V | 56.0 | 309.4 mV | SAT OK |
| `MN_C1` | `I_BM_CORE` | saturation | 19.2 uA | 300.1 uS | 15.7 1/V | 32.4 | 91.3 mV | SAT OK |
| `MN_C2` | `I_BM_CORE` | saturation | 19.1 uA | 306.2 uS | 16.0 1/V | 58.1 | 361.8 mV | SAT OK |
| `MP_C1` | `I_BM_CORE` | saturation | 19.2 uA | 263.2 uS | 13.7 1/V | 61.2 | 364.3 mV | SAT OK |
| `MP_C2` | `I_BM_CORE` | saturation | 19.1 uA | 257.6 uS | 13.5 1/V | 29.6 | 94.1 mV | SAT OK |
| `MN_BP` | `I_WS_BIAS` | saturation | 10.2 uA | 114.3 uS | 11.2 1/V | 49.9 | 364.4 mV | SAT OK |
| `MN_BN` | `I_WS_BIAS` | saturation | 10.2 uA | 53.5 uS | 5.2 1/V | 58.2 | 356.9 mV | SAT OK |
| `MP_O1` | `I_OUT_MIR` | saturation | 19.2 uA | 178.3 uS | 9.3 1/V | 23.6 | 83.9 mV | SAT OK |
| `MP_BN` | `I_WS_BIAS` | saturation | 10.2 uA | 95.4 uS | 9.3 1/V | 51.2 | 355.2 mV | SAT OK |
| `MP_BP` | `I_WS_BIAS` | saturation | 10.2 uA | 46.4 uS | 4.5 1/V | 79.3 | 335.5 mV | SAT OK |

### Figure 8: MOSFET Saturation Headroom (Vds - Vdsat) & gm/Id Dashboard
*Device-by-device saturation margin vs. spec threshold alongside inversion regime (gm/Id) and intrinsic gain (gm*ro).*

![Figure 8: MOSFET Saturation Headroom (Vds - Vdsat) & gm/Id Dashboard](figures/op_headroom.png)

## 6. Winning Device Sizing, Bound Audit & Next Engineering Actions

| Parameter | Initial | Winning Final | Change (%) | Bounds | Bound Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `w_n` | `2.4u` | **1.97u** | -17.9% | [800n, 20u] | INTERIOR |
| `l_n` | `450n` | **450n** | +0.0% | [150n, 2.5u] | INTERIOR |
| `w_p` | `4.8u` | **3.93u** | -18.1% | [1.5u, 40u] | INTERIOR |
| `l_p` | `450n` | **450n** | +0.0% | [150n, 2.5u] | INTERIOR |
| `r_bias` | `3.2k` | **4.44k** | +38.8% | [500, 25k] | INTERIOR |

### Recommended Engineering Next Actions
- All nominal hard specifications pass with comfortable margin — proceed to PVT corner sweep, Virtuoso layout/PEX, and Monte Carlo mismatch signoff.

---

# suite_07_beta_multiplier — Iteration Log & Engineering Rationale

Total Optimization Iterations: 7 | Accepted Improvements: 3 (43%) | Post-Signoff Probes: 8 | Best Iteration: #11 (SVS = 0.0000)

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
| `smoke` | 1 | 1 | 3.1367 |
| `physics` | 4 | 2 | 0.0000 |
| `signoff` | 8 | 0 | 0.0000 |
| `optimizer` | 2 | 0 | 0.0000 |

## 2. Complete Iteration-by-Iteration Change Table

| Iter | Phase | Targeted Metric | Parameter Changes | SVS | Delta SVS | Status | Engineering Rationale |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `smoke` | `fom_line_sens` | `l_n=450n; l_p=450n; r_bias=3.2k; w_n=2.4u ...` | 3.1367 | baseline | **BEST** | Initial nominal baseline evaluation |
| 2 | `physics` | `i_ref_err_pct` | `r_bias: 3.2k -> 4.08k` | 0.0000 | -3.1367 | **BEST** | CMOS reference skill: analytical R_bias trim (1.27x) for I_ref=28.27 uA -> 20.0 uA |
| 3 | `physics` | `fom_line_sens` | `w_n: 2.4u -> 1.97u` | 0.0000 | +0.0000 | **BEST** | FoM/Area Pareto polish on w_n (2.4u -> 1.97u) |
| 4 | `physics` | `fom_line_sens` | `w_n: 1.97u -> 1.615u` | 1.2872 | +1.2872 | **rejected** | FoM/Area Pareto polish on w_n (1.97u -> 1.615u) |
| 5 | `physics` | `fom_line_sens` | `w_p: 4.8u -> 3.935u` | 0.0000 | +0.0000 | **rejected** | FoM/Area Pareto polish on w_p (4.8u -> 3.935u) |
| 6 | `signoff` | `nominal_signoff_retention` | `w_n: 1.97u -> 2.07u; w_p: 3.935u -> 4.13u` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_+5pct |
| 7 | `signoff` | `nominal_signoff_retention` | `w_n: 1.97u -> 1.87u; w_p: 3.935u -> 3.74u` | 0.2298 | +0.2298 | **SIGNOFF** | signoff_sensitivity_-5pct |
| 8 | `optimizer` | `i_ref_err_pct` | `r_bias: 4.08k -> 3.55k; w_n: 1.97u -> 1.935u; w_p: 3.935u -> 3.87u` | 2.6622 | +2.6622 | **rejected** | Holistic retention polish: center I_ref right at 20.0 uA (<1.5% err) for 100% +/-5% width retention |
| 9 | `signoff` | `nominal_signoff_retention` | `w_n: 1.97u -> 2.07u; w_p: 3.935u -> 4.13u` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_+5pct |
| 10 | `signoff` | `nominal_signoff_retention` | `w_n: 1.97u -> 1.87u; w_p: 3.935u -> 3.74u` | 0.2298 | +0.2298 | **SIGNOFF** | signoff_sensitivity_-5pct |
| 11 | `optimizer` | `i_ref_err_pct` | `r_bias: 4.08k -> 4.44k; w_p: 3.935u -> 3.93u` | 0.0000 | +0.0000 | **rejected** | Holistic retention polish: analytical R_bias trim (4.08k -> 4.44k) centering I_ref at 20.0 uA for 100% +/-5% width retention |
| 12 | `signoff` | `nominal_signoff_retention` | `w_n: 1.97u -> 2.07u; w_p: 3.935u -> 4.13u` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_+5pct |
| 13 | `signoff` | `nominal_signoff_retention` | `w_n: 1.97u -> 1.87u; w_p: 3.935u -> 3.74u` | 0.2298 | +0.2298 | **SIGNOFF** | signoff_sensitivity_-5pct |
| 14 | `signoff` | `nominal_signoff_retention` | `w_n: 1.97u -> 2.07u; w_p: 3.93u -> 4.125u` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_+5pct |
| 15 | `signoff` | `nominal_signoff_retention` | `w_n: 1.97u -> 1.87u; w_p: 3.93u -> 3.735u` | 0.0000 | +0.0000 | **SIGNOFF** | signoff_sensitivity_-5pct |

## 3. Accepted Milestone Engineering Walkthrough

### Iteration 1 (SVS = 3.1367, Hard Specs Passed: 3/4)
- **Targeted Metric:** `fom_line_sens`
- **Parameter Update:** `l_n`: `init` -> `450n`, `l_p`: `init` -> `450n`, `r_bias`: `init` -> `3.2k`, `w_n`: `init` -> `2.4u`, `w_p`: `init` -> `4.8u`
- **Rationale:** Initial nominal baseline evaluation
- **Remaining Gaps:** `i_ref_err_pct` (41.37 % vs <= 10 %)

### Iteration 2 (SVS = 0.0000, Hard Specs Passed: 4/4)
- **Targeted Metric:** `i_ref_err_pct`
- **Parameter Update:** `r_bias`: `3.2k` -> `4.08k`
- **Rationale:** CMOS reference skill: analytical R_bias trim (1.27x) for I_ref=28.27 uA -> 20.0 uA
- **Remaining Gaps:** None — all hard specifications met!

### Iteration 3 (SVS = 0.0000, Hard Specs Passed: 4/4)
- **Targeted Metric:** `fom_line_sens`
- **Parameter Update:** `w_n`: `2.4u` -> `1.97u`
- **Rationale:** FoM/Area Pareto polish on w_n (2.4u -> 1.97u)
- **Remaining Gaps:** None — all hard specifications met!

## 4. Key Trade-Offs Observed in Rejected Probes

- **Iter 4 (`fom_line_sens`):** Moving `w_n` (1.97u -> 1.615u) regressed SVS to 1.2872 — FoM/Area Pareto polish on w_n (1.97u -> 1.615u)
- **Iter 5 (`fom_line_sens`):** Moving `w_p` (4.8u -> 3.935u) regressed SVS to 0.0000 — FoM/Area Pareto polish on w_p (4.8u -> 3.935u)
- **Iter 8 (`i_ref_err_pct`):** Moving `r_bias` (4.08k -> 3.55k), `w_n` (1.97u -> 1.935u), `w_p` (3.935u -> 3.87u) regressed SVS to 2.6622 — Holistic retention polish: center I_ref right at 20.0 uA (<1.5% err) for 100% +/-5% width retention
- **Iter 11 (`i_ref_err_pct`):** Moving `r_bias` (4.08k -> 4.44k), `w_p` (3.935u -> 3.93u) regressed SVS to 0.0000 — Holistic retention polish: analytical R_bias trim (4.08k -> 4.44k) centering I_ref at 20.0 uA for 100% +/-5% width retention
