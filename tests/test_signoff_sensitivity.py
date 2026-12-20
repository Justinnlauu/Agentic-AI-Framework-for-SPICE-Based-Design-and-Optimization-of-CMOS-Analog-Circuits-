"""Offline unit tests for nominal spec signoff and ±5% post-signoff sizing sensitivity check."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from analog_agent.optimizer.ledger import ProjectLedger
from analog_agent.optimizer.signoff import (
    build_width_perturbation_params,
    identify_width_parameters,
    is_nominal_signoff_met,
    run_nominal_signoff_sensitivity,
)
from analog_agent.schemas import AnalysisDigest, DesignSpec, SpecMargin


REPO_ROOT = Path(__file__).resolve().parents[1]


def _load_tier1_cs_spec() -> DesignSpec:
    raw = yaml.safe_load((REPO_ROOT / "benchmarks" / "tier1" / "common_source" / "spec.yaml").read_text(encoding="utf-8"))
    return DesignSpec.model_validate(raw)


def _make_digest(spec: DesignSpec, *, svs: float, min_vds_mv: float, area_um2: float = 4.32) -> AnalysisDigest:
    passed = svs == 0.0 and min_vds_mv >= 50.0
    margins = [
        SpecMargin(
            metric=c.metric,
            op=c.op,
            actual=c.target if passed else 0.0,
            target=c.target,
            margin=0.0 if passed else -1.0,
            normalized_violation=0.0 if passed else svs / max(1, len(spec.constraints)),
            passed=passed,
            hard=c.hard,
            unit=c.unit,
        )
        for c in spec.constraints
    ]
    return AnalysisDigest(
        circuit_type=spec.circuit_type,
        sim_ok=True,
        metrics={"min_sat_margin_v": min_vds_mv / 1e3, "total_gate_area_um2": area_um2},
        margins=margins,
        all_hard_passed=passed,
        svs=svs,
        total_violation=svs,
        total_gate_area_um2=area_um2,
        min_vds_margin_mv=min_vds_mv,
        scalar_score=svs,
    )


def test_identify_and_perturb_width_parameters_by_5_pct() -> None:
    spec = _load_tier1_cs_spec()
    w_names = identify_width_parameters(spec)
    assert w_names == ["w_in", "w_load"]

    p_plus, p_minus, names = build_width_perturbation_params(spec.initial_params, spec, pct=5.0)
    assert names == ["w_in", "w_load"]
    assert p_plus["w_in"] == pytest.approx(8.0e-6 * 1.05)
    assert p_minus["w_in"] == pytest.approx(8.0e-6 * 0.95)
    assert p_plus["w_load"] == pytest.approx(16.0e-6 * 1.05)
    assert p_minus["w_load"] == pytest.approx(16.0e-6 * 0.95)
    # Non-width params remain unchanged
    assert p_plus["l_in"] == spec.initial_params["l_in"]
    assert p_minus["v_bp"] == spec.initial_params["v_bp"]


def test_nominal_signoff_runs_exact_two_perturbations_and_renders_dashboard(tmp_path: Path) -> None:
    spec = _load_tier1_cs_spec()
    nom_dig = _make_digest(spec, svs=0.0, min_vds_mv=85.0)
    assert is_nominal_signoff_met(nom_dig, spec) is True

    calls: list[tuple[dict[str, float], str]] = []

    def _mock_eval(params: dict[str, float], label: str) -> AnalysisDigest:
        calls.append((dict(params), label))
        # Simulate +5% passing and -5% failing -> 50% retention rate
        if "+5" in label:
            return _make_digest(spec, svs=0.0, min_vds_mv=75.0)
        return _make_digest(spec, svs=0.12, min_vds_mv=42.0)

    res = run_nominal_signoff_sensitivity(_mock_eval, spec, spec.initial_params, nom_dig, pct=5.0)
    assert len(calls) == 2
    assert res.converged is True
    assert res.nominal_only is True
    assert res.plus_5pct_passed is True
    assert res.minus_5pct_passed is False
    assert res.retention_rate == pytest.approx(0.5)

    # Persist into ledger and verify signoff HTML includes the ±5% sensitivity table
    ledger = ProjectLedger(tmp_path / "signoff_proj")
    ledger.save_spec(spec)
    ledger.save_nominal_signoff(res)
    html_path = ledger.build_signoff_dashboard(title="CS Nominal Signoff")
    html_text = html_path.read_text(encoding="utf-8")
    assert "Nominal Signoff" in html_text
    assert "50%" in html_text


def test_nominal_signoff_skips_perturbations_when_not_converged() -> None:
    spec = _load_tier1_cs_spec()
    fail_dig = _make_digest(spec, svs=0.25, min_vds_mv=30.0)
    assert is_nominal_signoff_met(fail_dig, spec) is False

    called = False

    def _never_called(params: dict[str, float], label: str) -> AnalysisDigest:
        nonlocal called
        called = True
        return fail_dig

    res = run_nominal_signoff_sensitivity(_never_called, spec, spec.initial_params, fail_dig)
    assert called is False
    assert res.converged is False
    assert res.retention_rate == 0.0
