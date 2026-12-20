# FYP Development Plan — Closed-Loop AI Framework for CMOS Analog IC Design

This roadmap breaks the Final Year Project (`analog-agent`) into **5 phases** composed of small, single-chat tasks targeting **nominal spec convergence** (no PVT corner sweeps) with full telemetry, physical circuit health metrics, agent trajectory metrics, and statistical reporting. Every task specifies exact target files and a Pass/Fail verification check.

---

## Phase 1: Multi-Tier Nominal Benchmark Suite, Reference Baselines & Spec Schemas
**Scope:** `benchmarks/`, `analog_agent/circuits/`, `analog_agent/schemas.py`
**Goal:** Define a standardized `spec.yaml` + clean `.scs` testbench structure under `benchmarks/` targeting nominal spec convergence across 3 complexity tiers (6–8 circuits total), with tunable parameter count ($D$), textbook/hand-calculated reference sizing baselines ($\text{FoM}_{\text{ref}}$, $\text{Area}_{\text{ref}}$), explicit nominal constraints, and Figure-of-Merit (FoM) definitions.

- [x] **P1.1 — Standardize Benchmark Schema, Reference Baselines & Tier 1 Current Mirror Benchmark**
  - *Target:* `analog_agent/schemas.py`, `analog_agent/circuits/current_mirror.py`, `benchmarks/README.md`, `benchmarks/tier1/current_mirror/` (`spec.yaml`, `netlist/dut/current_mirror.scs`, `netlist/tb/tb_current_mirror.scs`, `netlist/runs/run_base.scs`), `tests/test_benchmarks_tier1.py`
  - *Scope:* Extend `DesignSpec` in `analog_agent/schemas.py` with `tier`, `tunable_dim_d` ($D$), `reference_baseline` ($\text{FoM}_{\text{ref}}$, $\text{Area}_{\text{ref}}$, reference params, derivation notes), `fom_definition`, and explicit nominal constraint metadata (DC gain, UGBW, phase margin, power ceiling, output swing, minimum saturation margin; no PVT corner sweeps). Align `default_current_mirror_spec` and package the clean Tier 1 `current_mirror` benchmark (`spec.yaml` + clean `.scs` DUT/TB/run structure).
  - *Verify:* `.venv\Scripts\python.exe -m pytest tests/test_benchmarks_tier1.py -v` passes (Pass: schema loads, `tunable_dim_d == len(parameters)`, reference baseline and FoM fields populated, and netlist linter reports 0 errors on DUT/TB).

- [x] **P1.2 — Add Remaining Tier 1 Foundational Benchmarks (Common-Source Amplifier & Differential Pair)**
  - *Target:* `benchmarks/tier1/common_source/` (`spec.yaml`, `netlist/dut/`, `netlist/tb/`, `netlist/runs/`), `benchmarks/tier1/diff_pair/` (`spec.yaml`, `netlist/dut/`, `netlist/tb/`, `netlist/runs/`), `tests/test_benchmarks_tier1.py`
  - *Scope:* Author clean `.scs` decks and nominal `spec.yaml` files with tunable dimension $D$, textbook/hand-calculated reference baselines ($\text{FoM}_{\text{ref}}$, $\text{Area}_{\text{ref}}$), explicit nominal constraints (DC gain, UGBW/BW, power ceiling, output swing, minimum saturation margin), and FoM definitions.
  - *Verify:* `.venv\Scripts\python.exe -m pytest tests/test_benchmarks_tier1.py -v` passes (Pass: all Tier 1 benchmarks validate against `DesignSpec` and lint with 0 errors).

- [x] **P1.3 — Add Tier 2 Multi-Stage Amplifier Benchmarks (Two-Stage Miller Op-Amp, Telescopic Cascode OTA, Folded Cascode OTA)**
  - *Target:* `benchmarks/tier2/miller_opamp/`, `benchmarks/tier2/telescopic_ota/`, `benchmarks/tier2/folded_cascode_ota/` (each with `spec.yaml` + clean `.scs` DUT/TB/run decks), `tests/test_benchmarks_tier2_tier3.py`
  - *Scope:* Package nominal `spec.yaml` (DC gain, UGBW, phase margin, power ceiling, output swing, minimum saturation margin, FoM definition, $D$, $\text{FoM}_{\text{ref}}$, $\text{Area}_{\text{ref}}$) and clean parameterized `.scs` decks for all three Tier 2 amplifiers.
  - *Verify:* `.venv\Scripts\python.exe -m pytest tests/test_benchmarks_tier2_tier3.py -v` passes (Pass: schema validation and netlist lint pass with 0 errors across all Tier 2 circuits).

