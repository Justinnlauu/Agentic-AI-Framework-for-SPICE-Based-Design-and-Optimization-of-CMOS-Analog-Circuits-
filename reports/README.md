# Progressive 10+1 CMOS Analog IC Benchmark Suite — Verification Reports

Complete live **Cadence Spectre 23.1 (65 nm CMOS GP)** closed-loop sizing, **Cadence Virtuoso IC6.1.8** schematic synthesis (`analog_suite_10` library with 4 native Library Manager categories, `0 schCheck errors`), authentic **ADE L / ViVA XL** waveform captures, and two-tab engineering reports accessible directly from this repository.

## Executive Suite Scorecard

- **Circuits Completed:** **11 / 11** across 4 progressive categories
- **Spectre 65 nm CMOS Nominal Convergence:** **7 / 11 PASS**
- **Virtuoso Schematic Verification (`analog_suite_10`):** **11 / 11 circuits (17 schematic cells, all 0 `schCheck` errors)**
- **Live Cadence ADE L / ViVA Waveform Captures:** **11 / 11 circuits**
- **Cadence Host Directory:** `~/proj/analog_agent_suite/<category>/<circuit>/{netlist,sim,adel_viva,shots}`

## Structured Folder Map (Repo ↔ Cadence Host ↔ Virtuoso Library Manager)

| Category | Repo Reports Folder | Benchmarks Folder | Virtuoso Library Manager Category (`analog_suite_10`) |
| :--- | :--- | :--- | :--- |
| **01 · Elementary Stages (4)** | `reports/01_elementary_stages/` | `benchmarks/progressive_suite/01_elementary_stages/` | `01_Elementary_Stages` |
| **02 · Biasing Circuits (3)** | `reports/02_biasing_circuits/` | `benchmarks/progressive_suite/02_biasing_circuits/` | `02_Biasing_Circuits` |
| **03 · Amplifier Topologies (3)** | `reports/03_amplifier_topologies/` | `benchmarks/progressive_suite/03_amplifier_topologies/` | `03_Amplifier_Topologies` |
| **04 · Final Benchmark (1)** | `reports/04_final_benchmark/` | `benchmarks/progressive_suite/04_final_benchmark/` | `04_Final_Benchmark` |
| **05 · Additional Modular (2)** | `reports/05_additional_benchmarks/` | `benchmarks/tier2_miller_opamp/`, `benchmarks/tier3_shunt_feedback_tia/` | `vb_c13_optical_rx` (3-Module Hierarchies) |

## Per-Circuit Verification Matrix & Direct Report Links

