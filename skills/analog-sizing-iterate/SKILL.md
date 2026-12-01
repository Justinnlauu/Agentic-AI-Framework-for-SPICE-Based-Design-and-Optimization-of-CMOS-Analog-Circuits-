---
name: analog-sizing-iterate
description: "Steps 5-7 of CMOS analog design: update transistor sizing using physics rationale, parallel sensitivity probing, and numerical refinement; maintain the structured iteration ledger with rollback; and back-annotate winning parameters into Virtuoso with PDK CDF callbacks."
---

# Physics-Guided Sizing, Logging & Virtuoso Back-Annotation (Steps 5–7)

Combine analog circuit intuition with parallel Spectre probing and structured checkpointing so every iteration is explainable, reversible, and ultimately verified with live PDK CDF callbacks.

## Step 5: Reasoned Sizing Strategy

1. **Operating-Region Repair First (DC OP Table)**:
   - Inspect `digest.transistors`. If any mirror transistor is in `cutoff` or `triode` (`region != 2` or `sat_margin_v < 50 mV`), fix bias/overdrive before tuning small-signal metrics.
   - To reduce $V_{DSAT}$ (lower `v_out_min_v`, improve headroom): increase `w_unit` or `nf` at fixed $I_D$ (increases $g_m/I_D$, lowers $V_{OV}$).
   - To increase output resistance `r_out_dc_ohm` and reduce systematic `ratio_error_pct` (channel-length modulation): increase `l_mir` (keeping an eye on $V_{DSAT}$ and output capacitance `c_out_f`).
   - For accurate mirroring ratios, prefer integer unit-finger ratios (`nf_out / nf_ref`) with identical `w_unit` and `l_mir` for layout matching.

2. **Measure Real Sensitivities in Parallel (`SpectrePool`)**:
   ```bash
   analog-agent sensitivity optimization/<project> --delta 0.15 --max-workers 4
   ```
   Use the returned `metric_deltas` and `elasticities` to pick decoupled parameter moves rather than guessing step sizes.

3. **Optional Numerical Fine-Tuning**:
   Once all devices are cleanly in saturation and close to spec, hand off coupled fine-tuning to the optimizer (see also [`skills/optimizer/SKILL.md`](../optimizer/SKILL.md)):
   ```bash
   analog-agent optimize optimization/<project> --method coordinate --max-evals 15
   # or --method scipy / --method turbo when installed
   ```

4. **Topology Escalation**:
   If a 2-transistor mirror cannot simultaneously achieve target `r_out_dc_ohm` and `v_out_min_v` (diagnostics will flag this conflict), escalate to `current_mirror_cascode` (re-initialize or create a sibling project with `--circuit current_mirror_cascode`) instead of pushing `l_mir` or `w_unit` to unreasonable extremes.

## Step 6: Structured Logging, Rollback & Visual Report

- Every `analog-agent eval` call appends to `optimization/<project>/iterations.jsonl` with `param_diff`, `rationale`, `expected_effects`, `netlist_sha256`, `digest`, and `is_best`.
- Review progress compactly:
  ```bash
  analog-agent history optimization/<project> --last 15
  ```
- If an exploratory step degrades violation or fails convergence, roll back cleanly:
  ```bash
  analog-agent rollback optimization/<project>
  ```
- Generate the static HTML review dashboard (`tools/signoff.py`) + `HISTORY.md`:
  ```bash
  analog-agent report optimization/<project>
  ```

## Step 7: Outer-Loop Virtuoso CDF Back-Annotation & Signoff

Once all hard nominal constraints pass, sync the best checkpoint back to the Virtuoso schematic so **real PDK CDF callbacks** (`fingers`, `ad/as/pd/ps`, stress/proximity params) run, then re-verify in `+preset=aps`:

```bash
analog-agent backannotate optimization/<project> \
  --lib <workLib> \
  --cell <cellName> \
  --guard \
  --verify-sim
```

If post-CDF verification shifts any metric outside spec, run 1–2 calibration iterations on the post-CDF netlist and re-sync. For final PVT corner and Monte Carlo signoff in ADE Maestro, follow [`skills/virtuoso/references/simulation-flow.md`](../virtuoso/references/simulation-flow.md).
