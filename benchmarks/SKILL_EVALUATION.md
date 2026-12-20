# Analog-Agent Skill Quality & Test-Circuit Impact Evaluation

> **Evaluation Scope (Offline Contract Audit + Compact-Physics A/B Ablations):** Audits all **11 `skills/analog-*` skills** for YAML frontmatter, link integrity, CLI command validity, and quantitative A/B impact on the Tier 1–3 benchmark circuits (`5` paired trials/circuit, budget = `25`). Live Cadence/Spectre validation is tracked separately.
>
> **Reproduce:** `analog-agent eval-skills --output-dir optimization/skill_eval --n-trials 5 --max-evals 25 --markdown-out benchmarks/SKILL_EVALUATION.md`

- **Total `analog-*` Skills Evaluated:** 11
- **Mean Contract Quality Score:** 99.4 / 100
- **Mean Empirical Circuit Score:** 95.0 / 100
- **Mean Overall Skill Quality Score:** **96.8 / 100**

## Summary Scorecard (All Skills)
| Skill | Contract (/100) | Empirical (/100) | Overall (/100) | Evaluation Method & Quantitative Outcome |
|---|---:|---:|---:|---|
| `analog-circuit-verify` | 100.0 | 100.0 | **100.0** | Gate 2A lint: 16/16 DUT/TB decks clean (100.0%) |
| `analog-design-orchestrator` | 100.0 | 100.0 | **100.0** | 8/8 benchmark circuits verified (100.0%) |
| `analog-measure-analyze` | 100.0 | 100.0 | **100.0** | 8/8 benchmark circuits verified (100.0%) |
| `analog-pdk-grounding` | 100.0 | 100.0 | **100.0** | 8/8 benchmark circuits verified (100.0%) |
| `analog-sizing-iterate` | 100.0 | 97.7 | **98.6** | 8 circuits (physics_guided vs ablation_no_physics): Pass 100.0% vs 60.0% (+40.0 pp), ERT 2.98 vs 24.0 (8.07x speedup), BenchScore 96.5 vs 58.3 |
| `analog-campaign-benchmark` | 100.0 | 97.1 | **98.3** | 3 circuits (skill_guided vs bayesian): Pass 100.0% vs 60.0% (+40.0 pp), ERT 4.2 vs 20.67 (4.92x speedup), BenchScore 95.5 vs 56.3 |
| `analog-schematic-topology` | 93.0 | 100.0 | **97.2** | Offline builder verified (119 SKILL lines emitted) |
| `analog-gm-id-design` | 100.0 | 93.1 | **95.9** | 8 circuits: Iter-1 pass 87.5% vs 25.0% midpoint; init SVS reduced by **100.0%** (11.358 -> 0.006) |
| `analog-noise-matching` | 100.0 | 91.7 | **95.0** | 1 circuits (physics_guided vs ablation_no_matching): Pass 100.0% vs 100.0% (+0.0 pp), ERT 4.2 vs 5.6 (1.33x speedup), BenchScore 88.1 vs 84.7 |
| `analog-stability-compensation` | 100.0 | 89.8 | **93.9** | 4 circuits (physics_guided vs ablation_no_stability): Pass 100.0% vs 80.0% (+20.0 pp), ERT 3.3 vs 13.75 (4.17x speedup), BenchScore 96.5 vs 74.6 |
| `analog-bandgap-reference` | 100.0 | 75.9 | **85.5** | 1 circuits (physics_guided vs ablation_no_bandgap): Pass 100.0% vs 100.0% (+0.0 pp), ERT 2.2 vs 12.6 (5.73x speedup), BenchScore 93.7 vs 81.8 |

## Contract Audit Details (Frontmatter, Links, CLI Commands)
| Skill | Frontmatter | Links Checked | Broken Links | CLI Commands Valid | Issues |
|---|:---:|---:|---:|:---:|---|
| `analog-bandgap-reference` | PASS | 0 | 0 | PASS | None |
| `analog-campaign-benchmark` | PASS | 0 | 0 | PASS | None |
| `analog-circuit-verify` | PASS | 2 | 0 | PASS | None |
| `analog-design-orchestrator` | PASS | 11 | 0 | PASS | None |
| `analog-gm-id-design` | PASS | 2 | 0 | PASS | None |
| `analog-measure-analyze` | PASS | 3 | 0 | PASS | None |
| `analog-noise-matching` | PASS | 0 | 0 | PASS | None |
| `analog-pdk-grounding` | PASS | 2 | 0 | PASS | None |
| `analog-schematic-topology` | PASS | 2 | 0 | PASS | None |
| `analog-sizing-iterate` | PASS | 4 | 0 | PASS | None |
| `analog-stability-compensation` | PASS | 0 | 0 | PASS | None |
