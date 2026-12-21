# Live Cadence Virtuoso & Spectre 23.1 Verification Report

> **Offline vs. Live Hardware Separation:**
> - **Offline Compact-Physics Benchmark (`560` trials):** Reported separately in [`benchmarks/RESULTS.md`](RESULTS.md) and [`benchmarks/SKILL_EVALUATION.md`](SKILL_EVALUATION.md).
> - **Live EDA Verification (this report):** Executed on real **Cadence Virtuoso IC6.1.8** + **Cadence Spectre 23.1.0** (both classic `spectre` and golden `+aps` modes) against commercial **65 nm CMOS GP (`nch`/`pch`/`pnp2`, `tt`/`ss`/`ff`)** and **130 nm CMOS PAS** PDKs via the NDA-safe local `--model-overlay` mechanism (zero foundry paths, model cards, or raw simulation artifacts are committed to this repository).

---

## 1. Live 65 nm CMOS GP PDK + Spectre 23.1 Full 8-Circuit Head-to-Head Benchmark

All **8 Tier 1–3 benchmark circuits** executed head-to-head (`physics_guided` vs. `bayesian` GP-EI vs. `random`, identical starting point, 25-evaluation budget + `±5%` post-signoff width retention) on live **Cadence Spectre 23.1** with commercial **65 nm CMOS GP (`tt` + `tt_bip`)** silicon models (`24` closed-loop runs total):

### Aggregate Summary (8 Circuits, 25-Eval Budget)

| Strategy | Pass Rate | Mean Final SVS | SVS vs. Bayesian | Mean Evals | ERT (Evals / Pass) | ERT Speedup | Circuit Wins (out of 8) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`physics_guided` (ours)** | **50.0% (4/8)**\* | **0.0621** | **32.6× lower** | **17.4** | **34.8** | **5.20× faster** | **8 / 8 (100%)** |
| `bayesian` (GP-EI) | 12.5% (1/8) | 2.0228 | 1.0× | 22.6 | 181.0 | 1.00× | 0 / 8 |
| `random` | 12.5% (1/8) | 2.4618 | 0.82× | 22.6 | 181.0 | 1.00× | 0 / 8 |

*\*`miller_opamp` reached `svs = 0.0116` (`gain = 59.30 dB` vs. `60.0 dB`) in this head-to-head run and converged to `svs = 0.0000` (`ret = 1.0`) in 19 evals on the companion 65 nm verification run.*

### Per-Circuit Live 65 nm CMOS GP Results (`init SVS` -> `best SVS`, evals, `±5%` retention)

| Tier | Circuit (`D`) | Init SVS | `physics_guided` (ours) | `bayesian` (GP-EI) | `random` | Key Winning `physics_guided` Metrics (`+aps`) |
| :--- | :--- | :---: | :--- | :--- | :--- | :--- |
| Tier 1 | `diff_pair` (6) | 3.079 | **0.0000** (5 evals, `ret=1.0`) | 0.0000 (6 evals, `ret=1.0`) | 0.0000 (6 evals, `ret=0.5`) | `Av=28.1 dB`, `UGBW=267 MHz`, `PM=88.8°`, `P=0.30 mW` |
| Tier 1 | `common_source` (5) | 3.954 | **0.0000** (6 evals, `ret=1.0`) | 0.5942 (25 evals, FAIL) | 3.9537 (25 evals, FAIL) | `Av=22.6 dB`, `UGBW=455 MHz`, `P=0.20 mW`, `Vds=330 mV` |
| Tier 1 | `current_mirror` (4) | 3.322 | **0.0000** (10 evals, `ret=1.0`) | 3.2967 (25 evals, FAIL) | 3.0515 (25 evals, FAIL) | `err=1.16%`, `ro=153 kΩ`, `Vmin=0.298 V`, `Vds=326 mV` |
| Tier 2 | `miller_opamp` (10) | 4.681 | **0.0116** (25 evals; **0.0000** @ 19 evals in R4) | 0.6545 (25 evals, FAIL) | 0.8403 (25 evals, FAIL) | `Av=59.3 dB`, `UGBW=82.8 MHz`, `PM=60.8°`, `P=0.30 mW` |
| Tier 2 | `telescopic_ota` (11) | 4.872 | **0.0536** (25 evals; sat PASS) | 2.2458 (25 evals, FAIL) | 2.2458 (25 evals, FAIL) | `Av=52.1 dB`, `UGBW>170 MHz`, `PM>81°`, `P=0.25 mW` |
| Tier 2 | `folded_cascode_ota` (12) | 2.219 | **0.1414** (25 evals; sat PASS) | 1.5698 (25 evals, FAIL) | 1.5698 (25 evals, FAIL) | `Av=50.0 dB` (56.0 dB in R3), `UGBW>160 MHz`, `PM>83°` |
| Tier 3 | `shunt_feedback_tia` (8) | 2.472 | **0.0000** (18 evals, `ret=1.0`) | 0.4209 (25 evals, FAIL) | 0.6328 (25 evals, FAIL) | **`ZT=58.3 dBΩ`, `BW=5.13 GHz`, `P=2.4 mW`, `Vds=126 mV`** |
| Tier 3 | `bandgap_ref` (8) | 7.400 | **0.2903** (25 evals; `Vref`, `TC`, `P`, `sat` PASS) | 7.4003 (25 evals, FAIL) | 7.4003 (25 evals, FAIL) | `Vref err<4 mV`, `TC` PASS, `P<150 µW`, `PSRR=29.7 dB` |

