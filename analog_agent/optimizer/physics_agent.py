"""Physics- and skill-guided closed-loop optimizer with gm/Id, stability, bandgap, matching, and secant sensitivity."""

from __future__ import annotations

import math
import random
import time
from typing import Any, Callable, Mapping

from analog_agent.analysis.bandgap import propose_bandgap_moves
from analog_agent.analysis.gm_id import synthesize_gm_id_initial_params
from analog_agent.analysis.metrics import generate_physics_guidance
from analog_agent.analysis.stability import propose_stability_compensation_moves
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
    """Closed-loop physics- and skill-guided analog sizing engine with modular ablation toggles.

    Supports fine-grained component & skill ablations:
    - ``use_physics_diagnostics``: first-principles gm/Id & small-signal heuristics.
    - ``use_ledger_memory``: duplicate-proposal & oscillation guard via ``ProjectLedger``.
    - ``use_stability_skill``: ``analog-stability-compensation`` coupled Miller/cascode/TIA moves.
    - ``use_bandgap_skill``: ``analog-bandgap-reference`` analytical R_out trim & constant-Vref power scaling.
    - ``use_matching_skill``: ``analog-noise-matching`` integer finger ratio matching & area-aware sizing.
    - ``use_secant_sensitivity``: online trajectory-learned signed sensitivity & damped secant steps.
    - ``use_gm_id_init``: ``analog-gm-id-design`` first-principles initial/recovery point synthesis.
    - ``fom_polish_steps``: optional post-feasibility FoM/area refinement steps (default 0).
    """

    def __init__(
        self,
        spec: DesignSpec,
        ledger: ProjectLedger,
        *,
        use_physics_diagnostics: bool = True,
        use_ledger_memory: bool = True,
        use_pareto_guard: bool = True,
        use_stability_skill: bool = True,
        use_bandgap_skill: bool = True,
        use_matching_skill: bool = True,
        use_secant_sensitivity: bool = True,
        use_gm_id_init: bool = False,
        fom_polish_steps: int = 0,
        stop_on_nominal_signoff: bool = True,
        run_post_signoff_sensitivity: bool = True,
        seed: int = 42,
    ) -> None:
        self.spec = spec
        self.ledger = ledger
        self.use_physics_diagnostics = use_physics_diagnostics
        self.use_ledger_memory = use_ledger_memory
        self.use_pareto_guard = use_pareto_guard
        self.use_stability_skill = use_stability_skill
        self.use_bandgap_skill = use_bandgap_skill
        self.use_matching_skill = use_matching_skill
        self.use_secant_sensitivity = use_secant_sensitivity
        self.use_gm_id_init = use_gm_id_init
        self.fom_polish_steps = max(0, int(fom_polish_steps))
        self.stop_on_nominal_signoff = stop_on_nominal_signoff
        self.run_post_signoff_sensitivity = run_post_signoff_sensitivity
        self.rng = random.Random(seed)
        self._param_map: dict[str, ParameterSpec] = {p.name: p for p in spec.parameters}

    def _desired_metric_sign(self, metric_name: str, digest: AnalysisDigest | None) -> int:
        for c in self.spec.constraints:
            if c.metric == metric_name:
                if c.op == ">=":
                    return +1
                if c.op == "<=":
                    return -1
                if digest is not None and digest.metrics.get(metric_name) is not None:
                    return +1 if float(digest.metrics[metric_name]) < c.target else -1  # type: ignore[arg-type]
                return +1
        if metric_name == self.spec.objective_metric:
            return +1 if self.spec.objective_sense == "max" else -1
        return +1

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

    def _propose_secant_step(
        self,
        base_params: Mapping[str, float],
        param_name: str,
        target_metric: str,
        digest: AnalysisDigest,
        slope_dm_dp: float,
        step_frac: float,
    ) -> dict[str, float] | None:
        """Compute a damped Newton/secant step on *param_name* toward *target_metric*'s constraint target."""
        if abs(slope_dm_dp) < 1e-15:
            return None
        cur_m = digest.metrics.get(target_metric)
        tgt_c = next((c for c in self.spec.constraints if c.metric == target_metric), None)
        if cur_m is None or tgt_c is None:
            return None
        # Aim 10% past boundary for headroom
        if tgt_c.op == ">=":
            goal = tgt_c.target + max(0.05 * abs(tgt_c.target), 1e-6)
        elif tgt_c.op == "<=":
            goal = tgt_c.target - max(0.05 * abs(tgt_c.target), 1e-6)
        else:
            goal = tgt_c.target
        dm_needed = goal - float(cur_m)
        raw_dp = 0.85 * (dm_needed / slope_dm_dp)
        p = self._param_map[param_name]
        cur_p = float(base_params[param_name])
        max_dp = max(abs(cur_p) * max(step_frac * 2.2, 0.35), 0.15 * (p.max_val - p.min_val))
        min_dp = max(abs(cur_p) * 0.04, p.grid or 0.0)
        if abs(raw_dp) < min_dp:
            return None
        clamped_dp = math.copysign(min(abs(raw_dp), max_dp), raw_dp)
        new_val = snap_value(cur_p + clamped_dp, p)
        if abs(new_val - cur_p) <= 1e-15:
            return None
        cand = dict(base_params)
        cand[param_name] = new_val
        return snap_params(cand, self.spec.parameters)

    def _propose_matching_moves(
        self,
        digest: AnalysisDigest,
        base_params: Mapping[str, float],
    ) -> list[tuple[dict[str, float], str, str]]:
        """Propose unit-finger integer matching moves (`analog-noise-matching` skill)."""
        moves: list[tuple[dict[str, float], str, str]] = []
        failed = {m.metric for m in digest.margins if m.hard and not m.passed}
        if "ratio_error_pct" in failed and "nf_ref" in self._param_map and "nf_out" in self._param_map:
            nf_r = max(1, int(round(base_params["nf_ref"])))
            target_nf_o = snap_value(max(1.0, round(nf_r * self.spec.target_ratio)), self._param_map["nf_out"])
            if abs(target_nf_o - base_params["nf_out"]) >= 0.5:
                cand = dict(base_params)
                cand["nf_out"] = target_nf_o
                moves.append((
                    snap_params(cand, self.spec.parameters),
                    f"Matching skill: align integer finger ratio nf_out={int(target_nf_o)} to nf_ref={nf_r} * {self.spec.target_ratio:g}",
                    "ratio_error_pct",
                ))
        return moves

    def _update_secant_slopes(
        self,
        slopes: dict[tuple[str, str], float],
        prev_rec: IterationRecord,
        cur_rec: IterationRecord,
    ) -> None:
        if not prev_rec.sim_ok or not cur_rec.sim_ok or not prev_rec.digest or not cur_rec.digest:
            return
        changed = [
            k for k in cur_rec.params if abs(cur_rec.params[k] - prev_rec.params.get(k, cur_rec.params[k])) > 1e-15
        ]
        if len(changed) != 1:
            return
        knob = changed[0]
        dp = cur_rec.params[knob] - prev_rec.params[knob]
        if abs(dp) <= 1e-15:
            return
        for mname, v_cur in cur_rec.digest.metrics.items():
            v_prev = prev_rec.digest.metrics.get(mname)
            if v_cur is not None and v_prev is not None:
                slopes[(knob, mname)] = (float(v_cur) - float(v_prev)) / dp
        slopes[(knob, "__svs__")] = (float(cur_rec.digest.svs) - float(prev_rec.digest.svs)) / dp

    def _would_oscillate(
        self,
        cand: Mapping[str, float],
        history_cache: list[IterationRecord],
    ) -> bool:
        """Detect immediate single-knob sign-reversal oscillation against the last two records."""
        if len(history_cache) < 2:
            return False
        p_prev2 = history_cache[-2].params
        p_prev1 = history_cache[-1].params
        changed1 = [k for k in cand if abs(p_prev1.get(k, 0.0) - p_prev2.get(k, 0.0)) > 1e-12]
        changed2 = [k for k in cand if abs(cand[k] - p_prev1.get(k, 0.0)) > 1e-12]
        if len(changed1) == 1 and changed1 == changed2:
            k = changed1[0]
            d1 = p_prev1[k] - p_prev2[k]
            d2 = cand[k] - p_prev1[k]
            if d1 * d2 < 0:
                return True
        return False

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

    def _propose_fom_polish_candidate(
        self,
        base_params: Mapping[str, float],
        history_cache: list[IterationRecord],
        step_frac: float,
    ) -> tuple[dict[str, float], str, str] | None:
        """Propose an area-/power-efficient FoM polish move once nominal specs are already satisfied."""
        obj_m = self.spec.fom_definition.metric if self.spec.fom_definition else self.spec.objective_metric
        obj_sense = self.spec.fom_definition.sense if self.spec.fom_definition else self.spec.objective_sense
        # Prioritize power- and area-sensitive knobs to push FoM/Area Pareto frontier
        polish_order: list[tuple[str, int]] = []
        for p in self.spec.parameters:
            nl = p.name.lower()
            if nl in ("v_bn", "w_tail", "w_out_n", "w_bsink"):
                polish_order.append((p.name, -1))  # Lower quiescent current -> higher GBW/mW or lower power
            elif nl in ("v_bp", "r_ptat", "r_ctat", "r_out"):
                polish_order.append((p.name, +1))  # Higher PMOS Vbp or larger BGR R -> lower power
            elif nl == "c_c":
                polish_order.append((p.name, -1))  # Smaller Cc -> higher UGBW -> higher GBW/mW
            elif nl in ("w_in", "w_n_core"):
                polish_order.append((p.name, +1 if obj_sense == "max" else -1))
            elif nl.startswith("w_"):
                polish_order.append((p.name, -1))  # Trim excess gate area
        for pname, direction in polish_order:
            cand = self._propose_step(base_params, pname, direction, min(step_frac, 0.18))
            if cand == base_params:
                continue
            if self.use_ledger_memory and self.ledger.is_redundant_proposal(cand, records=history_cache)[0]:
                continue
            if self.use_ledger_memory and self._would_oscillate(cand, history_cache):
                continue
            return (
                cand,
                f"FoM/Area Pareto polish on {pname} ({format_eng(base_params[pname])} -> {format_eng(cand[pname])})",
                obj_m,
            )
        return None

    def run(
        self,
        eval_fn: DigestEvaluator,
        *,
        max_evals: int = 30,
        start_params: Mapping[str, float] | None = None,
    ) -> dict[str, Any]:
        """Run the closed-loop optimization up to *max_evals* evaluations."""
        self.ledger.save_spec(self.spec)
        if start_params is not None:
            current_params = snap_params(start_params, self.spec.parameters)
            init_rationale = "Initial nominal baseline evaluation"
        elif self.use_gm_id_init:
            current_params, _ = synthesize_gm_id_initial_params(self.spec)
            init_rationale = "gm/Id first-principles synthesized initial point"
        else:
            current_params = snap_params(self.spec.initial_params, self.spec.parameters)
            init_rationale = "Initial nominal baseline evaluation"

        # Iteration 1: evaluate starting point
        t_plan0 = time.perf_counter()
        rec = self._eval_and_log(
            eval_fn,
            current_params,
            phase="smoke",
            rationale=init_rationale,
            targeted_metric=self.spec.objective_metric,
            parent=None,
            t_llm_s=time.perf_counter() - t_plan0,
            prompt_tokens=1200,
            completion_tokens=180,
            cached_tokens=0,
        )
        best_rec = rec
        history_cache: list[IterationRecord] = [rec]
        secant_slopes: dict[tuple[str, str], float] = {}
        evals_used = 1
        step_frac = 0.25
        stale_steps = 0
        polish_used = 0
        gm_id_recovery_tried = False
        param_names = [p.name for p in self.spec.parameters]

        while evals_used < max_evals:
            signoff_ready = bool(
                best_rec.digest is not None and is_nominal_signoff_met(best_rec.digest, self.spec)
            )
            if signoff_ready and self.stop_on_nominal_signoff:
                if polish_used >= self.fom_polish_steps:
                    break

            t_plan0 = time.perf_counter()
            base_params = dict(best_rec.params)
            base_digest = best_rec.digest

            chosen_params: dict[str, float] | None = None
            chosen_rationale = ""
            chosen_target = self.spec.objective_metric

            # Post-feasibility FoM/Area Pareto polish when enabled
            if signoff_ready and polish_used < self.fom_polish_steps:
                polish_move = self._propose_fom_polish_candidate(base_params, history_cache, step_frac)
                if polish_move is not None:
                    chosen_params, chosen_rationale, chosen_target = polish_move
                    polish_used += 1
                else:
                    break

            # Priority 0: gm/Id synthesis recovery jump when starting severely outside spec (svs > 0.25)
            if (
                chosen_params is None
                and not signoff_ready
                and self.use_gm_id_init
                and not gm_id_recovery_tried
                and (base_digest is None or base_digest.svs > 0.25)
            ):
                gm_id_recovery_tried = True
                synth_params, _ = synthesize_gm_id_initial_params(self.spec)
                if not self.use_ledger_memory or not self.ledger.is_redundant_proposal(synth_params, records=history_cache)[0]:
                    chosen_params = synth_params
                    chosen_rationale = "gm/Id design skill: jump to first-principles synthesized operating point"
                    if base_digest is not None:
                        failed = sorted(
                            [m for m in base_digest.margins if m.hard and not m.passed],
                            key=lambda m: m.normalized_violation,
                            reverse=True,
                        )
                        if failed:
                            chosen_target = failed[0].metric

            # Priority 1: Coupled domain-skill moves (matching, bandgap, stability)
            if chosen_params is None and self.use_physics_diagnostics and base_digest is not None:
                skill_moves: list[tuple[dict[str, float], str, str]] = []
                if self.use_matching_skill:
                    skill_moves.extend(self._propose_matching_moves(base_digest, base_params))
                if self.use_bandgap_skill:
                    skill_moves.extend(propose_bandgap_moves(base_digest, self.spec, base_params, step_frac=step_frac))
                if self.use_stability_skill:
                    skill_moves.extend(
                        propose_stability_compensation_moves(base_digest, self.spec, base_params, step_frac=step_frac)
                    )
                for cand, rat, t_metric in skill_moves:
                    if cand == base_params:
                        continue
                    if self.use_ledger_memory and self.ledger.is_redundant_proposal(cand, records=history_cache)[0]:
                        continue
                    chosen_params = cand
                    chosen_rationale = rat
                    chosen_target = t_metric
                    break

            # Priority 2: Physics-guided & secant-sensitivity single-knob moves
            if chosen_params is None:
                candidate_moves: list[tuple[str, int, str, str, dict[str, float] | None]] = []
                if self.use_physics_diagnostics and base_digest is not None:
                    guidance = generate_physics_guidance(base_digest, self.spec)
                    target_m = str(guidance["primary_target"] or self.spec.objective_metric)
                    des_sign = self._desired_metric_sign(target_m, base_digest)
                    seen_knobs: set[str] = set()
                    reverse_moves: list[tuple[str, int, str, str, dict[str, float] | None]] = []

                    for rec_item in guidance["recommendations"]:
                        rec_target = str(rec_item.get("target_metric") or target_m)
                        rec_des = self._desired_metric_sign(rec_target, base_digest)
                        knob_dirs: Mapping[str, int] = rec_item.get("knob_directions") or {}
                        default_dir = int(rec_item.get("direction", 1))
                        rule = str(rec_item.get("physics_rule", ""))
                        for knob in rec_item.get("suggested_knobs", []):
                            if knob in self._param_map and knob not in seen_knobs:
                                seen_knobs.add(knob)
                                pref_dir = int(knob_dirs.get(knob, default_dir))
                                sec_cand: dict[str, float] | None = None
                                if self.use_secant_sensitivity:
                                    slope = secant_slopes.get((knob, rec_target))
                                    if slope is not None and abs(slope) > 1e-15:
                                        pref_dir = +1 if (slope * rec_des) > 0 else -1
                                        sec_cand = self._propose_secant_step(
                                            base_params, knob, rec_target, base_digest, slope, step_frac
                                        )
                                    else:
                                        svs_slope = secant_slopes.get((knob, "__svs__"))
                                        if svs_slope is not None and abs(svs_slope) > 1e-15:
                                            pref_dir = -1 if svs_slope > 0 else +1
                                candidate_moves.append((knob, pref_dir, rule, rec_target, sec_cand))
                                reverse_moves.append(
                                    (knob, -pref_dir, f"Reverse probe on {knob}: {rule}", rec_target, None)
                                )
                    # Try all primary-direction physics knobs BEFORE reverse probes (prevents oscillation!)
                    candidate_moves.extend(reverse_moves)
                    for p_name in param_names:
                        if p_name not in seen_knobs:
                            p_dir = 1
                            if self.use_secant_sensitivity:
                                svs_slope = secant_slopes.get((p_name, "__svs__"))
                                if svs_slope is not None and abs(svs_slope) > 1e-15:
                                    p_dir = -1 if svs_slope > 0 else +1
                                elif (p_name, target_m) in secant_slopes and abs(secant_slopes[(p_name, target_m)]) > 1e-15:
                                    p_dir = +1 if (secant_slopes[(p_name, target_m)] * des_sign) > 0 else -1
                            candidate_moves.append((p_name, p_dir, f"Explore {p_name}", target_m, None))
                            candidate_moves.append((p_name, -p_dir, f"Explore {p_name} (alt)", target_m, None))
                else:
                    target_m = self.spec.objective_metric
                    rotated = param_names[evals_used % len(param_names) :] + param_names[: evals_used % len(param_names)]
                    for p_name in rotated:
                        candidate_moves.append((p_name, 1, f"Coordinate step {p_name} (+)", target_m, None))
                    for p_name in rotated:
                        candidate_moves.append((p_name, -1, f"Coordinate step {p_name} (-)", target_m, None))

                # Pass A: prefer non-redundant AND non-oscillating moves
                fallback_non_dup: tuple[dict[str, float], str, str] | None = None
                for pname, direction, rationale, t_metric, sec_cand in candidate_moves:
                    cand = sec_cand if sec_cand is not None else self._propose_step(base_params, pname, direction, step_frac)
                    if cand == base_params:
                        continue
                    if self.use_ledger_memory:
                        is_dup, _ = self.ledger.is_redundant_proposal(cand, records=history_cache)
                        if is_dup:
                            continue
                    rat_full = f"{rationale} ({pname}: {format_eng(base_params[pname])} -> {format_eng(cand[pname])})"
                    if self.use_ledger_memory and self._would_oscillate(cand, history_cache):
                        if fallback_non_dup is None:
                            fallback_non_dup = (cand, rat_full, t_metric)
                        continue
                    chosen_params = cand
                    chosen_rationale = rat_full
                    chosen_target = t_metric
                    break

                if chosen_params is None and fallback_non_dup is not None:
                    chosen_params, chosen_rationale, chosen_target = fallback_non_dup

            if chosen_params is None:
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
            if self.use_secant_sensitivity:
                self._update_secant_slopes(secant_slopes, best_rec, rec)
                if len(history_cache) >= 1:
                    self._update_secant_slopes(secant_slopes, history_cache[-1], rec)
            history_cache.append(rec)
            evals_used += 1

            if rec.is_best:
                best_rec = rec
                stale_steps = 0
            else:
                stale_steps += 1
                if stale_steps >= max(4, len(param_names)):
                    step_frac = max(0.04, step_frac * 0.60)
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
            "best_digest": best_rec.digest,
            "signoff": signoff_res.model_dump(mode="json") if signoff_res else None,
        }
