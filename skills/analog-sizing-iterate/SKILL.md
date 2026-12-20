---
name: analog-sizing-iterate
description: "Steps 5-7 of CMOS analog design: iteratively size any CMOS analog circuit (current mirrors, CS/diff-pair amplifiers, OTAs, multi-stage op-amps, wideband TIAs, limiting amplifiers, comparators, bias/bandgaps) using universal gm/Id physics, parallel Spectre sensitivity probing, bounded numerical optimization, structured rollback logging, and generic Virtuoso CDF back-annotation."
---

# Universal Physics-Guided Analog Sizing, Logging & Back-Annotation (Steps 5–7)

Drive SPICE sizing across **any** CMOS analog block using a four-tier hierarchy—fixing DC operating-region legality first, decoupling small/large-signal trade-offs via measured parallel sensitivities, applying numerical fine-tuning inside the feasible basin, and syncing winning parameters back to Virtuoso with real PDK CDF callbacks.

## Step 5: Universal 4-Tier Sizing Methodology

### Tier 1 — Role-Aware DC Bias & Operating-Region Legality (Hard Gate)
Inspect `digest.transistors` before tuning AC/transient specs. Every MOS device is checked against its declared `expected_region` in `spec.yaml` (`device_roles`):
- **`saturation`** (amplifiers, mirrors, cascodes, tail sources): require `region == 2` and `sat_margin_v = |Vds| - |Vdsat| >= 50 mV`.
- **`triode`** (switches, linear degeneration / VGA pass-FETs): require `region == 1`.
- **`cutoff`** (standby swing clamps such as `MN_CL_*` / `MP_CL_*` at nominal DC): require `region == 0` so clamps do not load small-signal gain.
- **`subthreshold`** (ultra-low-power weak-inversion stages): require `region == 3`.

**Universal $g_m/I_D$ Physical Levers**:
| Knob Change | Primary Physical Effect | Secondary Trade-Off / Cost |
| :--- | :--- | :--- |
| **$\uparrow W$ (or `nf`) at fixed $I_D, L$** | $\uparrow g_m/I_D$, $\uparrow g_m$ (sub-linear), $\downarrow V_{OV}$ & $\downarrow V_{DSAT}$ (more voltage headroom) | $\uparrow C_{gg}, C_{dd}$ (pushes parasitic poles lower) |
| **$\uparrow L$ at fixed $W/L, I_D$** | $\uparrow r_o = 1/g_{ds}$, $\uparrow$ intrinsic gain $g_m/g_{ds}$, $\downarrow 1/f$ noise & Pelgrom mismatch ($\propto 1/\sqrt{WL}$) | $\downarrow f_T \propto 1/L^2$, $\uparrow C_{gg}$ (lower speed) |
| **$\uparrow I_D$ and $\uparrow W$ together (constant $g_m/I_D$)** | Scales $g_m$ and bandwidth up linearly, $\downarrow$ thermal noise ($\overline{v_n^2} \propto 1/g_m$) at constant $V_{OV}$ & $f_T$ | Linearly $\uparrow P_{DC}$ |
| **$\uparrow R$ / $\uparrow L_{pk}$ / $\uparrow C_c$ (passives)** | Tunes transimpedance / damping / peaking $Q$ / dominant pole directly without shifting MOS $g_m/I_D$ | Headroom ($I_D R$ drop), area, or transient ringing |