- [x] **P1.4 — Add Tier 3 Specialized / Multi-Constraint Benchmarks (Bandgap Voltage Reference & Shunt-Feedback TIA)**
  - *Target:* `benchmarks/tier3/bandgap_ref/`, `benchmarks/tier3/shunt_feedback_tia/` (each with `spec.yaml` + clean `.scs` DUT/TB/run decks), `tests/test_benchmarks_tier2_tier3.py`
  - *Scope:* Package nominal `spec.yaml` ($D$, $\text{FoM}_{\text{ref}}$, $\text{Area}_{\text{ref}}$, explicit nominal constraints, FoM definition) and clean `.scs` decks for the Tier 3 specialized blocks (zero raw outputs).
  - *Verify:* `.venv\Scripts\python.exe -m pytest tests/test_benchmarks_tier2_tier3.py -v` passes (Pass: all 6–8 benchmarks across Tiers 1–3 validate and lint cleanly offline).

---

## Phase 2: Hands-Free SPICE Bridge & Physical Health Metric Extractor
**Scope:** `analog_agent/bridge/`, `analog_agent/analysis/metrics.py`
**Goal:** Ensure parameter-update-to-PSF cycles run hands-free and deterministically extract electrical specs, Normalized Spec Violation Score ($\text{SVS}$), physical circuit health metrics, and structured failure diagnostics.

- [x] **P2.1 — Harden Hands-Free Sizing, Spectre Batch Execution & Back-Annotation Bridge**
  - *Target:* `analog_agent/bridge/pdk.py`, `analog_agent/bridge/runner.py`, `analog_agent/bridge/backannotate.py`, `analog_agent/bridge/topology_builder.py`, `tests/test_pdk_and_backannotate.py`, `tests/test_runner_and_ledger.py`
  - *Scope:* Harden programmatic sizing/biasing updates, deterministic Spectre batch execution, and CDF back-annotation so parameter-update-to-PSF cycles run hands-free with reliable error capture.
  - *Verify:* `.venv\Scripts\python.exe -m pytest tests/test_pdk_and_backannotate.py tests/test_runner_and_ledger.py -v` passes (Pass: 0 failures, deterministic deck SHA-256, and clean error reporting on simulated runner faults).

- [x] **P2.2 — Expand Electrical Spec Extractors & Normalized Spec Violation Score (SVS)**
  - *Target:* `analog_agent/analysis/metrics.py`, `analog_agent/schemas.py`, `tests/test_generic_metrics_and_sizing.py`
  - *Scope:* Extract DC operating points, DC gain, UGBW, phase margin, power, output swing, and compute Normalized Spec Violation Score ($\text{SVS}$) cleanly in `AnalysisDigest`.
  - *Verify:* `.venv\Scripts\python.exe -m pytest tests/test_generic_metrics_and_sizing.py -v` passes (Pass: synthetic PSF fixtures match analytic gain/UGBW/PM/power/swing within 1% and $\text{SVS} = 0$ iff all hard specs pass).

- [x] **P2.3 — Physical Circuit Health Metrics & Structured Failure Diagnostics**
  - *Target:* `analog_agent/analysis/metrics.py`, `analog_agent/schemas.py`, `tests/test_generic_metrics_and_sizing.py`
  - *Scope:* Extract **Total Active Gate Area ($\sum W \cdot L$ in $\mu\text{m}^2$)** and **Minimum Saturation Margin ($\min(V_{DS} - V_{DS,\text{sat}})$ in $\text{mV}$)** across all MOSFETs, and emit structured diagnostics identifying which transistor left saturation or which spec missed target when a run fails.
  - *Verify:* `.venv\Scripts\python.exe -m pytest tests/test_generic_metrics_and_sizing.py -v` passes (Pass: unit tests verify exact $\sum W \cdot L$ in $\mu\text{m}^2$, $\min(V_{DS} - V_{DS,\text{sat}})$ in $\text{mV}$, and structured instance/spec diagnostic records on failing runs).

