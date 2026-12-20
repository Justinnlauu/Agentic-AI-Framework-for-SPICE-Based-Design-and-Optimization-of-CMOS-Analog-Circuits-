---
name: analog-bandgap-reference
description: "Sub-1V current-mode Banba and Brokaw CMOS bandgap voltage reference design, zero-TC PTAT/CTAT resistor ratioing, analytical R_out voltage trimming, PSRR optimization, and error-amp headroom verification. TRIGGER whenever designing, debugging, or sizing a bandgap reference (bandgap_ref) to hit Vref accuracy, PSRR, quiescent power, and saturation margin simultaneously."
---

# Precision Sub-1V CMOS Bandgap Reference Sizing

Design and trim current-mode Banba bandgap references (`benchmarks/tier3/bandgap_ref/`) using exact analytical PTAT/CTAT scaling (`analog_agent.analysis.bandgap`) so $V_{\text{ref}}$ converges in 1–2 iterations instead of blind coordinate search.

## Governing Sub-1V Current-Mode Banba Equations

In a current-mode Banba BGR with emitter area ratio $N$ (typically $N = 8$), the error amplifier forces $V_X = V_Y = V_{BE1}$ across matched PMOS mirror branches:

$$I_{\text{PTAT}} = \frac{\Delta V_{BE}}{R_{\text{PTAT}}} = \frac{V_T \ln(N)}{R_{\text{PTAT}}}, \qquad I_{\text{CTAT}} = \frac{V_{BE1}}{R_{\text{CTAT}}}$$

$$I_{\text{branch}} = I_{\text{PTAT}} + I_{\text{CTAT}}, \qquad V_{\text{ref}} = R_{\text{out}} \cdot I_{\text{branch}}$$

## Orthogonal Sizing & Trimming Levers

| Failing Constraint | Exact Analytical Action | Why It Decouples Trade-Offs |
| :--- | :--- | :--- |
| **`v_ref_err_mv > 10 mV`** | Set $R_{\text{out,new}} = R_{\text{out}} \cdot \frac{V_{\text{ref,target}}}{V_{\text{ref,actual}}}$ | Exact 1-step linear trim with zero change to $I_{\text{branch}}$, $P_{DC}$, or TC ratio |
| **Temperature Coefficient (TC)** | Hold $R_{\text{CTAT}} / R_{\text{PTAT}} \approx 8.0\text{–}9.0$ (for $N=8$) | Cancels $\partial V_{BE}/\partial T \approx -1.6\text{ mV/K}$ with $\partial (V_T \ln 8)/\partial T \approx +0.18\text{ mV/K}$ |
| **`p_dc_w` exceeds ceiling** | Scale $(R_{\text{PTAT}}, R_{\text{CTAT}}, R_{\text{out}})$ **up proportionally** by factor $\alpha$ | Reduces $I_{\text{branch}}$ and $P_{DC}$ by $1/\alpha$ while keeping $V_{\text{ref}}$ and TC invariant! |
| **`psrr_db < 40 dB`** | Lengthen PMOS mirror `l_mir` ($\ge 350\text{–}600\text{ nm}$) and ensure high error-amp gain | Raises mirror output resistance $r_o \propto L$, suppressing $V_{DD} \to V_{\text{ref}}$ feedthrough |
| **`min_sat_margin_v < 50 mV`** | Center error-amp tail bias `v_bn` ($\approx 0.48\text{–}0.52\text{ V}$) and widen `w_pmir` | Lowers $V_{DSAT}$ on the PMOS mirror branches so $V_{DD} - V_{BE} \approx 0.44\text{ V}$ sustains saturation |

## Design & Verification Checklist

1. **Pre-Flight Check**: Run `analog-agent verify optimization/<project>` to confirm zero netlist errors and non-degenerate DC operating point (verify startup — $I_{\text{branch}} > 0$, not stuck at the zero-current stable state).
2. **Closed-Loop Trim**: Use `diagnose_bandgap` and `propose_bandgap_moves` (`analog_agent.analysis.bandgap`) or `analog-agent eval`:
   - Fix `min_sat_margin_v` and `psrr_db` (`l_mir`, `w_pmir`, `v_bn`) first.
   - Co-scale `(r_ptat, r_ctat, r_out)` if `p_dc_w` exceeds ceiling.
   - Apply exact analytical `r_out` trim to drive `v_ref_err_mv < 2–5 mV`.
3. **Post-Signoff Check**: Run `analog-agent signoff optimization/<project> --pct 5.0` to confirm $\pm 5\%$ width mismatch retains `v_ref_err_mv <= 10 mV`, `psrr_db >= 40 dB`, and saturation margin $\ge 50\text{ mV}$.