### Tier 2 — Parallel Sensitivity Jacobian & Trade-Off Decoupling (`SpectrePool`)
Never guess coupled multi-parameter step sizes blindly. Measure local elasticities $S^M_P = \frac{\partial \ln |M|}{\partial \ln |P|}$ in parallel:
```bash
analog-agent sensitivity optimization/<project> --delta 0.15 --max-workers 4
```
- Pair each failing constraint with the parameter having the largest aligned elasticity and smallest cross-coupling onto already-passing constraints.
- Load the matching **circuit-class playbook** on demand for domain-specific equations and trade-off levers:
  - **Current mirrors & bias references**: [`references/current-mirrors-and-bias.md`](references/current-mirrors-and-bias.md)
  - **Amplifiers, OTAs & multi-stage op-amps**: [`references/ota-and-opamps.md`](references/ota-and-opamps.md)
  - **Wideband TIAs, limiting amplifiers & optical RX**: [`references/wideband-tia-and-la.md`](references/wideband-tia-and-la.md)
  - **Dynamic comparators & regenerative latches**: [`references/comparators-and-latches.md`](references/comparators-and-latches.md)

### Tier 3 — Bounded Numerical Fine-Tuning
Once all devices satisfy their DC roles (`role_ok == true`) and hard constraints are near spec, hand off coupled fine-tuning to the bounded optimizer via `analog-agent optimize`:
```bash
analog-agent optimize optimization/<project> --method coordinate --max-evals 20
# or --method scipy (<=5 smooth params) / --method turbo (4-20 coupled params)
```

### Tier 4 — Generalized Pareto-Wall Detection & Topology Escalation
Inspect `pareto_conflicts` returned by `analog-agent sensitivity` (and `digest.diagnostics`). When two failing hard constraints pull every sensitive parameter in opposite directions (e.g., 2T mirror $R_{out}$ vs. $V_{out,\min}$; 5T OTA DC gain vs. output swing; R-feedback TIA gain vs. $-3\text{ dB}$ BW at fixed $C_{PD}$), **stop pushing sizes to extreme bounds** and propose a concrete topology escalation from the relevant reference playbook.

## Step 6: Structured Experiment Ledger, Memory Guard, Nominal Signoff & Reporting

- Every `analog-agent eval` logs the full 17-field telemetry record (`iter`, `params`, `tunable_dim_D`, `metrics`, `svs`, `total_gate_area_um2`, `min_vds_margin_mv`, `passed_all_specs`, `valid_sim`, `targeted_metric`, `t_llm_s`, `t_spectre_s`, `t_bridge_s`, `prompt_tokens`, `completion_tokens`, `cached_tokens`, `est_cost_usd`) to `optimization/<project>/iterations.jsonl`.
- Consult `ProjectLedger.is_redundant_proposal(...)` and `summarize_trial_memory(...)` before proposing the next sizing point so the loop never repeats already-tested points or oscillates.
- Inspect dynamic constraint progress (columns adapt automatically to `spec.yaml`):
  ```bash
  analog-agent history optimization/<project> --last 15
  ```
- Roll back immediately if an exploratory jump degrades `svs` / `total_violation` or breaks convergence:
  ```bash
  analog-agent rollback optimization/<project>
  ```
- Stop as soon as **nominal spec signoff** passes (`svs == 0` and minimum saturation margin passes—no PVT corner sweeps), then run the 2-run **$\pm 5\%$ Nominal Sizing Sensitivity** check and build the review dashboard:
  ```bash
  analog-agent signoff optimization/<project> --pct 5.0
  analog-agent report optimization/<project>
  ```

## Step 7: Generic Outer-Loop Virtuoso CDF Back-Annotation & Signoff

Map every tunable parameter in `spec.yaml` to schematic instances via `cdf_targets` (`"<INST>:<shorthand_or_cdf>"` or `"<INST>@<device_alias>:<shorthand_or_cdf>"`, supporting MOS `w`/`wf`/`l`/`nf`/`m` and passives `r`/`c`/`l`), then sync the winning checkpoint to Virtuoso and re-verify in golden `+preset=aps`:
```bash
analog-agent backannotate optimization/<project> \
  --lib <workLib> \
  --cell <cellName> \
  --guard \
  --verify-sim
```
If post-CDF parasitics (`ad/as/pd/ps`) shift any metric outside spec, run 1–2 calibration steps and re-sync.
