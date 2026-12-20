# Analog-Agent Statistical Evaluation Report

> **Evaluation Scope (Offline Compact-Physics Benchmark):** Generated offline across **8 circuits** (`10` independent trials/circuit × `7` strategies = **560 trials**, budget = `25`, shared initial parameter jitter = `±55%`, seed = `100`) using `analog_agent.circuits.physics_models`. Live Cadence Spectre / foundry PDK runs must be verified separately with `--evaluator spectre`.
>
> **Reproduce:** `analog-agent benchmark-scorecard optimization/scorecard_offline --n-trials 10 --max-evals 25 --jitter 0.55 --seed 100`

## 0. Executive Quantitative Scorecard (`AnalogBenchScore` / 100)
| Method | Total (/100) | Convergence (/30) | Efficiency (/20) | Quality vs Ref (/20) | Physical Health (/15) | Reasoning (/15) |
|---|---:|---:|---:|---:|---:|---:|
| **physics_guided** | **96.5** | 30.0 | 18.4 | 18.7 | 14.4 | 15.0 |
| **ablation_no_memory** | **93.8** | 28.5 | 17.7 | 18.0 | 14.5 | 15.0 |
| **skill_guided** | **92.8** | 30.0 | 17.7 | 15.5 | 14.5 | 15.0 |
| **ablation_no_physics** | **64.9** | 19.9 | 4.4 | 13.5 | 14.4 | 12.7 |
| **naive_llm** | **60.9** | 19.1 | 4.4 | 12.1 | 14.7 | 10.5 |
| **bayesian** | **59.6** | 19.5 | 3.2 | 11.8 | 14.7 | 10.4 |
| **random** | **48.0** | 12.8 | 0.0 | 10.0 | 14.8 | 10.4 |

## 1. Efficiency & Cost
| Method | Pass Rate (95% Wilson CI) | ERT | Iter Med (IQR) | AUC-SVS Med | Runtime s Med (IQR) | Tokens Med (IQR) | Cost $ Med (IQR) | Latency Share (LLM/Spec/Br) | Prompt Slope |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| physics_guided | 100.0% [95.4%, 100.0%] | 2.9 | 2.0 (1.0) | 0.055 | 0.120 (0.060) | 3120 (1860) | 0.0108 (0.0043) | 0%/83%/17% | 220.0 |
| ablation_no_memory | 95.0% [87.8%, 98.0%] | 3.7 | 2.0 (1.0) | 0.055 | 0.120 (0.060) | 3040 (1700) | 0.0106 (0.0041) | 0%/83%/17% | 140.0 |
| skill_guided | 100.0% [95.4%, 100.0%] | 3.7 | 4.0 (1.0) | 0.027 | 0.240 (0.060) | 6960 (1980) | 0.0196 (0.0045) | 0%/83%/17% | 180.0 |
| ablation_no_physics | 66.2% [55.4%, 75.7%] | 19.7 | 9.5 (22.0) | 0.414 | 0.571 (1.324) | 19330 (69520) | 0.0400 (0.1159) | 0%/83%/17% | 122.6 |
| naive_llm | 63.7% [52.8%, 73.4%] | 19.7 | 9.0 (23.0) | 0.111 | 0.700 (1.840) | 9500 (24380) | 0.0342 (0.0886) | 23%/64%/13% | 0.0 |
| bayesian | 65.0% [54.1%, 74.5%] | 21.1 | 13.0 (22.0) | 0.224 | 0.780 (1.320) | 0 (0) | 0.0000 (0.0000) | 0%/83%/17% | - |
| random | 42.5% [32.3%, 53.4%] | 37.6 | 25.0 (22.0) | 0.206 | 1.500 (1.320) | 0 (0) | 0.0000 (0.0000) | 0%/83%/17% | - |