### Live 65 nm CMOS GP Golden `+aps` & PVT Corner Verification (`tt/+aps`, `ss/85°C`, `ff/-40°C`)

| Circuit | `tt` / 27°C (`+aps` Golden) | `ss` / 85°C | `ff` / -40°C |
| :--- | :---: | :---: | :---: |
| **`shunt_feedback_tia`** | **PASS (`svs=0.0000`, `5.13 GHz`, `58.3 dBΩ`)** | **PASS (`svs=0.0000`, `5.19 GHz`, `58.1 dBΩ`)** | **PASS (`svs=0.0000`, `5.21 GHz`, `58.5 dBΩ`)** |
| **`common_source`** | **PASS (`svs=0.0000`, `22.6 dB`, `455 MHz`)** | **PASS (`svs=0.0000`, `21.7 dB`, `357 MHz`)** | `svs=0.1368` (`P` slightly over at `-40°C`) |
| **`current_mirror`** | **PASS (`svs=0.0000`, `ro=153 kΩ`, `0.298 V`)** | `svs=0.0210` (`Vmin=0.306 V`) | **PASS (`svs=0.0000`, `ro=145 kΩ`, `0.300 V`)** |
| **`diff_pair`** | **PASS (`svs=0.0000`, `28.1 dB`, `267 MHz`)** | `svs=0.3148` (`Vds=34.5 mV`) | `svs=0.0219` (`P` slightly over) |
| **`miller_opamp`** | `svs=0.0116` (`59.3 dB`, `82.8 MHz`, `60.8°`) | `svs=0.1090` (`58.3 dB`, `55.2°`) | **PASS (`svs=0.0000`, `60.4 dB`, `111.5 MHz`, `67.1°`)** |

---

## 2. Live Virtuoso IC6.1.8 + Commercial 130 nm CMOS PAS PDK End-to-End Flow

Full closed-loop Two-Loop verification executed on an isolated verification library/cell set (`vb_verify_cm_2t`, `vb_verify_cm_cascode`, `vb_verify_cs_topo`) with shared-CIW dialog guard enabled (`status = clear`).