| # | Category | Circuit | Hierarchy | Evals | Best SVS | Status | Key 65 nm Silicon Metrics | Virtuoso Cells | Repo Report | Interactive HTML | Google Doc (Live Images) |
| :--- | :--- | :--- | :--- | :---: | :---: | :---: | :--- | :--- | :--- | :--- | :--- |
| 01 | 01 · Elementary Stages | **Diode-Load Common-Source** | Flat | 12 | `0.0000` | **PASS** | Av=10.44 dB, UGBW=285.46 MHz, BW=89.96 MHz, P=50.40 uW | `c01_diode_load` | [Report](01_elementary_stages/01_diode_load/README.md) | [HTML](01_elementary_stages/01_diode_load/circuit_report.html) | — |
| 02 | 01 · Elementary Stages | **Common-Source Amplifier** | Flat | 6 | `0.0000` | **PASS** | Av=22.63 dB, UGBW=477.44 MHz, BW=35.35 MHz, P=243.27 uW | `c02_common_source` | [Report](01_elementary_stages/02_common_source/README.md) | [HTML](01_elementary_stages/02_common_source/circuit_report.html) | — |
| 03 | 01 · Elementary Stages | **Source Follower Buffer** | Flat | 1 | `0.0000` | **PASS** | Av=-1.41 dB, BW=2426.84 MHz, P=307.39 uW | `c03_source_follower` | [Report](01_elementary_stages/03_source_follower/README.md) | [HTML](01_elementary_stages/03_source_follower/circuit_report.html) | — |
| 04 | 01 · Elementary Stages | **Common-Gate Amplifier** | Flat | 4 | `0.0000` | **PASS** | Av=26.88 dB, UGBW=1226.66 MHz, BW=55.61 MHz, P=209.21 uW | `c04_common_gate` | [Report](01_elementary_stages/04_common_gate/README.md) | [HTML](01_elementary_stages/04_common_gate/circuit_report.html) | — |
| 05 | 02 · Biasing Circuits | **2T Current Mirror** | Flat | 10 | `0.0000` | **PASS** | Err=1.25 %, Rout=152.79 kOhm, Vmin=0.30 V, Iref=50.00 uA, P=120.75 uW | `c05_current_mirror` | [Report](02_biasing_circuits/05_current_mirror/README.md) | [HTML](02_biasing_circuits/05_current_mirror/circuit_report.html) | — |
| 06 | 02 · Biasing Circuits | **4T Cascode Current Mirror** | Flat | 6 | `0.0000` | **PASS** | Err=0.37 %, Rout=2.72 MOhm, Vmin=0.17 V, Iref=50.00 uA, P=120.22 uW | `c06_cascode_mirror` | [Report](02_biasing_circuits/06_cascode_mirror/README.md) | [HTML](02_biasing_circuits/06_cascode_mirror/circuit_report.html) | — |
| 07 | 02 · Biasing Circuits | **Beta-Multiplier Reference** | Flat | 18 | `0.4477` | PARTIAL (0.4477) | Iref=18.48 uA, Line=17.37 %/V, P=67.19 uW | `c07_beta_multiplier` | [Report](02_biasing_circuits/07_beta_multiplier/README.md) | [HTML](02_biasing_circuits/07_beta_multiplier/circuit_report.html) | — |
| 08 | 03 · Amplifier Topologies | **Differential Amplifier (5T)** | Flat | 5 | `0.0000` | **PASS** | Av=28.12 dB, UGBW=254.41 MHz, BW=10.04 MHz, PM=88.99 deg, P=247.44 uW | `c08_diff_pair` | [Report](03_amplifier_topologies/08_diff_pair/README.md) | [HTML](03_amplifier_topologies/08_diff_pair/circuit_report.html) | — |
| 09 | 03 · Amplifier Topologies | **Telescopic Cascode Op-Amp (3-Module)** | 3-Module | 18 | `0.0581` | PARTIAL (0.0581) | Av=51.80 dB, UGBW=213.07 MHz, BW=0.55 MHz, PM=82.11 deg, P=264.57 uW | `c09_telescopic_top`, `c09_telescopic_diff_in`, `c09_telescopic_cascode`, `c09_telescopic_pmos_load` | [Report](03_amplifier_topologies/09_telescopic_cascode/README.md) | [HTML](03_amplifier_topologies/09_telescopic_cascode/circuit_report.html) | — |
| 10 | 03 · Amplifier Topologies | **Folded-Cascode Op-Amp (3-Module)** | 3-Module | 18 | `0.1494` | PARTIAL (0.1494) | Av=49.55 dB, UGBW=193.18 MHz, BW=0.64 MHz, PM=85.63 deg, P=652.39 uW | `c10_folded_top`, `c10_folded_diff_in`, `c10_folded_fold_cas`, `c10_folded_nmos_load` | [Report](03_amplifier_topologies/10_folded_cascode/README.md) | [HTML](03_amplifier_topologies/10_folded_cascode/circuit_report.html) | — |
| 11 | 04 · Final Benchmark | **Subthreshold 2T Voltage Reference** | Flat | 18 | `5.4987` | PARTIAL (5.4987) | Vref=235.98 mV, TC=342.26 ppm/C, Line=26.92 mV/V, P=29.0 nW | `c11_subthreshold_2t_ref` | [Report](04_final_benchmark/11_subthreshold_2t_ref/README.md) | [HTML](04_final_benchmark/11_subthreshold_2t_ref/circuit_report.html) | — |

## Additional Flagship 3-Module Benchmarks (Multi-Corner `tt/+aps`, `ss/85°C`, `ff/-40°C`)

| Circuit | Hierarchy | Key 65 nm Silicon Metrics (`+aps`) | Virtuoso Cells (`0 schCheck errors`) | Repo Report | Interactive HTML | Google Doc (Live Images) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Two-Stage Miller Op-Amp (3-Module)** | 3-Module | Av=59.3 dB (60.4 dB @ ff), UGBW=82.8 MHz, PM=60.8 deg, P=299 uW | `vb_mod_miller_top`, `vb_mod_miller_diff_in`, `vb_mod_miller_comp`, `vb_mod_miller_cs_out` | [Report](05_additional_benchmarks/miller_opamp/README.md) | [HTML](05_additional_benchmarks/miller_opamp/circuit_report.html) | — |
| **Broadband Shunt-Feedback TIA (3-Module)** | 3-Module | **PASS all 3 PVT corners**: ZT=58.3 dBOhm, BW=5.13 GHz, P=2.40 mW | `vb_mod_tia_top`, `vb_mod_tia_core_amp`, `vb_mod_tia_fb_peak`, `vb_mod_tia_out_buf` | [Report](05_additional_benchmarks/shunt_feedback_tia/README.md) | [HTML](05_additional_benchmarks/shunt_feedback_tia/circuit_report.html) | — |
