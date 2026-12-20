"""Offline tests for TSMC65-style CDF discovery, back-annotation, and skill frontmatter validity."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import yaml

from virtuoso_bridge.models import ExecutionStatus, VirtuosoResult

from analog_agent.bridge.backannotate import sync_params_to_schematic, verify_cdf_plan
from analog_agent.circuits.current_mirror import default_current_mirror_spec
from analog_agent.bridge.pdk import (
    discover_pdk_device,
    format_eng,
    parse_eng,
    snap_params,
    validate_params_against_spec,
)
from analog_agent.schemas import PDKProfile


class _FakeSymbolOps:
    def read_ports(self, lib: str, cell: str, view: str = "symbol") -> dict[str, Any]:
        return {"termOrder": ["D", "G", "S", "B"], "terms": []}


class _FakeSchematicOps:
    def __init__(self) -> None:
        self.checked: list[tuple[str, str]] = []

    def check_and_save(self, lib: str, cell: str) -> Any:
        self.checked.append((lib, cell))
        return SimpleNamespace(
            ok=True,
            status="saved",
            check_error_count=0,
            check_warning_count=0,
        )

    def read(self, lib: str, cell: str, include_param_evidence: bool = False) -> dict[str, Any]:
        return {
            "instances": [
                {"name": "M_REF", "params": {"w": "2u", "l": "250n", "fingers": "2"}},
                {"name": "M_OUT", "params": {"w": "2u", "l": "250n", "fingers": "2"}},
            ]
        }


class _FakeVirtuosoClient:
    def __init__(self) -> None:
        self.symbol = _FakeSymbolOps()
        self.schematic = _FakeSchematicOps()
        self.skill_calls: list[str] = []
        self.opened_windows: list[tuple[str, str, str]] = []

    def open_window(self, lib: str, cell: str, view: str = "schematic") -> VirtuosoResult:
        self.opened_windows.append((lib, cell, view))
        return VirtuosoResult(status=ExecutionStatus.SUCCESS, output="t")

    def execute_skill(self, skill_code: str, timeout: float = 30.0) -> VirtuosoResult:
        self.skill_calls.append(skill_code)
        # CDF discovery query (TSMC-style: nf is read-only "nil", fingers is editable)
        if "cdfGetBaseCellCDF" in skill_code:
            return VirtuosoResult(
                status=ExecutionStatus.SUCCESS,
                output=(
                    '(("model" "Model name" "nil" "nch") '
                    '("w" "Finger Width" t "1u") '
                    '("l" "Length" t "60n") '
                    '("nf" "Number of Fingers" "nil" "1") '
                    '("fingers" "Fingers" t "1") '
                    '("m" "Multiplier" t "1"))'
                ),
            )
        if "geGetEditCellView()" in skill_code:
            return VirtuosoResult(status=ExecutionStatus.SUCCESS, output='"workLib|cm_test"')
        if "inst~>libName" in skill_code:
            return VirtuosoResult(status=ExecutionStatus.SUCCESS, output='"tsmcN65|nch"')
        if "cdfGetInstCDF(inst)" in skill_code and "p~>editable" in skill_code:
            return VirtuosoResult(
                status=ExecutionStatus.SUCCESS,
                output=(
                    '(("w" "Finger Width" t) '
                    '("l" "Length" t) '
                    '("nf" "Number of Fingers" "nil") '
                    '("fingers" "Fingers" t) '
                    '("m" "Multiplier" t))'
                ),
            )
        return VirtuosoResult(status=ExecutionStatus.SUCCESS, output="t")


def test_discover_pdk_device_maps_readonly_nf_to_fingers() -> None:
    client = _FakeVirtuosoClient()
    dev = discover_pdk_device(client, "tsmcN65", "nch")
    assert dev.terminals == ["D", "G", "S", "B"]
    assert dev.model_name == "nch"
    assert "nf" in dev.readonly_cdf
    assert dev.shorthand_map["nf"] == "fingers"
    assert dev.shorthand_map["w"] == "w"
    assert dev.shorthand_map["l"] == "l"
    assert dev.width_is_per_finger is True


def test_backannotate_runs_cdf_callbacks_and_verifies_check_save() -> None:
    client = _FakeVirtuosoClient()
    dev = discover_pdk_device(client, "tsmcN65", "nch")
    pdk = PDKProfile(pdk_name="tsmc65", lib="tsmcN65", nmos=dev)
    spec = default_current_mirror_spec("cm_ba")

    out = sync_params_to_schematic(
        client,
        "workLib",
        "cm_test",
        spec,
        pdk,
        {"w_unit": 2.0e-6, "l_mir": 250e-9, "nf_ref": 2, "nf_out": 4},
        use_dialog_guard=False,
    )
    assert out["check_ok"] is True
    assert out["applied_cdf"]["M_REF"]["fingers"] == "2"
    assert out["applied_cdf"]["M_OUT"]["fingers"] == "4"
    assert ("workLib", "cm_test") in client.schematic.checked
    assert any("cdfUpdateInstParam" in sk for sk in client.skill_calls)


def test_eng_parsing_and_grid_snapping() -> None:
    assert abs(parse_eng("250n") - 250e-9) < 1e-18
    assert abs(parse_eng("1.5u") - 1.5e-6) < 1e-18
    assert format_eng(250e-9) == "250n"
    spec = default_current_mirror_spec("cm_grid", grid_m=5e-9, min_l_m=60e-9)
    snapped = snap_params({"w_unit": "1.233u", "l_mir": "52n", "nf_ref": "2.6"}, spec.parameters)
    assert abs(snapped["w_unit"] - 1.235e-6) < 1e-12
    assert abs(snapped["l_mir"] - 60e-9) < 1e-12
    assert snapped["nf_ref"] == 3.0

    # Validation helper catches missing, out-of-bounds, and off-grid parameters
    warns = validate_params_against_spec(
        {"w_unit": "1.233u", "l_mir": "50n", "nf_ref": 2}, spec.parameters
    )
    assert any("off-grid" in w for w in warns)
    assert any("out of bounds" in w for w in warns)
    assert any("Missing parameter 'nf_out'" in w for w in warns)


def test_verify_cdf_plan_offline_dry_run() -> None:
    client = _FakeVirtuosoClient()
    dev = discover_pdk_device(client, "tsmcN65", "nch")
    pdk = PDKProfile(pdk_name="tsmc65", lib="tsmcN65", nmos=dev)
    spec = default_current_mirror_spec("cm_plan")
    plan = verify_cdf_plan(spec, pdk, spec.initial_params)
    assert plan["ok"] is True
    assert set(plan["updates_by_inst"]) == {"M_REF", "M_OUT"}


def test_all_new_skills_have_valid_yaml_frontmatter() -> None:
    import re

    repo_root = Path(__file__).resolve().parents[1]
    expected_skills = [
        "analog-design-orchestrator",
        "analog-pdk-grounding",
        "analog-circuit-verify",
        "analog-measure-analyze",
        "analog-sizing-iterate",
        "analog-schematic-topology",
    ]
    md_link_re = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
    for name in expected_skills:
        skill_md = repo_root / "skills" / name / "SKILL.md"
        assert skill_md.is_file(), f"Missing skill: {skill_md}"
        text = skill_md.read_text(encoding="utf-8")
        assert text.startswith("---\n"), f"Missing frontmatter start in {skill_md}"
        parts = text.split("---", 2)
        assert len(parts) >= 3
        meta = yaml.safe_load(parts[1])
        assert meta["name"] == name
        assert isinstance(meta["description"], str) and len(meta["description"]) > 20

        # Verify every local relative markdown reference inside SKILL.md exists on disk
        for raw_target in md_link_re.findall(parts[2]):
            target = raw_target.split("#", 1)[0].strip()
            if not target or "://" in target or target.startswith("mailto:"):
                continue
            resolved = (skill_md.parent / target).resolve()
            assert resolved.exists(), f"Broken markdown link {raw_target!r} in {skill_md}"
