"""CLI entrypoint (`analog-agent`) for coding-agent-driven CMOS analog design and optimization."""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

from analog_agent.analysis.circuit_report import (
    generate_circuit_report_bundle,
    publish_bundle_to_gdocs,
)
from analog_agent.analysis.gm_id import synthesize_gm_id_initial_params
from analog_agent.analysis.report import generate_full_report, load_campaign_trials
from analog_agent.analysis.skill_eval import evaluate_all_skills, render_skill_evaluation_markdown
from analog_agent.bridge.backannotate import sync_params_to_schematic
from analog_agent.bridge.modular_builder import (
    build_hierarchical_in_virtuoso,
    build_modular_plan_for_circuit,
    emit_modular_spectre,
    render_hierarchy_diagram,
    should_modularize,
)
from analog_agent.circuits.current_mirror import (
    build_current_mirror_schematic,
    default_current_mirror_spec,
    extract_model_includes_from_raw_netlist,
    generate_current_mirror_decks,
)
from analog_agent.circuits.physics_models import list_all_benchmark_dirs, make_physics_evaluator
from analog_agent.optimizer.baselines import STRATEGY_NAMES, run_strategy
from analog_agent.optimizer.campaign import run_multi_trial_campaign
from analog_agent.optimizer.ledger import ProjectLedger, estimate_llm_cost_usd
from analog_agent.optimizer.signoff import run_nominal_signoff_sensitivity
from analog_agent.bridge.pdk import (
    discover_pdk_device,
    format_eng,
    load_pdk_profile,
    parse_eng,
    save_pdk_profile,
    snap_params,
)
from analog_agent.bridge.runner import (
    evaluate_point,
    run_numerical_refine,
    run_sensitivity_probe,
)
from analog_agent.schemas import (
    DesignSpec,
    IterationRecord,
    MetricExtractorSpec,
    ParameterSpec,
    PDKDeviceProfile,
    PDKProfile,
    SpecConstraint,
)


def _print_json(data: Any) -> None:
    print(json.dumps(data, indent=2, default=str))


def _parse_params_arg(raw: str | None) -> dict[str, Any]:
    """Parse either a JSON object or comma-separated `k=v` pairs (PowerShell-safe)."""
    if not raw or not raw.strip():
        return {}
    text = raw.strip()
    if text.startswith("{"):
        try:
            loaded = json.loads(text)
            if isinstance(loaded, dict):
                return loaded
        except json.JSONDecodeError:
            pass
    out: dict[str, Any] = {}
    for item in text.strip("{}").split(","):
        item = item.strip()
        if not item:
            continue
        sep = "=" if "=" in item else ":"
        if sep not in item:
            raise ValueError(f"Invalid parameter entry {item!r}; expected key=value or JSON")
        k, v = item.split(sep, 1)
        out[k.strip().strip('"').strip("'")] = v.strip().strip('"').strip("'")
    return out


def _load_or_placeholder_pdk(ledger: ProjectLedger, pdk_name: str = "tsmc65") -> PDKProfile:
    if ledger.pdk_path.is_file():
        return load_pdk_profile(ledger.pdk_path)
    nmos = PDKDeviceProfile(
        lib=pdk_name,
        cell="nch",
        shorthand_map={"w": "w", "l": "l", "nf": "fingers", "m": "m"},
        model_name="nch",
    )
    pmos = PDKDeviceProfile(
        lib=pdk_name,
        cell="pch",
        shorthand_map={"w": "w", "l": "l", "nf": "fingers", "m": "m"},
        model_name="pch",
    )
    return PDKProfile(
        pdk_name=pdk_name,
        lib=pdk_name,
        nmos=nmos,
        pmos=pmos,
        devices={"nch": nmos, "pch": pmos},
        source="manual",
        notes=["Placeholder profile created prior to `analog-agent discover-pdk`."],
    )


def _generate_custom_starter_project(
    project_dir: Path,
    circuit_type: str,
    vdd_v: float,
    pdk: PDKProfile,
) -> tuple[DesignSpec, dict[str, Path]]:
    """Scaffold a generic starter spec and lint-clean DUT/TB/run decks for arbitrary circuits."""
    slug = re.sub(r"[^A-Za-z0-9_]+", "_", circuit_type).strip("_") or "custom_block"
    dut_rel = f"netlist/dut/{slug}.scs"
    tb_rel = f"netlist/tb/tb_{slug}.scs"
    run_rel = "netlist/runs/run_base.scs"

    spec = DesignSpec(
        project_name=project_dir.name,
        circuit_type=circuit_type,
        vdd_v=vdd_v,
        dut_netlist=dut_rel,
        tb_netlists=[tb_rel],
        run_netlist=run_rel,
        testbench_vars={"vdd_val": vdd_v, "c_load": 100e-15},
        parameters=[
            ParameterSpec(
                name="w_in",
                min_val=200e-9,
                max_val=80e-6,
                grid=5e-9,
                kind="float",
                unit="m",
                cdf_targets=["MN_IN:w"],
            ),
            ParameterSpec(
                name="l_in",
                min_val=60e-9,
                max_val=2e-6,
                grid=5e-9,
                kind="float",
                unit="m",
                cdf_targets=["MN_IN:l"],
            ),
            ParameterSpec(
                name="r_load",
                min_val=200.0,
                max_val=50e3,
                grid=10.0,
                kind="float",
                unit="Ohm",
                cdf_targets=["R_LOAD:r"],
            ),
        ],
        metric_extractors=[
            MetricExtractorSpec(name="gain_db", kind="ac_gain_db", signal="vout"),
            MetricExtractorSpec(name="bw_3db_hz", kind="ac_bw_3db_hz", signal="vout"),
            MetricExtractorSpec(name="ugbw_hz", kind="ac_ugbw_hz", signal="vout"),
            MetricExtractorSpec(name="phase_margin_deg", kind="ac_phase_margin_deg", signal="vout"),
            MetricExtractorSpec(name="p_dc_w", kind="dc_power_w", signal="V_VDD:p"),
        ],
        constraints=[
            SpecConstraint(metric="gain_db", op=">=", target=15.0, weight=2.0, hard=True, unit="dB"),
            SpecConstraint(metric="bw_3db_hz", op=">=", target=100e6, weight=1.5, hard=True, unit="Hz"),
            SpecConstraint(metric="min_sat_margin_v", op=">=", target=0.05, weight=3.0, hard=True, unit="V"),
        ],
        objective_metric="p_dc_w",
        objective_sense="min",
        initial_params={"w_in": 4e-6, "l_in": 180e-9, "r_load": 2e3},
    )

    dut_path = project_dir / dut_rel
    tb_path = project_dir / tb_rel
    run_path = project_dir / run_rel
    dut_path.parent.mkdir(parents=True, exist_ok=True)
    tb_path.parent.mkdir(parents=True, exist_ok=True)
    run_path.parent.mkdir(parents=True, exist_ok=True)

    n_model = (pdk.nmos.model_name if pdk.nmos and pdk.nmos.model_name else "nch")
    dut_path.write_text(
        "\n".join([
            f"// Curated DUT subcircuit: {slug} (customize topology in place)",
            "// MOS terminal order: D G S B (drain gate source bulk/body)",
            f"subckt {slug} (vin vout vdd vss)",
            "parameters w_in=4u l_in=180n r_load=2k",
            f"    MN_IN (vout vin vss vss) {n_model} w=w_in l=l_in nf=1 m=1",
            "    R_LOAD (vdd vout) resistor r=r_load",
            f"ends {slug}",
            "",
        ]),
        encoding="utf-8",
    )
    tb_path.write_text(
        "\n".join([
            f"// Testbench for {slug} (DC OP + AC Bode)",
            "V_VDD (vdd 0) vsource dc=vdd_val type=dc",
            "V_VSS (vss 0) vsource dc=0 type=dc",
            "V_IN (vin 0) vsource dc=0.6 mag=1 type=dc",
            "C_LOAD (vout 0) capacitor c=c_load",
            f"I_DUT (vin vout vdd vss) {slug} w_in=w_in l_in=l_in r_load=r_load",
            "",
            'dcOp dc write="spectre.dc" maxiters=150 maxsteps=10000 annotate=status',
            "dcOpInfo info what=oppoint where=rawfile",
            "ac ac start=1k stop=100G dec=20 annotate=status",
            "save vin vout V_VDD:p I_DUT.MN_IN:oppoint",
            "saveOptions options save=selected",
            "",
        ]),
        encoding="utf-8",
    )

    includes = (
        "\n".join(pdk.model_includes)
        if pdk.model_includes
        else f"model {n_model} bsim4 type=n"
    )
    run_path.write_text(
        "\n".join([
            "simulator lang=spectre",
            "global 0",
            "",
            f"parameters vdd_val={vdd_v:g} c_load=100f w_in=4u l_in=180n r_load=2k",
            "",
            includes,
            "",
            f'include "../dut/{slug}.scs"',
            f'include "../tb/tb_{slug}.scs"',
            "",
        ]),
        encoding="utf-8",
    )
    return spec, {"dut": dut_path, "tb": tb_path, "run": run_path}


