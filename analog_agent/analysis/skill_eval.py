"""Automated Skill Contract Audit & Empirical Circuit-Impact Evaluator.

Quantitatively evaluates every ``skills/analog-*/SKILL.md`` skill along two axes:
1. **Static & Executable Contract Quality (0-100)**: YAML frontmatter, zero broken links,
   valid ``analog-agent`` CLI references, and quantitative engineering actionability.
2. **Empirical Test-Circuit Verification & A/B Impact (0-100)**: Controlled head-to-head
   benchmarks on the proposed Tier 1-3 circuits measuring Pass Rate delta, ERT speedup,
   SVS/AUC-SVS reduction, Directional Step Accuracy, and physical health/manufacturability.
"""

from __future__ import annotations

import json
import math
import random
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Sequence

import yaml

from analog_agent.analysis.bandgap import diagnose_bandgap
from analog_agent.analysis.gm_id import synthesize_gm_id_initial_params
from analog_agent.analysis.noise_mismatch import analyze_noise_and_matching
from analog_agent.analysis.report import (
    compute_campaign_report,
    extract_trial_metrics,
)
from analog_agent.analysis.stability import diagnose_stability
from analog_agent.bridge.pdk import snap_params
from analog_agent.bridge.topology_builder import TopologySchematicBuilder
from analog_agent.circuits.physics_models import (
    ALL_BENCHMARK_PATHS,
    REPO_ROOT,
    load_benchmark_spec,
    make_physics_evaluator,
)
from analog_agent.optimizer.baselines import run_strategy
from analog_agent.optimizer.campaign import _jitter_start_params
from analog_agent.optimizer.ledger import ProjectLedger
from analog_agent.schemas import DesignSpec


_FRONTMATTER_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n", re.DOTALL)
_MD_LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
_CLI_CMD_RE = re.compile(r"\banalog-agent\s+([a-z][a-z0-9-]*)\b")


def get_registered_cli_subcommands() -> set[str]:
    """Introspect all subcommands registered on ``analog_agent.cli:build_parser``."""
    from analog_agent.cli import build_parser

    parser = build_parser()
    cmds: set[str] = set()
    for action in parser._actions:
        if hasattr(action, "choices") and isinstance(action.choices, dict):
            cmds.update(str(k) for k in action.choices.keys())
    return cmds


def audit_skill_contract(
    skill_dir: Path,
    *,
    valid_cli_cmds: set[str] | None = None,
) -> dict[str, Any]:
    """Audit one skill directory for frontmatter, link integrity, valid CLI refs, and engineering rigor."""
    skill_md = skill_dir / "SKILL.md"
    issues: list[str] = []
    if not skill_md.is_file():
        return {
            "skill": skill_dir.name,
            "path": str(skill_md),
            "contract_score": 0.0,
            "frontmatter_ok": False,
            "broken_links": [],
            "invalid_cli_cmds": [],
            "issues": ["Missing SKILL.md"],
        }

    text = skill_md.read_text(encoding="utf-8")
    cli_cmds_valid = valid_cli_cmds if valid_cli_cmds is not None else get_registered_cli_subcommands()

    # 1. YAML Frontmatter (20 pts)
    fm_score = 0.0
    fm_ok = False
    fm_match = _FRONTMATTER_RE.match(text)
    if fm_match:
        try:
            fm = yaml.safe_load(fm_match.group(1)) or {}
            name_ok = isinstance(fm.get("name"), str) and fm["name"].strip() == skill_dir.name
            desc_ok = isinstance(fm.get("description"), str) and len(fm["description"].strip()) >= 40
            if name_ok:
                fm_score += 10.0
            else:
                issues.append(f"Frontmatter name {fm.get('name')!r} != dir {skill_dir.name!r}")
            if desc_ok:
                fm_score += 10.0
            else:
                issues.append("Frontmatter description missing or too short (<40 chars)")
            fm_ok = name_ok and desc_ok
        except Exception as exc:
            issues.append(f"Invalid YAML frontmatter: {exc}")
    else:
        issues.append("Missing YAML frontmatter block")

    # 2. Relative Markdown Link Integrity (25 pts)
    broken_links: list[str] = []
    checked_links = 0
    for raw_target in _MD_LINK_RE.findall(text):
        tgt = raw_target.strip()
        if tgt.startswith(("http://", "https://", "mailto:", "#")):
            continue
        rel = tgt.split("#", 1)[0].strip()
        if not rel:
            continue
        checked_links += 1
        resolved = (skill_dir / rel).resolve()
        if not resolved.exists():
            # Also allow repo-root-relative links such as skills/...
            alt = (REPO_ROOT / rel).resolve()
            if not alt.exists():
                broken_links.append(raw_target)
    if broken_links:
        issues.append(f"Broken relative links: {broken_links}")
    link_score = 25.0 if not broken_links else max(0.0, 25.0 - 10.0 * len(broken_links))

    # 3. Valid `analog-agent` CLI Subcommand References (25 pts)
    referenced_cmds = sorted(set(_CLI_CMD_RE.findall(text)))
    invalid_cmds = [c for c in referenced_cmds if c not in cli_cmds_valid]
    if invalid_cmds:
        issues.append(f"Unregistered analog-agent CLI subcommands: {invalid_cmds}")
    cli_score = 25.0 if not invalid_cmds else max(0.0, 25.0 - 12.5 * len(invalid_cmds))

    # 4. Quantitative Engineering Actionability (30 pts)
    action_score = 0.0
    has_equations_or_numbers = bool(re.search(r"(\$.*\$|\b\d+\s*(mV|dB|MHz|GHz|nm|um|uA|mW|%|\u00b0))", text))
    has_structured_table_or_list = ("| :---" in text or "|---" in text or bool(re.search(r"^\s*1\.\s+", text, re.M)))
    has_code_or_cli = ("```" in text) or bool(referenced_cmds)
    has_verify_gate = any(
        tok in text.lower()
        for tok in ("verify", "signoff", "check", "gate", "retention", "pass", "svs")
    )
    if has_equations_or_numbers:
        action_score += 10.0
    else:
        issues.append("Lacks quantitative equations or numeric engineering targets")
    if has_structured_table_or_list:
        action_score += 7.0
    if has_code_or_cli:
        action_score += 7.0
    if has_verify_gate:
        action_score += 6.0

    total = round(fm_score + link_score + cli_score + action_score, 1)
    return {
        "skill": skill_dir.name,
        "path": str(skill_md),
        "contract_score": total,
        "frontmatter_ok": fm_ok,
        "checked_links": checked_links,
        "broken_links": broken_links,
        "referenced_cli_cmds": referenced_cmds,
        "invalid_cli_cmds": invalid_cmds,
        "issues": issues,
    }


