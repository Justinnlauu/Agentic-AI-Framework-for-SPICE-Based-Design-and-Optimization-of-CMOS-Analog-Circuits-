"""Offline unit tests for deck rendering, parallel sensitivity probing, ledger, rollback, and signoff report."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from virtuoso_bridge.models import ExecutionStatus, SimulationResult

from analog_agent.circuits.current_mirror import (
    default_current_mirror_spec,
    generate_current_mirror_decks,
)
from analog_agent.cli import main as cli_main
from analog_agent.optimizer.ledger import ProjectLedger
from analog_agent.bridge.runner import render_run_deck, run_sensitivity_probe
from analog_agent.schemas import IterationRecord, PDKDeviceProfile, PDKProfile
from tests.test_current_mirror_analyzer import _write_synthetic_cm_psf


class _FakeSpectreSimulator:
    """Deterministic fake Spectre simulator writing synthetic PSF ASCII proportional to W/L."""

    def __init__(self, work_dir: Path) -> None:
        self.work_dir = work_dir
        self.calls: list[tuple[str, dict[str, Any]]] = []

    def run_simulation(self, netlist: str | Path, params: dict[str, Any]) -> SimulationResult:
        self.calls.append((str(netlist), dict(params)))
        deck_text = Path(netlist).read_text(encoding="utf-8")
        # Extract w_unit and l_mir to produce realistic monotonic sensitivity
        l_scale = 1.0
        w_scale = 1.0
        for tok in deck_text.split():
            if tok.startswith("l_mir="):
                val = tok.split("=", 1)[1]
                if val.endswith("n"):
                    l_scale = float(val[:-1]) / 200.0
            elif tok.startswith("w_unit="):
                val = tok.split("=", 1)[1]
                if val.endswith("u"):
                    w_scale = float(val[:-1]) / 2.0

        raw_dir = Path(netlist).parent / "sim.raw"
        _write_synthetic_cm_psf(
            raw_dir,
            r_out=200e3 * l_scale,
            v_knee=max(0.10, 0.24 / (w_scale ** 0.5)),
            m_out_vdsat=max(0.08, 0.16 / (w_scale ** 0.5)),
        )
        return SimulationResult(
            status=ExecutionStatus.SUCCESS,
            metadata={"output_dir": str(raw_dir)},
        )

    def run_parallel(
        self, tasks: list[tuple[Path, dict[str, Any]]], max_workers: int = 4
    ) -> list[SimulationResult]:
        return [self.run_simulation(net, params) for net, params in tasks]


def _make_dummy_pdk() -> PDKProfile:
    return PDKProfile(
        pdk_name="tsmc65",
        lib="tsmcN65",
        nmos=PDKDeviceProfile(
            lib="tsmcN65",
            cell="nch",
            shorthand_map={"w": "w", "l": "l", "nf": "fingers", "m": "m"},
            model_name="nch",
        ),
        model_includes=['include "/remote/pdk/tsmc65/models.scs" section=tt'],
        source="manual",
    )


def test_render_run_deck_stages_local_includes_and_preserves_remote_pdk(tmp_path: Path) -> None:
    spec = default_current_mirror_spec("cm_render")
    pdk = _make_dummy_pdk()
    decks = generate_current_mirror_decks(tmp_path, spec, pdk)

    out_dir = tmp_path / "runs" / "iter_001"
    deck_path, includes, sha = render_run_deck(
        decks["run"],
        {"w_unit": 3.0e-6, "l_mir": 300e-9, "nf_ref": 2, "nf_out": 4},
        spec.parameters,
        out_dir,
    )

    text = deck_path.read_text(encoding="utf-8")
    assert "w_unit=3u" in text
    assert "l_mir=300n" in text
    assert "nf_out=4" in text
    # Local includes are staged into out_dir and rewritten to basenames
    assert {p.name for p in includes} == {"current_mirror.scs", "tb_current_mirror.scs"}
    assert 'include "current_mirror.scs"' in text
    assert 'include "tb_current_mirror.scs"' in text
    # Remote PDK include stays untouched
    assert 'include "/remote/pdk/tsmc65/models.scs" section=tt' in text
    assert len(sha) == 64


def test_parallel_sensitivity_probe_computes_positive_ro_vs_l_sensitivity(tmp_path: Path) -> None:
    spec = default_current_mirror_spec("cm_sens")
    pdk = _make_dummy_pdk()
    decks = generate_current_mirror_decks(tmp_path, spec, pdk)
    fake_sim = _FakeSpectreSimulator(tmp_path)

    out = run_sensitivity_probe(
        fake_sim,
        decks["run"],
        spec,
        spec.initial_params,
        tmp_path / "probe",
        delta_frac=0.20,
        max_workers=4,
    )
    rows_by_param = {r["param"]: r for r in out["rows"]}
    assert "l_mir" in rows_by_param
    assert rows_by_param["l_mir"]["metric_deltas"]["r_out_dc_ohm"] > 0
    assert rows_by_param["w_unit"]["metric_deltas"]["v_out_min_v"] < 0
    # Verify include_files was passed to SpectreSimulator for remote compatibility
    assert all("include_files" in call_params for _, call_params in fake_sim.calls)


def test_ledger_append_rollback_and_signoff_report(tmp_path: Path) -> None:
    project_dir = tmp_path / "proj"
    rc = cli_main(["init-project", str(project_dir), "--circuit", "current_mirror_2t"])
    assert rc == 0

    # Verify Gate 2A netlist lint passes cleanly on generated decks (skip live sim)
    rc_verify = cli_main(["verify", str(project_dir), "--skip-sim"])
    assert rc_verify == 0

    ledger = ProjectLedger(project_dir)
    spec = ledger.load_spec()
    raw1 = tmp_path / "r1"
    raw2 = tmp_path / "r2"
    _write_synthetic_cm_psf(raw1, r_out=120e3, v_knee=0.28)
    _write_synthetic_cm_psf(raw2, r_out=260e3, v_knee=0.20)

    from analog_agent.circuits.current_mirror import analyze_current_mirror

    d1 = analyze_current_mirror(raw1, spec, sim_ok=True)
    d2 = analyze_current_mirror(raw2, spec, sim_ok=True)

    rec1 = ledger.append_record(
        IterationRecord(
            iter_id=1,
            phase="physics",
            params={"w_unit": 2e-6, "l_mir": 200e-9, "nf_ref": 2, "nf_out": 2},
            rationale="Initial baseline",
            sim_ok=True,
            digest=d1,
        )
    )
    rec2 = ledger.append_record(
        IterationRecord(
            iter_id=2,
            parent_iter_id=1,
            phase="physics",
            params={"w_unit": 4e-6, "l_mir": 400e-9, "nf_ref": 2, "nf_out": 2},
            param_diff=ledger.compute_param_diff(rec1.params, {"w_unit": 4e-6, "l_mir": 400e-9, "nf_ref": 2, "nf_out": 2}),
            rationale="Increased L for Rout and W for Vout_min",
            sim_ok=True,
            digest=d2,
        )
    )
    assert rec1.is_best is True
    assert rec2.is_best is True

    best_id, best_params = ledger.rollback_params()
    assert best_id == 2
    assert best_params["l_mir"] == 400e-9

    table = ledger.format_history_table()
    assert "| 2 | physics |" in table

    html_path = ledger.build_signoff_dashboard(title="Test CM Review")
    assert html_path.is_file()
    assert (project_dir / "HISTORY.md").is_file()