def _cmd_init_project(args: argparse.Namespace) -> int:
    ledger = ProjectLedger(args.project_dir)
    ledger.ensure_dirs()
    pdk = _load_or_placeholder_pdk(ledger, pdk_name=args.pdk)
    if not ledger.pdk_path.is_file():
        save_pdk_profile(pdk, ledger.pdk_path)

    if args.circuit in ("current_mirror_2t", "current_mirror_cascode"):
        spec = default_current_mirror_spec(
            project_name=Path(args.project_dir).name,
            circuit_type=args.circuit,
            polarity=args.polarity,
            vdd_v=parse_eng(args.vdd),
            i_ref_a=parse_eng(args.i_ref),
            target_ratio=float(args.ratio),
            v_out_nom_v=parse_eng(args.v_out) if args.v_out else None,
        )
        ledger.save_spec(spec)
        decks = generate_current_mirror_decks(ledger.root, spec, pdk)
    else:
        spec, decks = _generate_custom_starter_project(
            ledger.root, args.circuit, parse_eng(args.vdd), pdk
        )
        ledger.save_spec(spec)

    _print_json(
        {
            "ok": True,
            "project_dir": str(ledger.root),
            "circuit_type": spec.circuit_type,
            "spec_path": str(ledger.spec_path),
            "pdk_path": str(ledger.pdk_path),
            "decks": {k: str(v) for k, v in decks.items()},
        }
    )
    return 0


def _cmd_discover_pdk(args: argparse.Namespace) -> int:
    from virtuoso_bridge import VirtuosoClient

    ledger = ProjectLedger(args.project_dir)
    ledger.ensure_dirs()
    client = VirtuosoClient.from_env(profile=args.profile)

    devices: dict[str, PDKDeviceProfile] = {}
    nmos = discover_pdk_device(client, args.lib, args.nmos) if args.nmos else None
    pmos = discover_pdk_device(client, args.lib, args.pmos) if args.pmos else None
    if nmos is not None:
        devices[args.nmos] = nmos
    if pmos is not None:
        devices[args.pmos] = pmos

    for item in args.device or []:
        if "=" in item:
            alias, cell_name = item.split("=", 1)
        else:
            alias, cell_name = item, item
        alias, cell_name = alias.strip(), cell_name.strip()
        dev = discover_pdk_device(client, args.lib, cell_name)
        devices[alias] = dev
        if nmos is None and cell_name.lower().startswith(("n", "mn")):
            nmos = dev
        elif pmos is None and cell_name.lower().startswith(("p", "mp")):
            pmos = dev

    includes = list(args.model_include or [])
    profile = PDKProfile(
        pdk_name=args.pdk_name or args.lib,
        lib=args.lib,
        nmos=nmos,
        pmos=pmos,
        devices=devices,
        model_includes=includes,
        default_corner=args.corner,
        source="live_virtuoso",
    )
    out = save_pdk_profile(profile, ledger.pdk_path)
    if ledger.spec_path.is_file():
        spec = ledger.load_spec()
        if spec.circuit_type in ("current_mirror_2t", "current_mirror_cascode"):
            generate_current_mirror_decks(ledger.root, spec, profile)
    _print_json({"ok": True, "pdk_path": str(out), "profile": profile.model_dump(mode="json")})
    return 0


def _cmd_build_schematic(args: argparse.Namespace) -> int:
    from virtuoso_bridge import VirtuosoClient

    ledger = ProjectLedger(args.project_dir)
    spec = ledger.load_spec()
    if spec.circuit_type not in ("current_mirror_2t", "current_mirror_cascode"):
        raise RuntimeError(
            f"Built-in `build-schematic` supports current_mirror_*; for {spec.circuit_type!r}, "
            "use `TopologySchematicBuilder` (`skills/analog-schematic-topology/SKILL.md`)."
        )
    pdk = load_pdk_profile(ledger.pdk_path)
    params = _parse_params_arg(args.params) if args.params else spec.initial_params
    client = VirtuosoClient.from_env(profile=args.profile)
    if args.guard:
        client.dialogs.enable_guard(protect_inflight=True)
    res = build_current_mirror_schematic(
        client, args.lib, args.cell, spec, pdk, params, replace=args.replace
    )
    _print_json(res)
    return 0 if res.get("check_ok") else 1


def _cmd_export_and_split(args: argparse.Namespace) -> int:
    from virtuoso_bridge import VirtuosoClient

    ledger = ProjectLedger(args.project_dir)
    spec = ledger.load_spec()
    pdk = load_pdk_profile(ledger.pdk_path)
    client = VirtuosoClient.from_env(profile=args.profile)
    exported = client.schematic.export_netlist(args.lib, args.cell, output_dir=ledger.raw_dir)
    raw_input = Path(exported.output) if getattr(exported, "output", None) else (ledger.raw_dir / "input.scs")
    if raw_input.is_dir():
        raw_input = raw_input / "input.scs"

    if spec.circuit_type in ("current_mirror_2t", "current_mirror_cascode"):
        decks = generate_current_mirror_decks(
            ledger.root, spec, pdk, raw_netlist_path=raw_input if raw_input.is_file() else None
        )
        _print_json(
            {
                "ok": True,
                "raw_input": str(raw_input),
                "decks": {k: str(v) for k, v in decks.items()},
            }
        )
        return 0

    # Generic export: harvest model includes into pdk_profile.json and report raw path for semantic split
    includes: list[str] = []
    if raw_input.is_file():
        includes, _ = extract_model_includes_from_raw_netlist(raw_input)
        if includes:
            pdk.model_includes = includes
            save_pdk_profile(pdk, ledger.pdk_path)
    _print_json(
        {
            "ok": raw_input.is_file(),
            "raw_input": str(raw_input),
            "extracted_model_includes": includes,
            "note": "Split raw_input into netlist/dut/, netlist/tb/, and netlist/runs/ per skills/netlist/SKILL.md.",
        }
    )
    return 0 if raw_input.is_file() else 1


