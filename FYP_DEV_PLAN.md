# FYP Development Plan — Closed-Loop AI Framework for CMOS Analog IC Design

This roadmap breaks the Final Year Project into **5 milestones** composed of small, single-chat tasks tied directly to the layered repository structure. Every task has an explicit target file and a Pass/Fail verification check.

---

## Milestone 1: Reliable EDA / SPICE Bridge
**Goal:** Zero-click automated parameter injection, PDK-legal grid snapping, remote-safe Spectre execution, and GUI-equivalent Virtuoso CDF back-annotation.

- [x] **M1.1 — PDK Introspection & Grid Snapping**
  - *Target:* `analog_agent/bridge/pdk.py`, `tests/test_pdk_and_backannotate.py`
  - *Verify:* `uv run --extra dev pytest tests/test_pdk_and_backannotate.py` passes (Pass: 0 failures).
- [x] **M1.2 — Standalone Spectre Deck Rendering & Parallel Probing**
  - *Target:* `analog_agent/bridge/runner.py`, `tests/test_runner_and_ledger.py`
  - *Verify:* `uv run --extra dev pytest tests/test_runner_and_ledger.py` passes (Pass: deck SHA-256 deterministic & sensitivity probe succeeds).
- [ ] **M1.3 — End-to-End Live Spectre & Virtuoso Smoke Check Command**
  - *Target:* `analog_agent/cli.py`, `analog_agent/bridge/runner.py`
  - *Verify:* `uv run analog-agent verify optimization/<project> --mode ax` exits 0 with `sim_ok: true` and zero manual Virtuoso GUI clicks.
- [ ] **M1.4 — Multi-Corner (PVT) Deck Injection Support**
  - *Target:* `analog_agent/schemas.py`, `analog_agent/bridge/runner.py`, `tests/test_runner_and_ledger.py`
  - *Verify:* New unit test renders TT/FF/SS + temperature corner decks cleanly and passes `uv run --extra dev pytest tests/test_runner_and_ledger.py`.

---

## Milestone 2: Analog Metric Extraction & Validation
**Goal:** Deterministic, compact extraction of DC operating points, small-signal AC/STB metrics, transient/eye metrics, noise, power, and saturation-region checks without dumping raw PSF waveforms into LLM context.

- [x] **M2.1 — Universal PSF ASCII Extractors & Role-Aware DC OP Checks**
  - *Target:* `analog_agent/analysis/metrics.py`, `tests/test_generic_metrics_and_sizing.py`
  - *Verify:* `uv run --extra dev pytest tests/test_generic_metrics_and_sizing.py` passes (Pass: DC OP saturation margin, AC Bode gain/UGBW/PM, transient/eye, noise, and Pareto conflict tests green).
- [ ] **M2.2 — Add Common-Mode Rejection (CMRR), PSRR & Slew-Rate Extractors**
  - *Target:* `analog_agent/analysis/metrics.py`, `skills/analog-measure-analyze/references/psf-extractors.md`, `tests/test_generic_metrics_and_sizing.py`
  - *Verify:* Offline synthetic PSF tests confirm CMRR (dB), PSRR (dB), and rising/falling slew rate (V/us) match analytic values within 1%.
- [ ] **M2.3 — Automated Operating-Region Violation Diagnostics**
  - *Target:* `analog_agent/analysis/metrics.py`, `analog_agent/schemas.py`
  - *Verify:* Synthetic cutoff/triode transistor test triggers structured `diagnostics` warnings naming the offending instance and `Vds - Vdsat` margin.

---

## Milestone 3: Closed-Loop Optimizer MVP (Tier 1 Circuits)
**Goal:** End-to-end closed-loop optimization converging reliably on Tier-1 CMOS building blocks with full ledger tracking and rollback.

- [ ] **M3.1 — Package Clean Tier-1 Benchmark Specs & Netlists**
  - *Target:* `benchmarks/tier1/current_mirror/` (`spec.yaml`, `dut.scs`, `tb.scs`), `benchmarks/tier1/common_source/`
  - *Verify:* `uv run analog-agent verify benchmarks/tier1/current_mirror` (or offline deck render test) validates schema and deck syntax with 0 errors.