## 2. Physical Circuit Health, Manufacturability & Multi-Objective Scaling
| Method | Gate Area um^2 Med (IQR) | Min Vds Margin mV Med (IQR) | ±5% Retention | Pelgrom 3σ Offset (mV) | Thermal Noise (nV/rtHz) | FoM_AI/FoM_ref Med (IQR) | Area_AI/Area_ref Med (IQR) | Pareto HV |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| physics_guided | 14.00 (19.02) | 77.1 (67.4) | 91.9% | 7.96 | 6.0 | 1.62 (0.94) | 0.96 (0.33) | 17.222 |
| ablation_no_memory | 14.00 (18.78) | 77.1 (67.4) | 92.8% | 8.03 | 6.0 | 1.61 (0.94) | 0.95 (0.31) | 14.907 |
| skill_guided | 22.00 (34.83) | 90.0 (64.0) | 93.1% | 6.01 | 6.6 | 1.17 (0.97) | 1.28 (0.58) | 11.760 |
| ablation_no_physics | 14.05 (20.48) | 77.1 (86.5) | 91.5% | 7.08 | 5.5 | 1.55 (1.01) | 1.05 (0.29) | 11.891 |
| naive_llm | 20.02 (30.25) | 80.7 (120.1) | 96.1% | 6.55 | 6.4 | 1.54 (1.00) | 1.40 (0.84) | 13.134 |
| bayesian | 24.82 (73.95) | 78.9 (106.4) | 95.2% | 4.92 | 6.5 | 1.57 (2.23) | 1.58 (3.03) | 35.749 |
| random | 20.31 (38.61) | 72.3 (98.9) | 97.1% | 6.36 | 7.2 | 1.82 (2.14) | 1.14 (2.22) | 18.315 |

## 3. Agent Trajectory & Reasoning Quality
| Method | Directional Step Accuracy (%) | Self-Correction Recovery (%) | Redundant / Oscillation Rate (%) |
|---|---:|---:|---:|
| physics_guided | 100.0% | 100.0% | 0.0% |
| ablation_no_memory | 100.0% | 100.0% | 0.0% |
| skill_guided | 100.0% | 100.0% | 0.0% |
| ablation_no_physics | 66.7% | 100.0% | 0.0% |
| naive_llm | 50.0% | 75.0% | 0.0% |
| bayesian | 50.0% | 72.7% | 0.0% |
| random | 50.0% | 72.7% | 0.0% |

## 4. Statistical Significance Tests & Effect Sizes
| Comparison | Δ Pass (pp) | ERT Speedup | Circuit W/T/L | Cliff's δ (Evals) | Fisher's Exact p (Pass) | Mann-Whitney U p (Evals) | Mann-Whitney U p (Cost) |
|---|---:|---:|:---:|---:|---:|---:|---:|
| physics_guided vs. ablation_no_memory | +5.0 | 1.28x | 2/6/0 | -0.00 (negligible) | 0.1203 | 0.9986 | 0.0327 |
| physics_guided vs. ablation_no_physics | +33.8 | 6.76x | 8/0/0 | -0.53 (large) | 0.0000 | 0.0000 | 0.0000 |
| physics_guided vs. bayesian | +35.0 | 7.26x | 7/1/0 | -0.55 (large) | 0.0000 | 0.0000 | 0.0000 |
| physics_guided vs. naive_llm | +36.2 | 6.76x | 6/2/0 | -0.43 (medium) | 0.0000 | 0.0000 | 0.0011 |
| physics_guided vs. random | +57.5 | 12.92x | 7/1/0 | -0.55 (large) | 0.0000 | 0.0000 | 0.0000 |
| physics_guided vs. skill_guided | +0.0 | 1.28x | 6/2/0 | -0.58 (large) | 1.0000 | 0.0000 | 0.0000 |

