---
name: analog-noise-matching
description: "Quantitative Pelgrom device mismatch (sigma_Vth, 3-sigma offset, current mirror mismatch), thermal/flicker noise budgeting, and area-normalized Figure-of-Merit optimization for CMOS analog circuits. TRIGGER when optimizing input-referred noise, DC offset, current mirror matching, active gate area, or Pareto FoM-vs-area trade-offs."
---

# Noise, Pelgrom Mismatch & Area-Efficiency Optimization

Prevent optimizers from converging to unrealistically tiny, noisy, or mismatch-sensitive devices by enforcing quantitative Pelgrom matching, thermal/$1/f$ noise, and active gate area ($\sum W \cdot L$) metrics (`analog_agent.analysis.noise_mismatch`).

## Governing Manufacturability Equations

1. **Pelgrom Threshold-Voltage Mismatch**:
   $$\sigma_{\Delta V_{th}} = \frac{A_{Vth}}{\sqrt{m \cdot W \cdot L}}, \qquad V_{\text{os}, 3\sigma} \approx 3\,\sigma_{\Delta V_{th}}$$
   (For 65nm-class CMOS, $A_{Vth} \approx 3.5\text{ mV}\cdot\mu\text{m}$, $A_\beta \approx 1.2\%\cdot\mu\text{m}$.)
2. **Current Mirror / Bias Branch Mismatch**:
   $$\sigma_{\Delta I_D / I_D} = \sqrt{\left(\frac{2\,\sigma_{\Delta V_{th}}}{V_{OV}}\right)^2 + \sigma_{\Delta \beta / \beta}^2}$$
   Raising $V_{OV}$ (lower $g_m/I_D \approx 9\text{–}11\text{ V}^{-1}$) and increasing $W \cdot L$ area suppresses current mismatch quadratically.
3. **Differential-Pair Input-Referred Noise**:
   $$\overline{v_{n,in}^2}(f) \approx \frac{8 k T \gamma}{g_{m1}}\left(1 + \frac{g_{m,\text{load}}}{g_{m1}}\right) + \frac{2 K_f}{C_{ox} W_{in} L_{in} f}\left[1 + \left(\frac{g_{m,\text{load}}}{g_{m1}}\right)^2 \frac{K_{f,p} W_{in} L_{in}}{K_{f,n} W_{\text{load}} L_{\text{load}}}\right]$$

## Sizing Rules for Low Noise, Low Offset & Compact Area

- **Input Pair vs. Active Load**: Use **high $g_m/I_D$** ($14\text{–}17\text{ V}^{-1}$) on the differential input pair and **low $g_m/I_D$** ($8\text{–}11\text{ V}^{-1}$, longer $L_{\text{load}}$) on the active mirror load so $g_{m,\text{load}}/g_{m1} \ll 1$.
- **Unit-Finger Ratio Matching (`current_mirror`, `bandgap_ref`)**: Keep identical unit finger width `w_unit` and length `l_mir` across matched branches and set integer `nf_out = round(nf_ref * target_ratio)` so STI stress and WPE cancel.
- **Area-Normalized Pareto Discipline**: Always inspect both $\text{FoM}_{\text{AI}} / \text{FoM}_{\text{ref}}$ and $\text{Area}_{\text{AI}} / \text{Area}_{\text{ref}}$ (`total_gate_area_um2`). Avoid bloating non-critical buffer/load widths beyond what is needed for saturation margin and matching.

## Quantitative Audit Workflow

1. Evaluate any converged design point with `analyze_noise_and_matching(spec, params, digest)` (`analog_agent.analysis.noise_mismatch`) or via `analog-agent analyze-campaign` / `analog-agent benchmark-scorecard`.
2. Inspect:
   - `est_3sigma_offset_mv` (target $< 10\text{–}15\text{ mV}$ for op-amps/OTAs/BGR error amps)
   - `pelgrom_sigma_id_pct` (target $< 2\%$ for precision mirrors)
   - `est_thermal_noise_nv_rthz` and `fom_per_area`
3. Verify $\pm 5\%$ width perturbation retention via `analog-agent signoff optimization/<project> --pct 5.0` before final Virtuoso CDF back-annotation.