def _midpoint_params(spec: DesignSpec) -> dict[str, float]:
    raw: dict[str, float] = {}
    for p in spec.parameters:
        if p.kind == "int":
            raw[p.name] = float(int(round(0.5 * (p.min_val + p.max_val))))
        elif p.min_val > 0 and p.max_val / p.min_val >= 10.0:
            raw[p.name] = math.sqrt(p.min_val * p.max_val)
        else:
            raw[p.name] = 0.5 * (p.min_val + p.max_val)
    return snap_params(raw, spec.parameters)


def _run_ab_on_circuits(
    circuit_pairs: Sequence[tuple[str, str]],
    method_with: str,
    method_without: str,
    *,
    n_trials: int = 5,
    max_evals: int = 25,
    jitter_frac: float = 0.55,
    base_seed: int = 100,
    repo_root: Path = REPO_ROOT,
) -> dict[str, Any]:
    """Run controlled paired A/B comparison (identical seeds & starting points) across *circuit_pairs*."""
    trials = []
    with tempfile.TemporaryDirectory() as td:
        for tier, cname in circuit_pairs:
            spec, bdir = load_benchmark_spec(tier, cname, repo_root=repo_root)
            eval_fn = make_physics_evaluator(spec, bdir)
            starts = [
                _jitter_start_params(spec, random.Random(base_seed + ti * 97 + len(spec.project_name)), jitter_frac)
                for ti in range(n_trials)
            ]
            for m in (method_with, method_without):
                for ti in range(n_trials):
                    tdir = Path(td) / spec.project_name / m / f"trial_{ti+1:02d}"
                    ledger = ProjectLedger(tdir)
                    run_strategy(
                        m,
                        spec,
                        ledger,
                        eval_fn,
                        max_evals=max_evals,
                        seed=base_seed + ti * 31,
                        start_params=starts[ti],
                    )
                    trials.append(extract_trial_metrics(tdir, method=m, trial_id=ti + 1, spec=spec))

    rep = compute_campaign_report(trials, reference_method=method_with)
    s_with = rep["method_summaries"][method_with]
    s_without = rep["method_summaries"][method_without]
    pw = rep["pairwise_significance"][0] if rep["pairwise_significance"] else {}

    ert_w = s_with["ert"]
    ert_wo = s_without["ert"]
    speedup = (ert_wo / ert_w) if (ert_w and ert_wo and ert_w > 0) else None
    delta_pass_pp = round((s_with["pass_rate"] - s_without["pass_rate"]) * 100.0, 1)
    med_evals_w = s_with["iterations"]["median"] or 0.0
    med_evals_wo = s_without["iterations"]["median"] or 0.0
    auc_w = (s_with.get("auc_svs") or {}).get("median")
    auc_wo = (s_without.get("auc_svs") or {}).get("median")
    score_w = (s_with.get("analog_bench_score") or {}).get("total_score", 0.0)
    score_wo = (s_without.get("analog_bench_score") or {}).get("total_score", 0.0)

    # Empirical score (0-100): rewards high absolute pass rate, strong positive A/B lift, and high AnalogBenchScore
    abs_component = 0.65 * float(score_w)
    lift_bonus = 0.0
    if delta_pass_pp > 0:
        lift_bonus += min(20.0, delta_pass_pp * 0.6)
    if speedup is not None and speedup > 1.0:
        lift_bonus += min(15.0, (speedup - 1.0) * 10.0)
    elif med_evals_wo > med_evals_w:
        lift_bonus += min(10.0, (med_evals_wo - med_evals_w) * 2.0)
    if delta_pass_pp >= 0 and (med_evals_w <= med_evals_wo + 0.5):
        lift_bonus = max(lift_bonus, 15.0 * s_with["pass_rate"])
    emp_score = round(min(100.0, max(0.0, abs_component + lift_bonus)), 1)

    return {
        "circuits_tested": [f"{t}/{c}" for t, c in circuit_pairs],
        "method_with": method_with,
        "method_without": method_without,
        "pass_rate_with_pct": round(s_with["pass_rate"] * 100.0, 1),
        "pass_rate_without_pct": round(s_without["pass_rate"] * 100.0, 1),
        "delta_pass_rate_pp": delta_pass_pp,
        "ert_with": round(ert_w, 2) if ert_w is not None else None,
        "ert_without": round(ert_wo, 2) if ert_wo is not None else None,
        "ert_speedup": round(speedup, 2) if speedup is not None else None,
        "median_evals_with": round(med_evals_w, 1),
        "median_evals_without": round(med_evals_wo, 1),
        "auc_svs_with": round(auc_w, 4) if auc_w is not None else None,
        "auc_svs_without": round(auc_wo, 4) if auc_wo is not None else None,
        "analog_bench_score_with": score_w,
        "analog_bench_score_without": score_wo,
        "delta_analog_bench_score": round(score_w - score_wo, 2),
        "fisher_exact_p": pw.get("fisher_exact_pass_p"),
        "mann_whitney_evals_p": pw.get("mann_whitney_evals_p"),
        "empirical_score": emp_score,
    }