def _resolve_verify_decks(ledger: ProjectLedger, spec: DesignSpec) -> tuple[list[Path], list[Path], Path]:
    if spec.circuit_type in ("current_mirror_2t", "current_mirror_cascode") and not spec.dut_netlist:
        duts = [ledger.root / "netlist" / "dut" / "current_mirror.scs"]
        tbs = [ledger.root / "netlist" / "tb" / "tb_current_mirror.scs"]
    else:
        duts = (
            [ledger.root / spec.dut_netlist]
            if spec.dut_netlist
            else sorted((ledger.root / "netlist" / "dut").glob("*.scs"))
        )
        tbs = (
            [ledger.root / t for t in spec.tb_netlists]
            if spec.tb_netlists
            else sorted((ledger.root / "netlist" / "tb").glob("*.scs"))
        )
    run_path = ledger.root / spec.run_netlist
    return duts, tbs, run_path


def _cmd_verify(args: argparse.Namespace) -> int:
    ledger = ProjectLedger(args.project_dir)
    spec = ledger.load_spec()
    repo_root = Path(__file__).resolve().parents[1]
    checker = repo_root / "skills" / "netlist" / "scripts" / "check_spectre_netlist.py"

    duts, tbs, run_path = _resolve_verify_decks(ledger, spec)

    report: dict[str, Any] = {"gate_2a_netlist_lint": {}, "gate_2b_dcop_smoke": None}
    lint_ok = bool(duts and tbs)

    lint_targets: list[tuple[str, Path, str]] = []
    for idx, p in enumerate(duts):
        label = "dut" if len(duts) == 1 else f"dut_{idx + 1}_{p.stem}"
        lint_targets.append((label, p, "dut"))
    for idx, p in enumerate(tbs):
        label = "tb" if len(tbs) == 1 else f"tb_{idx + 1}_{p.stem}"
        lint_targets.append((label, p, "tb"))

    for label, path, mode in lint_targets:
        proc = subprocess.run(
            [sys.executable, str(checker), str(path), "--mode", mode, "--format", "json"],
            capture_output=True,
            text=True,
            check=False,
        )
        out_text = proc.stdout.strip()
        if out_text.startswith("[") or out_text.startswith("{"):
            parsed = json.loads(out_text)
            issues = parsed if isinstance(parsed, list) else parsed.get("issues", [])
            payload: Any = {"issues": issues}
        else:
            issues = []
            payload = {"raw": proc.stdout, "stderr": proc.stderr}
        errors = [i for i in issues if isinstance(i, dict) and i.get("severity") == "error"]
        if errors or proc.returncode not in (0, 1):
            lint_ok = False
        report["gate_2a_netlist_lint"][label] = payload

    smoke_ok = True
    if not args.skip_sim:
        from virtuoso_bridge.spectre.runner import SpectreSimulator

        sim = SpectreSimulator.from_env(
            work_dir=ledger.root / "runs" / "smoke",
            timeout=args.timeout,
            profile=args.profile,
        )
        sim_res, digest, sha, deck = evaluate_point(
            sim,
            run_path,
            spec,
            spec.initial_params,
            ledger.root / "runs" / "smoke",
            sim_mode=args.mode,
            project_dir=ledger.root,
        )
        smoke_ok = bool(sim_res.ok)
        report["gate_2b_dcop_smoke"] = {
            "sim_ok": bool(sim_res.ok),
            "errors": sim_res.errors,
            "netlist_sha256": sha,
            "deck": str(deck),
            "digest": digest.model_dump(mode="json"),
        }

    report["ok"] = lint_ok and smoke_ok
    _print_json(report)
    return 0 if report["ok"] else 1


def _cmd_eval(args: argparse.Namespace) -> int:
    from virtuoso_bridge.spectre.runner import SpectreSimulator

    ledger = ProjectLedger(args.project_dir)
    spec = ledger.load_spec()
    run_template = ledger.root / spec.run_netlist

    prior_records = ledger.load_records()
    parent = prior_records[-1] if prior_records else None
    base_params = dict(parent.params) if parent else dict(spec.initial_params)

    override_raw = _parse_params_arg(args.params)
    merged = dict(base_params)
    merged.update({k: parse_eng(v) for k, v in override_raw.items()})
    snapped = snap_params(merged, spec.parameters)

    iter_id = ledger.next_iter_id()
    iter_dir = ledger.iter_dir(iter_id)
    sim = SpectreSimulator.from_env(work_dir=iter_dir / "raw", timeout=args.timeout, profile=args.profile)

    sim_res, digest, sha, deck_path = evaluate_point(
        sim, run_template, spec, snapped, iter_dir, sim_mode=args.mode, project_dir=ledger.root
    )

    prompt_tok = int(getattr(args, "prompt_tokens", 0) or 0)
    comp_tok = int(getattr(args, "completion_tokens", 0) or 0)
    cached_tok = int(getattr(args, "cached_tokens", 0) or 0)
    est_cost = getattr(args, "est_cost_usd", None)
    if est_cost is None:
        est_cost = estimate_llm_cost_usd(prompt_tok, comp_tok, cached_tok)

    rec = IterationRecord(
        iter_id=iter_id,
        parent_iter_id=parent.iter_id if parent else None,
        phase=args.phase,
        params=snapped,
        tunable_dim_D=spec.tunable_dim_d,
        param_diff=ledger.compute_param_diff(parent.params if parent else None, snapped),
        rationale=args.rationale,
        expected_effects=args.expected,
        targeted_metric=getattr(args, "targeted_metric", "") or "",
        netlist_sha256=sha,
        sim_mode=args.mode,
        sim_ok=bool(sim_res.ok),
        sim_errors=list(sim_res.errors or []),
        digest=digest,
        t_llm_s=float(getattr(args, "t_llm_s", 0.0) or 0.0),
        t_spectre_s=float(digest.t_spectre_s or 0.0),
        t_bridge_s=float(digest.t_bridge_s or 0.0),
        prompt_tokens=prompt_tok,
        completion_tokens=comp_tok,
        cached_tokens=cached_tok,
        est_cost_usd=float(est_cost),
        artifacts={
            "run_deck": str(deck_path),
            "raw_dir": str((sim_res.metadata or {}).get("output_dir", "")),
        },
    )
    saved = ledger.append_record(rec)
    _print_json(saved.model_dump(mode="json"))
    return 0 if saved.sim_ok else 1


def _cmd_sensitivity(args: argparse.Namespace) -> int:
    from virtuoso_bridge.spectre.runner import SpectreSimulator

    ledger = ProjectLedger(args.project_dir)
    spec = ledger.load_spec()
    run_template = ledger.root / spec.run_netlist
    best = ledger.get_best_record()
    base_params = dict(best.params) if best else dict(spec.initial_params)

    probe_dir = ledger.runs_dir / f"sensitivity_{ledger.next_iter_id():03d}"
    sim = SpectreSimulator.from_env(work_dir=probe_dir / "raw", timeout=args.timeout, profile=args.profile)
    out = run_sensitivity_probe(
        sim,
        run_template,
        spec,
        base_params,
        probe_dir,
        delta_frac=args.delta,
        max_workers=args.max_workers,
        sim_mode=args.mode,
        project_dir=ledger.root,
    )
    _print_json(out)
    return 0


