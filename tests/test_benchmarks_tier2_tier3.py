"""Offline unit tests for standardized Tier 2 and Tier 3 benchmark specs, baselines, and clean .scs decks."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from analog_agent.schemas import DesignSpec


REPO_ROOT = Path(__file__).resolve().parents[1]
BENCHMARKS_DIR = REPO_ROOT / "benchmarks"
NETLIST_CHECKER = REPO_ROOT / "skills" / "netlist" / "scripts" / "check_spectre_netlist.py"

TIER2_TIER3_CASES = [
    (
        "tier2",
        "miller_opamp",
        10,
        200.0,
        23.32,
        {"dc_gain", "ugbw", "phase_margin", "power_ceiling", "output_swing", "min_sat_margin"},
    ),
    (
        "tier2",
        "telescopic_ota",
        11,
        350.0,
        30.02,
        {"dc_gain", "ugbw", "phase_margin", "power_ceiling", "output_swing", "min_sat_margin"},
    ),
    (
        "tier2",
        "folded_cascode_ota",
        12,
        220.0,
        39.04,
        {"dc_gain", "ugbw", "phase_margin", "power_ceiling", "output_swing", "min_sat_margin"},
    ),
    (
        "tier3",
        "bandgap_ref",
        8,
        72.0,
        22.0,
        {"dc_gain", "power_ceiling", "min_sat_margin", "other"},
    ),
    (
        "tier3",
        "shunt_feedback_tia",
        9,
        1500.0,
        7.5,
        {"dc_gain", "ugbw", "power_ceiling", "min_sat_margin", "other"},
    ),
]


@pytest.mark.parametrize(
    ("tier", "circuit_name", "expected_dim", "expected_fom_ref", "expected_area_ref", "expected_categories"),
    TIER2_TIER3_CASES,
)
def test_tier2_tier3_benchmark_specs_validate(
    tier: str,
    circuit_name: str,
    expected_dim: int,
    expected_fom_ref: float,
    expected_area_ref: float,
    expected_categories: set[str],
) -> None:
    spec_path = BENCHMARKS_DIR / tier / circuit_name / "spec.yaml"
    assert spec_path.is_file(), f"Missing benchmark spec: {spec_path}"

    raw = yaml.safe_load(spec_path.read_text(encoding="utf-8"))
    spec = DesignSpec.model_validate(raw)

    assert spec.tier == tier
    assert spec.nominal_only is True
    assert spec.tunable_dim_d == len(spec.parameters) == expected_dim
    assert spec.fom_definition is not None
    assert spec.fom_definition.metric == spec.objective_metric
    assert spec.fom_definition.sense == spec.objective_sense

    assert spec.reference_baseline is not None
    assert spec.reference_baseline.fom_ref == pytest.approx(expected_fom_ref)
    assert spec.reference_baseline.area_ref_um2 == pytest.approx(expected_area_ref)
    assert set(spec.reference_baseline.params) == {p.name for p in spec.parameters}
    assert set(spec.initial_params) == {p.name for p in spec.parameters}

    categories = {c.category for c in spec.constraints}
    assert expected_categories.issubset(categories)


@pytest.mark.parametrize(("tier", "circuit_name"), [(c[0], c[1]) for c in TIER2_TIER3_CASES])
def test_tier2_tier3_benchmark_decks_exist_and_lint_clean(tier: str, circuit_name: str) -> None:
    bench_dir = BENCHMARKS_DIR / tier / circuit_name
    raw = yaml.safe_load((bench_dir / "spec.yaml").read_text(encoding="utf-8"))
    spec = DesignSpec.model_validate(raw)

    assert spec.dut_netlist is not None
    dut_path = bench_dir / spec.dut_netlist
    run_path = bench_dir / spec.run_netlist
    tb_paths = [bench_dir / p for p in spec.tb_netlists]

    assert dut_path.is_file()
    assert run_path.is_file()
    assert len(tb_paths) == 1 and tb_paths[0].is_file()

    for path, mode in [(dut_path, "dut"), (tb_paths[0], "tb")]:
        proc = subprocess.run(
            [sys.executable, str(NETLIST_CHECKER), str(path), "--mode", mode, "--format", "json"],
            capture_output=True,
            text=True,
            check=False,
        )
        assert proc.returncode in (0, 1), proc.stderr
        out_text = proc.stdout.strip()
        if out_text.startswith("[") or out_text.startswith("{"):
            parsed = json.loads(out_text)
            issues = parsed if isinstance(parsed, list) else parsed.get("issues", [])
        else:
            issues = []
        errors = [i for i in issues if isinstance(i, dict) and i.get("severity") == "error"]
        assert errors == [], f"Netlist lint errors in {path}: {errors}"


def test_total_benchmark_suite_spans_all_three_tiers() -> None:
    all_specs = sorted(BENCHMARKS_DIR.glob("tier*/*/spec.yaml"))
    assert 6 <= len(all_specs) <= 8
    tiers_present = {p.parents[1].name for p in all_specs}
    assert tiers_present == {"tier1", "tier2", "tier3"}
