# Analog-Agent Skill Quality & Test-Circuit Impact Evaluation

> **Evaluation Scope (Offline Contract Audit + Compact-Physics A/B Ablations):** Audits all **13 `skills/analog-*` skills** for YAML frontmatter, link integrity, CLI command validity, and quantitative A/B impact on the Tier 1–3 benchmark circuits. Live Cadence/Spectre hardware validation is tracked separately.
>
> **Reproduce:** `analog-agent eval-skills --output-dir optimization/skill_eval --n-trials 5 --max-evals 25 --markdown-out benchmarks/SKILL_EVALUATION.md`

- **Total `analog-*` Skills Evaluated:** 13
- **Mean Contract Quality Score:** 99.5 / 100
- **Mean Empirical Circuit Score:** 96.4 / 100
- **Mean Overall Skill Quality Score:** **97.6 / 100**

## Summary Scorecard (All Skills)
| Skill | Contract (/100) | Empirical (/100) | Overall (/100) | Evaluation Method & Quantitative Outcome |
|---|---:|---:|---:|---|
| `analog-circuit-verify` | 100.0 | 100.0 | **100.0** | Gate 2A lint: 16/16 DUT/TB decks clean (100.0%) |
| `analog-design-orchestrator` | 100.0 | 100.0 | **100.0** | 8/8 benchmark circuits verified (100.0%) |
| `analog-gdocs-report` | 100.0 | 100.0 | **100.0** | 2-tab report bundle on `miller_opamp`: Tab 1 summary + Tab 2 iteration rationale + 4 high-DPI PNG figures & Docs batch JSONs verified |
| `analog-hierarchical-modular` | 100.0 | 100.0 | **100.0** | 3-module `miller_opamp`: 3 leaf Spectre subckts + top DUT, Virtuoso symbol SKILL (`dbCreateTerm`), and hierarchy diagram PNG verified |
| `analog-measure-analyze` | 100.0 | 100.0 | **100.0** | 8/8 benchmark circuits verified (100.0%) |
| `analog-pdk-grounding` | 100.0 | 100.0 | **100.0** | 8/8 benchmark circuits verified (100.0%) |
| `analog-campaign-benchmark` | 100.0 | 97.1 | **98.3** | 3 circuits (skill_guided vs bayesian): Pass 100.0% vs 60.0% (+40.0 pp), ERT 4.2 vs 20.67 (4.92x speedup), BenchScore 95.5 vs 56.2 |
| `analog-sizing-iterate` | 100.0 | 97.1 | **98.3** | 8 circuits (physics_guided vs ablation_no_physics): Pass 100.0% vs 57.5% (+42.5 pp), ERT 3.7 vs 26.39 (7.13x speedup), BenchScore 95.5 vs 56.4 |
| `analog-stability-compensation` | 100.0 | 96.9 | **98.1** | 4 circuits (physics_guided vs ablation_no_stability): Pass 100.0% vs 60.0% (+40.0 pp), ERT 3.65 vs 24.92 (6.83x speedup), BenchScore 95.2 vs 54.9 |
| `analog-schematic-topology` | 93.0 | 100.0 | **97.2** | Offline builder verified (119 SKILL lines emitted) |
| `analog-gm-id-design` | 100.0 | 93.1 | **95.9** | 8 circuits: Iter-1 pass 87.5% vs 25.0% midpoint; init SVS reduced by **100.0%** (11.358 -> 0.006) |
| `analog-noise-matching` | 100.0 | 93.1 | **95.9** | 1 circuits (physics_guided vs ablation_no_matching): Pass 100.0% vs 100.0% (+0.0 pp), ERT 2.6 vs 4.8 (1.85x speedup), BenchScore 90.1 vs 81.3 |
| `analog-bandgap-reference` | 100.0 | 75.9 | **85.5** | 1 circuits (physics_guided vs ablation_no_bandgap): Pass 100.0% vs 100.0% (+0.0 pp), ERT 2.2 vs 13.0 (5.91x speedup), BenchScore 93.7 vs 80.8 |

## Contract Audit Details (Frontmatter, Links, CLI Commands)
| Skill | Frontmatter | Links Checked | Broken Links | CLI Commands Valid | Issues |
|---|:---:|---:|---:|:---:|---|
| `analog-bandgap-reference` | PASS | 0 | 0 | PASS | None |
| `analog-campaign-benchmark` | PASS | 0 | 0 | PASS | None |
| `analog-circuit-verify` | PASS | 2 | 0 | PASS | None |
| `analog-design-orchestrator` | PASS | 13 | 0 | PASS | None |
| `analog-gdocs-report` | PASS | 0 | 0 | PASS | None |
| `analog-gm-id-design` | PASS | 2 | 0 | PASS | None |
| `analog-hierarchical-modular` | PASS | 2 | 0 | PASS | None |
| `analog-measure-analyze` | PASS | 3 | 0 | PASS | None |
| `analog-noise-matching` | PASS | 0 | 0 | PASS | None |
| `analog-pdk-grounding` | PASS | 2 | 0 | PASS | None |
| `analog-schematic-topology` | PASS | 2 | 0 | PASS | None |
| `analog-sizing-iterate` | PASS | 4 | 0 | PASS | None |
| `analog-stability-compensation` | PASS | 0 | 0 | PASS | None |