def _cmd_optimize(args: argparse.Namespace) -> int:
    from virtuoso_bridge.spectre.runner import SpectreSimulator

    ledger = ProjectLedger(args.project_dir)
    spec = ledger.load_spec()
    run_template = ledger.root / spec.run_netlist
    best = ledger.get_best_record()
    start_params = dict(best.params) if best else dict(spec.initial_params)

    sim = SpectreSimulator.from_env(
        work_dir=ledger.runs_dir / "opt_raw", timeout=args.timeout, profile=args.profile
    )

    def _cb(params: dict[str, float], rationale: str) -> float:
        prior = ledger.load_records()
        parent = prior[-1] if prior else None
        iter_id = ledger.next_iter_id()
        iter_dir = ledger.iter_dir(iter_id)
        sim_res, digest, sha, deck_path = evaluate_point(
            sim, run_template, spec, params, iter_dir, sim_mode=args.mode, project_dir=ledger.root
        )
        rec = IterationRecord(
            iter_id=iter_id,
            parent_iter_id=parent.iter_id if parent else None,
            phase="optimizer",
            params=params,
            tunable_dim_D=spec.tunable_dim_d,
            param_diff=ledger.compute_param_diff(parent.params if parent else None, params),
            rationale=rationale,
            netlist_sha256=sha,
            sim_mode=args.mode,
            sim_ok=bool(sim_res.ok),
            sim_errors=list(sim_res.errors or []),
            digest=digest,
            t_spectre_s=float(digest.t_spectre_s or 0.0),
            t_bridge_s=float(digest.t_bridge_s or 0.0),
            artifacts={
                "run_deck": str(deck_path),
                "raw_dir": str((sim_res.metadata or {}).get("output_dir", "")),
            },
        )
        ledger.append_record(rec)
        return float(digest.scalar_score) if sim_res.ok else 1e6

    summary = run_numerical_refine(
        _cb, spec, start_params, method=args.method, max_evals=args.max_evals
    )
    _print_json(summary)
    return 0


def _cmd_history(args: argparse.Namespace) -> int:
    ledger = ProjectLedger(args.project_dir)
    if args.json:
        _print_json([r.model_dump(mode="json") for r in ledger.load_records()[-args.last :]])
    else:
        print(ledger.format_history_table(limit=args.last))
    return 0


def _cmd_rollback(args: argparse.Namespace) -> int:
    ledger = ProjectLedger(args.project_dir)
    src_id, params = ledger.rollback_params(iter_id=args.iter)
    _print_json(
        {
            "ok": True,
            "rolled_back_to_iter": src_id,
            "params": params,
            "formatted": {k: format_eng(v) for k, v in params.items()},
        }
    )
    return 0


def _cmd_report(args: argparse.Namespace) -> int:
    ledger = ProjectLedger(args.project_dir)
    html_path = ledger.build_signoff_dashboard(title=args.title)
    _print_json({"ok": True, "signoff_html": str(html_path), "history_md": str(ledger.root / "HISTORY.md")})
    return 0


def _cmd_signoff(args: argparse.Namespace) -> int:
    from virtuoso_bridge.spectre.runner import SpectreSimulator

    ledger = ProjectLedger(args.project_dir)
    spec = ledger.load_spec()
    run_template = ledger.root / spec.run_netlist
    target_rec = ledger.get_record(args.iter) if args.iter is not None else ledger.get_best_record()
    if target_rec is None or target_rec.digest is None:
        raise RuntimeError("No valid evaluated iteration found for nominal signoff.")

    def _eval_pert(pert_params: dict[str, float], label: str) -> Any:
        iter_id = ledger.next_iter_id()
        iter_dir = ledger.iter_dir(iter_id)
        sim = SpectreSimulator.from_env(work_dir=iter_dir / "raw", timeout=args.timeout, profile=args.profile)
        sim_res, digest, sha, deck = evaluate_point(
            sim, run_template, spec, pert_params, iter_dir, sim_mode=args.mode, project_dir=ledger.root
        )
        ledger.append_record(
            IterationRecord(
                iter_id=iter_id,
                parent_iter_id=target_rec.iter_id,
                phase="signoff",
                params=pert_params,
                tunable_dim_D=spec.tunable_dim_d,
                param_diff=ledger.compute_param_diff(target_rec.params, pert_params),
                rationale=label,
                netlist_sha256=sha,
                sim_mode=args.mode,
                sim_ok=bool(sim_res.ok),
                sim_errors=list(sim_res.errors or []),
                digest=digest,
                artifacts={"run_deck": str(deck), "raw_dir": str((sim_res.metadata or {}).get("output_dir", ""))},
            )
        )
        return digest

    res = run_nominal_signoff_sensitivity(
        _eval_pert, spec, target_rec.params, target_rec.digest, pct=args.pct
    )
    out_json = ledger.save_nominal_signoff(res)
    html_path = ledger.build_signoff_dashboard(title=args.title)
    _print_json(
        {
            "ok": res.converged,
            "nominal_signoff_json": str(out_json),
            "signoff_html": str(html_path),
            "result": res.model_dump(mode="json"),
        }
    )
    return 0 if res.converged else 1


def _make_live_spectre_eval_fn(
    spec: DesignSpec,
    bench_dir: Path,
    trial_dir: Path,
    *,
    sim_mode: str = "ax",
    timeout: int = 600,
    profile: str | None = None,
) -> Any:
    from virtuoso_bridge.spectre.runner import SpectreSimulator

    template = bench_dir / spec.run_netlist
    counter = {"n": 0}

    def _eval(params: dict[str, float], _label: str) -> Any:
        counter["n"] += 1
        run_dir = trial_dir / "runs" / f"sim_{counter['n']:03d}"
        sim = SpectreSimulator.from_env(work_dir=run_dir / "raw", timeout=timeout, profile=profile)
        _sim_res, digest, _sha, _deck = evaluate_point(
            sim, template, spec, params, run_dir, sim_mode=sim_mode, project_dir=bench_dir
        )
        return digest

    return _eval


def _cmd_baseline(args: argparse.Namespace) -> int:
    ledger = ProjectLedger(args.project_dir)
    spec = ledger.load_spec()
    if getattr(args, "evaluator", "spectre") == "physics":
        eval_fn = make_physics_evaluator(spec, ledger.root)
    else:
        eval_fn = _make_live_spectre_eval_fn(
            spec,
            ledger.root,
            ledger.root,
            sim_mode=args.mode,
            timeout=args.timeout,
            profile=args.profile,
        )
    out = run_strategy(
        args.method,
        spec,
        ledger,
        eval_fn,
        max_evals=args.max_evals,
        seed=args.seed,
        stop_on_nominal_signoff=not args.no_early_stop,
        run_post_signoff_sensitivity=not args.skip_sensitivity,
    )
    _print_json(out)
    return 0 if out.get("converged") else 1


