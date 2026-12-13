# Playbook: Wideband TIAs, Limiting Amplifiers & Optical Receivers

Covers Shunt-Feedback / CMOS-Inverter TIAs, Cherry-Hooper / Cascode Limiting Amplifiers (LA), Active-Inductor Loads, Series Inductive Peaking, AGC Loops, and Offset-Cancellation Slicers (such as the SilTerra C13 Optical Receiver).

## Key Metrics (`metric_extractors` in `spec.yaml`)
- `zt_db_ohm` (`ac_gain_db` on `OUT` with `1A` AC input current: $20\log_{10}|Z_T|$ in $\text{dB}\Omega$).
- `bw_3db_hz` (`ac_bw_3db_hz`), `peaking_db` (`ac_peaking_db`, typically keep $\le 1.0\text{–}1.5\text{ dB}$ to prevent ISI ringing), `gd_ripple_s` (`ac_group_delay_ripple_s`).
- `eye_height_v` (`tran_eye_height_v` with `ui_s`), `eye_width_s` (`tran_eye_width_s` with `ui_s`).
- `p_dc_w` (`dc_power_w`).

## Decoupled Sizing Levers

### 1. Shunt-Feedback CMOS Inverter TIA (`tia_siso`)
- **Transimpedance Limit**: $Z_T(0) \approx \frac{A_0 R_F}{1 + A_0} - \frac{1}{g_{m1}}$, and input pole $f_{in} \approx \frac{1 + A_0}{2\pi R_F (C_{PD} + C_{pad} + C_{in,TIA})}$.
- **Optimal Input Inverter Sizing ($C_{in,TIA}$ vs. $g_{m1}$)**: Match $C_{in,TIA} = C_{gg,N1} + C_{gg,P1} \approx 0.5\text{–}1.0 \times (C_{PD} + C_{pad})$ using minimum channel length (`nm_hp`/`nm_hpl`/`pm_hpl` $L_{\min}$ for maximum $f_T$). Too small $\rightarrow$ low $A_0, g_{m1}$ and high thermal noise; too large $\rightarrow$ self-loading kills $f_{in}$.
- **Self-Biased Inverter Midpoint ($V_{mid} \approx V_{DD}/2$)**: Keep PMOS-to-NMOS width ratio (`nf_p1 / nf_n1` $\approx 1.8\text{–}2.5$ depending on mobility ratio) balanced so both `MP_T1` and `MN_T1` stay cleanly in saturation (`sat_margin_v >= 100 mV`).
- **Feedback $R_F$ vs. BW**: $\uparrow R_F$ raises $Z_T$ and lowers input-referred resistor noise $\overline{i_{n,RF}^2} = 4kT/R_F$, but lowers $f_{in}$ ($\text{Transimpedance Limit } Z_T \cdot BW \propto \frac{A_0 f_T}{C_{PD}}$).
- **AGC Pass-FET (`MN_VGA`)**: Must remain in `cutoff` (`expected_region: "cutoff"`) at small optical input $i_{pd}$ so it does not shunt $R_F$, and turn on smoothly into `triode` only at high input overload.

### 2. Active-Inductor & Series $R\text{-}L$ Peaking (TIA Post-Amp & LA Stages)
- **Active Inductor (`MP_ACT` + $R_{ZP}$, `MN_ACT` + $R_{ZN}$, or `MP_MIR_REF` + $R_{GMIR}$)**:
  - Synthesizes $Z_{act}(s) \approx \frac{1 + s R_Z C_{gs}}{g_m + s C_{gs}}$ ($L_{eq} \approx \frac{R_Z C_{gs}}{g_m}$).
  - $\uparrow R_Z$ introduces a stronger LHP zero $\omega_z = 1/(R_Z C_{gs})$, extending `bw_3db_hz` (~1.5–1.8×) at the cost of $\uparrow$ `peaking_db` and group-delay ripple. Keep `peaking_db <= 1.2 dB` per stage in cascaded 3-stage LAs (peaking adds across $N$ stages!).
- **Series Shunt/Bridge Peaking (`R_SPK` + `L_SPK` / `L_PK_O`)**:
  - Splits output capacitance from next-stage input capacitance ($\sim 2\text{–}2.5\times$ BW extension). Use small series damping `R_SPK` ($10\text{–}25\ \Omega$) to tame high-$Q$ ringing and maximize `eye_height_v` / `eye_width_s` on PRBS31.
- **Standby Swing Clamps (`MN_CL_PRE/POST`, `MP_CL_PRE/POST`)**:
  - Set `expected_region: "cutoff"` in `device_roles` at nominal DC bias; tune `VCL_HI` / `VCL_LO` so clamps only conduct on large limiting swings, preventing saturation recovery tail ISI.
- **RC Self-Referenced Offset Slicers (`R_SL` + `C_SL`)**:
  - Low-pass corner $f_{LP} = \frac{1}{2\pi R_{SL} C_{SL}}$ must sit well below the lowest run-length spectral content of the PRBS pattern to avoid baseline wander (eye closure on long consecutive identical digits).

## Topology Escalation Rules
- **Single-Stage R-TIA Gain-Bandwidth Wall**: Add a **Cascode input isolation FET (RGC / Regulated Cascode TIA)** to shield large $C_{PD}$ by loop gain, or follow with a **Cherry-Hooper + Inductive-Peaking Post-Amplifier**.