---

## Phase 3: Closed-Loop MVP, Telemetry Ledger & Post-Signoff Sensitivity
**Scope:** `analog_agent/optimizer/{ledger.py, signoff.py}`, `analog_agent/cli.py`, `skills/analog-*/`
**Goal:** Log full per-iteration runtime/token/cost/health telemetry, automate nominal spec signoff with a $\pm 5\%$ sizing sensitivity check, and validate closed-loop convergence across all Tier 1 circuits.

- [x] **P3.1 — Upgrade Telemetry Ledger Schema & Per-Iteration Logging**
  - *Target:* `analog_agent/schemas.py`, `analog_agent/optimizer/ledger.py`, `analog_agent/cli.py`, `tests/test_runner_and_ledger.py`
  - *Scope:* Upgrade `ledger.py` and `IterationRecord` to log per-iteration telemetry: `iter`, `params`, `tunable_dim_D`, `metrics`, `svs`, `total_gate_area_um2`, `min_vds_margin_mv`, `passed_all_specs`, `valid_sim`, `targeted_metric`, `t_llm_s`, `t_spectre_s`, `t_bridge_s`, `prompt_tokens`, `completion_tokens`, `cached_tokens`, and `est_cost_usd`.
  - *Verify:* `.venv\Scripts\python.exe -m pytest tests/test_runner_and_ledger.py -v` passes (Pass: JSONL round-trip preserves all 17 telemetry fields with zero data loss).

- [x] **P3.2 — Implement Nominal Spec Signoff & $\pm 5\%$ Nominal Sizing Sensitivity Check**
  - *Target:* `analog_agent/optimizer/signoff.py`, `analog_agent/cli.py`, `tests/test_signoff_sensitivity.py`
  - *Scope:* Implement nominal spec signoff in `signoff.py` (stopping once `svs == 0` and minimum saturation margin passes—no PVT corner sweeps) plus a lightweight **$\pm 5\%$ Nominal Sizing Sensitivity check** (2 post-signoff runs perturbing converged widths by $\pm 5\%$) to compute Nominal Spec Retention Rate and display it in the signoff dashboard.
  - *Verify:* `.venv\Scripts\python.exe -m pytest tests/test_signoff_sensitivity.py -v` passes (Pass: mock evaluator confirms exactly 2 post-signoff width-perturbation runs and accurate Nominal Spec Retention Rate calculation).

- [x] **P3.3 — End-to-End Closed-Loop Validation on All Tier 1 Circuits**
  - *Target:* `analog_agent/cli.py`, `skills/analog-sizing-iterate/SKILL.md`, `tests/test_tier1_closed_loop.py`
  - *Scope:* Validate end-to-end closed-loop convergence across all Tier 1 circuits (Current Mirror, Common-Source Amplifier, Differential Pair), logging full telemetry and running post-signoff $\pm 5\%$ sensitivity checks (target: $\ge 80\%$ valid runs).
  - *Verify:* Offline mock-simulator loop passes `.venv\Scripts\python.exe -m pytest tests/test_tier1_closed_loop.py -v`, and live Spectre runs achieve $\ge 80\%$ valid converged runs across Tier 1.

---

## Phase 4: Physics-Guided Reasoning Upgrade & Tier 2/3 Scaling
**Scope:** `analog_agent/optimizer/`, `analog_agent/analysis/metrics.py`, `skills/analog-*/`
**Goal:** Equip the closed-loop optimizer with first-principles analog heuristics, Pareto conflict detection, and trial-history memory, then scale to multi-trial campaigns across Tier 2 and Tier 3 circuits.

