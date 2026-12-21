# suite_07_beta_multiplier — Circuit Summary & Verification Report

Status: NEAR-PASS / PARTIAL (SVS = 0.4477) | Topology: beta_multiplier (tier2, D = 5) | Process: 65 nm CMOS GP | Generated: 2026-12-21 11:43 UTC

## 1. Executive Verification & Figure-of-Merit Scorecard

| Key Performance Indicator | Value |
| :--- | :--- |
| Nominal Spec Signoff | NEAR-PASS / PARTIAL (SVS = 0.4477) |
| Evaluations to Best Design | Iteration #18 / 18 total evaluations |
| SVS Convergence (Init -> Best) | 1.3826 -> 0.4477 |
| Worst-Case Saturation Margin (Vds - Vdsat) | 291.7 mV |
| Total Active Gate Area (W*L) | 719.20 um^2 |
| Multi-Corner PVT Verification | Not run |
| Post-Signoff +/-5% Width Sensitivity Retention | 0% |

## 2. Modular Circuit Architecture & Per-Module Schematic Breakdown

Architecture: suite_07_beta_multiplier (beta_multiplier)
Modularity Gate: Recommended modular hierarchy (tier2, 5 devices, D=5): separating into functional stages improves schematic readability, per-stage debugging, and reuse.

### Figure 1: Modular Circuit Architecture & Signal Flow
*suite_07_beta_multiplier (beta_multiplier) decomposed into 1 functional block(s).*

![Figure 1: Modular Circuit Architecture & Signal Flow](figures/topology_diagram.png)

| Module Instance | Functional Block | Role | Devices | Interface (In -> Out) | Active Devices / Bias Current |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `I_CORE` | Core Stage (beta_multiplier) | `input_stage` | MN_1, MN_2, MP_1, MP_2, MP_OUT | VIN / IREF -> VOUT / IOUT | 5 MOS (max Id = 19.0 uA) |

### 2.1 Module `I_CORE` — Core Stage (beta_multiplier)
- **Role & Function:** `input_stage` — Single-stage CMOS beta_multiplier core (5 active devices).
- **Port Interface:** Inputs: `VIN / IREF` | Outputs: `VOUT / IOUT` | Supplies: `VDD, VSS`
- **Devices:** MN_1, MN_2, MP_1, MP_2, MP_OUT
- **Stage Operating Summary:** 5 active MOSFETs | Min Vds-Vdsat = 291.7 mV | Avg gm/Id = 11.0 1/V

### Figure 2: Module I_CORE Virtuoso Schematic — Core Stage (beta_multiplier) (c07_beta_multiplier)
*Live Cadence Virtuoso schematic of `c07_beta_multiplier` (MN_1, MN_2, MP_1, MP_2, MP_OUT, 0 schCheck errors).*

![Figure 2: Module I_CORE Virtuoso Schematic — Core Stage (beta_multiplier) (c07_beta_multiplier)](figures/c07_beta_multiplier.png)

## 3. Target vs. Achieved Specifications & Multi-Corner Signoff

| Metric | Target | Achieved | Abs. Margin | Margin (%) | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `i_ref_err_pct` | <= 10 % | **7.585 %** | 2.415 % | +24.1% | PASS |
| `line_sens_pct_v` | <= 12 %/V | **17.37 %/V** | -5.372 %/V | -44.8% | FAIL |
| `p_dc_w` | <= 150.0 uW | **67.2 uW** | 82.8 uW | +55.2% | PASS |
| `min_sat_margin_v` | >= 45.0 mV | **0.2917 V** | 246.7 mV | +548.2% | PASS |

## 4. Cadence ADE L / ViVA Result Graphs & Simulated Waveforms

Direct electrical verification graphs exported from Cadence Virtuoso ADE L / ViVA XL and live Spectre PSF data (including multi-corner PVT overlays where simulated).

### Figure 3: Cadence Virtuoso ADE L / ViVA Result Graph
*Authentic waveform graph exported directly from Cadence Virtuoso ADE L / ViVA XL (vb_adel_viva_07_beta_multiplier.png).*

![Figure 3: Cadence Virtuoso ADE L / ViVA Result Graph](figures/vb_adel_viva_07_beta_multiplier.png)

### Figure 4: Spectre DC Sweep Characteristic
*Measured directly from winning iteration PSF ASCII DC sweep simulation data.*

![Figure 4: Spectre DC Sweep Characteristic](figures/dc_sweep.png)


## 5. Transistor Operating Points, Headroom & Manufacturability

