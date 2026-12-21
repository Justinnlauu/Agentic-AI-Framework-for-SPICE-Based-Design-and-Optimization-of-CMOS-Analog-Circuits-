# suite_06_cascode_mirror — Circuit Summary & Verification Report

Status: CONVERGED (ALL HARD SPECS PASSED) | Topology: current_mirror_cascode (tier1, D = 5) | Process: 65 nm CMOS GP | Generated: 2026-12-21 11:38 UTC

## 1. Executive Verification & Figure-of-Merit Scorecard

| Key Performance Indicator | Value |
| :--- | :--- |
| Nominal Spec Signoff | CONVERGED (ALL HARD SPECS PASSED) |
| Evaluations to Best Design | Iteration #7 / 6 total evaluations |
| SVS Convergence (Init -> Best) | 2.1898 -> 0.0000 |
| Worst-Case Saturation Margin (Vds - Vdsat) | 70.7 mV |
| Total Active Gate Area (W*L) | 10.08 um^2 |
| Multi-Corner PVT Verification | Not run |
| Post-Signoff +/-5% Width Sensitivity Retention | 100% |
| Output Impedance / Power | 22593.4 kOhm/mW |

## 2. Modular Circuit Architecture & Per-Module Schematic Breakdown

Architecture: suite_06_cascode_mirror (current_mirror_cascode)
Modularity Gate: Recommended modular hierarchy for multi-stage topology 'current_mirror_cascode'.

### Figure 1: Modular Circuit Architecture & Signal Flow
*suite_06_cascode_mirror (current_mirror_cascode) decomposed into 1 functional block(s).*

![Figure 1: Modular Circuit Architecture & Signal Flow](figures/topology_diagram.png)

| Module Instance | Functional Block | Role | Devices | Interface (In -> Out) | Active Devices / Bias Current |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `I_CORE` | Core Stage (current_mirror_cascode) | `input_stage` | M_REF, M_OUT, M_CAS_REF, M_CAS_OUT | VIN / IREF -> VOUT / IOUT | 4 MOS (max Id = 50.2 uA) |

### 2.1 Module `I_CORE` — Core Stage (current_mirror_cascode)
- **Role & Function:** `input_stage` — Single-stage CMOS current_mirror_cascode core (4 active devices).
- **Port Interface:** Inputs: `VIN / IREF` | Outputs: `VOUT / IOUT` | Supplies: `VDD, VSS`
- **Devices:** M_REF, M_OUT, M_CAS_REF, M_CAS_OUT
- **Stage Operating Summary:** 4 active MOSFETs | Min Vds-Vdsat = 70.7 mV | Avg gm/Id = 16.0 1/V

### Figure 2: Module I_CORE Virtuoso Schematic — Core Stage (current_mirror_cascode) (c06_cascode_mirror)
*Live Cadence Virtuoso schematic of `c06_cascode_mirror` (M_REF, M_OUT, M_CAS_REF, M_CAS_OUT, 0 schCheck errors).*

![Figure 2: Module I_CORE Virtuoso Schematic — Core Stage (current_mirror_cascode) (c06_cascode_mirror)](figures/c06_cascode_mirror.png)

## 3. Target vs. Achieved Specifications & Multi-Corner Signoff

| Metric | Target | Achieved | Abs. Margin | Margin (%) | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `ratio_error_pct` | <= 1.5 % | **0.3708 %** | 1.129 % | +75.3% | PASS |
| `r_out_dc_ohm` | >= 1.00 MOhm | **2.72 MOhm** | 1.72 MOhm | +171.6% | PASS |
| `v_out_min_v` | <= 0.55 V | **169.8 mV** | 0.3802 V | +69.1% | PASS |
| `min_sat_margin_v` | >= 45.0 mV | **70.7 mV** | 25.7 mV | +57.1% | PASS |

## 4. Cadence ADE L / ViVA Result Graphs & Simulated Waveforms

Direct electrical verification graphs exported from Cadence Virtuoso ADE L / ViVA XL and live Spectre PSF data (including multi-corner PVT overlays where simulated).

### Figure 3: Cadence Virtuoso ADE L / ViVA Result Graph
*Authentic waveform graph exported directly from Cadence Virtuoso ADE L / ViVA XL (vb_adel_viva_06_cascode_mirror.png).*

![Figure 3: Cadence Virtuoso ADE L / ViVA Result Graph](figures/vb_adel_viva_06_cascode_mirror.png)

### Figure 4: Spectre AC Bode Magnitude & Phase Response
*Measured directly from live Spectre PSF ASCII AC simulation data with specification target lines.*

![Figure 4: Spectre AC Bode Magnitude & Phase Response](figures/bode_response.png)

### Figure 5: Spectre DC Sweep Characteristic
*Measured directly from winning iteration PSF ASCII DC sweep simulation data.*

![Figure 5: Spectre DC Sweep Characteristic](figures/dc_sweep.png)


## 5. Transistor Operating Points, Headroom & Manufacturability

Worst Pelgrom sigma_Vth: N/A mV | Worst Current Mismatch: N/A% | Est. Input-Referred Thermal Noise: N/A nV/sqrt(Hz)

| Device | Module | Region | Id | gm | gm/Id | gm*ro | Vds - Vdsat | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `M_REF` | `I_CORE` | saturation | 50.0 uA | 748.0 uS | 15.0 1/V | 34.8 | 123.0 mV | SAT OK |
| `M_OUT` | `I_CORE` | saturation | 50.2 uA | 750.8 uS | 15.0 1/V | 36.0 | 132.1 mV | SAT OK |
| `M_CAS_REF` | `I_CORE` | saturation | 50.0 uA | 839.3 uS | 16.8 1/V | 22.4 | 70.7 mV | SAT OK |
| `M_CAS_OUT` | `I_CORE` | subthreshold | 50.2 uA | 869.3 uS | 17.3 1/V | 48.8 | 476.2 mV | SAT OK |

### Figure 6: MOSFET Saturation Headroom (Vds - Vdsat) & gm/Id Dashboard
*Device-by-device saturation margin vs. spec threshold alongside inversion regime (gm/Id) and intrinsic gain (gm*ro).*

![Figure 6: MOSFET Saturation Headroom (Vds - Vdsat) & gm/Id Dashboard](figures/op_headroom.png)

## 6. Winning Device Sizing, Bound Audit & Next Engineering Actions

| Parameter | Initial | Winning Final | Change (%) | Bounds | Bound Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `w_unit` | `2u` | **2.1u** | +5.0% | [500n, 10u] | INTERIOR |
| `l_mir` | `350n` | **350n** | +0.0% | [120n, 1.5u] | INTERIOR |
| `l_cas` | `250n` | **250n** | +0.0% | [100n, 1u] | INTERIOR |
| `v_cas` | `780m` | **630m** | -19.2% | [550m, 1.05] | INTERIOR |
| `nf_out` | `4` | **4** | +0.0% | [2, 8] | INTERIOR |

### Recommended Engineering Next Actions
- All nominal hard specifications pass with comfortable margin — proceed to PVT corner sweep, Virtuoso layout/PEX, and Monte Carlo mismatch signoff.