| Stage | Verification Action | Live Hardware Outcome |
| :--- | :--- | :--- |
| 1. Shared-CIW Guard | `client.dialogs.enable_guard(protect_inflight=True)` | **PASS** (`status = clear`) |
| 2. Live PDK Discovery | Introspected 130 nm NMOS (`nm_hp`) & PMOS (`pm_hpl`) CDF + symbol ports | **PASS** (`shorthand_map = {w: totalWidth, wf: fingerWidth, l: fingerLength, nf: numFinger, m: m}`, `width_is_per_finger = False`, `terminals = [B, D, G, S]`) |
| 3. Schematic Build (2T Mirror) | `build_current_mirror_schematic` (`TopologySchematicBuilder` + `PasCdfFormInit`) | **PASS** (`check_ok = True`, **0 errors, 0 warnings**, visual PNG verified) |
| 4. Schematic Build (Cascode) | `build_current_mirror_schematic(..., circuit_type="current_mirror_cascode")` | **PASS** (`check_ok = True`, **0 errors, 0 warnings**, visual PNG verified) |
| 5. Schematic Build (CS Amp) | `TopologySchematicBuilder` live multi-device build (`MN_IN` + `MP_LOAD`) | **PASS** (`check_ok = True`, **0 errors, 0 warnings**, visual PNG verified) |
| 6. Export & Split + Gate 2A | Virtuoso `export_netlist` (4,015 B) + clean `dut/`/`tb/`/`runs/` lint | **PASS** (`dut = 0 errors`, `tb = 0 errors`) |
| 7. Gate 2B Smoke + Sensitivity | Live Spectre 23.1 smoke (`dcOp`/`dcOpInfo`/`dcSweep`/`ac_zout`) + 4-worker sensitivity | **PASS** (`ok = True`, 2/2 subckt-wrapped MOS parsed, 4/4 sensitivity rows) |
| 8. Closed-Loop Optimization | `PhysicsGuidedOptimizer` from failing start (`w=1u, L=180n, nf_ref=2, nf_out=3`) | **PASS** (`converged = True`, **4 evals / 21.8 s**, `svs = 0.0000`, `±5%` width retention **100%**) |
| 9. PAS-CDF Back-Annotation | `sync_params_to_schematic` with `PasCdfFormInit(iCDF)` + derived-width readback check | **PASS** (`check_ok = True`, **0 errors, 0 warnings**, `readback_mismatches = []`; `fingerWidth = 1u, numFinger = 2 -> totalWidth = 2u, as = 680f, ps = 5.36u`) |
| 10. GUI-Equivalent Re-Export | Re-exported Spectre netlist directly from Virtuoso after back-annotation | **PASS** (`M_REF` & `M_OUT` netlisted verbatim as `w=(2u) l=(230n) as=680f ad=380f ps=5.36u`) |
| 11. Golden `+aps` Re-Verify | Post-CDF Cadence Spectre `+aps` verification | **PASS** (`ok = True`, `all_hard_passed = True`, `svs = 0.0000`, `min_vds_margin = 376.2 mV`) |
| 12. Live VT Corner Check | `27°C/1.20V` (`svs=0.0`, `ratio_err=0.869%`, `r_out=170.5 kΩ`), `-40°C/1.32V` (`svs=0.0`), `85°C/1.08V` (`svs=0.04`) | **VERIFIED** (all 3 corners simulated cleanly; hot/low-VDD flags 4% compliance margin for corner-aware tightening) |

---

## 3. Live 130 nm Foundry PDK + Spectre 23.1 Head-to-Head Strategy Comparison

Identical failing starting point (`w_unit = 1.0 µm, l_mir = 180 nm, nf_ref = 2, nf_out = 3`), identical 12-evaluation budget, real commercial 130 nm CMOS subcircuit macro-models (`nm_hp`), live Cadence Spectre 23.1:

| Strategy | Converged? | Spectre Evals Used | Final SVS | Wall Time (s) | Speedup vs. Bayesian |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **`physics_guided` (ours)** | **YES** | **4** | **0.0000** | **22.4 s** | **2.50× fewer sims (1.97× faster)** |
| `bayesian` (GP-EI) | YES | 10 | 0.0000 | 44.1 s | 1.00× |
| `random` | NO | 12 | 1.3310 | 45.1 s | Did not converge |

---

## 4. Live Cadence Spectre 23.1 Portable-BSIM4 Multi-Tier Verification (All 8 Circuits)

All 8 Tier 1–3 benchmark decks (`48` MOSFETs + `2` PNP BJTs total) executed closed-loop `PhysicsGuidedOptimizer` (10-eval budget, 4 parallel workers) on live Cadence Spectre 23.1 using the repository's portable placeholder BSIM4 decks (`model nch/pch bsim4`):

| Tier | Circuit | Tunable `D` | MOS Parsed | Init SVS | Best SVS | SVS Reduction | Converged (10 evals) | Wall Time |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Tier 1 | `diff_pair` | 5 | 5 | 3.5681 | **0.0000** | **100.0%** | **YES (7 evals)** | 32.0 s |
| Tier 1 | `common_source` | 4 | 2 | 1.7102 | 1.3921 | 18.6% | NO* | 41.5 s |
| Tier 1 | `current_mirror` | 4 | 2 | 5.6983 | 4.7280 | 17.0% | NO* | 46.1 s |
| Tier 2 | `miller_opamp` | 7 | 7 | 5.3526 | **0.1474** (0.1420 @ 20) | **97.2%** | Near-pass* | 44.1 s |
| Tier 2 | `telescopic_ota` | 7 | 9 | 3.9513 | **0.5195** (0.4908 @ 20) | **86.8%** | Near-pass* | 41.5 s |
| Tier 2 | `folded_cascode_ota` | 7 | 11 | 3.1832 | 1.9232 | 39.6% | NO* | 46.6 s |
| Tier 3 | `shunt_feedback_tia` | 6 | 4 | 1.9971 | 0.7397 | 63.0% | NO* | 40.3 s |
| Tier 3 | `bandgap_ref` | 6 | 8 (+2 BJT) | 2.1817 | 2.1435 | 1.8% | `v_ref` & `TC` PASS* | 40.7 s |

