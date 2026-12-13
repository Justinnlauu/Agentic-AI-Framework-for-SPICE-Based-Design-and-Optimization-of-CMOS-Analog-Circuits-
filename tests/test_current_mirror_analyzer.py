"""Offline unit tests for Current Mirror PSF ASCII analysis and spec margin scoring."""

from __future__ import annotations

import math
from pathlib import Path

from analog_agent.circuits.current_mirror import (
    analyze_current_mirror,
    default_current_mirror_spec,
)


def _write_synthetic_cm_psf(
    raw_dir: Path,
    *,
    i_ref: float = 50e-6,
    i_out_nom: float = 50.2e-6,
    r_out: float = 250e3,
    c_out: float = 50e-15,
    v_knee: float = 0.22,
    m_out_region: int = 2,
    m_out_vds: float = 0.60,
    m_out_vdsat: float = 0.16,
) -> None:
    """Write synthetic, non-proprietary Spectre PSF ASCII files for a 2T NMOS current mirror."""
    raw_dir.mkdir(parents=True, exist_ok=True)

    # 1. dcOp.dc (non-swept scalars)
    (raw_dir / "dcOp.dc").write_text(
        f"""HEADER
"PSFversion" "1.00"
"analysis" "dcOp"
TYPE
"V" FLOAT DOUBLE PROP( "units" "V" )
"I" FLOAT DOUBLE PROP( "units" "A" )
VALUE
"iref_node" "V" 0.52
"out_node" "V" {m_out_vds:.6g}
"V_OUT:p" "I" {-i_out_nom:.9e}
"I_REF:p" "I" {i_ref:.9e}
END
""",
        encoding="utf-8",
    )

    # 2. dcOpInfo.info (BSIM-style OP structs)
    (raw_dir / "dcOpInfo.info").write_text(
        f"""HEADER
"PSFversion" "1.00"
"analysis" "dcOpInfo"
TYPE
"bsim_op" STRUCT(
  "region" INT BYTE
  "ids" FLOAT DOUBLE
  "vgs" FLOAT DOUBLE
  "vth" FLOAT DOUBLE
  "vds" FLOAT DOUBLE
  "vdsat" FLOAT DOUBLE
  "gm" FLOAT DOUBLE
  "gds" FLOAT DOUBLE
  "cgg" FLOAT DOUBLE
)
VALUE
"I_MIRROR.M_REF" "bsim_op" (
  2
  {i_ref:.9e}
  0.52
  0.34
  0.52
  0.16
  4.8e-4
  4.0e-6
  12.0e-15
)
"I_MIRROR.M_OUT" "bsim_op" (
  {m_out_region}
  {i_out_nom:.9e}
  0.52
  0.34
  {m_out_vds:.6g}
  {m_out_vdsat:.6g}
  4.8e-4
  {1.0 / r_out:.9e}
  {c_out:.9e}
)
END
""",
        encoding="utf-8",
    )

    # 3. dcSweep.dc (swept V_OUT from 0 -> 1.2V)
    sweep_lines = [
        "HEADER",
        '"PSFversion" "1.00"',
        "TYPE",
        '"V" FLOAT DOUBLE',
        '"I" FLOAT DOUBLE',
        "SWEEP",
        '"v_out_bias" "V"',
        "TRACE",
        '"V_OUT:p" "I"',
        "VALUE",
    ]
    for k in range(101):
        v = 1.2 * k / 100.0
        if v < v_knee:
            # Smooth triode roll-off
            i_val = i_out_nom * (1.0 - ((v_knee - v) / max(v_knee, 1e-6)) ** 2)
        else:
            i_val = i_out_nom + (v - 0.6) / r_out
        sweep_lines.append(f'"v_out_bias" {v:.6f}')
        sweep_lines.append(f'"V_OUT:p" {-i_val:.9e}')
    sweep_lines.append("END\n")
    (raw_dir / "dcSweep.dc").write_text("\n".join(sweep_lines), encoding="utf-8")

    # 4. ac_zout.ac (1V AC excitation at V_OUT => I_ac = Y_out = 1/r_out + j*2*pi*f*c_out)
    ac_lines = [
        "HEADER",
        '"PSFversion" "1.00"',
        "TYPE",
        '"freq" FLOAT DOUBLE',
        '"I" COMPLEX DOUBLE',
        "SWEEP",
        '"freq" "freq"',
        "TRACE",
        '"V_OUT:p" "I"',
        "VALUE",
    ]
    for exp_idx in range(141):
        freq = 1e3 * (10.0 ** (exp_idx / 20.0))
        g_real = 1.0 / r_out
        b_imag = 2.0 * math.pi * freq * c_out
        ac_lines.append(f'"freq" {freq:.9e}')
        ac_lines.append(f'"V_OUT:p" ({g_real:.9e} {b_imag:.9e})')
    ac_lines.append("END\n")
    (raw_dir / "ac_zout.ac").write_text("\n".join(ac_lines), encoding="utf-8")


