---
name: analog-campaign-benchmark
description: "Run reproducible multi-trial CMOS analog optimization campaigns, head-to-head baselines (random, Bayesian GP-EI, naive zero-shot LLM), skill/component ablations, statistical hypothesis testing, and quantitative skill quality evaluation across Tiers 1-3. TRIGGER when benchmarking optimizers, quantifying project outcomes, evaluating skill quality on test circuits, or generating thesis-ready Markdown/LaTeX tables and plots."
---

# Automated Multi-Trial Benchmarking, Ablation & Quantitative Evaluation

Turn qualitative design claims into statistically rigorous, reproducible quantitative evidence across all 8 Tier 1–3 benchmark circuits (`benchmarks/tier1/`–`tier3/`).

## Available Optimization Strategies & Ablations

| Strategy | Description |
| :--- | :--- |
| `skill_guided` | Full agentic stack: `analog-gm-id-design` + `analog-stability-compensation` + `analog-bandgap-reference` + online secant sensitivity + ledger memory + FoM polish |
| `physics_guided` | Closed-loop physics-guided optimizer with `gm/Id`, stability, bandgap, secant sensitivity, and ledger memory (starts from shared jittered starting points) |
| `bayesian` | Zero-dependency RBF Gaussian Process + Expected Improvement baseline |
| `random` | Uniform/log-uniform grid-snapped random search baseline |
| `naive_llm` | Stateless zero-shot LLM proposer without physics diagnostics or ledger memory |
| `ablation_no_physics` | Disables first-principles physics guidance (coordinate stepping only) |
| `ablation_no_memory` | Disables ledger duplicate-proposal memory guard |
| `ablation_no_stability` | Disables `analog-stability-compensation` coupled moves |
| `ablation_no_bandgap` | Disables `analog-bandgap-reference` analytical trim moves |
| `ablation_no_secant` | Disables online trajectory-learned secant sensitivity |

## Reproducible CLI Workflows

### 1. Run a Multi-Trial Campaign (Offline Compact Physics or Live Spectre)
```bash
# One-command 8-circuit offline physics scorecard (campaign + stats + plots):
analog-agent benchmark-scorecard optimization/scorecard_offline \
  --n-trials 10 --max-evals 25 --jitter 0.55

# Or run a custom campaign directly:
analog-agent campaign optimization/campaign_offline \
  --benchmarks benchmarks/tier1/current_mirror benchmarks/tier1/common_source benchmarks/tier1/diff_pair \
               benchmarks/tier2/miller_opamp benchmarks/tier2/telescopic_ota benchmarks/tier2/folded_cascode_ota \
               benchmarks/tier3/bandgap_ref benchmarks/tier3/shunt_feedback_tia \
  --methods skill_guided,physics_guided,bayesian,random,naive_llm,ablation_no_physics,ablation_no_memory \
  --evaluator physics \
  --n-trials 10 \
  --max-evals 25

# Live Cadence Spectre hardware campaign (identical command with --evaluator spectre):
analog-agent campaign optimization/campaign_live --benchmarks benchmarks/tier1/common_source --evaluator spectre --n-trials 5 --max-evals 30
```

### 2. Generate Statistical Report, Per-Circuit Breakdown, Scorecard & Plots
```bash
analog-agent analyze-campaign optimization/campaign_offline/campaign_summary.json \
  optimization/campaign_offline/report \
  --reference-method physics_guided
```
Produces:
- `report.json`: full structured statistical output (including `AnalogBenchScore`, Cliff's Delta effect sizes, ERT speedups, AUC-SVS, per-circuit & per-tier tables, Pelgrom mismatch/noise summaries).
- `summary.md` & `summary.tex`: publication-ready Markdown and LaTeX `booktabs` tables.
- `plots/`: convergence curves, dimensionality scaling ($D$), latency breakdown, Pareto frontier, and per-circuit pass-rate/ERT charts.

### 3. Quantitatively Audit & Ablate Every Installed Skill on Test Circuits
```bash
analog-agent eval-skills --output-dir optimization/skill_eval --n-trials 5 --max-evals 25
```
Measures both **Static/Executable Contract Quality (0–100)** (frontmatter, broken links, CLI validity, equation/verification density) and **Empirical Circuit Impact (0–100)** (head-to-head A/B delta in Pass Rate, ERT speedup, SVS/AUC-SVS, Directional Step Accuracy, FoM/Ref, and physical health across the relevant Tier 1–3 circuits).

## Reporting Discipline

- Always report **offline compact-physics benchmarks** separately from **live Cadence Spectre / foundry PDK hardware runs**.
- Never commit raw `.psf`, `.raw`, `.log`, or `optimization/` outputs—commit only clean Markdown summaries (`benchmarks/RESULTS.md`, `benchmarks/SKILL_EVALUATION.md`) when publishing benchmark evidence.
