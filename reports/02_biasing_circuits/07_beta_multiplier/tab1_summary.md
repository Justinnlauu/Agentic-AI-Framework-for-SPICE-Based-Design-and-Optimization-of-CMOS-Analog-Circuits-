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