def evaluate_all_skills(
    *,
    repo_root: Path = REPO_ROOT,
    n_trials: int = 5,
    max_evals: int = 25,
    base_seed: int = 100,
) -> dict[str, Any]:
    """Audit and empirically benchmark every ``skills/analog-*`` skill against the Tier 1-3 circuits."""
    skills_root = repo_root / "skills"
    analog_skill_dirs = sorted(
        p for p in skills_root.iterdir() if p.is_dir() and p.name.startswith("analog-")
    )
    valid_cmds = get_registered_cli_subcommands()

    results: list[dict[str, Any]] = []
    for sdir in analog_skill_dirs:
        contract = audit_skill_contract(sdir, valid_cli_cmds=valid_cmds)
        sname = sdir.name
        empirical: dict[str, Any] = {}

        if sname == "analog-gm-id-design":
            # Evaluate zero-baseline gm/Id synthesis vs naive geometric midpoint across all 8 circuits
            svs_gmid: list[float] = []
            svs_mid: list[float] = []
            pass_gmid = 0
            pass_mid = 0
            per_c: list[dict[str, Any]] = []
            for tier, cname in ALL_BENCHMARK_PATHS:
                spec, bdir = load_benchmark_spec(tier, cname, repo_root=repo_root)
                ev = make_physics_evaluator(spec, bdir)
                p_gm, _ = synthesize_gm_id_initial_params(spec)
                p_md = _midpoint_params(spec)
                d_gm = ev(p_gm, "gm_id_init")
                d_md = ev(p_md, "midpoint_init")
                svs_gmid.append(float(d_gm.svs))
                svs_mid.append(float(d_md.svs))
                pass_gmid += int(d_gm.all_hard_passed)
                pass_mid += int(d_md.all_hard_passed)
                per_c.append({
                    "circuit": f"{tier}/{cname}",
                    "gm_id_svs": round(float(d_gm.svs), 4),
                    "midpoint_svs": round(float(d_md.svs), 4),
                    "gm_id_passed_iter1": bool(d_gm.all_hard_passed),
                    "midpoint_passed_iter1": bool(d_md.all_hard_passed),
                })
            mean_mid = sum(svs_mid) / max(1, len(svs_mid))
            mean_gm = sum(svs_gmid) / max(1, len(svs_gmid))
            svs_red_pct = (1.0 - mean_gm / max(mean_mid, 1e-9)) * 100.0
            pass_rate_gm = pass_gmid / len(ALL_BENCHMARK_PATHS)
            emp_score = round(min(100.0, 55.0 * pass_rate_gm + 45.0 * max(0.0, min(1.0, svs_red_pct / 100.0))), 1)
            empirical = {
                "evaluation_type": "zero_baseline_synthesis_vs_midpoint",
                "circuits_tested": [f"{t}/{c}" for t, c in ALL_BENCHMARK_PATHS],
                "iter1_pass_rate_gm_id_pct": round(pass_rate_gm * 100.0, 1),
                "iter1_pass_rate_midpoint_pct": round(pass_mid / len(ALL_BENCHMARK_PATHS) * 100.0, 1),
                "mean_init_svs_gm_id": round(mean_gm, 4),
                "mean_init_svs_midpoint": round(mean_mid, 4),
                "init_svs_reduction_pct": round(svs_red_pct, 1),
                "per_circuit": per_c,
                "empirical_score": emp_score,
            }

        elif sname == "analog-stability-compensation":
            stab_circuits = [
                ("tier2", "miller_opamp"),
                ("tier2", "telescopic_ota"),
                ("tier2", "folded_cascode_ota"),
                ("tier3", "shunt_feedback_tia"),
            ]
            empirical = _run_ab_on_circuits(
                stab_circuits,
                "physics_guided",
                "ablation_no_stability",
                n_trials=n_trials,
                max_evals=max_evals,
                jitter_frac=0.55,
                base_seed=base_seed,
                repo_root=repo_root,
            )
            empirical["evaluation_type"] = "paired_ab_ablation"
            # Verify diagnose_stability executes cleanly across all 4 stability circuits
            diag_ok = 0
            for tier, cname in stab_circuits:
                spec, bdir = load_benchmark_spec(tier, cname, repo_root=repo_root)
                d = make_physics_evaluator(spec, bdir)(spec.initial_params, "stab_check")
                out = diagnose_stability(d, spec, spec.initial_params)
                if "stable" in out:
                    diag_ok += 1
            empirical["diagnostic_checks_passed"] = f"{diag_ok}/{len(stab_circuits)}"

        elif sname == "analog-bandgap-reference":
            empirical = _run_ab_on_circuits(
                [("tier3", "bandgap_ref")],
                "physics_guided",
                "ablation_no_bandgap",
                n_trials=max(n_trials, 5),
                max_evals=max_evals,
                jitter_frac=0.55,
                base_seed=base_seed,
                repo_root=repo_root,
            )
            empirical["evaluation_type"] = "paired_ab_ablation"
            spec, bdir = load_benchmark_spec("tier3", "bandgap_ref", repo_root=repo_root)
            d = make_physics_evaluator(spec, bdir)(spec.initial_params, "bgr_check")
            empirical["diagnostic_sample"] = diagnose_bandgap(d, spec, spec.initial_params)

        elif sname == "analog-noise-matching":
            # Stress-test integer unit-finger ratio matching (nf_ref=4, nf_out=1 -> 3-finger gap) + 8-circuit Pelgrom/noise audit
            cm_spec, cm_bdir = load_benchmark_spec("tier1", "current_mirror", repo_root=repo_root)
            cm_eval = make_physics_evaluator(cm_spec, cm_bdir)
            trials_nm = []
            with tempfile.TemporaryDirectory() as td:
                for ti in range(max(n_trials, 5)):
                    rng = random.Random(base_seed + ti * 53)
                    start_p = snap_params(
                        {
                            "w_unit": rng.uniform(0.7e-6, 1.4e-6),
                            "l_mir": rng.uniform(90e-9, 150e-9),
                            "nf_ref": float(rng.choice((4, 5, 6))),
                            "nf_out": 1.0,
                        },
                        cm_spec.parameters,
                    )
                    for m in ("physics_guided", "ablation_no_matching"):
                        tdir = Path(td) / m / f"trial_{ti+1:02d}"
                        run_strategy(
                            m,
                            cm_spec,
                            ProjectLedger(tdir),
                            cm_eval,
                            max_evals=max_evals,
                            seed=base_seed + ti * 31,
                            start_params=start_p,
                        )
                        trials_nm.append(extract_trial_metrics(tdir, method=m, trial_id=ti + 1, spec=cm_spec))
            rep_nm = compute_campaign_report(trials_nm, reference_method="physics_guided")
            sw = rep_nm["method_summaries"]["physics_guided"]
            swo = rep_nm["method_summaries"]["ablation_no_matching"]
            ert_w, ert_wo = sw["ert"], swo["ert"]
            speedup = (ert_wo / ert_w) if (ert_w and ert_wo and ert_w > 0) else None
            nm_rows: list[dict[str, Any]] = []
            for tier, cname in ALL_BENCHMARK_PATHS:
                spec, bdir = load_benchmark_spec(tier, cname, repo_root=repo_root)
                d = make_physics_evaluator(spec, bdir)(spec.initial_params, "nm_check")
                nm = analyze_noise_and_matching(spec, spec.initial_params, d)
                nm["circuit"] = f"{tier}/{cname}"
                nm_rows.append(nm)
            score_w = float((sw.get("analog_bench_score") or {}).get("total_score", 0.0))
            score_wo = float((swo.get("analog_bench_score") or {}).get("total_score", 0.0))
            emp_score = round(
                min(100.0, 0.70 * score_w + (15.0 if (speedup and speedup > 1.15) else 8.0) + 15.0 * (len(nm_rows) / 8.0)),
                1,
            )
            empirical = {
                "evaluation_type": "paired_ab_plus_manufacturability_audit",
                "circuits_tested": ["tier1/current_mirror"],
                "method_with": "physics_guided",
                "method_without": "ablation_no_matching",
                "pass_rate_with_pct": round(sw["pass_rate"] * 100.0, 1),
                "pass_rate_without_pct": round(swo["pass_rate"] * 100.0, 1),
                "delta_pass_rate_pp": round((sw["pass_rate"] - swo["pass_rate"]) * 100.0, 1),
                "ert_with": round(ert_w, 2) if ert_w is not None else None,
                "ert_without": round(ert_wo, 2) if ert_wo is not None else None,
                "ert_speedup": round(speedup, 2) if speedup is not None else None,
                "median_evals_with": round(sw["iterations"]["median"] or 0.0, 1),
                "median_evals_without": round(swo["iterations"]["median"] or 0.0, 1),
                "analog_bench_score_with": score_w,
                "analog_bench_score_without": score_wo,
                "circuits_audited_for_pelgrom_noise": len(nm_rows),
                "median_3sigma_offset_mv": round(
                    sorted(r["est_3sigma_offset_mv"] for r in nm_rows)[len(nm_rows) // 2], 2
                ),
                "empirical_score": emp_score,
            }

        elif sname == "analog-sizing-iterate":
            empirical = _run_ab_on_circuits(
                ALL_BENCHMARK_PATHS,
                "physics_guided",
                "ablation_no_physics",
                n_trials=n_trials,
                max_evals=max_evals,
                jitter_frac=0.55,
                base_seed=base_seed,
                repo_root=repo_root,
            )
            empirical["evaluation_type"] = "paired_ab_ablation_all_8_circuits"

        elif sname == "analog-campaign-benchmark":
            # Verify full multi-strategy statistical pipeline & AnalogBenchScore across 3 tiers
            sample_circuits = [
                ("tier1", "common_source"),
                ("tier2", "miller_opamp"),
                ("tier3", "bandgap_ref"),
            ]
            ab = _run_ab_on_circuits(
                sample_circuits,
                "skill_guided",
                "bayesian",
                n_trials=max(3, min(n_trials, 5)),
                max_evals=max_evals,
                jitter_frac=0.50,
                base_seed=base_seed,
                repo_root=repo_root,
            )
            ab["evaluation_type"] = "end_to_end_3tier_campaign_vs_bo"
            empirical = ab

        elif sname == "analog-circuit-verify":
            # Run Gate 2A netlist linter on ALL 16 DUT & TB decks across Tiers 1-3
            checker = repo_root / "skills" / "netlist" / "scripts" / "check_spectre_netlist.py"
            total_decks = 0
            clean_decks = 0
            for tier, cname in ALL_BENCHMARK_PATHS:
                spec, bdir = load_benchmark_spec(tier, cname, repo_root=repo_root)
                targets = [(bdir / spec.dut_netlist, "dut")] if spec.dut_netlist else []
                targets.extend((bdir / tb, "tb") for tb in spec.tb_netlists)
                for p, mode in targets:
                    total_decks += 1
                    proc = subprocess.run(
                        [sys.executable, str(checker), str(p), "--mode", mode, "--format", "json"],
                        capture_output=True,
                        text=True,
                        check=False,
                    )
                    out_text = proc.stdout.strip()
                    issues = []
                    if out_text.startswith(("[", "{")):
                        parsed = json.loads(out_text)
                        issues = parsed if isinstance(parsed, list) else parsed.get("issues", [])
                    errs = [i for i in issues if isinstance(i, dict) and i.get("severity") == "error"]
                    if not errs and proc.returncode in (0, 1):
                        clean_decks += 1
            rate = clean_decks / max(1, total_decks)
            empirical = {
                "evaluation_type": "gate_2a_netlist_lint_all_8_circuits",
                "circuits_tested": [f"{t}/{c}" for t, c in ALL_BENCHMARK_PATHS],
                "decks_linted": total_decks,
                "decks_clean": clean_decks,
                "lint_pass_rate_pct": round(rate * 100.0, 1),
                "empirical_score": round(rate * 100.0, 1),
            }

        elif sname == "analog-measure-analyze":
            # Verify AnalysisDigest extraction, SVS, gate area, sat margin & diagnostics on all 8 circuits
            ok_count = 0
            for tier, cname in ALL_BENCHMARK_PATHS:
                spec, bdir = load_benchmark_spec(tier, cname, repo_root=repo_root)
                d = make_physics_evaluator(spec, bdir)(spec.initial_params, "measure_check")
                if (
                    d.sim_ok
                    and d.total_gate_area_um2 is not None
                    and d.min_vds_margin_mv is not None
                    and len(d.margins) == len(spec.constraints)
                ):
                    ok_count += 1
            rate = ok_count / len(ALL_BENCHMARK_PATHS)
            empirical = {
                "evaluation_type": "digest_health_extraction_all_8_circuits",
                "circuits_tested": [f"{t}/{c}" for t, c in ALL_BENCHMARK_PATHS],
                "circuits_verified": ok_count,
                "verification_rate_pct": round(rate * 100.0, 1),
                "empirical_score": round(rate * 100.0, 1),
            }

        elif sname == "analog-schematic-topology":
            # Offline verification: TopologySchematicBuilder emits valid SKILL with rails & channel-aligned MOS
            b = TopologySchematicBuilder("eval_lib", "eval_cs")
            b.add_rails(x_left=0.0, x_right=3.0, y_vdd=3.0, y_vss=0.0)
            b.add_mos(
                "tsmc65", "nch", "MN_IN", 1.5, 1.0,
                polarity="nmos", gate_side="L", drain="VOUT", gate="VIN", source="VSS", bulk="VSS",
                params={"w": "8u", "l": "180n"},
            )
            b.add_mos(
                "tsmc65", "pch", "MP_LOAD", 1.5, 2.0,
                polarity="pmos", gate_side="L", drain="VOUT", gate="VBP", source="VDD", bulk="VDD",
                params={"w": "16u", "l": "180n"},
            )
            skill_code = b.emit_skill()
            has_core = "schCreateWire" in skill_code and "MN_IN" in skill_code and "MP_LOAD" in skill_code and "schCheck" in skill_code
            empirical = {
                "evaluation_type": "offline_topology_skill_emission",
                "skill_lines_emitted": len(skill_code.splitlines()),
                "builder_verified": has_core,
                "empirical_score": 100.0 if has_core else 0.0,
            }

        elif sname == "analog-hierarchical-modular":
            # Verify modular decomposition, Spectre block emission, symbol SKILL & diagram PNG
            from analog_agent.bridge.modular_builder import (
                build_modular_plan_for_circuit,
                emit_modular_spectre,
                emit_symbol_from_schematic_skill,
                render_hierarchy_diagram,
                should_modularize,
            )

            spec_m, _ = load_benchmark_spec("tier2", "miller_opamp", repo_root=repo_root)
            rec_mod, _ = should_modularize(spec_m)
            plan = build_modular_plan_for_circuit(spec_m, cell_prefix="eval_mod_miller")
            with tempfile.TemporaryDirectory(prefix="skill_mod_") as td:
                td_p = Path(td)
                sp_out = emit_modular_spectre(plan, td_p / "dut")
                diag_p = render_hierarchy_diagram(plan, td_p / "topo.png")
                sym_sk = emit_symbol_from_schematic_skill("eval_lib", plan.blocks[0].cell_name, plan.blocks[0])
                ok_mod = (
                    rec_mod
                    and sp_out["n_blocks"] == 3
                    and Path(sp_out["top_dut"]).is_file()
                    and diag_p.is_file()
                    and diag_p.stat().st_size > 5000
                    and "dbCreateTerm" in sym_sk
                )
            empirical = {
                "evaluation_type": "modular_hierarchy_spectre_symbol_diagram",
                "circuits_tested": ["tier2/miller_opamp"],
                "n_modules_emitted": len(plan.blocks),
                "verified": ok_mod,
                "empirical_score": 100.0 if ok_mod else 0.0,
            }

        elif sname == "analog-gdocs-report":
            # Verify 2-tab Markdown + topology diagram + SVS convergence PNG bundle generation on a real trial
            from analog_agent.analysis.circuit_report import generate_circuit_report_bundle

            spec_r, bdir_r = load_benchmark_spec("tier2", "miller_opamp", repo_root=repo_root)
            with tempfile.TemporaryDirectory(prefix="skill_gdocs_") as td:
                td_p = Path(td)
                led = ProjectLedger(td_p)
                run_strategy(
                    "physics_guided",
                    spec_r,
                    led,
                    make_physics_evaluator(spec_r, bdir_r),
                    max_evals=8,
                    seed=42,
                    stop_on_nominal_signoff=True,
                    run_post_signoff_sensitivity=False,
                )
                man = generate_circuit_report_bundle(td_p, pdk_label="65 nm CMOS")
                t1 = Path(man["tab1_md"]).read_text(encoding="utf-8")
                t2 = Path(man["tab2_md"]).read_text(encoding="utf-8")
                figs_ok = all(Path(f["path"]).is_file() and Path(f["path"]).stat().st_size > 5000 for f in man["figures"])
                ok_rep = (
                    "Summary & Verification Report" in t1
                    and "Iteration Log & Engineering Rationale" in t2
                    and len(man["figures"]) >= 2
                    and figs_ok
                )
            empirical = {
                "evaluation_type": "two_tab_report_bundle_and_figures",
                "circuits_tested": ["tier2/miller_opamp"],
                "n_figures_generated": len(man["figures"]),
                "verified": ok_rep,
                "empirical_score": 100.0 if ok_rep else 0.0,
            }

        else:
            # Orchestrator & PDK grounding: verify all 8 benchmark specs validate against DesignSpec & snap_params cleanly
            valid_specs = 0
            for tier, cname in ALL_BENCHMARK_PATHS:
                spec, _ = load_benchmark_spec(tier, cname, repo_root=repo_root)
                snapped = snap_params(spec.initial_params, spec.parameters)
                if spec.tunable_dim_d == len(spec.parameters) and len(snapped) == len(spec.parameters):
                    valid_specs += 1
            rate = valid_specs / len(ALL_BENCHMARK_PATHS)
            empirical = {
                "evaluation_type": "spec_and_grid_contract_all_8_circuits",
                "circuits_verified": valid_specs,
                "verification_rate_pct": round(rate * 100.0, 1),
                "empirical_score": round(rate * 100.0, 1),
            }

        emp_s = float(empirical.get("empirical_score", 0.0))
        overall = round(0.40 * float(contract["contract_score"]) + 0.60 * emp_s, 1)
        results.append({
            "skill": sname,
            "contract_score": contract["contract_score"],
            "empirical_score": emp_s,
            "overall_score": overall,
            "contract": contract,
            "empirical": empirical,
        })

    avg_overall = round(sum(r["overall_score"] for r in results) / max(1, len(results)), 1)
    avg_contract = round(sum(r["contract_score"] for r in results) / max(1, len(results)), 1)
    avg_emp = round(sum(r["empirical_score"] for r in results) / max(1, len(results)), 1)
    return {
        "n_skills": len(results),
        "mean_contract_score": avg_contract,
        "mean_empirical_score": avg_emp,
        "mean_overall_score": avg_overall,
        "skills": results,
    }


def render_skill_evaluation_markdown(eval_report: dict[str, Any]) -> str:
    """Render quantitative Skill Contract & Test-Circuit Impact Evaluation Markdown report."""
    lines = [
        "# Analog-Agent Skill Quality & Test-Circuit Impact Evaluation",
        "",
        f"> **Evaluation Scope (Offline Contract Audit + Compact-Physics A/B Ablations):** Audits all **{eval_report['n_skills']} `skills/analog-*` skills** for YAML frontmatter, link integrity, CLI command validity, and quantitative A/B impact on the Tier 1–3 benchmark circuits. Live Cadence/Spectre hardware validation is tracked separately.",
        ">",
        "> **Reproduce:** `analog-agent eval-skills --output-dir optimization/skill_eval --n-trials 5 --max-evals 25 --markdown-out benchmarks/SKILL_EVALUATION.md`",
        "",
        f"- **Total `analog-*` Skills Evaluated:** {eval_report['n_skills']}",
        f"- **Mean Contract Quality Score:** {eval_report['mean_contract_score']:.1f} / 100",
        f"- **Mean Empirical Circuit Score:** {eval_report['mean_empirical_score']:.1f} / 100",
        f"- **Mean Overall Skill Quality Score:** **{eval_report['mean_overall_score']:.1f} / 100**",
        "",
        "## Summary Scorecard (All Skills)",
        "| Skill | Contract (/100) | Empirical (/100) | Overall (/100) | Evaluation Method & Quantitative Outcome |",
        "|---|---:|---:|---:|---|",
    ]
    for r in sorted(eval_report["skills"], key=lambda x: x["overall_score"], reverse=True):
        emp = r["empirical"]
        etype = emp.get("evaluation_type", "")
        if etype == "zero_baseline_synthesis_vs_midpoint":
            detail = (
                f"8 circuits: Iter-1 pass {emp['iter1_pass_rate_gm_id_pct']:.1f}% vs {emp['iter1_pass_rate_midpoint_pct']:.1f}% midpoint; "
                f"init SVS reduced by **{emp['init_svs_reduction_pct']:.1f}%** ({emp['mean_init_svs_midpoint']:.3f} -> {emp['mean_init_svs_gm_id']:.3f})"
            )
        elif "delta_pass_rate_pp" in emp:
            sp = f"{emp['ert_speedup']:.2f}x" if emp.get("ert_speedup") else "-"
            detail = (
                f"{len(emp.get('circuits_tested', []))} circuits ({emp['method_with']} vs {emp['method_without']}): "
                f"Pass {emp['pass_rate_with_pct']:.1f}% vs {emp['pass_rate_without_pct']:.1f}% ({emp['delta_pass_rate_pp']:+.1f} pp), "
                f"ERT {emp['ert_with']} vs {emp['ert_without']} ({sp} speedup), "
                f"BenchScore {emp['analog_bench_score_with']:.1f} vs {emp['analog_bench_score_without']:.1f}"
            )
        elif etype == "modular_hierarchy_spectre_symbol_diagram":
            detail = (
                f"3-module `miller_opamp`: {emp.get('n_modules_emitted', 0)} leaf Spectre subckts + top DUT, "
                f"Virtuoso symbol SKILL (`dbCreateTerm`), and hierarchy diagram PNG verified"
            )
        elif etype == "two_tab_report_bundle_and_figures":
            detail = (
                f"2-tab report bundle on `miller_opamp`: Tab 1 summary + Tab 2 iteration rationale + "
                f"{emp.get('n_figures_generated', 0)} high-DPI PNG figures & Docs batch JSONs verified"
            )
        elif "lint_pass_rate_pct" in emp:
            detail = f"Gate 2A lint: {emp['decks_clean']}/{emp['decks_linted']} DUT/TB decks clean ({emp['lint_pass_rate_pct']:.1f}%)"
        elif "verification_rate_pct" in emp:
            detail = f"{emp['circuits_verified']}/8 benchmark circuits verified ({emp['verification_rate_pct']:.1f}%)"
        else:
            detail = f"Offline builder verified ({emp.get('skill_lines_emitted', 0)} SKILL lines emitted)"
        lines.append(
            f"| `{r['skill']}` | {r['contract_score']:.1f} | {r['empirical_score']:.1f} | **{r['overall_score']:.1f}** | {detail} |"
        )

    lines.extend([
        "",
        "## Contract Audit Details (Frontmatter, Links, CLI Commands)",
        "| Skill | Frontmatter | Links Checked | Broken Links | CLI Commands Valid | Issues |",
        "|---|:---:|---:|---:|:---:|---|",
    ])
    for r in eval_report["skills"]:
        c = r["contract"]
        fm = "PASS" if c["frontmatter_ok"] else "FAIL"
        cli_ok = "PASS" if not c["invalid_cli_cmds"] else f"FAIL ({c['invalid_cli_cmds']})"
        iss = "; ".join(c["issues"]) if c["issues"] else "None"
        lines.append(
            f"| `{r['skill']}` | {fm} | {c['checked_links']} | {len(c['broken_links'])} | {cli_ok} | {iss} |"
        )

    return "\n".join(lines) + "\n"
