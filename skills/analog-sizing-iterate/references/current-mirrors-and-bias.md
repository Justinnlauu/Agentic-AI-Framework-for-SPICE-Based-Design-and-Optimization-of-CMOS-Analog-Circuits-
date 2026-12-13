# Playbook: Current Mirrors & Bias References

## Key Metrics & Constraints
- `ratio_error_pct` ($\le 1\text{–}2\%$): systematic $V_{DS}$ mismatch + channel-length modulation.
- `r_out_dc_ohm` / `r_out_ac_ohm`: small- and large-signal output impedance.
- `v_out_min_v`: compliance headroom where $|I_{out} - I_{nom}| / I_{nom} \le \text{tol}$.
- `zout_bw_hz`: output pole $1 / (2\pi R_{out} C_{out})$.

## Decoupled Sizing Levers
1. **Matching & Ratio Accuracy**: Fix integer unit-finger ratios `nf_out / nf_ref = target_ratio` with identical unit finger width `w_unit` and length `l_mir` so STI stress and well-proximity effects cancel.
2. **Raise `r_out` & Reduce Systematic Error**: Increase `l_mir` ($\uparrow r_o \propto L$), then compensate the resulting $\uparrow V_{DSAT}$ by widening `w_unit` to keep $g_m/I_D \approx 12\text{–}16\text{ V}^{-1}$.
3. **Lower `v_out_min_v` (Compliance Headroom)**: Increase `w_unit` or `nf` at fixed $I_{ref}$ ($\downarrow V_{OV}$).

## Topology Escalation Rules
- **2T Mirror Wall (`r_out_dc_ohm` $\uparrow$ vs. `v_out_min_v` $\downarrow$)**: Escalate to **Low-Voltage / Wide-Swing Cascode Current Mirror** (`current_mirror_cascode` with optimal $V_{cas} \approx V_{GS,\text{cas}} + V_{OV,\text{mir}} + 50\text{ mV}$, boosting $R_{out}$ by $g_{m,\text{cas}} r_{o,\text{cas}}$ at only one extra $V_{DSAT}$ cost) or **Regulated Cascode** when ultra-high $R_{out}$ is required.
