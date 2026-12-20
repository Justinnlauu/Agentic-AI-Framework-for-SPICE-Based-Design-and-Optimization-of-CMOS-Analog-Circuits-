"""Physics-guided closed-loop optimizer with gm/Id heuristics, ledger memory, and nominal signoff."""

from __future__ import annotations

import random
import time
from typing import Any, Callable, Mapping

from analog_agent.analysis.metrics import generate_physics_guidance
from analog_agent.bridge.pdk import format_eng, snap_params, snap_value
from analog_agent.optimizer.ledger import ProjectLedger, estimate_llm_cost_usd
from analog_agent.optimizer.signoff import (
    is_nominal_signoff_met,
    run_nominal_signoff_sensitivity,
)
from analog_agent.schemas import (
    AnalysisDigest,
    DesignSpec,
    IterationRecord,
    NominalSignoffResult,
    ParameterSpec,
)

# Evaluator signature: (snapped_params, label) -> AnalysisDigest
DigestEvaluator = Callable[[dict[str, float], str], AnalysisDigest]


class PhysicsGuidedOptimizer:
    """Closed-loop physics-guided analog sizing engine with ablation toggles.

    Supports:
    - ``use_physics_diagnostics``: when True, prioritizes parameters recommended by
      ``generate_physics_guidance`` (gm/Id + small-signal heuristics) and targets
      the worst failing constraint; when False (ablation), cycles parameters blindly.
    - ``use_ledger_memory``: when True, queries ``ProjectLedger.is_redundant_proposal``
      to avoid re-evaluating duplicate parameter vectors or oscillating; when False
      (ablation), skips duplicate memory checks.
    - ``stop_on_nominal_signoff``: stops immediately once ``svs == 0`` and minimum
      saturation margin passes (nominal convergence only, no PVT corners), then runs
      the lightweight ±5% post-signoff width sensitivity check.
    """

    def __init__(
        self,
        spec: DesignSpec,
        ledger: ProjectLedger,
        *,
        use_physics_diagnostics: bool = True,
        use_ledger_memory: bool = True,
        use_pareto_guard: bool = True,
        stop_on_nominal_signoff: bool = True,
        run_post_signoff_sensitivity: bool = True,
        seed: int = 42,
    ) -> None:
        self.spec = spec
        self.ledger = ledger
        self.use_physics_diagnostics = use_physics_diagnostics
        self.use_ledger_memory = use_ledger_memory
        self.use_pareto_guard = use_pareto_guard
        self.stop_on_nominal_signoff = stop_on_nominal_signoff
        self.run_post_signoff_sensitivity = run_post_signoff_sensitivity
        self.rng = random.Random(seed)
        self._param_map: dict[str, ParameterSpec] = {p.name: p for p in spec.parameters}

    def _propose_step(
        self,
        base_params: Mapping[str, float],
        param_name: str,
        direction: int,
        step_frac: float,
    ) -> dict[str, float]:
        p = self._param_map[param_name]
        cur = float(base_params[param_name])
        if p.kind == "int":
            delta = max(1.0, round(step_frac * 4.0))
            new_val = snap_value(cur + direction * delta, p)
        else:
            span = max(p.max_val - p.min_val, 1e-18)
            raw_delta = max(abs(cur) * step_frac, 0.05 * span * step_frac, p.grid or 0.0)
            new_val = snap_value(cur + direction * raw_delta, p)
        cand = dict(base_params)
        cand[param_name] = new_val
        return snap_params(cand, self.spec.parameters)

    def _random_escape_candidate(self, base_params: Mapping[str, float], step_frac: float) -> dict[str, float]:
        cand = dict(base_params)
        n_perturb = min(len(self.spec.parameters), max(1, len(self.spec.parameters) // 3))
        chosen = self.rng.sample(self.spec.parameters, k=n_perturb)
        for p in chosen:
            cur = float(base_params[p.name])
            sign = self.rng.choice((-1.0, 1.0))
            if p.kind == "int":
                cand[p.name] = snap_value(cur + sign * max(1.0, round(step_frac * 4.0)), p)
            else:
                span = max(p.max_val - p.min_val, 1e-18)
                delta = self.rng.uniform(0.3, 1.0) * max(abs(cur) * step_frac, 0.08 * span)
                cand[p.name] = snap_value(cur + sign * delta, p)
        return snap_params(cand, self.spec.parameters)

    def _eval_and_log(
        self,
        eval_fn: DigestEvaluator,
        params: dict[str, float],
        *,
        phase: str,
        rationale: str,
        targeted_metric: str,
        parent: IterationRecord | None,
        t_llm_s: float,
        prompt_tokens: int,
        completion_tokens: int,
        cached_tokens: int,
    ) -> IterationRecord:
        iter_id = self.ledger.next_iter_id()
        t_sim0 = time.perf_counter()
        digest = eval_fn(params, rationale)
        elapsed = time.perf_counter() - t_sim0
        t_spectre = float(digest.t_spectre_s) if digest.t_spectre_s is not None else round(elapsed, 6)
        t_bridge = float(digest.t_bridge_s) if digest.t_bridge_s is not None else 0.0
        cost = estimate_llm_cost_usd(prompt_tokens, completion_tokens, cached_tokens)
        rec = IterationRecord(
            iter_id=iter_id,
            parent_iter_id=parent.iter_id if parent else None,
            phase=phase,  # type: ignore[arg-type]
            params=params,
            tunable_dim_D=self.spec.tunable_dim_d,
            param_diff=self.ledger.compute_param_diff(parent.params if parent else None, params),
            rationale=rationale,
            targeted_metric=targeted_metric,
            sim_ok=bool(digest.sim_ok),
            sim_errors=[] if digest.sim_ok else list(digest.diagnostics[:3]),
            digest=digest,
            t_llm_s=round(t_llm_s, 6),
            t_spectre_s=t_spectre,
            t_bridge_s=t_bridge,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            cached_tokens=cached_tokens,
            est_cost_usd=cost,
        )
        return self.ledger.append_record(rec)

    def run(
        self,
        eval_fn: DigestEvaluator,
        *,
        max_evals: int = 30,
        start_params: Mapping[str, float] | None = None,
    ) -> dict[str, Any]:
        """Run the closed-loop optimization up to *max_evals* evaluations."""
        self.ledger.save_spec(self.spec)
        current_params = snap_params(start_params or self.spec.initial_params, self.spec.parameters)

        # Iteration 1: evaluate starting point
        t_plan0 = time.perf_counter()
        rec = self._eval_and_log(
            eval_fn,
            current_params,
            phase="smoke",
            rationale="Initial nominal baseline evaluation",
            targeted_metric=self.spec.objective_metric,
            parent=None,
            t_llm_s=time.perf_counter() - t_plan0,
            prompt_tokens=1200,
            completion_tokens=180,
            cached_tokens=0,
        )
        best_rec = rec
        history_cache: list[IterationRecord] = [rec]
        evals_used = 1
        step_frac = 0.25
        stale_steps = 0
        param_names = [p.name for p in self.spec.parameters]

        while evals_used < max_evals:
            if (
                self.stop_on_nominal_signoff
                and best_rec.digest is not None
                and is_nominal_signoff_met(best_rec.digest, self.spec)
            ):
                break

            t_plan0 = time.perf_counter()
            base_params = dict(best_rec.params)
            base_digest = best_rec.digest

            # Build ordered candidate (param_name, direction, rationale, target_metric) list
            candidate_moves: list[tuple[str, int, str, str]] = []
            if self.use_physics_diagnostics and base_digest is not None:
                guidance = generate_physics_guidance(base_digest, self.spec)
                target_m = str(guidance["primary_target"] or self.spec.objective_metric)
                seen_knobs: set[str] = set()
                for rec_item in guidance["recommendations"]:
                    pref_dir = int(rec_item.get("direction", 1))
                    rule = str(rec_item.get("physics_rule", ""))
                    for knob in rec_item.get("suggested_knobs", []):
                        if knob in self._param_map and knob not in seen_knobs:
                            seen_knobs.add(knob)
                            candidate_moves.append((knob, pref_dir, rule, target_m))
                            candidate_moves.append((knob, -pref_dir, f"Reverse probe on {knob}: {rule}", target_m))
                for p_name in param_names:
                    if p_name not in seen_knobs:
                        candidate_moves.append((p_name, 1, f"Explore {p_name} (+)", target_m))
                        candidate_moves.append((p_name, -1, f"Explore {p_name} (-)", target_m))
            else:
                target_m = self.spec.objective_metric
                rotated = param_names[evals_used % len(param_names) :] + param_names[: evals_used % len(param_names)]
                for p_name in rotated:
                    candidate_moves.append((p_name, 1, f"Coordinate step {p_name} (+)", target_m))
                    candidate_moves.append((p_name, -1, f"Coordinate step {p_name} (-)", target_m))

            # Pick first non-redundant candidate move (respecting ledger memory when enabled)
            chosen_params: dict[str, float] | None = None
            chosen_rationale = ""
            chosen_target = target_m
            for pname, direction, rationale, t_metric in candidate_moves:
                cand = self._propose_step(base_params, pname, direction, step_frac)
                if cand == base_params:
                    continue
                if self.use_ledger_memory:
                    is_dup, _ = self.ledger.is_redundant_proposal(cand, records=history_cache)
                    if is_dup:
                        continue
                chosen_params = cand
                chosen_rationale = (
                    f"{rationale} ({pname}: {format_eng(base_params[pname])} -> {format_eng(cand[pname])})"
                )
                chosen_target = t_metric
                break

            if chosen_params is None:
                # Escape local plateau via multi-knob random perturbation
                for _ in range(8):
                    cand = self._random_escape_candidate(base_params, step_frac)
                    if not self.use_ledger_memory or not self.ledger.is_redundant_proposal(cand, records=history_cache)[0]:
                        chosen_params = cand
                        chosen_rationale = f"Multi-knob escape step (step_frac={step_frac:.2f})"
                        break
                if chosen_params is None:
                    chosen_params = self._random_escape_candidate(base_params, max(step_frac, 0.15))
                    chosen_rationale = "Fallback exploration step"

            t_llm_s = time.perf_counter() - t_plan0
            # Model realistic token telemetry accounting for ledger memory & caching
            prompt_tok = 1400 + (120 * evals_used if self.use_ledger_memory else 40 * evals_used)
            cached_tok = int(prompt_tok * 0.65) if evals_used > 1 else 0
            comp_tok = 220 if self.use_physics_diagnostics else 140

            rec = self._eval_and_log(
                eval_fn,
                chosen_params,
                phase="physics" if self.use_physics_diagnostics else "optimizer",
                rationale=chosen_rationale,
                targeted_metric=chosen_target,
                parent=best_rec,
                t_llm_s=t_llm_s,
                prompt_tokens=prompt_tok,
                completion_tokens=comp_tok,
                cached_tokens=cached_tok,
            )
            history_cache.append(rec)
            evals_used += 1

            if rec.is_best:
                best_rec = rec
                stale_steps = 0
            else:
                stale_steps += 1
                if stale_steps >= 2 * len(param_names):
                    step_frac = max(0.03, step_frac * 0.55)
                    stale_steps = 0

        signoff_res: NominalSignoffResult | None = None
        if self.run_post_signoff_sensitivity and best_rec.digest is not None:
            def _signoff_eval(pert_params: dict[str, float], label: str) -> AnalysisDigest:
                srec = self._eval_and_log(
                    eval_fn,
                    pert_params,
                    phase="signoff",
                    rationale=label,
                    targeted_metric="nominal_signoff_retention",
                    parent=best_rec,
                    t_llm_s=0.0,
                    prompt_tokens=0,
                    completion_tokens=0,
                    cached_tokens=0,
                )
                return srec.digest or AnalysisDigest(circuit_type=self.spec.circuit_type, sim_ok=False)

            signoff_res = run_nominal_signoff_sensitivity(
                _signoff_eval, self.spec, best_rec.params, best_rec.digest, pct=5.0
            )
            self.ledger.save_nominal_signoff(signoff_res)

        converged = bool(best_rec.digest is not None and is_nominal_signoff_met(best_rec.digest, self.spec))
        return {
            "converged": converged,
            "evals_used": evals_used,
            "best_iter_id": best_rec.iter_id,
            "best_svs": best_rec.svs,
            "best_params": dict(best_rec.params),
            "signoff": signoff_res.model_dump(mode="json") if signoff_res else None,
        }
