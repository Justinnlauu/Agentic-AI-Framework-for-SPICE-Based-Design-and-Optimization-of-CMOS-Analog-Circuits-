---
name: analog-measure-analyze
description: "Steps 3-4 of CMOS analog design: run standalone Spectre simulations (single or parallel SpectrePool) on any analog circuit and extract deterministic AC/STB, DC, Transient/Eye-Diagram, Noise, and role-aware MOS operating-point digests from PSF ASCII outputs."
---

# Universal Spectre Measurement & Deterministic PSF Analysis (Steps 3–4)

Use standalone Spectre execution via [`skills/spectre/SKILL.md`](../spectre/SKILL.md) for fast inner-loop runs without blocking the Virtuoso CIW. Always extract compact, deterministic metrics via `analog_agent.analysis.metrics` (configured in `spec.yaml` or a project-local `measure.py`) rather than dumping raw PSF waveforms into LLM context.

## Three Ways Metrics Are Extracted (`runner.py`)

1. **Declarative `metric_extractors` in `spec.yaml` (Recommended for Standard Circuits)**:
   - Supports 16 built-in extractors across AC/STB (`ac_gain_db`, `ac_bw_3db_hz`, `ac_ugbw_hz`, `ac_phase_margin_deg`, `ac_peaking_db`, `ac_group_delay_ripple_s`), DC (`dc_scalar`, `dc_power_w`, `dc_swing_compliance_v`), Transient & High-Speed Links (`tran_pp`, `tran_overshoot_pct`, `tran_slew_rate_v_per_s`, `tran_settling_time_s`, `tran_eye_height_v`, `tran_eye_width_s`), Noise (`noise_integrated_rms`), and composite FoM expressions (`expr`).
   - Differential outputs work directly via `"VOP-VON"` signal syntax.
   - Full YAML catalog and options: [`references/psf-extractors.md`](references/psf-extractors.md).
2. **Project-Local Python Plugin (`optimization/<project>/measure.py`)**:
   - For specialized domain post-processing (e.g., coherent FFT SNDR/ENOB, PSS/Pnoise jitter, multi-eye BER contours), define `def analyze(raw_dir: Path, spec: DesignSpec) -> dict[str, float | None]: ...` in `optimization/<project>/measure.py` (or set `custom_analyzer: "measure.py:analyze"` in `spec.yaml`).
   - `analog-agent` automatically merges your returned metrics with auto-discovered MOS `TransistorOP` records and `SpecConstraint` margin scoring.
3. **Built-In Circuit Templates** (e.g., `current_mirror_2t`, `current_mirror_cascode`).

## Running & Analyzing One Design Point

```bash
analog-agent eval optimization/<project> \
  --params '{"w_in":"8u","l_in":"130n","r_f":"500"}' \
  --rationale "Widen input stage at minimum L to push input pole past target BW" \
  --expected "Increase bw_3db_hz while keeping peaking_db <= 1.2 dB" \
  --mode ax
```

What `analog-agent eval` guarantees:
- Snaps every parameter to legal PDK grids/bounds from `spec.yaml` and injects `testbench_vars` + `parameters` in place.
- Stages local relative `dut/` & `tb/` includes into an immutable, SHA-256-hashed `runs/iter_NNN/` snapshot (identical locally and over SSH).
- Checks `result.ok` strictly (never treats partial/failed Spectre data as valid).
- Auto-discovers **all** MOS operating points from `dcOpInfo.info`, checks each transistor against `device_roles` (`expected_region`: `saturation`, `triode`, `cutoff`, `subthreshold`, or `any`), and returns a structured `AnalysisDigest` containing electrical `metrics`, signed `margins`, Normalized Spec Violation Score (`svs`), physical health metrics (`total_gate_area_um2`, `min_vds_margin_mv`), `all_hard_passed`, `scalar_score`, and `structured_diagnostics` pinpointing any off-region transistor or missed spec.

## Simulation Mode Discipline

- Daily inner-loop iterations: `--mode ax` (`+preset=ax +mt`, ~2× faster; falls back to `--mode spectre` or `--mode aps` if Spectre X is unlicensed—check `virtuoso-bridge status`).
- Final post-CDF / signoff checks: `--mode aps` (reference gold accuracy).
- Long transient / PRBS / transient-noise runs: use `save=selected` (`strobeoutput=strobeonly` where appropriate) and increase `--timeout 3600` per [`skills/spectre/SKILL.md`](../spectre/SKILL.md).