Worst Pelgrom sigma_Vth: N/A mV | Worst Current Mismatch: N/A% | Est. Input-Referred Thermal Noise: N/A nV/sqrt(Hz)

| Device | Module | Region | Id | gm | gm/Id | gm*ro | Vds - Vdsat | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `MN_1` | `I_CORE` | saturation | 18.4 uA | 233.2 uS | 12.7 1/V | 114.6 | 291.7 mV | SAT OK |
| `MN_2` | `I_CORE` | subthreshold | 19.0 uA | 361.1 uS | 19.0 1/V | 218.4 | 533.1 mV | SAT OK |
| `MP_1` | `I_CORE` | saturation | 18.6 uA | 145.6 uS | 7.8 1/V | 207.4 | 585.1 mV | SAT OK |
| `MP_2` | `I_CORE` | saturation | 18.4 uA | 144.0 uS | 7.8 1/V | 145.4 | 307.1 mV | SAT OK |
| `MP_OUT` | `I_CORE` | saturation | 18.6 uA | 145.1 uS | 7.8 1/V | 187.0 | 488.0 mV | SAT OK |

### Figure 5: MOSFET Saturation Headroom (Vds - Vdsat) & gm/Id Dashboard
*Device-by-device saturation margin vs. spec threshold alongside inversion regime (gm/Id) and intrinsic gain (gm*ro).*

![Figure 5: MOSFET Saturation Headroom (Vds - Vdsat) & gm/Id Dashboard](figures/op_headroom.png)

## 6. Winning Device Sizing, Bound Audit & Next Engineering Actions

| Parameter | Initial | Winning Final | Change (%) | Bounds | Bound Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `w_n` | `12u` | **21.56u** | +79.7% | [1u, 40u] | INTERIOR |
| `l_n` | `1.8u` | **4u** | +122.2% | [200n, 4u] | NEAR UPPER |
| `w_p` | `24u` | **24u** | +0.0% | [2u, 80u] | INTERIOR |
| `l_p` | `1.8u` | **4u** | +122.2% | [200n, 4u] | NEAR UPPER |
| `r_bias` | `4.5k` | **4.18k** | -7.1% | [500, 50k] | INTERIOR |

### Recommended Engineering Next Actions
- Close nominal hard-spec gap on `line_sens_pct_v` (achieved 17.37 %/V vs. target <= 12 %/V).
- Parameter `l_n` is near its upper bound (4u vs max 4u); expanding this bound may unlock extra margin.
- Parameter `l_p` is near its upper bound (4u vs max 4u); expanding this bound may unlock extra margin.

---

# suite_07_beta_multiplier — Iteration Log & Engineering Rationale

Total Optimization Iterations: 18 | Accepted Improvements: 8 (44%) | Post-Signoff Probes: 0 | Best Iteration: #18 (SVS = 0.4477)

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
| `smoke` | 1 | 1 | 1.3826 |
| `physics` | 17 | 7 | 0.4477 |

## 2. Complete Iteration-by-Iteration Change Table