def test_analyze_current_mirror_in_spec(tmp_path: Path) -> None:
    raw_dir = tmp_path / "run.raw"
    _write_synthetic_cm_psf(
        raw_dir,
        i_ref=50e-6,
        i_out_nom=50.2e-6,
        r_out=250e3,
        c_out=50e-15,
        v_knee=0.22,
    )
    spec = default_current_mirror_spec("cm_test", i_ref_a=50e-6, target_ratio=1.0)
    digest = analyze_current_mirror(raw_dir, spec, sim_ok=True)

    assert digest.sim_ok is True
    assert digest.all_hard_passed is True
    assert len(digest.transistors) == 2
    assert all(t.region == 2 and t.region_name == "saturation" for t in digest.transistors)

    assert digest.metrics["ratio_error_pct"] is not None
    assert abs(digest.metrics["ratio_error_pct"] - 0.4) < 0.05

    assert digest.metrics["r_out_dc_ohm"] is not None
    assert abs(digest.metrics["r_out_dc_ohm"] - 250e3) / 250e3 < 0.02

    assert digest.metrics["r_out_ac_ohm"] is not None
    assert abs(digest.metrics["r_out_ac_ohm"] - 250e3) / 250e3 < 0.02

    expected_bw = 1.0 / (2.0 * math.pi * 250e3 * 50e-15)
    assert digest.metrics["zout_bw_hz"] is not None
    assert abs(digest.metrics["zout_bw_hz"] - expected_bw) / expected_bw < 0.05

    assert digest.metrics["v_out_min_v"] is not None
    assert digest.metrics["v_out_min_v"] <= 0.25
    assert digest.metrics["min_sat_margin_v"] is not None
    assert abs(digest.metrics["min_sat_margin_v"] - 0.36) < 0.01


def test_analyze_current_mirror_detects_triode_and_escalation(tmp_path: Path) -> None:
    raw_dir = tmp_path / "run_bad.raw"
    _write_synthetic_cm_psf(
        raw_dir,
        i_ref=50e-6,
        i_out_nom=42e-6,
        r_out=40e3,
        v_knee=0.45,
        m_out_region=1,
        m_out_vds=0.14,
        m_out_vdsat=0.20,
    )
    spec = default_current_mirror_spec("cm_bad")
    digest = analyze_current_mirror(raw_dir, spec, sim_ok=True)

    assert digest.all_hard_passed is False
    assert any("triode" in msg.lower() for msg in digest.diagnostics)
    assert any("cascode" in msg.lower() for msg in digest.diagnostics)


def test_analyze_current_mirror_failed_sim_returns_penalty(tmp_path: Path) -> None:
    spec = default_current_mirror_spec("cm_fail")
    digest = analyze_current_mirror(tmp_path, spec, sim_ok=False)
    assert digest.sim_ok is False
    assert digest.all_hard_passed is False
    assert digest.scalar_score == 1e6
