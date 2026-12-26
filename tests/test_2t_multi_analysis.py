"""Offline unit tests for Table-2 2T PSF extractors and multi-analysis report plotting."""
from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

from analog_agent.analysis.circuit_report import (
    plot_dc_sweep_response,
    plot_output_noise,
    plot_psrr_response,
    plot_transient_startup,
)
from analog_agent.analysis.metrics import analyze_generic_psf
from analog_agent.schemas import DesignSpec


def _make_2t_spec() -> DesignSpec:
    return DesignSpec(
        project_name="test_2t_ref",
        circuit_type="subthreshold_2t_ref",
        vdd_v=0.60,
        v_out_nom_v=0.32,
        metric_extractors=[
            {"name": "v_ref_v", "kind": "dc_scalar", "signal": "vref"},
            {"name": "temp_tc_ppm", "kind": "dc_temp_tc_ppm", "signal": "vref", "options": {"t_nom_c": 27.0}},
            {"name": "vdd_min_v", "kind": "dc_vdd_min_v", "signal": "vref", "options": {"sweep_var": "vdd_val", "vdd_ref_v": 1.0, "tol_pct": 1.0}},
            {"name": "line_sens_pct_v", "kind": "dc_line_sens_pct_v", "signal": "vref", "options": {"sweep_var": "vdd_val", "vdd_start_v": 0.45, "vdd_stop_v": 1.40, "vdd_nom_v": 0.60}},
            {"name": "psrr_100hz_db", "kind": "ac_psrr_db", "signal": "vref", "options": {"f_eval_hz": 100.0}},
            {"name": "startup_time_s", "kind": "tran_settling_time_s", "signal": "vref", "options": {"tol_pct": 1.0}},
            {"name": "output_noise_v", "kind": "noise_integrated_rms", "signal": "out", "options": {"f_min_hz": 0.1, "f_max_hz": 10.0}},
            {"name": "p_dc_w", "kind": "dc_power_w", "signal": "V_VDD:p", "options": {"vdd_v": 0.60}},
        ],
        constraints=[
            {"metric": "v_ref_v", "op": ">=", "target": 0.28, "hard": True, "unit": "V"},
            {"metric": "temp_tc_ppm", "op": "<=", "target": 25.0, "hard": True, "unit": "ppm/C"},
            {"metric": "vdd_min_v", "op": "<=", "target": 0.40, "hard": True, "unit": "V"},
            {"metric": "line_sens_pct_v", "op": "<=", "target": 0.06, "hard": True, "unit": "%/V"},
            {"metric": "psrr_100hz_db", "op": "<=", "target": -75.0, "hard": True, "unit": "dB"},
            {"metric": "startup_time_s", "op": "<=", "target": 2.0e-3, "hard": True, "unit": "s"},
            {"metric": "output_noise_v", "op": "<=", "target": 5.0e-6, "hard": True, "unit": "V"},
            {"metric": "p_dc_w", "op": "<=", "target": 2.5e-10, "hard": True, "unit": "W"},
        ],
    )


def _mock_psf_map(raw_dir: Path) -> dict[str, dict[str, object]]:
    for fn in ("dcOp.dc", "dcTemp.dc", "dcLine.dc", "acPsrr.ac", "tranStart.tran.tran", "noiseOut.noise"):
        (raw_dir / fn).write_text("HEADER\n", encoding="utf-8")
    return {
        "dcOp.dc": {"vref": 0.321, "V_VDD:p": -2.35e-10},
        "dcTemp.dc": {
            "temp": [-40.0, 0.0, 27.0, 60.0, 85.0],
            "vref": [0.3208, 0.3211, 0.3210, 0.3212, 0.3215],
        },
        "dcLine.dc": {
            "vdd_val": [0.20, 0.30, 0.36, 0.45, 0.60, 1.00, 1.40],
            "vref": [0.195, 0.295, 0.3202, 0.3209, 0.3210, 0.32105, 0.32108],
        },
        "acPsrr.ac": {
            "freq": [1.0, 10.0, 100.0, 1e3, 1e4, 1e6],
            "vref": [5e-5, 5e-5, 5e-5, 8e-5, 1.5e-4, 1e-3],
        },
        "tranStart.tran.tran": {
            "time": [0.0, 2e-4, 5e-4, 8e-4, 1.2e-3, 5e-3, 10e-3],
            "vref": [0.0, 0.18, 0.29, 0.319, 0.3208, 0.3210, 0.3210],
        },
        "noiseOut.noise": {
            "freq": [0.1, 1.0, 10.0, 100.0, 1e4],
            "out": [2.0e-6, 1.2e-6, 0.8e-6, 0.5e-6, 0.2e-6],
        },
    }


def test_2t_table2_extractors_and_multi_analysis_plots(tmp_path: Path) -> None:
    raw = tmp_path / "run.raw"
    raw.mkdir()
    psf_map = _mock_psf_map(raw)
    spec = _make_2t_spec()

    def _fake_read(path: str | Path) -> dict[str, object]:
        return psf_map[Path(path).name]

    with patch("virtuoso_bridge.spectre.psf.read_psf_ascii", side_effect=_fake_read):
        dig = analyze_generic_psf(raw, spec, sim_ok=True)
        assert dig.all_hard_passed is True
        assert dig.svs == 0.0
        assert abs(dig.metrics["vdd_min_v"] - 0.36) < 1e-6
        assert dig.metrics["line_sens_pct_v"] < 0.06
        assert dig.metrics["psrr_100hz_db"] < -85.0
        assert dig.metrics["startup_time_s"] <= 1.2e-3
        assert dig.metrics["output_noise_v"] < 5.0e-6
        assert abs(dig.metrics["p_dc_w"] - 1.41e-10) < 1e-12

        figs = tmp_path / "figs"
        p_dc = plot_dc_sweep_response(raw, spec, dig, figs / "dc_sweep.png")
        p_psrr = plot_psrr_response(raw, spec, dig, figs / "psrr_response.png")
        p_tran = plot_transient_startup(raw, spec, dig, figs / "tran_startup.png")
        p_noise = plot_output_noise(raw, spec, dig, figs / "output_noise.png")
        for p in (p_dc, p_psrr, p_tran, p_noise):
            assert p is not None and p.is_file() and p.stat().st_size > 2000
