---
name: analog-gm-id-design
description: "First-principles gm/Id sizing and zero-baseline initial-point synthesis for CMOS analog circuits (mirrors, CS/diff-pair amplifiers, Miller op-amps, telescopic/folded cascode OTAs, bandgaps, and wideband TIAs). TRIGGER when synthesizing initial W/L/bias/passive parameters from spec.yaml before starting closed-loop SPICE sizing, or when choosing inversion regimes (weak/moderate/strong) to balance gain, UGBW, headroom, and power."
---

# First-Principles $g_m/I_D$ Analog Sizing & Initial-Point Synthesis

Never start closed-loop SPICE optimization from arbitrary parameter guesses or midpoints. Synthesize a physically consistent operating point directly from `spec.yaml` using the Jespers–Murmann $g_m/I_D$ methodology (`analog_agent.analysis.gm_id`), then refine with Spectre.

## Core $g_m/I_D$ Design Equations

| Design Quantity | First-Principles Equation | Typical Design Target |
| :--- | :--- | :--- |
| Effective Overdrive | $V_{OV} \approx \frac{2}{g_m/I_D}$ | $120\text{–}160\text{ mV}$ ($g_m/I_D \in [12, 17]\text{ V}^{-1}$) |
| Aspect Ratio | $\frac{W}{L} \approx \frac{2 I_D}{\mu C_{ox} V_{OV}^2}$ | Moderate inversion sweet spot for input pairs |
| Intrinsic Gain | $A_{i} = \frac{g_m}{g_{ds}} = \left(\frac{g_m}{I_D}\right) V_E L$ | Lengthen $L$ on loads/mirrors first to boost $r_o$ |
| Unity-Gain Bandwidth | $f_u = \frac{g_{m1}}{2\pi C_{\text{dom}}}$ | Size $I_D$ from $g_{m1,\text{req}} / (g_m/I_D)$ |
| Transit Frequency | $f_T \approx \frac{g_m}{2\pi C_{gg}} \propto \frac{1}{L^2 \cdot (g_m/I_D)}$ | Use $L_{\min}$ and lower $g_m/I_D$ ($10\text{–}13$) on high-speed cores |

## Inversion-Regime Selection by Device Role

1. **Differential Input Pairs & Amplifying Cores**: Target **moderate inversion** ($g_m/I_D \approx 14\text{–}17\text{ V}^{-1}$) to maximize transconductance efficiency ($g_m / P_{DC}$) and minimize input-referred thermal noise without collapsing $f_T$.
2. **Current Mirrors, Active Loads & Tail Sources**: Target **stronger inversion** ($g_m/I_D \approx 9\text{–}12\text{ V}^{-1}$, longer $L \ge 200\text{–}400\text{ nm}$) so load noise contribution ($g_{m,\text{load}}/g_{m1}$) drops, output resistance $r_o$ rises, and Pelgrom threshold mismatch impact on current ratio shrinks.
3. **Cascode Devices**: Allocate $V_{DS,\text{sat}} \approx 120\text{–}160\text{ mV}$ per stacked transistor with $\ge 50\text{ mV}$ saturation margin (`min_vds_margin_mv >= 50`). Keep cascode lengths near $1\text{–}1.5 \times L_{\min}$ to keep the folding/cascode pole well above $3 f_u$.
4. **Wideband TIA Cores**: Size total input gate capacitance $C_{gg,N} + C_{gg,P} \approx 0.4\text{–}0.6 \cdot C_{PD}$ at $L_{\min}$ to maximize the transimpedance-bandwidth product.

## Automated Synthesis Workflow

1. **Synthesize a physics-grounded starting point directly from `spec.yaml`** (uses only target specs, $V_{DD}$, $C_L$, and parameter bounds):
   ```bash
   analog-agent synthesize-init benchmarks/tier2/miller_opamp
   ```
2. **Verify DC operating-region legality and saturation margin** (`min_vds_margin_mv >= 50 mV`) before launching fine-tuning:
   ```bash
   analog-agent eval optimization/<project> --params '<synthesized_json>' --rationale "gm/Id first-principles initial sizing"
   ```
3. **Hand off to closed-loop refinement** using [`analog-sizing-iterate`](../analog-sizing-iterate/SKILL.md) (and [`analog-stability-compensation`](../analog-stability-compensation/SKILL.md) if phase margin or peaking requires pole-zero tuning).

## Quantitative Quality Gate

- Synthesized initial point must obey all PDK grid/bound constraints (`snap_params`).
- Must significantly reduce initial `svs` (typically $> 70\%$ SVS reduction vs. naive midpoint initialization) and keep active devices in saturation (`region == 2`).