## 5. Per-Tier Complexity Breakdown (Pass Rate / ERT / AnalogBenchScore)
| Tier | physics_guided | ablation_no_memory | skill_guided | ablation_no_physics | naive_llm | bayesian | random |
|---|---:|---:|---:|---:|---:|---:|---:|
| `tier1` | 100% / 2.2 / 96.5 | 100% / 2.2 / 96.5 | 100% / 3.4 / 92.7 | 93% / 5.5 / 86.6 | 100% / 4.4 / 90.6 | 90% / 8.8 / 80.8 | 73% / 12.9 / 71.0 |
| `tier2` | 100% / 3.5 / 96.4 | 93% / 4.6 / 88.7 | 100% / 4.0 / 90.6 | 33% / 59.9 / 44.5 | 30% / 63.9 / 38.0 | 70% / 21.0 / 61.4 | 27% / 72.6 / 37.7 |
| `tier3` | 100% / 3.0 / 96.9 | 90% / 4.9 / 91.1 | 100% / 3.9 / 93.2 | 75% / 19.4 / 69.5 | 60% / 24.8 / 53.4 | 20% / 105.5 / 38.5 | 20% / 103.8 / 38.2 |

## 6. Per-Circuit Quantitative Matrix (Pass Rate / Med Evals / Best SVS)
| Circuit | Tier | D | physics_guided | ablation_no_memory | skill_guided | ablation_no_physics | naive_llm | bayesian | random |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `tier1_common_source` | tier1 | 5 | 100% / 2.0 / 0.000 | 100% / 2.0 / 0.000 | 100% / 4.0 / 0.000 | 100% / 4.0 / 0.000 | 100% / 2.0 / 0.000 | 100% / 3.0 / 0.000 | 100% / 3.0 / 0.000 |
| `tier1_current_mirror` | tier1 | 4 | 100% / 3.0 / 0.000 | 100% / 3.0 / 0.000 | 100% / 3.0 / 0.000 | 100% / 3.5 / 0.000 | 100% / 7.0 / 0.000 | 70% / 21.0 / 0.000 | 20% / 25.0 / 0.285 |
| `tier1_diff_pair` | tier1 | 7 | 100% / 1.0 / 0.000 | 100% / 1.0 / 0.000 | 100% / 3.0 / 0.000 | 80% / 1.0 / 0.000 | 100% / 1.0 / 0.000 | 100% / 1.0 / 0.000 | 100% / 1.0 / 0.000 |
| `tier2_folded_cascode_ota` | tier2 | 12 | 100% / 2.5 / 0.000 | 100% / 2.5 / 0.000 | 100% / 4.0 / 0.000 | 10% / 25.0 / 0.599 | 0% / 25.0 / 0.815 | 80% / 15.5 / 0.000 | 0% / 25.0 / 0.500 |
| `tier2_miller_opamp` | tier2 | 10 | 100% / 4.0 / 0.000 | 80% / 4.0 / 0.000 | 100% / 4.0 / 0.000 | 60% / 13.0 / 0.000 | 90% / 3.5 / 0.000 | 90% / 4.0 / 0.000 | 80% / 4.0 / 0.000 |
| `tier2_telescopic_ota` | tier2 | 11 | 100% / 3.0 / 0.000 | 100% / 3.0 / 0.000 | 100% / 4.0 / 0.000 | 30% / 25.0 / 0.808 | 0% / 25.0 / 0.960 | 40% / 25.0 / 0.037 | 0% / 25.0 / 0.689 |
| `tier3_bandgap_ref` | tier3 | 8 | 100% / 2.0 / 0.000 | 100% / 2.0 / 0.000 | 100% / 4.0 / 0.000 | 70% / 21.0 / 0.000 | 30% / 25.0 / 0.158 | 10% / 25.0 / 1.632 | 0% / 25.0 / 3.009 |
| `tier3_shunt_feedback_tia` | tier3 | 9 | 100% / 2.0 / 0.000 | 80% / 2.0 / 0.000 | 100% / 4.0 / 0.000 | 80% / 9.0 / 0.000 | 90% / 3.0 / 0.000 | 30% / 25.0 / 0.164 | 40% / 25.0 / 0.087 |