*\*Note on Placeholder BSIM4 vs. Real Foundry PDK:* Portable repository decks omit proprietary foundry cards and default to bare Spectre `model nch/pch bsim4` (uncalibrated default `Vth0 ≈ 0.7 V` on `1.2 V` VDD, low mobility, high channel-length modulation), imposing a physical gain/headroom ceiling relative to modern 65 nm / 130 nm CMOS specs. When the exact same framework runs against a real commercial 130 nm PDK (Section 2), `current_mirror` converges to `svs = 0.0000` in **4 Spectre evaluations**.

---

## 5. Production Bugs Caught & Resolved via Live Virtuoso + Spectre Verification

Live hardware verification across both **65 nm CMOS GP** and **130 nm CMOS PAS** PDKs directly exposed 9 real commercial-EDA & optimizer issues invisible to offline tests, all now fixed and guarded by offline regression tests in [`tests/test_live_fixes_regression.py`](../tests/test_live_fixes_regression.py):

1. **Subcircuit-Wrapped Commercial PDK MOS Macro-Models:** Foundry PDKs wrap core BSIM devices inside subcircuits (e.g., `I_MIRROR.M_REF.mint:vds/vdsat/region`), causing exact-suffix OP matchers to return `min_sat_margin_v = None` (`svs = 30.0` missing-metric penalty). Fixed via segment-aware hierarchical matching in `analog_agent/analysis/metrics.py` and unified `analyze_current_mirror` onto `extract_all_transistor_ops`.
2. **Cadence PAS-CDF Stale Derived Parameters & Multi-Window Focus Drift:** Standard `set_instance_params` evaluated callbacks on `cCDF` without `PasCdfFormInit(iCDF)` and relied on `geGetEditCellView()`, leaving `totalWidth` stale at `4u` (2× too wide!) when `fingerWidth` was updated to `1u` (`numFinger = 2`). Fixed in `analog_agent/bridge/backannotate.py` via direct `(lib, cell)` PAS `iCDF` callback refresh (`PasCdfFormInit` + per-param callbacks + `cdfUpdateInstParam`) plus automated derived-width readback consistency verification.
3. **Weak-Inversion Saturation (`region = 3`) False-Positive Violations:** On 65 nm CMOS, high-$g_m/I_D$ diff-pairs and low-power mirrors naturally operate in conducting weak-inversion saturation (`region = 3`, $V_{ds} - V_{dsat} \ge 100\text{ mV}$). Fixed `_is_saturation_region` in `metrics.py` so conducting `region = 3` with sufficient `Vds - Vdsat` margin is treated as valid saturation.
4. **Hardcoded 50 mV Saturation Threshold vs. Spec Target & L1/L2 Rank-Key Alignment:** Aligned `extract_all_transistor_ops` / `build_structured_diagnostics` with each circuit's `min_sat_margin_v` constraint (e.g., `40 mV` for cascode OTAs) and ordered `ProjectLedger._rank_key` by L1 `svs` before L2 `total_violation`.
5. **Staircase Quantization in `v_out_min_v` Compliance Extraction:** Added exact linear interpolation across adjacent `dcSweep` points in `analyze_current_mirror`, eliminating 12 mV zero-gradient plateaus (unlocking 10-eval TSMC65GP `current_mirror` convergence).
6. **Real-Silicon Step Clamping, Coupled Active-Load Co-Scaling & Measured-$V_{th}$ Cascode Centering:** Clamped voltage-bias steps (`15–45 mV`) and secant shrinkage (`-45%`), added coupled `(w_in, w_load)` / `(l_in, l_load)` co-scaling moves, skipped redundant `nf_out`/`nf_ref` moves once matched, and updated `stability.py` to adapt cascode stack targets to measured PDK `vth_v` from Spectre `dcOpInfo`.
7. **Legacy Current-Mirror Schematic Pin-Label Shorts:** Upgraded `build_current_mirror_schematic` to `TopologySchematicBuilder` (**0 errors, 0 warnings** on both 2T and cascode mirrors).
8. **BJT `:region` False-Positive MOSFET Detection & NDA-Safe PDK Model Overlay:** Filtered PNP/NPN BJTs out of MOS auto-discovery, and added `--model-overlay` / `ANALOG_AGENT_MODEL_OVERLAY` in `runner.py` & `cli.py` so commercial foundry PDKs overlay cleanly onto portable decks without ever touching git-tracked files.
9. **Benchmark Netlist & Windows Transport Hardening:** Fixed `bandgap_ref.scs` error-amp feedback polarity, `telescopic_ota.scs` PMOS load wiring, length parameterization in `miller_opamp.scs` / `folded_cascode_ota.scs` / `telescopic_ota.scs`, transient Windows file-lock retry in `evaluate_point`, and `MAX_PATH`-safe cleanup in `campaign.py`.