- [ ] **M3.2 — Closed-Loop Convergence Test on Tier-1 Current Mirror**
  - *Target:* `analog_agent/bridge/runner.py`, `analog_agent/optimizer/ledger.py`, `analog_agent/cli.py`
  - *Verify:* Running `analog-agent optimize` on Tier-1 current mirror reaches `all_hard_passed: true` within budget, logs every step to `iterations.jsonl`, and produces `HISTORY.md` + `signoff/index.html`.
- [ ] **M3.3 — Post-CDF Virtuoso Signoff Validation (Tier 1)**
  - *Target:* `analog_agent/bridge/backannotate.py`, `analog_agent/cli.py`
  - *Verify:* `analog-agent backannotate optimization/<tier1_proj> --verify-sim` matches inner-loop Spectre metrics within <2% error after PDK CDF callbacks.

---

## Milestone 4: Physics-Guided Optimization & Scaling (Tier 2 & Tier 3 Circuits)
**Goal:** Combine analog trade-off heuristics, Pareto-wall detection, and structured iteration memory to scale to multi-stage OTAs, op-amps, comparators, and wideband RX blocks.

- [ ] **M4.1 — Add Tier-2 Benchmark Suite (5T OTA & Two-Stage Miller Op-Amp)**
  - *Target:* `benchmarks/tier2/ota_5t/`, `benchmarks/tier2/miller_opamp/` (`spec.yaml`, `dut.scs`, `tb.scs`)
  - *Verify:* Schema validation + synthetic PSF extraction test passes for gain, UGBW, phase margin, power, and saturation constraints.
- [ ] **M4.2 — Modular Optimizer Strategy Interface (Coordinate / SciPy / Bayesian-TuRBO / LLM-Guided)**
  - *Target:* `analog_agent/optimizer/` (extract optimization engines from `bridge/runner.py` into `optimizer/strategies.py`), `tests/test_runner_and_ledger.py`
  - *Verify:* `uv run --extra dev pytest` passes; each optimizer strategy runs through a unified interface and records identical `IterationRecord` schemas.
- [ ] **M4.3 — Automated Pareto-Wall & Topology Escalation Trigger**
  - *Target:* `analog_agent/analysis/metrics.py`, `skills/analog-sizing-iterate/SKILL.md`, `tests/test_generic_metrics_and_sizing.py`
  - *Verify:* Unit test verifies that conflicting hard-constraint sensitivities emit a structured topology-escalation recommendation instead of oscillating at parameter bounds.
- [ ] **M4.4 — Promote Clean Tier-3 Wideband Benchmark (10G Optical RX TIA/LA)**
  - *Target:* `benchmarks/tier3/optical_rx_10g/` (clean `spec.yaml` + parameterized `.scs` extracted from `optimization/`, zero raw outputs)
  - *Verify:* Clean netlist passes `analog-agent eval` and reproduces target transimpedance gain, -3 dB BW, and eye-opening metrics.

---

## Milestone 5: Benchmarking, Ablations & Thesis Figures
**Goal:** Reproducible head-to-head experiments, ablation studies, and publication-ready figures/tables for the FYP thesis.

- [ ] **M5.1 — Multi-Seed Benchmark Harness (Random vs. SciPy vs. TuRBO vs. Physics-Guided Agent)**
  - *Target:* `analog_agent/optimizer/benchmark.py` (new), `tests/test_benchmark_harness.py`
  - *Verify:* Dry-run with mock evaluator completes multi-seed runs and emits a normalized summary JSON/CSV table (evals-to-feasible, best FoM, success rate, wall-clock time).
- [ ] **M5.2 — Ablation Study Runner (With vs. Without Sensitivity Probing / Pareto Guard / PDK Snapping)**
  - *Target:* `analog_agent/optimizer/benchmark.py`
  - *Verify:* Single CLI/script invocation produces side-by-side ablation metrics across Tier 1–3 benchmarks.
- [ ] **M5.3 — Thesis Figure & LaTeX Table Generator**
  - *Target:* `analog_agent/optimizer/plots.py` (new)
  - *Verify:* Generates convergence curves (best FoM & constraint violation vs. Spectre evals), Pareto fronts, and LaTeX summary tables directly from `iterations.jsonl` ledgers.
