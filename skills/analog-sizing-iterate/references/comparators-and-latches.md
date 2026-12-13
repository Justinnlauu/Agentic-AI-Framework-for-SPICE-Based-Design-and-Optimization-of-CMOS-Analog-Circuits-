# Playbook: Dynamic Comparators & Regenerative Latches

Covers StrongARM latches, Double-Tail dynamic comparators, and continuous-time pre-amp + latch comparators.

## Key Metrics
- **Clock-to-Output Delay ($t_{clk\text{-}q}$)** at small differential overdrive $\Delta V_{in}$ (e.g., $1\text{–}5\text{ mV}$).
- **Input-Referred Noise & Offset ($\sigma_{V_{os}}, v_{n,in}$)**: evaluated via PSS + Pnoise (see `examples/02_spectre/04_strongarm_pss_pnoise.py`) or transient noise / Monte Carlo.
- **Energy per Comparison ($E_{\text{cycle}} = \int_0^{T_{clk}} V_{DD} I_{DD}(t)\,dt$)** and Kickback Voltage.

## Decoupled Sizing Levers
1. **Regeneration Speed ($\tau_{\text{reg}} = C_{\text{out}} / g_{m,\text{latch}}$)**:
   - Use minimum channel length $L_{\min}$ (LVT / `nm_hpl` / `pm_hpl`) on the cross-coupled NMOS/PMOS latch pair. Scale latch widths moderately so self-loading $C_{dd} + C_{gg}$ does not dominate load $C_L$.
2. **Input Offset & Thermal Noise**:
   - Dominated by the input differential pair during the pre-amplification integration window ($t_{\text{int}} \approx \frac{C_{\text{di}} V_{TH,n}}{I_{tail}/2}$).
   - Increase input pair $W_{in}$ (reduces Pelgrom mismatch $\sigma_{V_{TH}} = \frac{A_{VT}}{\sqrt{W_{in} L_{in}}}$ and increases $g_{m,in}/I_D$ for higher pre-amp voltage gain before latch turn-on).
   - Increase pre-amp integration capacitance slightly or moderate $I_{tail}$ if thermal noise exceeds budget while $t_{clk\text{-}q}$ has margin.
3. **Reset Completeness**:
   - Ensure precharge/reset switches fully pull internal nodes to $V_{DD}$/`VSS` within half a clock period at max $f_{clk}$ so zero hysteresis (memory of previous bit) remains.

## Topology Escalation Rules
- **Low-$V_{DD}$ Headroom or Kickback Wall on StrongARM**: Escalate to a **Double-Tail Dynamic Comparator** (separates low-noise high-$g_m/I_D$ input stage from high-current fast regeneration tail, reducing stack height and kickback) or add an isolation pre-amplifier.
