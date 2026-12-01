---
name: analog-measure-analyze
description: "Steps 3-4 of CMOS analog design: run standalone Spectre simulations (single or parallel SpectrePool) and extract deterministic electrical metrics and per-transistor DC operating-point digests from PSF ASCII outputs."
---

# Spectre Measurement & Deterministic Analysis (Steps 3–4)

Use standalone Spectre execution via [`skills/spectre/SKILL.md`](../spectre/SKILL.md) for fast inner-loop runs without blocking the Virtuoso CIW. Always rely on deterministic Python PSF extractors (`virtuoso_bridge.spectre.psf` + `analog_agent`) rather than reading raw waveform dumps into context.

## Running & Analyzing One Design Point

```bash
analog-agent eval optimization/<project> \
  --params '{"w_unit":"2u","l_mir":"250n","nf_ref":2,"nf_out":2}' \
  --rationale "Baseline 2T mirror sizing at nominal bias" \
  --expected "Check baseline saturation margin, Rout, and Vout_min" \
  --mode ax
```

What `analog-agent eval` guarantees:
- Snaps every parameter to the PDK legal grid and bounds from `spec.yaml`.
- Renders an immutable, self-contained `runs/iter_NNN/` snapshot with local `dut/` & `tb/` staged via Spectre `include_files` (works identically locally and over SSH).
- Executes Spectre with `-format psfascii` and checks `result.ok` strictly (non-empty `result.data` on a `PARTIAL`/`FAILURE` run is never treated as valid).
- Extracts a compact `AnalysisDigest` JSON containing:
  - **`transistors`**: Per-MOS `region` (`0=cutoff, 1=triode, 2=saturation, 3=subthreshold`), `id_a`, `vgs_v`, `vth_v`, `vov_v`, `vds_v`, `vdsat_v`, `sat_margin_v = |Vds| - |Vdsat|`, `gm_s`, `gds_s`, `gm_over_id`, `intrinsic_gain`, `cgg_f`.
  - **`metrics`**: `i_ref_a`, `i_out_nom_a`, `mirror_ratio`, `ratio_error_pct`, `r_out_dc_ohm`, `r_out_ac_ohm`, `v_out_min_v`, `zout_bw_hz`, `c_out_f`, `p_dc_w`, `min_sat_margin_v`.
  - **`margins`**: Signed margin per `SpecConstraint` plus `all_hard_passed`, `total_violation`, `scalar_score`, and physics `diagnostics`.

## Simulation Mode Discipline

- Daily inner-loop iterations: `--mode ax` (`+preset=ax +mt`, ~2× faster with minimal accuracy loss).
- Final post-CDF / signoff checks: `--mode aps` (reference gold accuracy).
- Avoid `--mode lx` or `--mode vx` for transient signal fidelity; check [`skills/spectre/SKILL.md`](../spectre/SKILL.md) for mode trade-offs and long-transient timeout (`--timeout 3600`).
