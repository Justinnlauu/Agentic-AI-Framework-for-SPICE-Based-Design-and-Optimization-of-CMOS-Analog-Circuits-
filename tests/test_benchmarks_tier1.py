"""Offline unit tests for standardized Tier 1 benchmark specs, baselines, and clean .scs decks."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest
import yaml
from pydantic import ValidationError

from analog_agent.circuits.current_mirror import default_current_mirror_spec
from analog_agent.schemas import DesignSpec


REPO_ROOT = Path(__file__).resolve().parents[1]
TIER1_DIR = REPO_ROOT / "benchmarks" / "tier1"
TIER1_CM_DIR = TIER1_DIR / "current_mirror"
NETLIST_CHECKER = REPO_ROOT / "skills" / "netlist" / "scripts" / "check_spectre_netlist.py"

TIER1_CASES = [
    (
        "current_mirror",
        4,
        0.25,
        1.6,
        {"ratio_error", "output_resistance", "output_swing", "power_ceiling", "min_sat_margin"},
    ),
    (
        "common_source",
        5,
        1250.0,
        4.32,
        {"dc_gain", "ugbw", "power_ceiling", "output_swing", "min_sat_margin"},
    ),
    (
        "diff_pair",
        7,
        520.0,
        10.6,
        {"dc_gain", "ugbw", "phase_margin", "power_ceiling", "output_swing", "min_sat_margin"},
    ),
]


@pytest.mark.parametrize(
    ("circuit_dir_name", "expected_dim", "expected_fom_ref", "expected_area_ref", "expected_categories"),
    TIER1_CASES,
)
def test_tier1_benchmark_specs_validate(
    circuit_dir_name: str,
    expected_dim: int,
    expected_fom_ref: float,
    expected_area_ref: float,
    expected_categories: set[str],
) -> None:
    spec_path = TIER1_DIR / circuit_dir_name / "spec.yaml"
    assert spec_path.is_file(), f"Missing benchmark spec: {spec_path}"

    raw = yaml.safe_load(spec_path.read_text(encoding="utf-8"))
    spec = DesignSpec.model_validate(raw)

    assert spec.tier == "tier1"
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


def test_tier1_current_mirror_spec_matches_default_builder() -> None:
    raw = yaml.safe_load((TIER1_CM_DIR / "spec.yaml").read_text(encoding="utf-8"))
    spec = DesignSpec.model_validate(raw)
    generated = default_current_mirror_spec("tier1_current_mirror", circuit_type="current_mirror_2t")
    assert spec.model_dump() == generated.model_dump()


def test_cascode_default_spec_baseline_and_dim_validation() -> None:
    cas = default_current_mirror_spec("tier1_cm_cascode", circuit_type="current_mirror_cascode")
    assert cas.tier == "tier1"
    assert cas.tunable_dim_d == 7
    assert cas.reference_baseline is not None
    assert cas.reference_baseline.area_ref_um2 == pytest.approx(2.56)

    with pytest.raises(ValidationError, match="tunable_dim_d"):
        DesignSpec(
            project_name="bad_dim",
            tunable_dim_d=5,
            parameters=cas.parameters,
        )


@pytest.mark.parametrize("circuit_dir_name", [case[0] for case in TIER1_CASES])
def test_tier1_benchmark_decks_exist_and_lint_clean(circuit_dir_name: str) -> None:
    bench_dir = TIER1_DIR / circuit_dir_name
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