def _cmd_campaign(args: argparse.Namespace) -> int:
    evaluator_kind = getattr(args, "evaluator", "spectre")

    def _factory(spec: DesignSpec, bench_dir: Path, trial_dir: Path) -> Any:
        if evaluator_kind == "physics":
            return make_physics_evaluator(spec, bench_dir)
        return _make_live_spectre_eval_fn(
            spec,
            bench_dir,
            trial_dir,
            sim_mode=args.mode,
            timeout=args.timeout,
            profile=args.profile,
        )

    methods = [m.strip() for m in args.methods.split(",") if m.strip()]
    summary = run_multi_trial_campaign(
        args.benchmarks,
        args.output_dir,
        _factory,
        methods=methods,
        n_trials=args.n_trials,
        max_evals=args.max_evals,
        base_seed=args.seed,
        start_jitter_frac=float(getattr(args, "jitter", 0.25)),
    )
    _print_json(summary)
    return 0


def _cmd_analyze_campaign(args: argparse.Namespace) -> int:
    trials = load_campaign_trials(args.campaign_summary)
    out = generate_full_report(
        trials,
        args.output_dir,
        reference_method=args.reference_method,
    )
    _print_json(
        {
            "ok": True,
            "json_path": out["json_path"],
            "markdown_path": out["markdown_path"],
            "latex_path": out["latex_path"],
            "plots": out["plots"],
        }
    )
    return 0


def _cmd_synthesize_init(args: argparse.Namespace) -> int:
    ledger = ProjectLedger(args.project_dir)
    spec = ledger.load_spec()
    params, info = synthesize_gm_id_initial_params(spec)
    payload: dict[str, Any] = {
        "ok": True,
        "circuit_type": spec.circuit_type,
        "tunable_dim_D": spec.tunable_dim_d,
        "params": params,
        "formatted": {k: format_eng(v) for k, v in params.items()},
        "synthesis": info,
    }
    if getattr(args, "verify_physics", False):
        digest = make_physics_evaluator(spec, ledger.root)(params, "gm_id_init_verify")
        payload["physics_check"] = {
            "all_hard_passed": digest.all_hard_passed,
            "svs": digest.svs,
            "min_vds_margin_mv": digest.min_vds_margin_mv,
            "total_gate_area_um2": digest.total_gate_area_um2,
            "metrics": digest.metrics,
        }
    _print_json(payload)
    return 0


