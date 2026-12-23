"""Inner-loop Spectre execution, remote-safe deck rendering, sensitivity probing, and numerical optimization."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import time
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Callable, Mapping, Sequence

import yaml

from analog_agent.circuits.current_mirror import analyze_current_mirror
from analog_agent.analysis.metrics import (
    analyze_generic_psf,
    detect_pareto_conflicts,
    load_and_run_custom_analyzer,
)
from analog_agent.bridge.pdk import format_eng, snap_params, snap_value
from analog_agent.schemas import AnalysisDigest, DesignSpec, ParameterSpec

_INCLUDE_RE = re.compile(r'^(\s*include\s+)(["\'])([^"\']+)\2(.*)$')
_PLACEHOLDER_MODEL_RE = re.compile(r"^\s*model\s+([A-Za-z_][A-Za-z0-9_]*)\s+(?:bsim4|bjt|mos)\b", re.IGNORECASE)


def load_model_overlay(
    overlay_path: str | Path,
) -> tuple[list[str], dict[str, str]]:
    """Load an NDA-safe local PDK model overlay YAML/JSON file.

    Schema::

        model_includes:
          - 'include "/path/to/pdk/models.scs" section=tt'
          - 'include "/path/to/pdk/models.scs" section=tt_bip'
        model_aliases:
          pnp_sub: pnp2

    Keeping this file outside git (e.g. under ``optimization/``) allows running
    portable benchmark decks against commercial foundry PDKs (TSMC65, SilTerra,
    etc.) without ever committing proprietary PDK paths or model text.
    """
    p = Path(overlay_path)
    if not p.is_file():
        raise FileNotFoundError(f"Model overlay file not found: {p}")
    raw_text = p.read_text(encoding="utf-8")
    data = json.loads(raw_text) if p.suffix.lower() == ".json" else yaml.safe_load(raw_text)
    if not isinstance(data, Mapping):
        return [], {}
    includes = [str(x).strip() for x in (data.get("model_includes") or []) if str(x).strip()]
    aliases = {
        str(k).strip(): str(v).strip()
        for k, v in (data.get("model_aliases") or {}).items()
        if str(k).strip() and str(v).strip()
    }
    return includes, aliases


def resolve_model_overlay(
    model_includes: Sequence[str] | None = None,
    model_aliases: Mapping[str, str] | None = None,
    overlay_path: str | Path | None = None,
) -> tuple[list[str], dict[str, str]]:
    """Resolve foundry model includes/aliases from explicit args or ``ANALOG_AGENT_MODEL_OVERLAY``."""
    inc: list[str] = []
    aliases: dict[str, str] = {}
    env_overlay = overlay_path or os.environ.get("ANALOG_AGENT_MODEL_OVERLAY")
    if env_overlay and Path(env_overlay).is_file():
        f_inc, f_aliases = load_model_overlay(env_overlay)
        inc.extend(f_inc)
        aliases.update(f_aliases)
    if model_includes:
        for item in model_includes:
            s = str(item).strip()
            if s:
                inc.append(s if s.lower().startswith("include ") else f'include "{s}"')
    if model_aliases:
        aliases.update({str(k): str(v) for k, v in model_aliases.items()})
    return list(dict.fromkeys(inc)), aliases


def _format_param_value(val: float, spec: ParameterSpec | None) -> str:
    if spec is not None and spec.kind == "int":
        return str(int(round(val)))
    return format_eng(val)


def _infer_project_dir(template_path: str | Path) -> Path | None:
    tp = Path(template_path).resolve()
    # Standard layout: <project>/netlist/runs/run_base.scs
    if tp.parent.name == "runs" and tp.parent.parent.name == "netlist":
        return tp.parent.parent.parent
    return tp.parent


def render_run_deck(
    template_path: str | Path,
    params: Mapping[str, float],
    param_specs: list[ParameterSpec],
    out_dir: str | Path,
    *,
    deck_name: str = "run.scs",
    extra_vars: Mapping[str, float] | None = None,
    model_includes: Sequence[str] | None = None,
    model_aliases: Mapping[str, str] | None = None,
) -> tuple[Path, list[Path], str]:
    """Render an immutable, self-contained run deck into *out_dir*.

    - Updates ``parameters ...`` assignments **in place** (respecting Spectre 21.1's
      eager dependent-parameter binding and broken ``-param X=Y`` flag).
    - Copies any local relative ``include "..."`` files (such as ``../dut/*.scs`` and
      ``../tb/*.scs``) into *out_dir* and rewrites their include lines to basenames so
      both local Spectre and remote SSH ``SpectreSimulator(include_files=...)`` work
      identically while leaving remote PDK model includes untouched.
    - Optionally applies an NDA-safe foundry PDK overlay (*model_includes* and
      *model_aliases*, or ``ANALOG_AGENT_MODEL_OVERLAY`` env var) to replace
      placeholder ``model nch/pch/pnp_sub`` cards strictly inside *out_dir*.

    Returns ``(run_deck_path, local_include_files, sha256_hex)``.
    """
    src = Path(template_path).resolve()
    if not src.is_file():
        raise FileNotFoundError(f"Spectre run deck template not found: {src}")
    dest_dir = Path(out_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)

    eff_includes, eff_aliases = resolve_model_overlay(model_includes, model_aliases)
    placeholder_names = {
        "nch",
        "pch",
        "pnp_sub",
        "nch_hvt",
        "nch_lvt",
        "nch_nat",
        "nch_25",
        "nch_nat25",
        *eff_aliases.keys(),
    }

    spec_map = {p.name: p for p in param_specs}
    snapped = snap_params(params, param_specs)
    merged_vars: dict[str, float] = dict(extra_vars or {})
    merged_vars.update(snapped)

    raw_text = src.read_text(encoding="utf-8", errors="replace")
    rendered_lines: list[str] = []
    staged_includes: list[Path] = []
    seen_includes: set[str] = set()
    in_params_block = False
    overlay_injected = False

    def _inject_overlay() -> None:
        nonlocal overlay_injected
        if eff_includes and not overlay_injected:
            rendered_lines.extend(eff_includes)
            overlay_injected = True

    for line in raw_text.splitlines():
        stripped = line.lstrip()
        if stripped.startswith("parameters ") or in_params_block:
            updated = line
            for name, val in merged_vars.items():
                formatted = _format_param_value(val, spec_map.get(name))
                updated = re.sub(
                    rf"(\b{re.escape(name)}\s*=\s*)([^\s\\]+)",
                    rf"\g<1>{formatted}",
                    updated,
                )
            rendered_lines.append(updated)
            in_params_block = updated.rstrip().endswith("\\")
            continue

        if eff_includes:
            m_mod = _PLACEHOLDER_MODEL_RE.match(line)
            if m_mod and m_mod.group(1) in placeholder_names:
                _inject_overlay()
                continue

        inc_match = _INCLUDE_RE.match(line)
        if inc_match:
            prefix, quote, raw_inc, suffix = inc_match.groups()
            inc_path = Path(raw_inc)
            resolved_local = (src.parent / inc_path).resolve() if not inc_path.is_absolute() else inc_path
            if resolved_local.is_file():
                _inject_overlay()
                staged_name = resolved_local.name
                staged_path = dest_dir / staged_name
                if staged_name not in seen_includes:
                    if eff_aliases:
                        inc_txt = resolved_local.read_text(encoding="utf-8", errors="replace")
                        for old_m, new_m in eff_aliases.items():
                            inc_txt = re.sub(rf"\b{re.escape(old_m)}\b", new_m, inc_txt)
                        staged_path.write_text(inc_txt, encoding="utf-8")
                    else:
                        shutil.copy2(resolved_local, staged_path)
                    staged_includes.append(staged_path)
                    seen_includes.add(staged_name)
                rendered_lines.append(f"{prefix}{quote}{staged_name}{quote}{suffix}")
                continue

        rendered_lines.append(line)

    _inject_overlay()
    rendered_text = "\n".join(rendered_lines) + "\n"
    deck_path = dest_dir / deck_name
    deck_path.write_text(rendered_text, encoding="utf-8")

    # Hash run deck + staged local includes for strict reproducibility
    h = hashlib.sha256()
    h.update(rendered_text.encode("utf-8"))
    for inc in sorted(staged_includes, key=lambda p: p.name):
        h.update(b"\0" + inc.name.encode("utf-8") + b"\0")
        h.update(inc.read_bytes())

    return deck_path, staged_includes, h.hexdigest()


def analyze_circuit_raw(
    raw_dir: str | Path,
    spec: DesignSpec,
    *,
    sim_ok: bool = True,
    project_dir: str | Path | None = None,
    params: Mapping[str, float] | None = None,
) -> AnalysisDigest:
    """Dispatch PSF analysis to custom ``measure.py``, current-mirror analyzer, or generic PSF toolkit."""
    proj_path = Path(project_dir) if project_dir is not None else None

    if spec.custom_analyzer:
        base_dir = proj_path or Path(raw_dir).parent
        return load_and_run_custom_analyzer(
            spec.custom_analyzer, base_dir, raw_dir, spec, sim_ok=sim_ok
        )

    if (
        proj_path is not None
        and (proj_path / "measure.py").is_file()
        and spec.circuit_type not in ("current_mirror_2t", "current_mirror_cascode")
    ):
        return load_and_run_custom_analyzer(
            "measure.py", proj_path, raw_dir, spec, sim_ok=sim_ok
        )

    if (
        spec.circuit_type in ("current_mirror_2t", "current_mirror_cascode")
        and not spec.metric_extractors
    ):
        return analyze_current_mirror(
            raw_dir, spec, sim_ok=sim_ok, params=params, project_dir=proj_path
        )

    return analyze_generic_psf(
        raw_dir, spec, sim_ok=sim_ok, params=params, project_dir=proj_path
    )


def evaluate_point(
    sim: Any,
    template_path: str | Path,
    spec: DesignSpec,
    params: Mapping[str, float],
    run_dir: str | Path,
    *,
    sim_mode: str = "ax",
    project_dir: str | Path | None = None,
    model_includes: Sequence[str] | None = None,
    model_aliases: Mapping[str, str] | None = None,
) -> tuple[Any, AnalysisDigest, str, Path]:
    """Render deck, run Spectre once, analyze PSF output, and return full results."""
    from virtuoso_bridge.spectre.runner import spectre_mode_args

    t_bridge_start = time.perf_counter()
    proj_dir = Path(project_dir) if project_dir is not None else _infer_project_dir(template_path)
    snapped = snap_params(params, spec.parameters)
    deck_path, include_files, sha256 = render_run_deck(
        template_path,
        snapped,
        spec.parameters,
        run_dir,
        extra_vars=spec.testbench_vars,
        model_includes=model_includes,
        model_aliases=model_aliases,
    )

    run_params: dict[str, Any] = {"spectre_args": spectre_mode_args(sim_mode)}
    if include_files:
        run_params["include_files"] = [str(p) for p in include_files]
    t_render_s = time.perf_counter() - t_bridge_start

    t_sim_start = time.perf_counter()
    sim_result: Any = None
    for attempt in range(2):
        try:
            sim_result = sim.run_simulation(str(deck_path), run_params)
        except Exception as exc:
            sim_result = SimpleNamespace(
                ok=False,
                errors=[f"Simulator exception: {exc}"],
                metadata={},
            )
        # Retry once on transient Windows filesystem lock during remote .raw download move
        errs_txt = " ".join(str(e) for e in (getattr(sim_result, "errors", None) or []))
        if getattr(sim_result, "ok", False) or attempt > 0 or (
            "WinError 5" not in errs_txt and "WinError 32" not in errs_txt
        ):
            break
        time.sleep(0.15)
    t_spectre_s = time.perf_counter() - t_sim_start

    t_analyze_start = time.perf_counter()
    raw_dir = (getattr(sim_result, "metadata", None) or {}).get("output_dir")
    if getattr(sim_result, "ok", False) and raw_dir:
        digest = analyze_circuit_raw(
            raw_dir, spec, sim_ok=True, project_dir=proj_dir, params=snapped
        )
    else:
        digest = analyze_circuit_raw(
            run_dir, spec, sim_ok=False, project_dir=proj_dir, params=snapped
        )
        errs = getattr(sim_result, "errors", None) or []
        if errs:
            digest.diagnostics.extend(errs[:5])
    t_bridge_s = t_render_s + (time.perf_counter() - t_analyze_start)
    digest.t_spectre_s = round(t_spectre_s, 6)
    digest.t_bridge_s = round(t_bridge_s, 6)
    if isinstance(getattr(sim_result, "metadata", None), dict):
        sim_result.metadata.setdefault("t_spectre_s", digest.t_spectre_s)
        sim_result.metadata.setdefault("t_bridge_s", digest.t_bridge_s)

    return sim_result, digest, sha256, deck_path


def evaluate_batch(
    sim: Any,
    template_path: str | Path,
    spec: DesignSpec,
    param_list: Sequence[Mapping[str, float]],
    batch_dir: str | Path,
    *,
    max_workers: int = 4,
    sim_mode: str = "ax",
    project_dir: str | Path | None = None,
    model_includes: Sequence[str] | None = None,
    model_aliases: Mapping[str, str] | None = None,
) -> list[tuple[Any, AnalysisDigest, str, Path]]:
    """Hands-free batch Spectre evaluation over multiple parameter points."""
    from virtuoso_bridge.spectre.runner import spectre_mode_args

    if not param_list:
        return []

    proj_dir = Path(project_dir) if project_dir is not None else _infer_project_dir(template_path)
    base_dir = Path(batch_dir)
    base_dir.mkdir(parents=True, exist_ok=True)
    mode_args = spectre_mode_args(sim_mode)

    staged: list[tuple[dict[str, float], Path, str, dict[str, Any], float]] = []
    for idx, raw_p in enumerate(param_list):
        t0 = time.perf_counter()
        snapped = snap_params(raw_p, spec.parameters)
        pt_dir = base_dir / f"pt_{idx:03d}"
        deck_path, inc_files, sha = render_run_deck(
            template_path,
            snapped,
            spec.parameters,
            pt_dir,
            extra_vars=spec.testbench_vars,
            model_includes=model_includes,
            model_aliases=model_aliases,
        )
        run_params: dict[str, Any] = {"spectre_args": list(mode_args)}
        if inc_files:
            run_params["include_files"] = [str(p) for p in inc_files]
        staged.append((snapped, deck_path, sha, run_params, time.perf_counter() - t0))

    tasks = [(deck_path, run_params) for _s, deck_path, _sha, run_params, _tr in staged]
    t_sim_start = time.perf_counter()
    if hasattr(sim, "run_parallel") and max_workers > 1 and len(tasks) > 1:
        try:
            sim_results = sim.run_parallel(tasks, max_workers=max(1, min(max_workers, len(tasks))))
        except Exception as exc:
            sim_results = [
                SimpleNamespace(ok=False, errors=[f"Batch simulator exception: {exc}"], metadata={})
                for _ in tasks
            ]
    else:
        sim_results = []
        for deck_path, run_params in tasks:
            try:
                sim_results.append(sim.run_simulation(str(deck_path), run_params))
            except Exception as exc:
                sim_results.append(
                    SimpleNamespace(ok=False, errors=[f"Simulator exception: {exc}"], metadata={})
                )
    per_pt_sim_s = (time.perf_counter() - t_sim_start) / max(1, len(tasks))

    outputs: list[tuple[Any, AnalysisDigest, str, Path]] = []
    for sim_res, (snapped, deck_path, sha, _rp, t_render_s) in zip(sim_results, staged):
        t_an = time.perf_counter()
        raw_dir = (getattr(sim_res, "metadata", None) or {}).get("output_dir")
        if getattr(sim_res, "ok", False) and raw_dir:
            digest = analyze_circuit_raw(
                raw_dir, spec, sim_ok=True, project_dir=proj_dir, params=snapped
            )
        else:
            digest = analyze_circuit_raw(
                deck_path.parent, spec, sim_ok=False, project_dir=proj_dir, params=snapped
            )
            errs = getattr(sim_res, "errors", None) or []
            if errs:
                digest.diagnostics.extend(errs[:5])
        digest.t_spectre_s = round(per_pt_sim_s, 6)
        digest.t_bridge_s = round(t_render_s + (time.perf_counter() - t_an), 6)
        outputs.append((sim_res, digest, sha, deck_path))

    return outputs


def build_perturbation_points(
    base_params: Mapping[str, float],
    param_specs: list[ParameterSpec],
    *,
    delta_frac: float = 0.15,
) -> list[tuple[str, float, float, dict[str, float]]]:
    """Generate one grid-snapped perturbation per free parameter."""
    snapped_base = snap_params(base_params, param_specs)
    points: list[tuple[str, float, float, dict[str, float]]] = []

    for p in param_specs:
        base_val = snapped_base.get(p.name, p.min_val)
        if p.kind == "int":
            cand = snap_value(base_val + 1.0, p)
            if cand == base_val:
                cand = snap_value(base_val - 1.0, p)
        else:
            step = max(abs(base_val) * delta_frac, p.grid or 0.0)
            cand = snap_value(base_val + step, p)
            if cand == base_val:
                cand = snap_value(base_val - step, p)

        if cand == base_val:
            continue

        pert = dict(snapped_base)
        pert[p.name] = cand
        points.append((p.name, base_val, cand, pert))
    return points


def run_sensitivity_probe(
    sim: Any,
    template_path: str | Path,
    spec: DesignSpec,
    base_params: Mapping[str, float],
    probe_dir: str | Path,
    *,
    delta_frac: float = 0.15,
    max_workers: int = 4,
    sim_mode: str = "ax",
    project_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Evaluate baseline + per-parameter perturbations concurrently via SpectrePool."""
    from virtuoso_bridge.spectre.runner import spectre_mode_args

    proj_dir = Path(project_dir) if project_dir is not None else _infer_project_dir(template_path)
    base_dir = Path(probe_dir)
    base_dir.mkdir(parents=True, exist_ok=True)

    snapped_base = snap_params(base_params, spec.parameters)
    perturbations = build_perturbation_points(snapped_base, spec.parameters, delta_frac=delta_frac)

    mode_args = spectre_mode_args(sim_mode)
    tasks: list[tuple[Path, dict[str, Any]]] = []
    labels: list[tuple[str, float, float, dict[str, float]]] = [
        ("__baseline__", 0.0, 0.0, snapped_base)
    ] + perturbations

    for idx, (pname, _bval, _pval, pdict) in enumerate(labels):
        sub_dir = base_dir / f"{idx:02d}_{pname}"
        deck_path, inc_files, _sha = render_run_deck(
            template_path,
            pdict,
            spec.parameters,
            sub_dir,
            extra_vars=spec.testbench_vars,
        )
        run_params: dict[str, Any] = {"spectre_args": list(mode_args)}
        if inc_files:
            run_params["include_files"] = [str(p) for p in inc_files]
        tasks.append((deck_path, run_params))

    results = sim.run_parallel(tasks, max_workers=max(1, min(max_workers, len(tasks))))
    digests: list[AnalysisDigest] = []
    for sim_res, (deck_path, _) in zip(results, tasks):
        raw_dir = (sim_res.metadata or {}).get("output_dir")
        if sim_res.ok and raw_dir:
            digests.append(analyze_circuit_raw(raw_dir, spec, sim_ok=True, project_dir=proj_dir))
        else:
            digests.append(analyze_circuit_raw(deck_path.parent, spec, sim_ok=False, project_dir=proj_dir))

    base_digest = digests[0]
    tracked_metrics = [c.metric for c in spec.constraints]
    if spec.objective_metric and spec.objective_metric not in tracked_metrics:
        tracked_metrics.append(spec.objective_metric)

    rows: list[dict[str, Any]] = []
    for (pname, bval, pval, _pdict), dig in zip(perturbations, digests[1:]):
        rel_dp = (pval - bval) / max(abs(bval), 1e-18)
        metric_deltas: dict[str, float | None] = {}
        elasticities: dict[str, float | None] = {}
        for m in tracked_metrics:
            m0 = base_digest.metrics.get(m)
            m1 = dig.metrics.get(m)
            if m0 is not None and m1 is not None:
                dm = m1 - m0
                metric_deltas[m] = dm
                if abs(m0) > 1e-18 and abs(rel_dp) > 1e-12:
                    elasticities[m] = (dm / abs(m0)) / rel_dp
                else:
                    elasticities[m] = None
            else:
                metric_deltas[m] = None
                elasticities[m] = None
        rows.append(
            {
                "param": pname,
                "base_val": bval,
                "perturbed_val": pval,
                "rel_delta_param": rel_dp,
                "sim_ok": dig.sim_ok,
                "score": dig.scalar_score,
                "score_delta": dig.scalar_score - base_digest.scalar_score,
                "metric_deltas": metric_deltas,
                "elasticities": elasticities,
            }
        )

    pareto_conflicts = detect_pareto_conflicts(rows, base_digest.margins)
    base_digest.pareto_conflicts = pareto_conflicts

    return {
        "baseline_params": snapped_base,
        "baseline_digest": base_digest.model_dump(mode="json"),
        "rows": rows,
        "pareto_conflicts": pareto_conflicts,
    }


def run_numerical_refine(
    eval_callback: Callable[[dict[str, float], str], float],
    spec: DesignSpec,
    start_params: Mapping[str, float],
    *,
    method: str = "coordinate",
    max_evals: int = 20,
) -> dict[str, Any]:
    """Run bounded numerical refinement using coordinate pattern search, scipy, or TuRBO."""
    param_specs = spec.parameters
    snapped_start = snap_params(start_params, param_specs)
    names = [p.name for p in param_specs]

    best_params = dict(snapped_start)
    best_score = eval_callback(best_params, f"{method}: initial checkpoint")
    eval_count = 1

    if method == "scipy":
        try:
            from scipy.optimize import minimize  # type: ignore[import-not-found]
        except ImportError as exc:
            raise RuntimeError(
                "scipy is not installed; install scipy or use --method coordinate"
            ) from exc

        # Optimize in normalized [0, 1] box so W, L, passives, and integer fingers scale evenly
        def _to_unit(pdict: Mapping[str, float]) -> list[float]:
            out = []
            for p in param_specs:
                span = max(p.max_val - p.min_val, 1e-18)
                out.append((pdict[p.name] - p.min_val) / span)
            return out

        def _from_unit(u: Any) -> dict[str, float]:
            raw = {}
            for val, p in zip(u, param_specs):
                clipped = min(max(float(val), 0.0), 1.0)
                raw[p.name] = p.min_val + clipped * (p.max_val - p.min_val)
            return snap_params(raw, param_specs)

        def _obj(u: Any) -> float:
            nonlocal eval_count, best_score, best_params
            if eval_count >= max_evals:
                return best_score
            cand = _from_unit(u)
            score = eval_callback(cand, f"scipy Nelder-Mead trial #{eval_count + 1}")
            eval_count += 1
            if score < best_score:
                best_score = score
                best_params = cand
            return score

        minimize(
            _obj,
            _to_unit(best_params),
            method="Nelder-Mead",
            options={"maxfev": max(1, max_evals - 1)},
        )
        return {"method": "scipy", "evals": eval_count, "best_score": best_score, "best_params": best_params}

    if method == "turbo":
        try:
            import numpy as np  # type: ignore[import-not-found]
            from turbo import Turbo1  # type: ignore[import-not-found]
        except ImportError as exc:
            raise RuntimeError(
                "TuRBO (numpy + torch + gpytorch + turbo) is not installed; "
                "use --method coordinate or install TuRBO per skills/optimizer/SKILL.md."
            ) from exc

        lb = np.array([p.min_val for p in param_specs], dtype=float)
        ub = np.array([p.max_val for p in param_specs], dtype=float)

        def _turbo_obj(x: Any) -> float:
            nonlocal eval_count, best_score, best_params
            raw = {name: float(val) for name, val in zip(names, x)}
            cand = snap_params(raw, param_specs)
            score = eval_callback(cand, f"TuRBO trial #{eval_count + 1}")
            eval_count += 1
            if score < best_score:
                best_score = score
                best_params = cand
            return float(score)

        n_init = min(max(2 * len(param_specs), 4), max(2, max_evals // 2))
        opt = Turbo1(f=_turbo_obj, lb=lb, ub=ub, n_init=n_init, max_evals=max(1, max_evals - 1), batch_size=1)
        opt.optimize()
        return {"method": "turbo", "evals": eval_count, "best_score": best_score, "best_params": best_params}

    # Zero-dependency coordinate pattern search (always available offline/online)
    step_frac = 0.25
    while eval_count < max_evals and step_frac >= 0.03:
        improved = False
        for p in param_specs:
            if eval_count >= max_evals:
                break
            cur = best_params[p.name]
            for sign in (1.0, -1.0):
                if eval_count >= max_evals:
                    break
                if p.kind == "int":
                    step = max(1.0, round(step_frac * 4))
                    cand_val = snap_value(cur + sign * step, p)
                else:
                    delta = max(abs(cur) * step_frac, p.grid or 0.0)
                    cand_val = snap_value(cur + sign * delta, p)
                if cand_val == cur:
                    continue
                cand = dict(best_params)
                cand[p.name] = cand_val
                score = eval_callback(
                    cand,
                    f"coordinate search step ({p.name}: {format_eng(cur)} -> {format_eng(cand_val)})",
                )
                eval_count += 1
                if score < best_score:
                    best_score = score
                    best_params = cand
                    improved = True
                    break
        if not improved:
            step_frac *= 0.5

    return {"method": "coordinate", "evals": eval_count, "best_score": best_score, "best_params": best_params}