| Iter | Phase | Targeted Metric | Parameter Changes | SVS | Delta SVS | Status | Engineering Rationale |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `smoke` | `fom_line_sens` | `l_n=1.8u; l_p=1.8u; r_bias=4.5k; w_n=12u ...` | 1.3826 | baseline | **BEST** | Initial nominal baseline evaluation |
| 2 | `physics` | `i_ref_err_pct` | `r_bias: 4.5k -> 4.18k` | 0.9988 | -0.3838 | **BEST** | Beta-multiplier skill: scale r_bias by 0.93x (I_ref=17.3uA vs 20.0uA) |
| 3 | `physics` | `line_sens_pct_v` | `l_n: 1.8u -> 2.43u; l_p: 1.8u -> 2.43u` | 0.7380 | -0.2608 | **BEST** | Beta-multiplier skill: co-lengthen (l_n, l_p) by 1.35x to boost ro and cut supply line sensitivity |
| 4 | `physics` | `line_sens_pct_v` | `l_n: 2.43u -> 3.28u; l_p: 2.43u -> 3.28u` | 0.8295 | +0.0915 | **rejected** | Beta-multiplier skill: co-lengthen (l_n, l_p) by 1.35x to boost ro and cut supply line sensitivity |
| 5 | `physics` | `line_sens_pct_v` | `r_bias: 4.18k -> 2.3k` | 14.0911 | +13.3531 | **rejected** | line_sens_pct_v missed target (20.86 <= 12.0): perturb dominant sensitivity knobs in the constraint-improving direction. (r_bias: 4.18k -... |
| 6 | `physics` | `line_sens_pct_v` | `r_bias: 4.18k -> 6.48k` | 4.0904 | +3.3524 | **rejected** | line_sens_pct_v missed target (20.86 <= 12.0): perturb dominant sensitivity knobs in the constraint-improving direction. (r_bias: 4.18k -... |
| 7 | `physics` | `line_sens_pct_v` | `w_n: 12u -> 15u` | 0.7330 | -0.0050 | **BEST** | Explore w_n (w_n: 12u -> 15u) |
| 8 | `physics` | `line_sens_pct_v` | `l_n: 2.43u -> 3.28u; l_p: 2.43u -> 3.28u` | 0.5410 | -0.1921 | **BEST** | Beta-multiplier skill: co-lengthen (l_n, l_p) by 1.35x to boost ro and cut supply line sensitivity |
| 9 | `physics` | `line_sens_pct_v` | `l_n: 3.28u -> 4u; l_p: 3.28u -> 4u` | 0.4668 | -0.0742 | **BEST** | Beta-multiplier skill: co-lengthen (l_n, l_p) by 1.35x to boost ro and cut supply line sensitivity |
| 10 | `physics` | `line_sens_pct_v` | `r_bias: 4.18k -> 2.3k` | 15.6777 | +15.2109 | **rejected** | line_sens_pct_v missed target (17.60 <= 12.0): perturb dominant sensitivity knobs in the constraint-improving direction. (r_bias: 4.18k -... |
| 11 | `physics` | `line_sens_pct_v` | `w_n: 15u -> 18.75u` | 0.4501 | -0.0167 | **BEST** | Explore w_n (w_n: 15u -> 18.75u) |
| 12 | `physics` | `line_sens_pct_v` | `r_bias: 4.18k -> 6.06k` | 3.6266 | +3.1765 | **rejected** | line_sens_pct_v missed target (17.40 <= 12.0): perturb dominant sensitivity knobs in the constraint-improving direction. (r_bias: 4.18k -... |
| 13 | `physics` | `line_sens_pct_v` | `w_n: 18.75u -> 23.43u` | 0.4885 | +0.0384 | **rejected** | Explore w_n (w_n: 18.75u -> 23.43u) |
| 14 | `physics` | `line_sens_pct_v` | `r_bias: 4.18k -> 2.3k` | 12.5383 | +12.0882 | **rejected** | line_sens_pct_v missed target (17.40 <= 12.0): perturb dominant sensitivity knobs in the constraint-improving direction. (r_bias: 4.18k -... |
| 15 | `physics` | `line_sens_pct_v` | `r_bias: 4.18k -> 6.48k` | 4.1538 | +3.7037 | **rejected** | line_sens_pct_v missed target (17.40 <= 12.0): perturb dominant sensitivity knobs in the constraint-improving direction. (r_bias: 4.18k -... |
| 16 | `physics` | `line_sens_pct_v` | `w_n: 18.75u -> 14.06u` | 0.5020 | +0.0519 | **rejected** | Explore w_n (w_n: 18.75u -> 14.06u) |
| 17 | `physics` | `line_sens_pct_v` | `r_bias: 4.18k -> 3.55k` | 1.7146 | +1.2645 | **rejected** | Reverse probe on r_bias: line_sens_pct_v missed target (17.40 <= 12.0): perturb dominant sensitivity knobs in the constraint-improving di... |
| 18 | `physics` | `line_sens_pct_v` | `w_n: 18.75u -> 21.56u` | 0.4477 | -0.0024 | **BEST** | Explore w_n (w_n: 18.75u -> 21.56u) |

## 3. Accepted Milestone Engineering Walkthrough

### Iteration 1 (SVS = 1.3826, Hard Specs Passed: 2/4)
- **Targeted Metric:** `fom_line_sens`
- **Parameter Update:** `l_n`: `init` -> `1.8u`, `l_p`: `init` -> `1.8u`, `r_bias`: `init` -> `4.5k`, `w_n`: `init` -> `12u`, `w_p`: `init` -> `24u`
- **Rationale:** Initial nominal baseline evaluation
- **Remaining Gaps:** `i_ref_err_pct` (13.58 % vs <= 10 %), `line_sens_pct_v` (24.3 %/V vs <= 12 %/V)

### Iteration 2 (SVS = 0.9988, Hard Specs Passed: 3/4)
- **Targeted Metric:** `i_ref_err_pct`
- **Parameter Update:** `r_bias`: `4.5k` -> `4.18k`
- **Rationale:** Beta-multiplier skill: scale r_bias by 0.93x (I_ref=17.3uA vs 20.0uA)
- **Remaining Gaps:** `line_sens_pct_v` (23.99 %/V vs <= 12 %/V)

### Iteration 3 (SVS = 0.7380, Hard Specs Passed: 3/4)
- **Targeted Metric:** `line_sens_pct_v`
- **Parameter Update:** `l_n`: `1.8u` -> `2.43u`, `l_p`: `1.8u` -> `2.43u`
- **Rationale:** Beta-multiplier skill: co-lengthen (l_n, l_p) by 1.35x to boost ro and cut supply line sensitivity
- **Remaining Gaps:** `line_sens_pct_v` (20.86 %/V vs <= 12 %/V)

### Iteration 7 (SVS = 0.7330, Hard Specs Passed: 3/4)
- **Targeted Metric:** `line_sens_pct_v`
- **Parameter Update:** `w_n`: `12u` -> `15u`
- **Rationale:** Explore w_n (w_n: 12u -> 15u)
- **Remaining Gaps:** `line_sens_pct_v` (20.8 %/V vs <= 12 %/V)

### Iteration 8 (SVS = 0.5410, Hard Specs Passed: 3/4)
- **Targeted Metric:** `line_sens_pct_v`
- **Parameter Update:** `l_n`: `2.43u` -> `3.28u`, `l_p`: `2.43u` -> `3.28u`
- **Rationale:** Beta-multiplier skill: co-lengthen (l_n, l_p) by 1.35x to boost ro and cut supply line sensitivity
- **Remaining Gaps:** `line_sens_pct_v` (18.49 %/V vs <= 12 %/V)

### Iteration 9 (SVS = 0.4668, Hard Specs Passed: 3/4)
- **Targeted Metric:** `line_sens_pct_v`
- **Parameter Update:** `l_n`: `3.28u` -> `4u`, `l_p`: `3.28u` -> `4u`
- **Rationale:** Beta-multiplier skill: co-lengthen (l_n, l_p) by 1.35x to boost ro and cut supply line sensitivity
- **Remaining Gaps:** `line_sens_pct_v` (17.6 %/V vs <= 12 %/V)

### Iteration 11 (SVS = 0.4501, Hard Specs Passed: 3/4)
- **Targeted Metric:** `line_sens_pct_v`
- **Parameter Update:** `w_n`: `15u` -> `18.75u`
- **Rationale:** Explore w_n (w_n: 15u -> 18.75u)
- **Remaining Gaps:** `line_sens_pct_v` (17.4 %/V vs <= 12 %/V)

### Iteration 18 (SVS = 0.4477, Hard Specs Passed: 3/4)
- **Targeted Metric:** `line_sens_pct_v`
- **Parameter Update:** `w_n`: `18.75u` -> `21.56u`
- **Rationale:** Explore w_n (w_n: 18.75u -> 21.56u)
- **Remaining Gaps:** `line_sens_pct_v` (17.37 %/V vs <= 12 %/V)

## 4. Key Trade-Offs Observed in Rejected Probes

- **Iter 4 (`line_sens_pct_v`):** Moving `l_n` (2.43u -> 3.28u), `l_p` (2.43u -> 3.28u) regressed SVS to 0.8295 — Beta-multiplier skill: co-lengthen (l_n, l_p) by 1.35x to boost ro and cut supply line sensitivity
- **Iter 5 (`line_sens_pct_v`):** Moving `r_bias` (4.18k -> 2.3k) regressed SVS to 14.0911 — line_sens_pct_v missed target (20.86 <= 12.0): perturb dominant sensitivity knobs in the constraint-improving direction. (r_bias: 4.18k -...
- **Iter 6 (`line_sens_pct_v`):** Moving `r_bias` (4.18k -> 6.48k) regressed SVS to 4.0904 — line_sens_pct_v missed target (20.86 <= 12.0): perturb dominant sensitivity knobs in the constraint-improving direction. (r_bias: 4.18k -...
- **Iter 10 (`line_sens_pct_v`):** Moving `r_bias` (4.18k -> 2.3k) regressed SVS to 15.6777 — line_sens_pct_v missed target (17.60 <= 12.0): perturb dominant sensitivity knobs in the constraint-improving direction. (r_bias: 4.18k -...
- **Iter 12 (`line_sens_pct_v`):** Moving `r_bias` (4.18k -> 6.06k) regressed SVS to 3.6266 — line_sens_pct_v missed target (17.40 <= 12.0): perturb dominant sensitivity knobs in the constraint-improving direction. (r_bias: 4.18k -...
