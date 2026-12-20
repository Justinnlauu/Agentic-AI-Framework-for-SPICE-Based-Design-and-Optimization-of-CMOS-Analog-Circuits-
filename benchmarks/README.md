# Analog Circuit Benchmarks

Store versioned, clean **nominal** circuit specifications (`spec.yaml`) and parameterized Spectre testbenches here, organized by complexity tier (6–8 circuits total, nominal spec convergence only—no PVT corner sweeps):

- `tier1/` — Foundational blocks (2–3 circuits): Current Mirror (`current_mirror/`), Common-Source Amplifier (`common_source/`), Differential Pair (`diff_pair/`).
- `tier2/` — Multi-stage amplifiers (2–3 circuits): Two-Stage Miller Op-Amp (`miller_opamp/`), Telescopic Cascode OTA (`telescopic_ota/`), Folded Cascode OTA (`folded_cascode_ota/`).
- `tier3/` — Specialized / multi-constraint blocks (1–2 circuits): Bandgap Voltage Reference (`bandgap_ref/`), Shunt-Feedback TIA (`shunt_feedback_tia/`).

## Standardized Benchmark Layout

Every benchmark directory under `benchmarks/<tier>/<circuit>/` follows the exact same structure:

```text
<circuit>/
├── spec.yaml                  # Validated against analog_agent.schemas.DesignSpec
└── netlist/
    ├── dut/<circuit>.scs      # Clean subcircuit only (no supplies, analyses, or saves)
    ├── tb/tb_<circuit>.scs    # Supplies, stimuli, analyses, and save=selected probes
    └── runs/run_base.scs      # Top-level parameters, placeholder model/includes, DUT+TB includes
```

### Required `spec.yaml` Metadata
- `tier`: `"tier1" | "tier2" | "tier3"`
- `tunable_dim_d`: integer tunable parameter count $D$ (validated against `len(parameters)`)
- `nominal_only`: `true` (nominal 27 °C spec convergence; no PVT corner sweeps)
- `fom_definition`: explicit Figure-of-Merit (`name`, `metric`, `sense`, `formula`, `unit`)
- `reference_baseline`: textbook/hand-calculated reference sizing (`fom_ref`, `area_ref_um2`, `params`, `metrics`, `notes`)
- `constraints`: explicit nominal constraints (DC gain, UGBW, phase margin, power ceiling, output swing, minimum saturation margin, etc.)

## Reproducible Quantitative Reports

- **[RESULTS.md](RESULTS.md)**: Full 8-circuit, 10-trial offline compact-physics benchmark scorecard (`AnalogBenchScore` / 100, Efficiency/Cost, Physical Health & Pelgrom Manufacturability, Trajectory Reasoning, Cliff's $\delta$ / Mann-Whitney / Fisher significance, Per-Tier & Per-Circuit matrices). Reproduce via:
  ```bash
  analog-agent benchmark-scorecard optimization/scorecard_offline --n-trials 10 --max-evals 25 --jitter 0.55 --markdown-out benchmarks/RESULTS.md
  ```
- **[SKILL_EVALUATION.md](SKILL_EVALUATION.md)**: Automated contract quality audit & paired A/B test-circuit impact evaluation across all 11 `skills/analog-*` skills. Reproduce via:
  ```bash
  analog-agent eval-skills --output-dir optimization/skill_eval --n-trials 5 --max-evals 25 --markdown-out benchmarks/SKILL_EVALUATION.md
  ```
- **[LIVE_VERIFICATION.md](LIVE_VERIFICATION.md)**: Live **Cadence Virtuoso IC6.1.8 + Spectre 23.1** end-to-end verification (commercial 130 nm CMOS PAS PDK closed-loop optimization, PAS-CDF back-annotation & netlist re-export, golden `+aps` signoff, and all 8 Tier 1–3 decks on live Spectre 23.1; anonymized with zero foundry paths or raw artifacts).

> **Rule:** Never commit raw Spectre outputs (`.raw`, `.psf`, `.log`, `.out`, waveforms, plots) or proprietary PDK model files here. Live optimization runs belong in gitignored `optimization/`.