def _cmd_eval_skills(args: argparse.Namespace) -> int:
    eval_rep = evaluate_all_skills(
        n_trials=args.n_trials,
        max_evals=args.max_evals,
        base_seed=args.seed,
    )
    md_text = render_skill_evaluation_markdown(eval_rep)
    out_paths: dict[str, str] = {}
    if args.output_dir:
        out_dir = Path(args.output_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        jpath = out_dir / "skill_evaluation.json"
        mpath = out_dir / "SKILL_EVALUATION.md"
        jpath.write_text(json.dumps(eval_rep, indent=2), encoding="utf-8")
        mpath.write_text(md_text, encoding="utf-8")
        out_paths["json_path"] = str(jpath)
        out_paths["markdown_path"] = str(mpath)
    if args.markdown_out:
        mp = Path(args.markdown_out)
        mp.parent.mkdir(parents=True, exist_ok=True)
        mp.write_text(md_text, encoding="utf-8")
        out_paths["markdown_out"] = str(mp)
    _print_json(
        {
            "ok": True,
            "n_skills": eval_rep["n_skills"],
            "mean_contract_score": eval_rep["mean_contract_score"],
            "mean_empirical_score": eval_rep["mean_empirical_score"],
            "mean_overall_score": eval_rep["mean_overall_score"],
            "outputs": out_paths,
        }
    )
    return 0


def _cmd_benchmark_scorecard(args: argparse.Namespace) -> int:
    benches = [Path(b) for b in args.benchmarks] if args.benchmarks else list_all_benchmark_dirs()
    methods = [m.strip() for m in args.methods.split(",") if m.strip()]
    out_root = Path(args.output_dir)
    camp_dir = out_root / "campaign"
    rep_dir = out_root / "report"

    summary = run_multi_trial_campaign(
        benches,
        camp_dir,
        lambda spec, bdir, _tdir: make_physics_evaluator(spec, bdir),
        methods=methods,
        n_trials=args.n_trials,
        max_evals=args.max_evals,
        base_seed=args.seed,
        start_jitter_frac=args.jitter,
    )
    trials = load_campaign_trials(summary["summary_path"])
    header_note = (
        f"> **Evaluation Scope (Offline Compact-Physics Benchmark):** Generated offline across **{len(benches)} circuits** "
        f"(`{args.n_trials}` independent trials/circuit × `{len(methods)}` strategies = **{len(trials)} trials**, "
        f"budget = `{args.max_evals}`, shared initial parameter jitter = `±{args.jitter*100:.0f}%`, seed = `{args.seed}`) "
        "using `analog_agent.circuits.physics_models`. Live Cadence Spectre / foundry PDK runs must be verified separately with `--evaluator spectre`.\n"
        ">\n"
        f"> **Reproduce:** `analog-agent benchmark-scorecard {args.output_dir} --n-trials {args.n_trials} "
        f"--max-evals {args.max_evals} --jitter {args.jitter:g} --seed {args.seed}`"
    )
    out = generate_full_report(
        trials, rep_dir, reference_method=args.reference_method, header_note=header_note
    )
    if args.markdown_out:
        mp = Path(args.markdown_out)
        mp.parent.mkdir(parents=True, exist_ok=True)
        mp.write_text(Path(out["markdown_path"]).read_text(encoding="utf-8"), encoding="utf-8")
    _print_json(
        {
            "ok": True,
            "n_circuits": len(benches),
            "n_trials_per_circuit": args.n_trials,
            "methods": methods,
            "scores": {
                m: out["report"]["method_summaries"][m]["analog_bench_score"]["total_score"]
                for m in out["report"]["methods"]
            },
            "json_path": out["json_path"],
            "markdown_path": out["markdown_path"],
            "latex_path": out["latex_path"],
            "plots": out["plots"],
        }
    )
    return 0


def _cmd_backannotate(args: argparse.Namespace) -> int:
    from virtuoso_bridge import VirtuosoClient

    ledger = ProjectLedger(args.project_dir)
    spec = ledger.load_spec()
    pdk = load_pdk_profile(ledger.pdk_path)
    src_id, params = ledger.rollback_params(iter_id=args.iter)

    client = VirtuosoClient.from_env(profile=args.profile)
    sync_out = sync_params_to_schematic(
        client,
        args.lib,
        args.cell,
        spec,
        pdk,
        params,
        use_dialog_guard=args.guard,
        verify_readback=True,
    )
    sync_out["source_iter_id"] = src_id

    if args.verify_sim:
        from virtuoso_bridge.spectre.runner import SpectreSimulator

        exported = client.schematic.export_netlist(
            args.lib, args.cell, output_dir=ledger.root / "raw_post_cdf"
        )
        raw_input = Path(exported.output) if getattr(exported, "output", None) else (ledger.root / "raw_post_cdf" / "input.scs")
        if raw_input.is_dir():
            raw_input = raw_input / "input.scs"
        if spec.circuit_type in ("current_mirror_2t", "current_mirror_cascode"):
            decks = generate_current_mirror_decks(
                ledger.root, spec, pdk, params=params, raw_netlist_path=raw_input if raw_input.is_file() else None
            )
            run_deck = decks["run"]
        else:
            run_deck = ledger.root / spec.run_netlist

        iter_id = ledger.next_iter_id()
        iter_dir = ledger.iter_dir(iter_id)
        sim = SpectreSimulator.from_env(work_dir=iter_dir / "raw", timeout=args.timeout, profile=args.profile)
        sim_res, digest, sha, deck = evaluate_point(
            sim, run_deck, spec, params, iter_dir, sim_mode="aps", project_dir=ledger.root
        )
        rec = IterationRecord(
            iter_id=iter_id,
            parent_iter_id=src_id,
            phase="cdf_verify",
            params=params,
            rationale=f"Post-CDF back-annotation verification (+preset=aps) from iter {src_id}",
            netlist_sha256=sha,
            sim_mode="aps",
            sim_ok=bool(sim_res.ok),
            sim_errors=list(sim_res.errors or []),
            digest=digest,
            virtuoso_synced=True,
            artifacts={"run_deck": str(deck), "raw_dir": str((sim_res.metadata or {}).get("output_dir", ""))},
        )
        ledger.append_record(rec)
        sync_out["post_cdf_verify"] = rec.model_dump(mode="json")

    _print_json(sync_out)
    return 0 if sync_out.get("check_ok") else 1


def _cmd_circuit_report(args: argparse.Namespace) -> int:
    corner_rows: list[dict[str, Any]] = []
    if args.corners_json and Path(args.corners_json).is_file():
        loaded = json.loads(Path(args.corners_json).read_text(encoding="utf-8"))
        if isinstance(loaded, list):
            corner_rows = loaded
    corner_raw_dirs: dict[str, str] = {}
    for entry in (args.corner_raw_dir or []):
        if "=" in entry:
            lbl, path_s = entry.split("=", 1)
            corner_raw_dirs[lbl.strip()] = path_s.strip()
    manifest = generate_circuit_report_bundle(
        args.project_dir,
        output_dir=args.output_dir,
        pdk_label=args.pdk_label,
        schematic_pngs=args.schematic_png or [],
        schematic_dir=args.schematic_dir,
        viva_png=args.viva_png,
        corner_rows=corner_rows,
        corner_raw_dirs=corner_raw_dirs or None,
        raw_dir_override=args.raw_dir,
        image_base_url=args.image_base_url,
    )
    out: dict[str, Any] = {"manifest": manifest}
    if args.publish_gdocs:
        out["gdocs"] = publish_bundle_to_gdocs(manifest)
    _print_json(out)
    return 0


def _cmd_build_modular(args: argparse.Namespace) -> int:
    import yaml

    proj = Path(args.project_dir)
    spec_path = proj / "spec.yaml"
    if not spec_path.is_file():
        spec_path = proj / "project" / "spec.yaml"
    if not spec_path.is_file():
        raise FileNotFoundError(f"Could not find spec.yaml under {proj}")
    spec = DesignSpec.model_validate(yaml.safe_load(spec_path.read_text(encoding="utf-8")))
    rec_mod, reason = should_modularize(spec)
    plan = build_modular_plan_for_circuit(spec, cell_prefix=args.cell_prefix)

    out_dir = Path(args.output_dir) if args.output_dir else (proj / "modular_out")
    out_dir.mkdir(parents=True, exist_ok=True)
    spectre_out = emit_modular_spectre(plan, out_dir / "netlist" / "dut")
    diag_png = render_hierarchy_diagram(plan, out_dir / "topology_diagram.png")

    result: dict[str, Any] = {
        "recommended_modular": rec_mod,
        "recommendation_reason": reason,
        "hierarchy": plan.to_summary_dict(),
        "spectre": spectre_out,
        "topology_diagram_png": str(diag_png.resolve()),
    }
    if args.virtuoso:
        if not args.lib:
            raise ValueError("--lib is required when passing --virtuoso")
        from virtuoso_bridge import VirtuosoClient

        ledger = ProjectLedger(proj)
        pdk = _load_or_placeholder_pdk(ledger)
        client = VirtuosoClient.from_env(profile=args.profile)
        if args.guard:
            client.dialogs.enable_guard(protect_inflight=True)
        result["virtuoso"] = build_hierarchical_in_virtuoso(
            client, args.lib, plan, pdk, replace=bool(args.replace)
        )
    _print_json(result)
    return 0


def _cmd_health_audit(args: argparse.Namespace) -> int:
    from analog_agent.analysis.holistic_health import evaluate_holistic_health

    proj = Path(args.project_dir)
    ledger = ProjectLedger(proj)
    spec = ledger.load_spec()
    best_rec = ledger.get_best_record()
    if best_rec is None:
        raise RuntimeError(f"No valid simulation records found in {proj}")
    signoff_info = None
    sf_p = proj / "nominal_signoff.json"
    if sf_p.is_file():
        signoff_info = json.loads(sf_p.read_text(encoding="utf-8"))
    res = evaluate_holistic_health(spec, best_rec.params, best_rec.digest, signoff=signoff_info)
    res["project"] = spec.project_name
    res["best_iter_id"] = best_rec.iter_id
    res["svs"] = best_rec.svs
    _print_json(res)
    return 0


def _cmd_guardband_check(args: argparse.Namespace) -> int:
    import yaml
    from analog_agent.optimizer.guardband import build_guardbanded_spec

    proj = Path(args.project_dir)
    ledger = ProjectLedger(proj)
    spec = ledger.load_spec()
    best_rec = ledger.get_best_record()
    if best_rec is None or best_rec.digest is None:
        raise RuntimeError(f"No valid simulation records found in {proj}")
    corners = json.loads(Path(args.corners_json).read_text(encoding="utf-8"))
    filtered = [
        c for c in corners
        if not c.get("circuit")
        or str(c["circuit"]).lower() in spec.project_name.lower()
        or spec.project_name.lower() in str(c["circuit"]).lower()
    ]
    g_spec, rep = build_guardbanded_spec(
        spec, best_rec.digest, filtered, safety_factor=float(args.safety_factor)
    )
    if args.emit_spec:
        out_p = Path(args.emit_spec)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(yaml.safe_dump(g_spec.model_dump(mode="json"), sort_keys=False), encoding="utf-8")
        rep["emitted_spec"] = str(out_p.resolve())
    _print_json(rep)
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="analog-agent",
        description="Coding-agent CLI for SPICE-based CMOS analog design and optimization.",
    )
    p.add_argument(
        "--model-overlay",
        default=None,
        help="Path to an NDA-safe local YAML/JSON PDK model overlay (model_includes + model_aliases).",
    )
    sub = p.add_subparsers(dest="command", required=True)

    # init-project
    sp = sub.add_parser("init-project", help="Initialize optimization project spec and starter decks.")
    sp.add_argument("project_dir")
    sp.add_argument(
        "--circuit",
        default="current_mirror_2t",
        help="Circuit template or custom block name (e.g. current_mirror_2t, current_mirror_cascode, ota_5t, tia_siso, custom).",
    )
    sp.add_argument("--polarity", choices=["nmos", "pmos"], default="nmos")
    sp.add_argument("--pdk", default="tsmc65")
    sp.add_argument("--vdd", default="1.2")
    sp.add_argument("--i-ref", default="50u")
    sp.add_argument("--ratio", type=float, default=1.0)
    sp.add_argument("--v-out", default=None)
    sp.set_defaults(func=_cmd_init_project)

    # discover-pdk
    sp = sub.add_parser("discover-pdk", help="Inspect live Virtuoso PDK symbol pins and editable CDF parameters.")
    sp.add_argument("project_dir")
    sp.add_argument("--lib", required=True, help="PDK library name in Virtuoso (e.g. tsmcN65, silterraC13).")
    sp.add_argument("--nmos", default=None, help="Primary NMOS cell name (e.g. nch, nm_hp).")
    sp.add_argument("--pmos", default=None, help="Primary PMOS cell name (e.g. pch, pm_hpl).")
    sp.add_argument(
        "--device",
        action="append",
        default=[],
        help="Additional PDK cell(s) as ALIAS=CELL or CELL (repeatable, e.g. --device nm_hpl=nm_hpl).",
    )
    sp.add_argument("--pdk-name", default=None)
    sp.add_argument("--corner", default="tt")
    sp.add_argument("--model-include", action="append", default=[])
    sp.add_argument("-p", "--profile", default=None)
    sp.set_defaults(func=_cmd_discover_pdk)

    # build-schematic
    sp = sub.add_parser("build-schematic", help="Draw built-in schematic in Virtuoso with PDK CDF callbacks.")
    sp.add_argument("project_dir")
    sp.add_argument("--lib", required=True)
    sp.add_argument("--cell", required=True)
    sp.add_argument("--params", default=None, help="JSON dict of initial parameters.")
    sp.add_argument("--replace", action="store_true")
    sp.add_argument("--guard", action="store_true", help="Enable shared-CIW dialog guard.")
    sp.add_argument("-p", "--profile", default=None)
    sp.set_defaults(func=_cmd_build_schematic)

    # export-and-split
    sp = sub.add_parser("export-and-split", help="Export golden netlist from Virtuoso and extract model includes.")
    sp.add_argument("project_dir")
    sp.add_argument("--lib", required=True)
    sp.add_argument("--cell", required=True)
    sp.add_argument("-p", "--profile", default=None)
    sp.set_defaults(func=_cmd_export_and_split)

    # verify
    sp = sub.add_parser("verify", help="Run Gate 2A netlist lint and Gate 2B dcOp smoke simulation.")
    sp.add_argument("project_dir")
    sp.add_argument("--skip-sim", action="store_true")
    sp.add_argument("--mode", default="ax")
    sp.add_argument("--timeout", type=int, default=600)
    sp.add_argument("-p", "--profile", default=None)
    sp.set_defaults(func=_cmd_verify)

    # eval
    sp = sub.add_parser("eval", help="Evaluate one parameter point, analyze PSF, and log rationale to iterations.jsonl.")
    sp.add_argument("project_dir")
    sp.add_argument("--params", required=True, help="JSON dict or k=v pairs of parameter overrides.")
    sp.add_argument("--rationale", required=True, help="Physical design rationale for this iteration.")
    sp.add_argument("--expected", default="", help="Expected metric change direction.")
    sp.add_argument("--targeted-metric", default="", help="Primary metric targeted by this iteration.")
    sp.add_argument("--t-llm-s", type=float, default=0.0, help="LLM latency in seconds for this iteration.")
    sp.add_argument("--prompt-tokens", type=int, default=0)
    sp.add_argument("--completion-tokens", type=int, default=0)
    sp.add_argument("--cached-tokens", type=int, default=0)
    sp.add_argument("--est-cost-usd", type=float, default=None)
    sp.add_argument("--phase", choices=["smoke", "physics", "sensitivity", "optimizer", "cdf_verify", "signoff"], default="physics")
    sp.add_argument("--mode", default="ax")
    sp.add_argument("--timeout", type=int, default=600)
    sp.add_argument("-p", "--profile", default=None)
    sp.set_defaults(func=_cmd_eval)

    # sensitivity
    sp = sub.add_parser("sensitivity", help="Run parallel SpectrePool perturbations to measure metric sensitivities.")
    sp.add_argument("project_dir")
    sp.add_argument("--delta", type=float, default=0.15)
    sp.add_argument("--max-workers", type=int, default=4)
    sp.add_argument("--mode", default="ax")
    sp.add_argument("--timeout", type=int, default=600)
    sp.add_argument("-p", "--profile", default=None)
    sp.set_defaults(func=_cmd_sensitivity)

    # optimize
    sp = sub.add_parser("optimize", help="Run bounded numerical refinement (coordinate, scipy, or turbo).")
    sp.add_argument("project_dir")
    sp.add_argument("--method", choices=["coordinate", "scipy", "turbo"], default="coordinate")
    sp.add_argument("--max-evals", type=int, default=20)
    sp.add_argument("--mode", default="ax")
    sp.add_argument("--timeout", type=int, default=600)
    sp.add_argument("-p", "--profile", default=None)
    sp.set_defaults(func=_cmd_optimize)

    # history
    sp = sub.add_parser("history", help="Display iteration ledger table or JSON.")
    sp.add_argument("project_dir")
    sp.add_argument("--last", type=int, default=15)
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=_cmd_history)

    # rollback
    sp = sub.add_parser("rollback", help="Print parameters from best checkpoint or specific iteration.")
    sp.add_argument("project_dir")
    sp.add_argument("--iter", type=int, default=None)
    sp.set_defaults(func=_cmd_rollback)

    # report
    sp = sub.add_parser("report", help="Build HISTORY.md and HTML signoff review dashboard.")
    sp.add_argument("project_dir")
    sp.add_argument("--title", default=None)
    sp.set_defaults(func=_cmd_report)

    # signoff
    sp = sub.add_parser("signoff", help="Run nominal spec signoff and +/-5%% post-signoff width sensitivity check.")
    sp.add_argument("project_dir")
    sp.add_argument("--iter", type=int, default=None, help="Iteration id (defaults to best).")
    sp.add_argument("--pct", type=float, default=5.0, help="Width perturbation percentage (default: 5.0).")
    sp.add_argument("--mode", default="ax")
    sp.add_argument("--timeout", type=int, default=600)
    sp.add_argument("--title", default=None)
    sp.add_argument("-p", "--profile", default=None)
    sp.set_defaults(func=_cmd_signoff)

    # baseline
    sp = sub.add_parser("baseline", help="Run a baseline or ablation strategy under a fixed evaluation budget.")
    sp.add_argument("project_dir")
    sp.add_argument("--method", choices=list(STRATEGY_NAMES), default="random")
    sp.add_argument("--evaluator", choices=["spectre", "physics"], default="spectre")
    sp.add_argument("--max-evals", type=int, default=30)
    sp.add_argument("--seed", type=int, default=42)
    sp.add_argument("--no-early-stop", action="store_true")
    sp.add_argument("--skip-sensitivity", action="store_true")
    sp.add_argument("--mode", default="ax")
    sp.add_argument("--timeout", type=int, default=600)
    sp.add_argument("-p", "--profile", default=None)
    sp.set_defaults(func=_cmd_baseline)

    # campaign
    sp = sub.add_parser("campaign", help="Run multi-trial closed-loop campaigns across benchmark directories.")
    sp.add_argument("output_dir")
    sp.add_argument("--benchmarks", nargs="+", required=True, help="One or more benchmark directories.")
    sp.add_argument("--methods", default="physics_guided", help="Comma-separated strategy list.")
    sp.add_argument("--evaluator", choices=["spectre", "physics"], default="spectre")
    sp.add_argument("--n-trials", type=int, default=5)
    sp.add_argument("--max-evals", type=int, default=35)
    sp.add_argument("--jitter", type=float, default=0.25)
    sp.add_argument("--seed", type=int, default=100)
    sp.add_argument("--mode", default="ax")
    sp.add_argument("--timeout", type=int, default=600)
    sp.add_argument("-p", "--profile", default=None)
    sp.set_defaults(func=_cmd_campaign)

    # analyze-campaign
    sp = sub.add_parser("analyze-campaign", help="Export Markdown/LaTeX statistical tables and plots from a campaign.")
    sp.add_argument("campaign_summary", help="Path to campaign_summary.json.")
    sp.add_argument("output_dir", help="Output directory for report.json, summary.md, summary.tex, and plots.")
    sp.add_argument("--reference-method", default="physics_guided")
    sp.set_defaults(func=_cmd_analyze_campaign)

    # synthesize-init
    sp = sub.add_parser("synthesize-init", help="Synthesize first-principles gm/Id initial parameters from spec.yaml.")
    sp.add_argument("project_dir", help="Project or benchmark directory containing spec.yaml.")
    sp.add_argument("--verify-physics", action="store_true", help="Evaluate synthesized point with compact physics model.")
    sp.set_defaults(func=_cmd_synthesize_init)

    # eval-skills
    sp = sub.add_parser("eval-skills", help="Audit all analog-* skills and benchmark their impact on Tier 1-3 circuits.")
    sp.add_argument("--output-dir", default=None, help="Directory to save skill_evaluation.json and SKILL_EVALUATION.md.")
    sp.add_argument("--markdown-out", default=None, help="Optional explicit path for Markdown scorecard.")
    sp.add_argument("--n-trials", type=int, default=5)
    sp.add_argument("--max-evals", type=int, default=25)
    sp.add_argument("--seed", type=int, default=100)
    sp.set_defaults(func=_cmd_eval_skills)

    # benchmark-scorecard
    sp = sub.add_parser("benchmark-scorecard", help="Run full 8-circuit offline physics benchmark & export AnalogBenchScore report.")
    sp.add_argument("output_dir", help="Workspace directory for campaign ledgers, JSON, Markdown, LaTeX, and plots.")
    sp.add_argument("--benchmarks", nargs="*", default=None, help="Optional subset of benchmark dirs (defaults to all 8).")
    sp.add_argument(
        "--methods",
        default="skill_guided,physics_guided,bayesian,random,naive_llm,ablation_no_physics,ablation_no_memory",
        help="Comma-separated strategy list.",
    )
    sp.add_argument("--reference-method", default="physics_guided")
    sp.add_argument("--n-trials", type=int, default=10)
    sp.add_argument("--max-evals", type=int, default=25)
    sp.add_argument("--jitter", type=float, default=0.55)
    sp.add_argument("--seed", type=int, default=100)
    sp.add_argument("--markdown-out", default=None, help="Optional explicit path to copy summary.md.")
    sp.set_defaults(func=_cmd_benchmark_scorecard)

    # circuit-report
    sp = sub.add_parser(
        "circuit-report",
        help="Build a 2-tab circuit summary + iteration-rationale report bundle (with waveform graphs) and optionally publish to Google Docs.",
    )
    sp.add_argument("project_dir", help="Completed optimization project directory (containing spec.yaml + iterations.jsonl).")
    sp.add_argument("--output-dir", default=None, help="Output directory for report bundle (default: <project_dir>/report_bundle).")
    sp.add_argument("--pdk-label", default="65 nm CMOS", help="Clean generic process label for report header.")
    sp.add_argument("--schematic-png", action="append", default=[], help="Optional Virtuoso schematic PNG path(s) to embed in Tab 1.")
    sp.add_argument("--schematic-dir", default=None, help="Directory of per-module Virtuoso schematic PNGs & ADE L / ViVA screenshots to auto-match.")
    sp.add_argument("--viva-png", default=None, help="Optional live Cadence ADE L / ViVA waveform graph PNG path.")
    sp.add_argument("--corners-json", default=None, help="Optional JSON list of corner verification rows.")
    sp.add_argument("--corner-raw-dir", action="append", default=[], help="Repeatable LABEL=PATH pairs for multi-corner PVT Bode overlay (e.g. 'tt/+aps=dir1').")
    sp.add_argument("--raw-dir", default=None, help="Optional explicit PSF raw directory for waveform plotting.")
    sp.add_argument("--image-base-url", default=None, help="Optional public HTTPS base URL for `figures/` to emit pure-Docs URL image batches (bypasses Drive upload quotas).")
    sp.add_argument("--publish-gdocs", action="store_true", help="Publish Tab 1, Tab 2, and all PNG figures directly to Google Docs via `gdocs`.")
    sp.set_defaults(func=_cmd_circuit_report)

    # build-modular
    sp = sub.add_parser(
        "build-modular",
        help="Decompose a complex circuit into modular sub-blocks (Spectre subcircuits, block diagram, and optional Virtuoso leaf+top hierarchy).",
    )
    sp.add_argument("project_dir", help="Benchmark or project directory containing spec.yaml.")
    sp.add_argument("--output-dir", default=None, help="Output directory for modular Spectre subcircuits and block diagram.")
    sp.add_argument("--cell-prefix", default=None, help="Optional prefix for generated leaf & top cell names.")
    sp.add_argument("--virtuoso", action="store_true", help="Also build leaf schematics, symbols, and top-level hierarchical schematic in Virtuoso.")
    sp.add_argument("--lib", default=None, help="Target Virtuoso library (required with --virtuoso).")
    sp.add_argument("--replace", action="store_true", help="Overwrite existing Virtuoso cells.")
    sp.add_argument("--guard", action="store_true", help="Enable shared-CIW dialog guard.")
    sp.add_argument("-p", "--profile", default=None)
    sp.set_defaults(func=_cmd_build_modular)

    # backannotate
    sp = sub.add_parser("backannotate", help="Sync winning params to Virtuoso schematic with PDK CDF callbacks.")
    sp.add_argument("project_dir")
    sp.add_argument("--lib", required=True)
    sp.add_argument("--cell", required=True)
    sp.add_argument("--iter", type=int, default=None, help="Iteration id (defaults to best).")
    sp.add_argument("--guard", action="store_true")
    sp.add_argument("--verify-sim", action="store_true", help="Re-export post-CDF netlist and verify in +preset=aps.")
    sp.add_argument("--timeout", type=int, default=600)
    sp.add_argument("-p", "--profile", default=None)
    sp.set_defaults(func=_cmd_backannotate)

    # health-audit
    sp = sub.add_parser(
        "health-audit",
        help="Compute 5-axis Holistic Design Health Score (DHS 0-100: headroom, area, power, bounds, retention) & list drawbacks.",
    )
    sp.add_argument("project_dir", help="Completed optimization project directory.")
    sp.set_defaults(func=_cmd_health_audit)

    # guardband-check
    sp = sub.add_parser(
        "guardband-check",
        help="Compute PVT corner drift vectors and emit guardbanded nominal spec.yaml targets.",
    )
    sp.add_argument("project_dir", help="Project directory containing spec.yaml and iterations.jsonl.")
    sp.add_argument("--corners-json", required=True, help="JSON file of multi-corner verification rows.")
    sp.add_argument("--safety-factor", type=float, default=1.12, help="Guardband safety multiplier (default: 1.12).")
    sp.add_argument("--emit-spec", default=None, help="Optional output path to write guardbanded spec.yaml.")
    sp.set_defaults(func=_cmd_guardband_check)

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if getattr(args, "model_overlay", None):
        os.environ["ANALOG_AGENT_MODEL_OVERLAY"] = str(Path(args.model_overlay).resolve())
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
