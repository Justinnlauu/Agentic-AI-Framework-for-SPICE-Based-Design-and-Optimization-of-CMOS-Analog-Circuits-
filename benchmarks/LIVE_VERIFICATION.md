# Live Cadence Virtuoso & Spectre 23.1 Verification Report

> **Offline vs. Live Hardware Separation:**
> - **Offline Compact-Physics Benchmark (`560` trials):** Reported separately in [`benchmarks/RESULTS.md`](RESULTS.md) and [`benchmarks/SKILL_EVALUATION.md`](SKILL_EVALUATION.md).
> - **Live EDA Verification (this report):** Executed on real **Cadence Virtuoso IC6.1.8** + **Cadence Spectre 23.1.0** (both classic `spectre` and golden `+aps` modes) against a commercial **130 nm CMOS PAS PDK** (anonymized; zero foundry paths, model cards, or raw simulation artifacts are committed to this repository).

---

## 1. Live Virtuoso IC6.1.8 + Commercial 130 nm CMOS End-to-End Flow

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

## 2. Live 130 nm Foundry PDK + Spectre 23.1 Head-to-Head Strategy Comparison

Identical failing starting point (`w_unit = 1.0 µm, l_mir = 180 nm, nf_ref = 2, nf_out = 3`), identical 12-evaluation budget, real commercial 130 nm CMOS subcircuit macro-models (`nm_hp`), live Cadence Spectre 23.1:

| Strategy | Converged? | Spectre Evals Used | Final SVS | Wall Time (s) | Speedup vs. Bayesian |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **`physics_guided` (ours)** | **YES** | **4** | **0.0000** | **22.4 s** | **2.50× fewer sims (1.97× faster)** |
| `bayesian` (GP-EI) | YES | 10 | 0.0000 | 44.1 s | 1.00× |
| `random` | NO | 12 | 1.3310 | 45.1 s | Did not converge |

---

## 3. Live Cadence Spectre 23.1 Multi-Tier Benchmark Verification (All 8 Circuits)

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

## 4. Production Bugs Caught & Resolved via Live Virtuoso + Spectre Verification

Live hardware verification directly exposed 5 subtle commercial-EDA bugs invisible to offline unit tests, all of which are now fixed and covered by offline regression tests in [`tests/test_live_fixes_regression.py`](../tests/test_live_fixes_regression.py):

1. **Subcircuit-Wrapped Commercial PDK MOS Macro-Models:** Foundry PDKs wrap core BSIM devices inside subcircuits (e.g., `I_MIRROR.M_REF.mint:vds/vdsat/region`), causing exact-suffix OP matchers to return `min_sat_margin_v = None` (`svs = 30.0` missing-metric penalty). Fixed via segment-aware hierarchical matching in `analog_agent/analysis/metrics.py` and unified `analyze_current_mirror` onto `extract_all_transistor_ops`.
2. **Cadence PAS-CDF Stale Derived Parameters & Multi-Window Focus Drift:** Standard `set_instance_params` evaluated callbacks on `cCDF` without `PasCdfFormInit(iCDF)` and relied on `geGetEditCellView()`, leaving `totalWidth` stale at `4u` (2× too wide!) when `fingerWidth` was updated to `1u` (`numFinger = 2`). Fixed in `analog_agent/bridge/backannotate.py` via direct `(lib, cell)` PAS `iCDF` callback refresh (`PasCdfFormInit` + per-param callbacks + `cdfUpdateInstParam`) plus automated derived-width readback consistency verification.
3. **Legacy Current-Mirror Schematic Pin-Label Shorts:** Legacy stub-label placement caused 2 `schCheck` shorts on live Virtuoso. Upgraded `build_current_mirror_schematic` to `TopologySchematicBuilder` (inward-facing mirror symmetry, exact-span rails, local bulk-to-source tie), achieving **0 errors, 0 warnings** on both 2T and cascode mirrors.
4. **BJT `:region` False-Positive MOSFET Detection:** Spectre emits `:region` for PNP BJTs (`Q_1`, `Q_N`) in `bandgap_ref`, falsely flagging them as non-saturated MOSFETs. Fixed via `_is_mos_instance` filtering in `analog_agent/analysis/metrics.py`.
5. **Benchmark Netlist & Windows Transport Hardening:** Fixed error-amp feedback polarity in `benchmarks/tier3/bandgap_ref/netlist/dut/bandgap_ref.scs` (`v_ref: 0.107 V -> 0.590 V`), wired the wide-swing PMOS mirror load in `benchmarks/tier2/telescopic_ota/netlist/dut/telescopic_ota.scs` (`gain: 0.98 dB -> 40.2 dB`), added transient Windows file-lock retry in `analog_agent/bridge/runner.py`, and added MAX_PATH-safe cleanup in `analog_agent/optimizer/campaign.py`.
