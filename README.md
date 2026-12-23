# Agentic AI Framework for CMOS Analog IC Design & Optimization

## What This Project Does
This Final Year Project (FYP) is a closed-loop AI framework for automated CMOS analog integrated circuit design and sizing. An AI agent (guided by modular analog design skills) proposes circuit parameters or topology updates, executes standalone Cadence Spectre simulations via a Python EDA bridge, extracts deterministic analog figures of merit (DC operating points, gain, UGBW, phase margin, eye opening, noise, power) from PSF outputs, and iterates until all hard specifications pass. Winning parameters are then back-annotated into Cadence Virtuoso schematics with full PDK/CDF callback execution for GUI-equivalent signoff.

## Current Project Status
- **Working:**
  - `analog-agent` CLI (`init-project`, `discover-pdk`, `build-schematic`, `build-modular`, `circuit-report`, `health-audit`, `guardband-check`, `export-and-split`, `verify`, `eval`, `sensitivity`, `optimize`, `history`, `rollback`, `report`, `signoff`, `baseline`, `campaign`, `analyze-campaign`, `synthesize-init`, `eval-skills`, `benchmark-scorecard`, `backannotate`).
  - **16 Modular CMOS Analog Skills (`skills/analog-*`)** — including `analog-gm-id-design`, `analog-stability-compensation`, `analog-bandgap-reference`, `analog-cmos-reference-sizing`, `analog-holistic-ppa-headroom`, `analog-pvt-guardband-centering`, `analog-noise-matching`, `analog-campaign-benchmark`, `analog-hierarchical-modular`, and `analog-gdocs-report`, audited via `analog-agent eval-skills` (**0 broken links**, **100% CLI contract compliance**).
  - **10+1 Progressive Analog Test Suite (`benchmarks/progressive_suite/`) & Repo-Accessible Reports (`reports/README.md`)** — organized cleanly into 4 progressive categories (`01_elementary_stages`, `02_biasing_circuits`, `03_amplifier_topologies` with 3-module hierarchical Telescopic & Folded-Cascode Op-Amps, and `04_final_benchmark` Subthreshold 2T Voltage Reference), mirroring the Cadence host directory tree and Virtuoso Library Manager categories (`analog_suite_10`). Every circuit report includes per-module pure-canvas Virtuoso schematic PNGs, live Cadence ADE L / ViVA result graphs, MOSFET headroom dashboards, Tab 2 iteration logs, and a standalone interactive 2-tab HTML report.
  - Curated 3-tier nominal benchmark suite (`benchmarks/tier1/`–`tier3/`, 8 circuits total, $D \in [4, 12]$) with textbook reference baselines ($\text{FoM}_{\text{ref}}$, $\text{Area}_{\text{ref}}$), explicit nominal constraints, compact offline physics models (`analog_agent/circuits/physics_models.py`), and lint-clean `.scs` decks.
  - Hands-free EDA/SPICE bridge: live PDK CDF discovery, grid snapping, deterministic Spectre deck rendering + batch execution, parallel sensitivity probing, CDF back-annotation, and `TopologySchematicBuilder`.
  - Universal PSF ASCII analyzer (`DC OP`, `DC sweep`, `AC/STB` including `ac_gain_margin_db` & `ac_f_peak_hz`, `transient/eye`, `noise`, SVS, Total Active Gate Area $\sum W \cdot L$, Min Saturation Margin in mV, Pelgrom mismatch & thermal noise estimator, structured failure diagnostics, Pareto conflict detector, and $g_m/I_D$ physics guidance).
  - Upgraded O(1)-cached 17-field telemetry ledger (`iterations.jsonl`), duplicate-proposal & oscillation guard, nominal spec signoff + $\pm 5\%$ sizing sensitivity check, skill- and physics-guided optimizer with online secant sensitivity, head-to-head baselines/ablations (`skill_guided`, `physics_guided`, `bayesian`, `random`, `naive_llm`, and 6 ablations), multi-trial campaign runner (`--evaluator physics|spectre`), and publication statistical reporting (`AnalogBenchScore`, Cliff's $\delta$, ERT speedup, AUC-SVS, per-tier/per-circuit matrices, Markdown/LaTeX/plots).
- **Next Up (Live Hardware Campaigns):**
  - Execute live Cadence/Spectre multi-trial campaigns (`--evaluator spectre`) across `benchmarks/tier1/`–`tier3/` on target PDK hardware and feed ledgers into `analog-agent analyze-campaign` for final thesis figures (see [FYP_DEV_PLAN.md](FYP_DEV_PLAN.md)).

## Quantifiable Benchmark Outcomes (Offline Compact-Physics Suite)

Reproducible results across all **8 Tier 1–3 circuits** (`10` trials/circuit × `7` strategies = **560 trials**, budget = `25` evals, shared initial jitter = `±55%`; full tables in [benchmarks/RESULTS.md](benchmarks/RESULTS.md) and skill audit in [benchmarks/SKILL_EVALUATION.md](benchmarks/SKILL_EVALUATION.md)):

| Strategy | `AnalogBenchScore` (/100) | Pass Rate (95% Wilson CI) | ERT (Evals) | Speedup vs. Ref | FoM / Ref | Area / Ref | ±5% Retention | Dir. Acc. |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **`physics_guided`** | **96.5** | **100.0%** [95.4%, 100.0%] | **2.9** | — | **1.62×** | **0.96×** | 91.9% | **100.0%** |
| `skill_guided` *(gm/Id + polish)* | **92.8** | **100.0%** [95.4%, 100.0%] | 3.7 | 0.79× | 1.17× | 1.28× | **93.1%** | **100.0%** |
| `ablation_no_memory` | 93.8 | 95.0% [87.8%, 98.0%] | 3.7 | 1.28× slower | 1.62× | 0.95× | 92.8% | 100.0% |
| `ablation_no_physics` | 64.9 | 66.2% [55.4%, 75.7%] | 19.7 | 6.70× slower | 1.55× | 1.05× | 91.5% | 66.7% |
| `naive_llm` | 60.9 | 63.7% [52.8%, 73.4%] | 19.7 | 6.70× slower | 1.54× | 1.40× | 96.1% | 50.0% |
| `bayesian` (GP-EI) | 59.6 | 65.0% [54.1%, 74.5%] | 21.1 | 7.19× slower | 1.57× | 1.58× | 95.2% | 50.0% |
| `random` | 48.0 | 42.5% [32.3%, 53.4%] | 37.6 | 12.81× slower | 1.82× | 1.14× | 97.1% | 50.0% |

> **Offline vs. Live Hardware Note:** The table above is verified on offline compact-physics models (`--evaluator physics`) for fast, deterministic algorithmic & skill benchmarking. Electrical equivalence on commercial foundry PDKs requires running the identical CLI with `--evaluator spectre` on live Cadence hardware.

## Repository Map
```text
.
├── README.md                              # Start here: human startup guide & agent brief
├── FYP_DEV_PLAN.md                        # Milestone-driven FYP roadmap & verification checks
├── pyproject.toml                         # Package config & `analog-agent` CLI entrypoint
├── analog_agent/                          # Core FYP framework
│   ├── cli.py                             # Start here (code): `analog-agent` CLI commands
│   ├── schemas.py                         # Pydantic v2 contracts (Spec, PDK, Digest, Ledger)
│   ├── bridge/
│   │   ├── pdk.py                         # Live PDK CDF introspection & legal grid snapping
│   │   ├── runner.py                      # Spectre deck rendering, eval, sensitivity, optimize
│   │   ├── backannotate.py                # Generic MOS + passive Virtuoso CDF back-annotation
│   │   ├── topology_builder.py            # Vertical-hierarchy Virtuoso schematic SKILL builder
│   │   ├── modular_builder.py             # Hierarchical multi-module Virtuoso + Spectre builder
│   │   ├── suite_builders.py              # 10+1 progressive suite Virtuoso builders + Library categories
│   │   └── viva_capture.py                # Pure-canvas hiExportImage + live ADE L / ViVA graph exporter
│   ├── analysis/
│   │   ├── metrics.py                     # Universal PSF extractors, SVS, health, Pareto & gm/Id guidance
│   │   ├── gm_id.py                       # First-principles gm/Id initial-point synthesis engine
│   │   ├── stability.py                   # Feedback stability, Miller Rz/Cc, cascode & TIA peaking advisor
│   │   ├── bandgap.py                     # Sub-1V Banba BGR analytical trim & TC/PSRR advisor
│   │   ├── cmos_references.py             # BJT-less Beta-Multiplier & Seok 2T Zero-TC weak-inversion advisor
│   │   ├── holistic_health.py             # 5-axis Design Health Score (DHS 0-100: headroom, area, power, bounds, retention)
│   │   ├── noise_mismatch.py              # Pelgrom mismatch, thermal/1f noise & area-FoM analyzer
│   │   ├── circuit_report.py              # 2-tab Markdown/HTML/Google Docs reporter & headroom/Bode/trajectory plots
│   │   ├── report.py                      # AnalogBenchScore, Cliff's delta, Markdown/LaTeX tables & plots
│   │   └── skill_eval.py                  # Automated skill contract audit & paired A/B circuit evaluator
│   ├── optimizer/
│   │   ├── ledger.py                      # O(1)-cached 17-field telemetry JSONL, memory guard & rollback
│   │   ├── signoff.py                     # Nominal signoff, ±5% width sensitivity & HTML dashboard
│   │   ├── guardband.py                   # Dynamic nominal-to-PVT corner drift guardband auto-centering
│   │   ├── physics_agent.py               # Skill- & physics-guided optimizer with secant sensitivity & holistic polish
│   │   ├── baselines.py                   # Random, Bayesian GP-EI, naive zero-shot LLM & 6 ablations
│   │   └── campaign.py                    # Multi-trial campaign runner across Tiers 1–3 & dim D
│   └── circuits/
│       ├── current_mirror.py              # Tier-1 reference circuit (2T & Cascode Mirror)
│       └── physics_models.py              # Compact offline physics models across all 8 Tier 1–3 circuits
├── benchmarks/                            # Tier 1–3 + Progressive 10+1 circuit specs, .scs TBs & RESULTS/LIVE_VERIFICATION.md
├── reports/                               # Repo-accessible circuit verification reports (README.md, HTML, figures, ADE L/ViVA PNGs)
├── skills/                                # 16 modular `analog-*` agent skills + bridge refs
├── tests/                                 # Offline FYP unit tests (pytest)
├── src/virtuoso_bridge/                   # Vendored Cadence Virtuoso / Spectre transport backend
└── optimization/                          # Gitignored live Spectre workspaces & raw PSF runs
```

## Quickstart Commands
```powershell
# 1. Install editable package with dev dependencies
uv pip install -e ".[dev]"

# 2. Run the offline unit test suite (no Cadence/SSH required)
uv run --extra dev pytest

# 3. Verify the CLI entrypoint
uv run analog-agent --help

# 4. Run the offline 8-circuit quantitative scorecard & skill quality evaluation
uv run analog-agent benchmark-scorecard optimization/scorecard_offline --n-trials 10 --max-evals 25 --jitter 0.55
uv run analog-agent eval-skills --output-dir optimization/skill_eval --n-trials 5 --max-evals 25
```

## Agent Context Protocol
- **Start here every chat:** Read `README.md` and `FYP_DEV_PLAN.md` first before inspecting source files.
- **Never scan ignored or raw artifacts:** Never read `_archive/`, `optimization/`, `runs/`, `.raw`, `.psf`, `.log`, `.csv`, or waveform/plot outputs.
- **Stay inside your target layer:** Inspect only the specific module(s) relevant to the current task (`bridge/`, `analysis/`, `optimizer/`, `circuits/`, or a single `skills/analog-*/` file).
- **Treat `src/virtuoso_bridge/` as a black-box backend:** Do not modify or audit vendored bridge internals unless fixing a confirmed transport/PSF bug.
- **Verify before claiming done:** Run `uv run --extra dev pytest` for offline changes, and state separately what was verified offline vs. on live Cadence/PDK hardware.
