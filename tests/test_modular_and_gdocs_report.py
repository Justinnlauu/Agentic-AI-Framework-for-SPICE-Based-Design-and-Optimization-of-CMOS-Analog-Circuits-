"""Offline tests for Hierarchical Modular Circuit Builder (`analog-hierarchical-modular`)
and Two-Tab Google Docs Circuit Reporter (`analog-gdocs-report`).
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import yaml

from virtuoso_bridge.models import ExecutionStatus, VirtuosoResult

from analog_agent.analysis.circuit_report import (
    generate_circuit_report_bundle,
    markdown_to_gdocs_batch_ops,
)
from analog_agent.analysis.skill_eval import audit_skill_contract, get_registered_cli_subcommands
from analog_agent.bridge.modular_builder import (
    build_hierarchical_in_virtuoso,
    build_modular_plan_for_circuit,
    emit_modular_spectre,
    emit_symbol_from_schematic_skill,
    render_hierarchy_diagram,
    should_modularize,
)
from analog_agent.circuits.physics_models import load_benchmark_spec, make_physics_evaluator
from analog_agent.optimizer.baselines import run_strategy
from analog_agent.optimizer.ledger import ProjectLedger
from analog_agent.schemas import PDKDeviceProfile, PDKProfile


def test_should_modularize_separates_primitives_from_complex_circuits() -> None:
    cm_spec, _ = load_benchmark_spec("tier1", "current_mirror")
    miller_spec, _ = load_benchmark_spec("tier2", "miller_opamp")
    fc_spec, _ = load_benchmark_spec("tier2", "folded_cascode_ota")
    bg_spec, _ = load_benchmark_spec("tier3", "bandgap_ref")
    tia_spec, _ = load_benchmark_spec("tier3", "shunt_feedback_tia")

    assert should_modularize(cm_spec)[0] is False
    for complex_spec in (miller_spec, fc_spec, bg_spec, tia_spec):
        rec, reason = should_modularize(complex_spec)
        assert rec is True, f"Expected modularization for {complex_spec.project_name}: {reason}"


def test_modular_miller_spectre_emission_passes_gate_2a_lint(tmp_path: Path) -> None:
    """Modular Spectre subcircuits (3 blocks + top DUT) must pass Gate 2A DUT lint with 0 errors."""
    repo_root = Path(__file__).resolve().parents[1]
    checker = repo_root / "skills" / "netlist" / "scripts" / "check_spectre_netlist.py"
    spec, _ = load_benchmark_spec("tier2", "miller_opamp")
    plan = build_modular_plan_for_circuit(spec, cell_prefix="test_mod_miller")
    assert len(plan.blocks) == 3

    sp_out = emit_modular_spectre(plan, tmp_path / "dut")
    assert sp_out["n_blocks"] == 3
    all_files = [Path(sp_out["top_dut"]), *[Path(p) for p in sp_out["block_files"]]]
    for scs in all_files:
        assert scs.is_file()
        proc = subprocess.run(
            [sys.executable, str(checker), str(scs), "--mode", "dut", "--format", "json"],
            capture_output=True,
            text=True,
            check=False,
        )
        parsed = json.loads(proc.stdout) if proc.stdout.strip().startswith(("[", "{")) else []
        issues = parsed if isinstance(parsed, list) else parsed.get("issues", [])
        errs = [i for i in issues if isinstance(i, dict) and i.get("severity") == "error"]
        assert errs == [], f"Lint errors in modular DUT {scs}: {errs}"

    diag_png = render_hierarchy_diagram(plan, tmp_path / "topo.png")
    assert diag_png.is_file() and diag_png.stat().st_size > 5000


def test_build_hierarchical_in_virtuoso_emits_leaf_schematics_symbols_and_top() -> None:
    """Offline mock Virtuoso verification of leaf schematic + symbol + top-level assembly."""
    spec, _ = load_benchmark_spec("tier2", "miller_opamp")
    plan = build_modular_plan_for_circuit(spec, cell_prefix="mock_mod_miller")
    dev_n = PDKDeviceProfile(lib="pdk65", cell="nch", shorthand_map={"w": "w", "l": "l", "nf": "fingers", "m": "m"}, width_is_per_finger=True)
    dev_p = PDKDeviceProfile(lib="pdk65", cell="pch", shorthand_map={"w": "w", "l": "l", "nf": "fingers", "m": "m"}, width_is_per_finger=True)
    pdk = PDKProfile(pdk_name="pdk65", lib="pdk65", nmos=dev_n, pmos=dev_p)

    loaded_scripts: list[str] = []
    checked_cells: list[str] = []

    class _FakeClient:
        schematic = SimpleNamespace(
            check_and_save=lambda lib, cell: (
                checked_cells.append(cell)
                or SimpleNamespace(ok=True, status="saved", check_error_count=0, check_warning_count=0)
            )
        )

        def execute_skill(self, code: str) -> VirtuosoResult:
            return VirtuosoResult(status=ExecutionStatus.SUCCESS, output="nil")

        def load_il(self, path: str) -> VirtuosoResult:
            loaded_scripts.append(Path(path).read_text(encoding="utf-8"))
            return VirtuosoResult(status=ExecutionStatus.SUCCESS, output="t")

    res = build_hierarchical_in_virtuoso(_FakeClient(), "workLib", plan, pdk, replace=True)
    assert res["all_ok"] is True
    assert res["top_errors"] == 0
    assert len(res["leaves"]) == 3
    # 3 leaf schematics + 3 leaf symbols + 1 top-level hierarchical schematic = 7 SKILL loads
    assert len(loaded_scripts) == 7
    assert set(checked_cells) == {
        "mock_mod_miller_diff_in",
        "mock_mod_miller_comp",
        "mock_mod_miller_cs_out",
        "mock_mod_miller_top",
    }
    sym_sk = emit_symbol_from_schematic_skill("workLib", plan.blocks[0].cell_name, plan.blocks[0])
    assert "dbCreateTerm" in sym_sk and "VINP" in sym_sk and "VOUT1" in sym_sk


def test_circuit_report_bundle_generates_two_tabs_batch_json_and_figures(tmp_path: Path) -> None:
    """generate_circuit_report_bundle must produce Tab 1 & Tab 2 Markdown, batch JSON, and PNG figures."""
    spec, bdir = load_benchmark_spec("tier2", "miller_opamp")
    proj = tmp_path / "miller_run"
    ledger = ProjectLedger(proj)
    run_strategy(
        "physics_guided",
        spec,
        ledger,
        make_physics_evaluator(spec, bdir),
        max_evals=8,
        seed=42,
        stop_on_nominal_signoff=True,
        run_post_signoff_sensitivity=False,
    )
    manifest = generate_circuit_report_bundle(
        proj,
        pdk_label="65 nm CMOS",
        corner_rows=[{"circuit": "miller_opamp", "corner": "tt_aps", "svs": 0.0, "min_vds_mv": 85.0, "pass": True}],
    )
    t1_md = Path(manifest["tab1_md"]).read_text(encoding="utf-8")
    t2_md = Path(manifest["tab2_md"]).read_text(encoding="utf-8")
    t1_batch = json.loads(Path(manifest["tab1_batch"]).read_text(encoding="utf-8"))
    t1_text_batch = json.loads(Path(manifest["tab1_text_batch"]).read_text(encoding="utf-8"))
    t2_batch = json.loads(Path(manifest["tab2_batch"]).read_text(encoding="utf-8"))

    assert "Circuit Summary & Verification Report" in t1_md
    assert "Modular Architecture" in t1_md
    assert "tt_aps" in t1_md
    assert "Iteration Log & Engineering Rationale" in t2_md
    assert "Accepted Milestone Walkthrough" in t2_md
    assert any(op["op"] == "insert-table" for op in t1_batch)
    assert any(op["op"] == "insert-image-from-file" for op in t1_batch)
    assert all(op["op"] != "insert-image-from-file" for op in t1_text_batch)
    assert any(op["op"] == "insert-table" for op in t2_batch)
    assert len(manifest["figures"]) >= 2
    for fig in manifest["figures"]:
        assert Path(fig["path"]).is_file() and Path(fig["path"]).stat().st_size > 5000


def test_new_skills_pass_contract_audit_100() -> None:
    """Both analog-gdocs-report and analog-hierarchical-modular must pass contract audit cleanly."""
    repo_root = Path(__file__).resolve().parents[1]
    cli_cmds = get_registered_cli_subcommands()
    assert "circuit-report" in cli_cmds
    assert "build-modular" in cli_cmds

    for sname in ("analog-gdocs-report", "analog-hierarchical-modular", "analog-design-orchestrator"):
        audit = audit_skill_contract(repo_root / "skills" / sname, valid_cli_cmds=cli_cmds)
        assert audit["frontmatter_ok"] is True, audit
        assert audit["broken_links"] == [], audit
        assert audit["invalid_cli_cmds"] == [], audit
        assert audit["contract_score"] >= 95.0, audit
