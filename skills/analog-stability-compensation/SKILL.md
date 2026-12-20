---
name: analog-stability-compensation
description: "Closed-loop feedback stability, phase/gain margin extraction, pole-zero separation, Miller Rz/Cc RHP-zero cancellation, cascode bias-stack headroom alignment, and wideband TIA inductive peaking damping. TRIGGER whenever designing or fixing phase margin, gain margin, passband peaking, transient overshoot, or cascode headroom in multi-stage op-amps, OTAs, or shunt-feedback TIAs."
---

# Feedback Stability, Compensation & Peaking Control

Ensure every closed-loop amplifier and feedback TIA meets phase margin ($\text{PM} \ge 60^\circ$), gain margin ($\text{GM} \ge 10\text{ dB}$), and passband peaking ($\le 1.5\text{ dB}$) targets with deterministic pole-zero physics (`analog_agent.analysis.stability`) instead of trial-and-error sweeps.

## Stability Metrics (`spec.yaml` Extractors)

- `phase_margin_deg` (`ac_phase_margin_deg`): require $\ge 60^\circ$ (target $65^\circ\text{–}72^\circ$ for critically damped step response).
- `gain_margin_db` (`ac_gain_margin_db`): require $\ge 10\text{ dB}$ at the $-180^\circ$ phase crossover.
- `peaking_db` (`ac_peaking_db`) & `f_peak_hz` (`ac_f_peak_hz`): require peaking $\le 1.5\text{ dB}$ on wideband TIAs and active-peaked stages.

## Circuit-Class Compensation Equations

### 1. Two-Stage Miller Op-Amp (`miller_opamp`)
- **Dominant pole & UGBW**: $f_u \approx \frac{g_{m1}}{2\pi C_c}$ (size $C_c \ge 0.35\text{–}0.5 C_L$).
- **Non-dominant output pole**: $f_{p2} \approx \frac{g_{m2}}{2\pi C_L}$. For $\text{PM} \ge 60^\circ$, enforce $f_{p2} \ge 2.2 f_u$ by scaling Stage-2 $g_{m2}$ (`w_out_p`, $I_{D2}$).
- **RHP-zero cancellation (Lead Compensation)**: The feedforward path through $C_c$ creates an RHP zero at $f_z = +\frac{g_{m2}}{2\pi C_c}$ that degrades phase margin. Insert series nulling resistor:
  $$R_z \approx \frac{1}{g_{m2}}\left(1 + \frac{C_L}{C_c}\right)$$
  to move the zero into the LHP right onto $f_{p2}$.

### 2. Telescopic & Folded Cascode OTAs (`telescopic_ota`, `folded_cascode_ota`)
- **Single-stage dominant pole** sits at the output ($f_u \approx \frac{g_{m1}}{2\pi C_L}$); stability is governed by the folding/cascode source pole $f_{p,\text{cas}} \approx \frac{g_{m,\text{cas}}}{2\pi C_{\text{par}}} \ge 3 f_u$.
- **Headroom-coupled stability**: When cascode bias voltages (`v_bn`, `v_bncas`, `v_bpcas`, `v_bp`/`v_bpfold`) drift, cascode devices drop into triode, collapsing $g_{m,\text{cas}}$ and both gain and phase margin. Always re-center the coupled bias stack before resizing widths:
  - Telescopic ($1.2\text{ V}$): $V_{bn} \approx 0.52\text{ V}$, $V_{bncas} \approx 0.78\text{ V}$, $V_{bpcas} \approx 0.45\text{ V}$, $V_{bp} \approx 0.68\text{ V}$.
  - Folded ($1.2\text{ V}$): $V_{bn} \approx 0.52\text{ V}$, $V_{bpfold} \approx 0.65\text{ V}$, $V_{bpcas} \approx 0.40\text{ V}$, $V_{bncas} \approx 0.68\text{ V}$.

### 3. Shunt-Feedback Wideband TIA (`shunt_feedback_tia`)
- **Bandwidth vs. Peaking ($Q$-factor)**: Series/shunt inductive peaking (`l_pk`) extends $-3\text{ dB}$ bandwidth by $1.4\text{–}1.8\times$, but excessive $L_{pk}$ raises damping factor $Q = \frac{1}{R_{\text{eff}}}\sqrt{\frac{L_{pk}}{C_{\text{tot}}}}$ and causes passband peaking $> 1.5\text{ dB}$ and eye-closing ringing.
- **Coupled damping move**: When `peaking_db > 1.5 dB`, step `l_pk` down by $20\text{–}35\%$ and compensate any `zt_db_ohm` loss by nudging `r_fb` up slightly while keeping `bw_3db_hz >= target`.

## Workflow & Verification

1. Run AC/STB analysis and check stability metrics via `analog-agent eval` or `analog-agent sensitivity`:
   ```bash
   analog-agent sensitivity optimization/<project> --delta 0.15 --max-workers 4
   ```
2. Apply coupled compensation moves (`diagnose_stability` / `propose_stability_compensation_moves` in `analog_agent.analysis.stability`) rather than tuning `c_c` or `r_z` blindly in isolation.
3. Confirm $\text{PM} \ge 60^\circ$, $\text{peaking} \le 1.5\text{ dB}$, and $\min(V_{DS} - V_{DS,\text{sat}}) \ge 40\text{–}50\text{ mV}$, then run `analog-agent signoff optimization/<project> --pct 5.0` to verify stability retention under $\pm 5\%$ width perturbations.
