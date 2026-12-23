---
name: analog-holistic-ppa-headroom
description: "Audit and actively polish converged CMOS analog circuits across 5 holistic PPA & reliability axes (MOSFET Vds-Vdsat headroom cushion, active silicon gate area compression, power/FoM efficiency, parameter bound centering, and +/-5% lithographic sensitivity retention) via the 0-100 Design Health Score (DHS). TRIGGER whenever optimizing circuits beyond bare SVS=0 feasibility to eliminate cliff-edge saturation headroom, area bloat, or bound-slamming drawbacks."
---

# Holistic PPA, Headroom Cushion & Silicon Area Polish (`analog-holistic-ppa-headroom`)

Eliminate "brittle silicon" drawbacks that survive naive hard-constraint (`SVS = 0`) stopping criteria. Even when a circuit nominally satisfies hard electrical targets, bare constraint optimizers often leave stacked transistors `0.5–5 mV` away from triode, bloat active gate area (`sum(W * L)`) by `5x–20x`, or pin sizing variables against search-space bounds.

## 5-Axis Quantitative Design Health Score (`DHS`, `0–100`)

Implemented in [holistic_health.py](../../analog_agent/analysis/holistic_health.py) and surfaced in [circuit_report.py](../../analog_agent/analysis/circuit_report.py) and `analog-agent health-audit`:

| Axis | Weight | Target Engineering Criterion | Drawback Prevented |
| :--- | :---: | :--- | :--- |
| **1. Voltage Headroom Cushion** | `25%` | $\min(V_{DS} - V_{DS,\text{sat}}) \ge V_{\text{floor}} + 35\text{ mV}$ (typically $\ge 75\text{–}95\text{ mV}$) | Prevents cascode/tail triode collapse under `10 °C` self-heating or `15 mV` bias ripple |
| **2. Silicon Area Compactness** | `25%` | $\sum (W_i \cdot L_i) \le 1.0\times \text{Area}_{\text{budget}}$ (`12 um^2` primitives, `35–85 um^2` refs/OTAs) | Prevents parasitic $C_{gs}/C_{gd}$ bandwidth drag, `-40 °C` thin-oxide gate tunneling, and die bloat |
| **3. Power & FoM Efficiency** | `20%` | $P_{DC} \le 0.85 \cdot P_{\max}$ with high $\text{FoM}_S = \frac{\text{UGBW} \cdot C_L}{I_{DD}}$ | Eliminates wasted quiescent tail/folding current once bandwidth target is met |
| **4. Bound & Matching Centering** | `15%` | All continuous knobs in safe interior $(4\%, 96\%)$ of `[min, max]`; $L \ge 120\text{ nm}$ on matched pairs | Avoids short-channel Pelgrom mismatch traps and saturated search boundaries |
| **5. Robustness & Retention** | `15%` | `SVS = 0.0000`, $\ge +5\%$ spec margin cushion, and `100%` post-signoff `±5%` width retention | Guarantees lithographic etch/implant tolerance without nominal spec failure |

## Two-Phase Optimization Procedure

### Phase 1 — Physics-Guided Hard-Constraint Convergence (`SVS -> 0`)
Run closed-loop sizing in [physics_agent.py](../../analog_agent/optimizer/physics_agent.py) until all hard electrical specifications and `min_sat_margin_v` pass (`SVS = 0.0000`).

### Phase 2 — Active Drawback-Aware Post-Feasibility Polish (`DHS -> 90+`)
Enable `fom_polish_steps >= 3` (powered by `propose_holistic_drawback_polish_moves` and `holistic_utility_tiebreaker`):
1. **Bottleneck Headroom Re-Centering:** Identify $\arg\min_i (V_{DS,i} - V_{DS,\text{sat},i})$ from Spectre `dcOpInfo`:
   - `MN_TAIL` pinched $\implies$ trim `v_bn` (`-15 to -20 mV`) or widen `w_tail` (`+16%`).
   - `MP_LD` vs. `MP_CAS` or `MN_MIR` vs. `MN_CS` imbalanced $\implies$ shift `v_bpcas` / `v_bncas` (`20–30 mV`) so series cascode stacks share $V_{DS} - V_{DS,\text{sat}} \ge 75\text{ mV}$ equally.
2. **Ratio-Preserving Gate-Area Compression:** Co-scale all transistor widths `w_*` by `0.84x–0.90x` simultaneously, preserving differential/mirror matching ratios while cutting $\sum W \cdot L$ and parasitic capacitances.
3. **Bound De-Slamming:** Relax any parameter within `3.5%` of `min_val`/`max_val` back to `8%` interior margin while verifying `SVS == 0.0000` is retained.

## CLI Usage & Verification Gate

```bash
# Audit holistic 5-axis Design Health Score (DHS) and list any remaining drawbacks:
analog-agent health-audit optimization/<project>

# Verify post-signoff +/-5% width perturbation retention (target: 100% retention, DHS >= 85 Grade A):
analog-agent signoff optimization/<project> --pct 5.0
```

- **Signoff Gate:** Require `SVS == 0.0000`, `retention_rate == 1.0` (`100%`), and `DHS >= 85.0` (**Grade A / A+**) with zero severe headroom or area-bloat warnings.
