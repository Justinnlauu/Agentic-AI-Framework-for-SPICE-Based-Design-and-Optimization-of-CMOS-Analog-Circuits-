"""CLI entrypoint (`analog-agent`) for coding-agent-driven CMOS analog design and optimization."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

from analog_agent.backannotate import sync_params_to_schematic
from analog_agent.circuits.current_mirror import (
    build_current_mirror_schematic,
    default_current_mirror_spec,
    generate_current_mirror_decks,
)
from analog_agent.ledger import ProjectLedger
from analog_agent.pdk import (
    discover_pdk_device,
    format_eng,
    load_pdk_profile,
    parse_eng,
    save_pdk_profile,
    snap_params,
)
from analog_agent.runner import (
    evaluate_point,
    run_numerical_refine,
    run_sensitivity_probe,
)
from analog_agent.schemas import (
    IterationRecord,
    PDKDeviceProfile,
    PDKProfile,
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
    return PDKProfile(
        pdk_name=pdk_name,
        lib=pdk_name,
        nmos=PDKDeviceProfile(
            lib=pdk_name,
            cell="nch",
            shorthand_map={"w": "w", "l": "l", "nf": "fingers", "m": "m"},
            model_name="nch",
        ),
        pmos=PDKDeviceProfile(
            lib=pdk_name,
            cell="pch",
            shorthand_map={"w": "w", "l": "l", "nf": "fingers", "m": "m"},
            model_name="pch",
        ),
        source="manual",
        notes=["Placeholder profile created prior to `analog-agent discover-pdk`."],
    )


def _cmd_init_project(args: argparse.Namespace) -> int:
    ledger = ProjectLedger(args.project_dir)
    ledger.ensure_dirs()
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
    pdk = _load_or_placeholder_pdk(ledger, pdk_name=args.pdk)
    if not ledger.pdk_path.is_file():
        save_pdk_profile(pdk, ledger.pdk_path)
    decks = generate_current_mirror_decks(ledger.root, spec, pdk)
    _print_json(
        {
            "ok": True,
            "project_dir": str(ledger.root),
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
    nmos = discover_pdk_device(client, args.lib, args.nmos) if args.nmos else None
    pmos = discover_pdk_device(client, args.lib, args.pmos) if args.pmos else None
    includes = list(args.model_include or [])
    profile = PDKProfile(
        pdk_name=args.pdk_name or args.lib,
        lib=args.lib,
        nmos=nmos,
        pmos=pmos,
        model_includes=includes,
        default_corner=args.corner,
        source="live_virtuoso",
    )
    out = save_pdk_profile(profile, ledger.pdk_path)
    # Regenerate decks if spec already exists
    if ledger.spec_path.is_file():
        spec = ledger.load_spec()
        generate_current_mirror_decks(ledger.root, spec, profile)
    _print_json({"ok": True, "pdk_path": str(out), "profile": profile.model_dump(mode="json")})
    return 0


def _cmd_build_schematic(args: argparse.Namespace) -> int:
    from virtuoso_bridge import VirtuosoClient

    ledger = ProjectLedger(args.project_dir)
    spec = ledger.load_spec()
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


def _cmd_verify(args: argparse.Namespace) -> int:
    ledger = ProjectLedger(args.project_dir)
    spec = ledger.load_spec()
    repo_root = Path(__file__).resolve().parents[1]
    checker = repo_root / "skills" / "netlist" / "scripts" / "check_spectre_netlist.py"

    dut_path = ledger.root / "netlist" / "dut" / "current_mirror.scs"
    tb_path = ledger.root / "netlist" / "tb" / "tb_current_mirror.scs"
    run_path = ledger.root / "netlist" / "runs" / "run_base.scs"

    report: dict[str, Any] = {"gate_2a_netlist_lint": {}, "gate_2b_dcop_smoke": None}
    lint_ok = True
    for label, path, mode in (("dut", dut_path, "dut"), ("tb", tb_path, "tb")):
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
            sim, run_path, spec, spec.initial_params, ledger.root / "runs" / "smoke", sim_mode=args.mode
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
    run_template = ledger.root / "netlist" / "runs" / "run_base.scs"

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
        sim, run_template, spec, snapped, iter_dir, sim_mode=args.mode
    )

    rec = IterationRecord(
        iter_id=iter_id,
        parent_iter_id=parent.iter_id if parent else None,
        phase=args.phase,
        params=snapped,
        param_diff=ledger.compute_param_diff(parent.params if parent else None, snapped),
        rationale=args.rationale,
        expected_effects=args.expected,
        netlist_sha256=sha,
        sim_mode=args.mode,
        sim_ok=bool(sim_res.ok),
        sim_errors=list(sim_res.errors or []),
        digest=digest,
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
    run_template = ledger.root / "netlist" / "runs" / "run_base.scs"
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
    )
    _print_json(out)
    return 0


def _cmd_optimize(args: argparse.Namespace) -> int:
    from virtuoso_bridge.spectre.runner import SpectreSimulator

    ledger = ProjectLedger(args.project_dir)
    spec = ledger.load_spec()
    run_template = ledger.root / "netlist" / "runs" / "run_base.scs"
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
            sim, run_template, spec, params, iter_dir, sim_mode=args.mode
        )
        rec = IterationRecord(
            iter_id=iter_id,
            parent_iter_id=parent.iter_id if parent else None,
            phase="optimizer",
            params=params,
            param_diff=ledger.compute_param_diff(parent.params if parent else None, params),
            rationale=rationale,
            netlist_sha256=sha,
            sim_mode=args.mode,
            sim_ok=bool(sim_res.ok),
            sim_errors=list(sim_res.errors or []),
            digest=digest,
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
        decks = generate_current_mirror_decks(
            ledger.root, spec, pdk, params=params, raw_netlist_path=raw_input if raw_input.is_file() else None
        )
        iter_id = ledger.next_iter_id()
        iter_dir = ledger.iter_dir(iter_id)
        sim = SpectreSimulator.from_env(work_dir=iter_dir / "raw", timeout=args.timeout, profile=args.profile)
        sim_res, digest, sha, deck = evaluate_point(
            sim, decks["run"], spec, params, iter_dir, sim_mode="aps"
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


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="analog-agent",
        description="Coding-agent CLI for SPICE-based CMOS analog design and optimization.",
    )
    sub = p.add_subparsers(dest="command", required=True)

    # init-project
    sp = sub.add_parser("init-project", help="Initialize optimization project spec and starter decks.")
    sp.add_argument("project_dir")
    sp.add_argument("--circuit", choices=["current_mirror_2t", "current_mirror_cascode"], default="current_mirror_2t")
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
    sp.add_argument("--lib", required=True, help="PDK library name in Virtuoso (e.g. tsmcN65).")
    sp.add_argument("--nmos", default=None, help="NMOS cell name (e.g. nch).")
    sp.add_argument("--pmos", default=None, help="PMOS cell name (e.g. pch).")
    sp.add_argument("--pdk-name", default=None)
    sp.add_argument("--corner", default="tt")
    sp.add_argument("--model-include", action="append", default=[])
    sp.add_argument("-p", "--profile", default=None)
    sp.set_defaults(func=_cmd_discover_pdk)

    # build-schematic
    sp = sub.add_parser("build-schematic", help="Draw current mirror schematic in Virtuoso with PDK CDF callbacks.")
    sp.add_argument("project_dir")
    sp.add_argument("--lib", required=True)
    sp.add_argument("--cell", required=True)
    sp.add_argument("--params", default=None, help="JSON dict of initial parameters.")
    sp.add_argument("--replace", action="store_true")
    sp.add_argument("--guard", action="store_true", help="Enable shared-CIW dialog guard.")
    sp.add_argument("-p", "--profile", default=None)
    sp.set_defaults(func=_cmd_build_schematic)

    # export-and-split
    sp = sub.add_parser("export-and-split", help="Export golden netlist from Virtuoso and split dut/tb/runs.")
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
    sp.add_argument("--params", required=True, help="JSON dict of parameter overrides.")
    sp.add_argument("--rationale", required=True, help="Physical design rationale for this iteration.")
    sp.add_argument("--expected", default="", help="Expected metric change direction.")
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
    sp = sub.add_parser("report", help="Build HISTORY.md and tools/signoff.py HTML review dashboard.")
    sp.add_argument("project_dir")
    sp.add_argument("--title", default=None)
    sp.set_defaults(func=_cmd_report)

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

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