- [x] **P4.1 — Physics-Guided Decision Loop ($g_m/I_D$ Heuristics, Pareto Conflict Detection & Ledger Memory)**
  - *Target:* `analog_agent/analysis/metrics.py`, `analog_agent/optimizer/ledger.py`, `skills/analog-sizing-iterate/SKILL.md`, `skills/analog-measure-analyze/SKILL.md`, `tests/test_generic_metrics_and_sizing.py`
  - *Scope:* Upgrade the decision loop with first-principles analog heuristics ($g_m/I_D$ and small-signal trade-offs), Pareto conflict detection in `metrics.py`, and trial-history memory from `ledger.py` to avoid redundant parameter proposals.
  - *Verify:* `.venv\Scripts\python.exe -m pytest tests/test_generic_metrics_and_sizing.py -v` passes (Pass: conflicting hard-constraint test emits structured Pareto guidance and duplicate-proposal guard flags redundant candidates).

- [x] **P4.2 — Multi-Trial Closed-Loop Campaigns Across Tier 2 & Tier 3 Circuits**
  - *Target:* `analog_agent/optimizer/campaign.py`, `analog_agent/cli.py`, `benchmarks/tier2/`, `benchmarks/tier3/`, `tests/test_campaign_runner.py`
  - *Scope:* Scale closed-loop optimization across Tier 2 and Tier 3 circuits with a reproducible multi-trial campaign runner (5–10 independent trials per circuit) spanning tunable dimensions $D$.
  - *Verify:* Offline dry-run passes `.venv\Scripts\python.exe -m pytest tests/test_campaign_runner.py -v`, and live multi-trial campaigns log complete per-trial telemetry ledgers for Tier 2 and Tier 3 benchmarks.

---

## Phase 5: Baseline Runners, Ablations & Statistical Analysis
**Scope:** `analog_agent/optimizer/`, `analog_agent/analysis/report.py`
**Goal:** Run head-to-head baselines and ablations under identical simulation budgets and generate publication-grade statistical tables and plots for the FYP thesis.

- [x] **P5.1 — Implement Baseline Runners & Ablation Toggles Under Identical Budgets**
  - *Target:* `analog_agent/optimizer/baselines.py`, `analog_agent/cli.py`, `tests/test_baselines.py`
  - *Scope:* Implement random search, standard Bayesian optimization, and naive zero-shot LLM prompting (without physics diagnostics or ledger memory) under identical simulation budgets, plus 1–2 ablation toggles (e.g., no physics diagnostics, no ledger memory), all writing the unified `IterationRecord` telemetry schema.
  - *Verify:* `.venv\Scripts\python.exe -m pytest tests/test_baselines.py -v` passes (Pass: all baselines and ablations obey identical simulation budgets and emit valid telemetry JSONL).

- [x] **P5.2 — Statistical Analysis, Markdown/LaTeX Tables & Publication-Grade Plots**
  - *Target:* `analog_agent/analysis/report.py`, `tests/test_report.py`
  - *Scope:* Build `analog_agent/analysis/report.py` to compute and export Markdown/LaTeX tables and publication-grade Matplotlib plots covering:
    - **Efficiency & Cost:** Pass Rate + 95% Wilson CI, Median & IQR (iterations, runtime, tokens, cost, FoM), Expected Running Time ($\text{ERT}$), latency share (`LLM` vs. `Spectre` vs. `Bridge`), prompt token growth slope, and Mann-Whitney $U$ / Fisher's Exact $p$-values.
    - **Physical Health & Multi-Objective Scaling:** Total Active Gate Area ($\sum W \cdot L$), Minimum Saturation Margin ($\min(V_{DS} - V_{DS,\text{sat}})$), $\pm 5\%$ Sizing Sensitivity Retention Rate, Normalized Ratio to Reference Sizing ($\text{FoM}_{\text{AI}} / \text{FoM}_{\text{ref}}$ and $\text{Area}_{\text{AI}} / \text{Area}_{\text{ref}}$), **Pareto Hypervolume Indicator**, and **Dimensionality Scaling Curve** (median simulations vs. tunable parameter count $D$).
    - **Agent Trajectory & Reasoning Quality:** **Directional Step Accuracy (%)**, **Self-Correction Recovery Rate (%)**, and **Redundant Proposal / Oscillation Rate (%)**.
  - *Verify:* `.venv\Scripts\python.exe -m pytest tests/test_report.py -v` passes (Pass: synthetic multi-trial ledgers produce verified statistical summaries, Markdown/LaTeX tables, and valid Matplotlib figures).
