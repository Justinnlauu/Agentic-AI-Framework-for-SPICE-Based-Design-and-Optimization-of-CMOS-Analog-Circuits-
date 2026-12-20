# Declarative PSF Extractor Reference (`spec.yaml`)

Configure `metric_extractors` and `device_roles` inside `optimization/<project>/spec.yaml` so `analog-agent verify / eval / sensitivity / optimize` works on any analog circuit with zero framework edits.

## 1. Role-Aware DC Operating-Point Checks (`device_roles`)

If `device_roles` is omitted, every MOS found in `dcOpInfo.info` defaults to `expected_region: "saturation"` with `min_sat_margin_v: 0.05`. Declare explicit roles whenever a circuit includes switches, linear pass-FETs, or standby clamps:

```yaml
device_roles:
  - inst: MN_INP
    expected_region: saturation
    min_sat_margin_v: 0.08
    role_note: "Diff-pair input (hierarchical I_DUT.MN_INP matched automatically)"
  - inst: MN_VGA
    expected_region: cutoff
    role_note: "AGC shunt FET must stay off at small-signal nominal bias"
  - inst: MN_CL_PRE
    expected_region: cutoff
    role_note: "Standby high-swing clamp"
```

## 2. Built-In `metric_extractors` Catalog

All extractors support differential signals via `"SIG_P-SIG_N"` (e.g., `signal: "vop-von"`).

| `kind` | Default PSF File(s) | Key `options` | Description |
| :--- | :--- | :--- | :--- |
| `ac_gain_db` | `ac.ac`, `stb.stb` | `f_eval_hz`, `from_peak` | `20*log10(|signal / ref_signal|)` at DC (or `f_eval_hz` for AC-coupled stages; transimpedance $\text{dB}\Omega$ when excited by `mag=1` AC current). |
| `ac_bw_3db_hz` | `ac.ac` | `f_eval_hz`, `from_peak` | Log-interpolated $-3.01\text{ dB}$ cutoff frequency. |
| `ac_ugbw_hz` | `ac.ac`, `stb.stb` | `f_eval_hz` | Log-interpolated $0\text{ dB}$ unity-gain crossover frequency. |
| `ac_phase_margin_deg` | `ac.ac`, `stb.stb` | `f_eval_hz` | Unwrapped phase margin at `ugbw_hz` (automatically normalized across $0^\circ$ and $\pm 180^\circ$ DC conventions). |
| `ac_gain_margin_db` | `ac.ac`, `stb.stb` | `f_eval_hz` | Gain margin ($-\text{mag}_{\text{dB}}$) at the $-180^\circ$ phase crossover frequency. |
| `ac_peaking_db` | `ac.ac` | `f_eval_hz` | Maximum gain overshoot above low-frequency/midband gain ($\ge 0\text{ dB}$). |
| `ac_f_peak_hz` | `ac.ac` | `f_eval_hz` | Frequency of maximum passband gain magnitude (resonance/peaking frequency). |
| `ac_group_delay_ripple_s` | `ac.ac` | `f_min_hz`, `f_max_hz` | Peak-to-peak variation of $\tau_g(f) = -\frac{1}{2\pi}\frac{d\phi}{df}$ over `[f_min_hz, f_max_hz]`. |
| `dc_scalar` | `dcOp.dc` | `abs: true\|false` | Node voltage or branch current scalar from DC OP. |
| `dc_power_w` | `dcOp.dc` | `vdd_v`, `supply_branch` | $V_{DD} \cdot |I(\text{supply\_branch})|$ (defaults to `spec.vdd_v` and `"V_VDD:p"`). |
| `dc_swing_compliance_v` | `dcSweep.dc` | `sweep_var`, `v_nom`, `tol_pct` | Lowest swept voltage where `signal` stays within `tol_pct` of its value at `v_nom`. |
| `tran_pp` | `tran.tran.tran` | `t_start_s`, `t_stop_s` | Peak-to-peak transient amplitude after startup `t_start_s`. |
| `tran_overshoot_pct` | `tran.tran.tran` | `t_start_s`, `t_stop_s` | Step percentage overshoot relative to initial and final settled value. |
| `tran_slew_rate_v_per_s` | `tran.tran.tran` | `edge: "rising"\|"falling"`, `t_start_s` | 10%–90% transition edge rate $\Delta V / \Delta t$. |
| `tran_settling_time_s` | `tran.tran.tran` | `tol_pct: 1.0`, `t_start_s` | Settling time into $\pm\text{tol\_pct}\%$ error band. |
| `tran_eye_height_v` | `tran.tran.tran` | `ui_s` *(req)*, `t_start_s`, `v_th` | Inner vertical eye opening folded modulo unit interval `ui_s`. |
| `tran_eye_width_s` | `tran.tran.tran` | `ui_s` *(req)*, `t_start_s`, `v_th` | Inner horizontal eye opening across `[0, ui_s)`. |
| `noise_integrated_rms` | `noise.noise` | `f_min_hz`, `f_max_hz`, `is_power_spectral_density` | Integrated RMS noise $\sqrt{\int S_n(f)\,df}$. |
| `expr` | *(in-memory)* | `expr: "..."` | Safe math expression (`+ - * / **`, `log10`, `sqrt`, `abs`, `min`, `max`, `pi`) over extracted metrics. |

## 3. Example: Differential OTA + Transient Step Spec

```yaml
project_name: ota_5t_opt
circuit_type: ota_5t
vdd_v: 1.2
dut_netlist: netlist/dut/ota_5t.scs
tb_netlists:
  - netlist/tb/tb_ota_5t.scs
run_netlist: netlist/runs/run_base.scs
metric_extractors:
  - { name: gain_db, kind: ac_gain_db, signal: "vop-von" }
  - { name: ugbw_hz, kind: ac_ugbw_hz, signal: "vop-von" }
  - { name: phase_margin_deg, kind: ac_phase_margin_deg, signal: "vop-von" }
  - { name: p_dc_w, kind: dc_power_w, signal: "V_VDD:p" }
  - { name: fom_mhz_per_mw, kind: expr, options: { expr: "(ugbw_hz * 1e-6) / (p_dc_w * 1e3)" } }
```