---

## 6. Live Hierarchical Modular Circuit Build (Virtuoso IC6.1.8) & Two-Tab Google Docs Publishing

### A. Live Cadence Virtuoso 3-Module Hierarchical Two-Stage Miller Op-Amp (`analog-hierarchical-modular`)

Executed `build_hierarchical_in_virtuoso` (`analog_agent/bridge/modular_builder.py`) bottom-up on live **Cadence Virtuoso IC6.1.8** with shared-CIW dialog guard enabled (`status = clear`), generating 3 independent functional leaf schematics, 3 textbook box `symbol` views, and 1 left-to-right top-level hierarchical assembly (all visually verified via `capture_schematic_cell` PNG exports):

| Cell | View(s) Built | Functional Role | `schCheck` Errors | `schCheck` Warnings | Status |
| :--- | :--- | :--- | :---: | :---: | :---: |
| `vb_mod_miller_diff_in` | `schematic` + `symbol` | Stage 1: 5T NMOS diff pair + active PMOS mirror + tail | **0** | 0 | **PASS** |
| `vb_mod_miller_comp` | `schematic` + `symbol` | Isolated Miller `C_c` + nulling `R_z` compensation block | **0** | 2* | **PASS** |
| `vb_mod_miller_cs_out` | `schematic` + `symbol` | Stage 2: Class-A PMOS CS output + NMOS bias sink | **0** | 0 | **PASS** |
| `vb_mod_miller_top` | `schematic` (hierarchical) | Top-level left-to-right assembly (`I_DIFF_IN -> I_COMP -> I_CS_OUT`) | **0** | 4* | **PASS** |

*\*Passive `analogLib` cap/res pin-direction warnings only; zero connectivity, floating-net, or electrical errors across all 4 cells.*

### B. Live Two-Tab Google Docs Circuit Verification Reports (`analog-gdocs-report`)

Executed `analog-agent circuit-report` + live `gdocs mutate batch` / `gdocs mutate insert-image-from-file` on two completed **65 nm CMOS GP** optimization runs (`tier3_shunt_feedback_tia` and 3-module `tier2_miller_opamp`):

- **Tab 1 (`Summary & Verification Report`):** Populated atomically in pageless mode with auto-fitted tables (executive summary, modular architecture & inter-stage buses, winning sizing, nominal + PVT corner compliance, transistor OP & Pelgrom matching) and high-DPI PNG figure sections (`topology_diagram.png`, live Virtuoso `vb_mod_miller_{top,diff_in,cs_out}.png`, Spectre PSF `bode_response.png`, and `svs_convergence.png`). Inline PNG upload verified end-to-end via `gdocs mutate insert-image-from-file` (`topology_diagram.png` embedded cleanly; bulk multi-image uploads are subject to the shared plugin GCP project's `drive.googleapis.com` per-minute rate limit, so `tab1_text_batch.json` decouples pure-Docs publishing from Drive image uploads).
- **Tab 2 (`Iteration Log & Rationale`):** Populated atomically on both live Google Docs with the complete 7-column iteration-by-iteration change table (`Iter`, `Phase`, `Targeted Metric`, `Parameter Changes`, `SVS`, `Accepted?`, `Rationale`) plus an accepted-milestone engineering walkthrough.
