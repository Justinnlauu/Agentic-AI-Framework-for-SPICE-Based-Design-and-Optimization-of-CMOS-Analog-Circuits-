# Playbook: Amplifiers, OTAs & Multi-Stage Op-Amps

Covers Common-Source (CS) stages, 5-Transistor OTAs, Telescopic/Folded-Cascode OTAs, and 2-Stage Miller-Compensated Op-Amps.

## Key Metrics (`metric_extractors` in `spec.yaml`)
- `gain_db` (`ac_gain_db`), `ugbw_hz` (`ac_ugbw_hz`), `phase_margin_deg` (`ac_phase_margin_deg`), `bw_3db_hz` (`ac_bw_3db_hz`).
- `slew_rate` (`tran_slew_rate_v_per_s`), `settling_s` (`tran_settling_time_s`), `overshoot_pct` (`tran_overshoot_pct`).
- `v_noise_rms` (`noise_integrated_rms`), `p_dc_w` (`dc_power_w`).

## Decoupled Sizing Levers
1. **Unity-Gain Bandwidth (`ugbw_hz`)**: $f_u \approx \frac{g_{m1}}{2\pi C_c}$ (2-stage) or $\frac{g_{m1}}{2\pi C_L}$ (single-stage).
   - Increase input-pair $g_{m1}$ by scaling $I_{tail}$ and $W_{in}$ together (high $g_m/I_D \approx 15\text{–}18\text{ V}^{-1}$ maximizes $g_{m1}$ per mW), or reduce $C_c$ if phase margin permits.
2. **Phase Margin (`phase_margin_deg` $\ge 60^\circ$)**:
   - **2-Stage Miller**: Keep non-dominant output pole $f_{p2} \approx \frac{g_{m2}}{2\pi C_L} \ge 2.2 \cdot f_u$ by increasing Stage-2 $g_{m2}$ ($I_{D2}, W_2$). Cancel the RHP zero $f_z = \frac{g_{m2}}{2\pi C_c}$ by adding/tuning series nulling resistor $R_z \approx \frac{1}{g_{m2}}\left(1 + \frac{C_L}{C_c}\right)$ (places LHP zero on $f_{p2}$).
   - **Folded/Telescopic Cascode**: Keep folding/cascode source node pole $f_{p,\text{cas}} \approx \frac{g_{m,\text{cas}}}{2\pi C_{\text{par}}} \ge 3 \cdot f_u$ by using minimum-or-near-minimum $L_{\text{cas}}$ (`nm_hpl` / LVT) without excessive $W_{\text{cas}}$.
3. **DC Gain (`gain_db`)**: $A_v = g_{m1} R_{out,1} \cdot g_{m2} R_{out,2}$.
   - Increase channel lengths $L_{\text{load}}, L_{\text{in}}$ on mirror/load FETs first (minimal speed penalty on non-signal nodes) before lengthening signal-path cascodes.
4. **Slew Rate (`slew_rate`)**: $SR = \min\left(\frac{I_{tail}}{C_c}, \frac{I_{D2} - I_{tail}}{C_L + C_c}\right)$. Raise $I_{tail}$ (and lower $g_m/I_D$ of the input pair toward $10\text{–}12\text{ V}^{-1}$ if $f_u$ is already met).
5. **Input-Referred Noise**: Dominated by input pair + active load: $\overline{v_{n,in}^2} \approx \frac{8kT\gamma}{g_{m1}}\left(1 + \frac{g_{m,\text{load}}}{g_{m1}}\right) + \text{flicker}$. Maximize $g_{m1}/g_{m,\text{load}}$ (high $g_m/I_D$ on input pair, low $g_m/I_D$ / longer $L_{\text{load}}$ on mirror load) and increase $W_{in} L_{in}$ area for $1/f$ corner reduction.

## Topology Escalation Rules
- **5T OTA Gain Wall ($A_v > 45\text{–}50\text{ dB}$ in sub-130nm)**: Escalate to **Folded Cascode OTA** (if wide ICMR/swing needed) or **2-Stage Miller Op-Amp** (if rail-to-rail output swing needed).
- **2-Stage Driving Large $C_L$ at Low Power**: Escalate from RC Miller to **Cascode-Miller (Ahuja) Compensation** to boost $f_{p2}$ without burning massive $I_{D2}$.
