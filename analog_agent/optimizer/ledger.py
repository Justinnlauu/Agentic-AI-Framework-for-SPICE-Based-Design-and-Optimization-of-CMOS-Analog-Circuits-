"""Append-only structured experiment ledger, checkpoint/rollback, and signoff dashboard export."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Mapping

import yaml

from analog_agent.bridge.pdk import format_eng
from analog_agent.schemas import DesignSpec, IterationRecord, NominalSignoffResult


TELEMETRY_KEYS: tuple[str, ...] = (
    "iter",
    "params",
    "tunable_dim_D",
    "metrics",
    "svs",
    "total_gate_area_um2",
    "min_vds_margin_mv",
    "passed_all_specs",
    "valid_sim",
    "targeted_metric",
    "t_llm_s",
    "t_spectre_s",
    "t_bridge_s",
    "prompt_tokens",
    "completion_tokens",
    "cached_tokens",
    "est_cost_usd",
)


def estimate_llm_cost_usd(
    prompt_tokens: int,
    completion_tokens: int,
    cached_tokens: int = 0,
    *,
    input_per_1m_usd: float = 2.50,
    cached_per_1m_usd: float = 0.625,
    output_per_1m_usd: float = 10.00,
) -> float:
    """Estimate USD cost for one LLM turn accounting for prompt caching."""
    uncached = max(0, int(prompt_tokens) - int(cached_tokens))
    cached = max(0, min(int(cached_tokens), int(prompt_tokens)))
    out_tok = max(0, int(completion_tokens))
    cost = (
        (uncached / 1e6) * input_per_1m_usd
        + (cached / 1e6) * cached_per_1m_usd
        + (out_tok / 1e6) * output_per_1m_usd
    )
    return round(cost, 8)


class ProjectLedger:
    """Manages spec, PDK profile, iterations.jsonl, and immutable run snapshots for one project."""

    def __init__(self, project_dir: str | Path) -> None:
        self.root = Path(project_dir)
        self.spec_path = self.root / "spec.yaml"
        self.pdk_path = self.root / "pdk_profile.json"
        self.ledger_path = self.root / "iterations.jsonl"
        self.runs_dir = self.root / "runs"
        self.raw_dir = self.root / "raw"
        self.signoff_dir = self.root / "signoff"
        self._dirs_ready = False
        self._records_cache: list[IterationRecord] | None = None
        self._ledger_sig: tuple[int, int] | None = None
        self._best_cache: IterationRecord | None = None
        self._spec_cache: DesignSpec | None = None
        self._spec_sig: tuple[int, int] | None = None

    def _file_sig(self, path: Path) -> tuple[int, int] | None:
        try:
            st = path.stat()
            return (st.st_mtime_ns, st.st_size)
        except OSError:
            return None

    def ensure_dirs(self) -> None:
        if self._dirs_ready and self.root.is_dir():
            return
        for d in (
            self.root,
            self.runs_dir,
            self.raw_dir,
            self.root / "netlist" / "dut",
            self.root / "netlist" / "tb",
            self.root / "netlist" / "runs",
        ):
            d.mkdir(parents=True, exist_ok=True)
        self._dirs_ready = True

    def save_spec(self, spec: DesignSpec) -> Path:
        self.ensure_dirs()
        self.spec_path.write_text(
            yaml.safe_dump(spec.model_dump(mode="json"), sort_keys=False),
            encoding="utf-8",
        )
        self._spec_cache = spec
        self._spec_sig = self._file_sig(self.spec_path)
        return self.spec_path

    def load_spec(self) -> DesignSpec:
        sig = self._file_sig(self.spec_path)
        if self._spec_cache is not None and sig is not None and sig == self._spec_sig:
            return self._spec_cache
        raw = yaml.safe_load(self.spec_path.read_text(encoding="utf-8"))
        spec = DesignSpec.model_validate(raw)
        self._spec_cache = spec
        self._spec_sig = sig
        return spec

    def load_records(self) -> list[IterationRecord]:
        sig = self._file_sig(self.ledger_path)
        if sig is None:
            self._records_cache = []
            self._ledger_sig = None
            self._best_cache = None
            return []
        if self._records_cache is not None and sig == self._ledger_sig:
            return list(self._records_cache)
        records: list[IterationRecord] = []
        for line in self.ledger_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            records.append(IterationRecord.model_validate_json(line))
        self._records_cache = records
        self._ledger_sig = sig
        cand_pool = [r for r in records if r.sim_ok and r.digest is not None and r.phase != "signoff"]
        if not cand_pool:
            cand_pool = [r for r in records if r.sim_ok and r.digest is not None]
        self._best_cache = min(cand_pool, key=self._effective_rank_key) if cand_pool else None
        return list(records)

    def next_iter_id(self) -> int:
        sig = self._file_sig(self.ledger_path)
        if self._records_cache is not None and sig == self._ledger_sig:
            return (self._records_cache[-1].iter_id + 1) if self._records_cache else 1
        records = self.load_records()
        return (records[-1].iter_id + 1) if records else 1

    def iter_dir(self, iter_id: int) -> Path:
        d = self.runs_dir / f"iter_{iter_id:03d}"
        d.mkdir(parents=True, exist_ok=True)
        return d

    @staticmethod
    def compute_param_diff(
        prev_params: Mapping[str, float] | None,
        new_params: Mapping[str, float],
    ) -> dict[str, dict[str, float | None]]:
        prev = prev_params or {}
        diff: dict[str, dict[str, float | None]] = {}
        for k in sorted(set(prev) | set(new_params)):
            old_v = prev.get(k)
            new_v = new_params.get(k)
            if old_v != new_v:
                diff[k] = {"before": old_v, "after": new_v}
        return diff

    @staticmethod
    def _rank_key(rec: IterationRecord) -> tuple[int, int, float, float, float]:
        """Lower tuple is better: sim_ok -> all_hard_passed -> svs (L1) -> total_violation (L2) -> scalar_score."""
        if not rec.sim_ok or rec.digest is None:
            return (1, 1, 1e9, 1e9, 1e9)
        return (
            0,
            0 if rec.digest.all_hard_passed else 1,
            rec.digest.svs,
            rec.digest.total_violation,
            rec.digest.scalar_score,
        )

    def _effective_rank_key(self, rec: IterationRecord) -> tuple[int, int, int, float, float, float]:
        """Rank records using PVT corner pass count and holistic PPA/headroom health tie-breaking when feasible."""
        b0, b1, b2, b3, b4 = self._rank_key(rec)
        pvt_pass = int((rec.metadata or {}).get("pvt_corners_passed", 0))
        if (
            rec.sim_ok
            and rec.digest is not None
            and rec.digest.all_hard_passed
            and (self._spec_cache is not None or self.spec_path.is_file())
        ):
            try:
                from analog_agent.analysis.holistic_health import holistic_utility_tiebreaker

                spec = self.load_spec()
                return (b0, b1, -pvt_pass, b2, b3, holistic_utility_tiebreaker(spec, rec.params, rec.digest))
            except Exception:
                return (b0, b1, -pvt_pass, b2, b3, b4)
        return (b0, b1, -pvt_pass, b2, b3, b4)

    def get_best_record(self) -> IterationRecord | None:
        sig = self._file_sig(self.ledger_path)
        if sig is None:
            return None
        if self._records_cache is not None and sig == self._ledger_sig:
            return self._best_cache
        records = self.load_records()
        cand_pool = [r for r in records if r.sim_ok and r.digest is not None and r.phase != "signoff"]
        if not cand_pool:
            cand_pool = [r for r in records if r.sim_ok and r.digest is not None]
        if not cand_pool:
            return None
        self._best_cache = min(cand_pool, key=self._effective_rank_key)
        return self._best_cache

    def get_record(self, iter_id: int) -> IterationRecord:
        for r in self.load_records():
            if r.iter_id == iter_id:
                return r
        raise KeyError(f"Iteration {iter_id} not found in {self.ledger_path}")

    def append_record(self, record: IterationRecord) -> IterationRecord:
        self.ensure_dirs()
        if (record.tunable_dim_D is None or record.tunable_dim_D == 0) and self.spec_path.is_file():
            try:
                spec = self.load_spec()
                record.tunable_dim_D = spec.tunable_dim_d
            except Exception:
                pass
        prior_best = self.get_best_record()
        if record.sim_ok and record.digest is not None and record.phase != "signoff":
            if prior_best is None or self._effective_rank_key(record) < self._effective_rank_key(prior_best):
                record.is_best = True
            else:
                record.is_best = False
        else:
            record.is_best = False

        with self.ledger_path.open("a", encoding="utf-8") as fh:
            fh.write(record.model_dump_json() + "\n")
            fh.flush()

        # Keep in-memory cache coherent in O(1)
        if self._records_cache is not None:
            self._records_cache.append(record)
        else:
            self._records_cache = [record]
        if record.is_best:
            self._best_cache = record
        self._ledger_sig = self._file_sig(self.ledger_path)

        # Also save a standalone JSON copy inside runs/iter_NNN/record.json
        rec_dir = self.iter_dir(record.iter_id)
        (rec_dir / "record.json").write_text(record.model_dump_json(indent=2), encoding="utf-8")
        return record

    def export_telemetry_rows(self) -> list[dict[str, Any]]:
        """Export standardized 17-field telemetry dictionaries for all logged iterations."""
        rows: list[dict[str, Any]] = []
        for r in self.load_records():
            dumped = r.model_dump(mode="json")
            rows.append({k: dumped.get(k) for k in TELEMETRY_KEYS})
        return rows

    def is_redundant_proposal(
        self,
        candidate_params: Mapping[str, float],
        *,
        rel_tol: float = 1e-4,
        abs_tol: float = 1e-12,
        records: list[IterationRecord] | None = None,
    ) -> tuple[bool, int | None]:
        """Check whether *candidate_params* repeats any previously evaluated point in ledger memory."""
        history = records if records is not None else self.load_records()
        for rec in history:
            if set(rec.params.keys()) != set(candidate_params.keys()):
                continue
            same = True
            for k, v_new in candidate_params.items():
                v_old = rec.params[k]
                if abs(v_new - v_old) > max(abs_tol, rel_tol * max(abs(v_new), abs(v_old))):
                    same = False
                    break
            if same:
                return True, rec.iter_id
        return False, None

    def summarize_trial_memory(self, *, last_k: int = 8) -> str:
        """Build a compact trial-history memory summary for physics-guided next-step decisions."""
        records = self.load_records()
        if not records:
            return "No prior iterations recorded."
        best = self.get_best_record()
        lines = [
            f"Total iterations: {len(records)}; best iter: {best.iter_id if best else 'none'} "
            f"(svs={best.svs if best else 'n/a'}, area={best.total_gate_area_um2 if best else 'n/a'} um^2)."
        ]
        for rec in records[-last_k:]:
            lines.append(
                f"  iter={rec.iter_id} phase={rec.phase} valid={rec.valid_sim} "
                f"pass={rec.passed_all_specs} svs={rec.svs} target={rec.targeted_metric or '-'} "
                f"diff={list(rec.param_diff.keys())}"
            )
        return "\n".join(lines)

    def save_nominal_signoff(self, result: NominalSignoffResult) -> Path:
        """Persist nominal signoff & ±5% sensitivity result for signoff dashboard and reporting."""
        preview_data = self.root / "preview" / "data"
        preview_data.mkdir(parents=True, exist_ok=True)
        out_path = preview_data / "nominal_signoff.json"
        out_path.write_text(result.model_dump_json(indent=2), encoding="utf-8")
        return out_path

    def rollback_params(self, *, iter_id: int | None = None) -> tuple[int, dict[str, float]]:
        """Return (source_iter_id, params) from a specific iteration or the best checkpoint."""
        target = self.get_record(iter_id) if iter_id is not None else self.get_best_record()
        if target is None:
            raise ValueError("No successful iteration available to roll back to.")
        return target.iter_id, dict(target.params)

    def _select_display_metrics(
        self, records: list[IterationRecord], *, max_cols: int = 5
    ) -> tuple[list[str], dict[str, str]]:
        """Select circuit-appropriate metric columns and units from spec.yaml or records."""
        cols: list[str] = []
        units: dict[str, str] = {}
        if self.spec_path.is_file():
            try:
                spec = self.load_spec()
                for c in spec.constraints:
                    if c.metric not in cols:
                        cols.append(c.metric)
                    if c.unit:
                        units[c.metric] = c.unit
                if spec.objective_metric and spec.objective_metric not in cols:
                    cols.append(spec.objective_metric)
            except Exception:
                pass
        if not cols:
            for r in reversed(records):
                if r.digest and r.digest.metrics:
                    cols = list(r.digest.metrics.keys())
                    break
        return cols[:max_cols], units

    @staticmethod
    def _format_metric_cell(metric: str, val: float | None, unit: str = "") -> str:
        if val is None:
            return "-"
        if metric.endswith("_pct") or unit == "%":
            return f"{val:.2f}%"
        if metric.endswith("_db") or unit.lower() in ("db", "dbohm"):
            return f"{val:.2f}dB"
        if metric.endswith("_deg") or unit.lower() == "deg":
            return f"{val:.1f}deg"
        return format_eng(val, sig_figs=3)

    def format_history_table(self, *, limit: int = 15) -> str:
        records = self.load_records()
        if not records:
            return "_No iterations logged yet._"
        best = self.get_best_record()
        best_id = best.iter_id if best else None
        tail = records[-limit:] if limit > 0 else records

        metric_cols, units = self._select_display_metrics(records)
        header_metrics = " | ".join(metric_cols)
        align_metrics = " | ".join("---:" for _ in metric_cols)
        if metric_cols:
            header = f"| Iter | Phase | OK | Pass | {header_metrics} | Score | Best | Rationale |"
            sep = f"|---:|---|:-:|:-:| {align_metrics} |---:|:-:|---|"
        else:
            header = "| Iter | Phase | OK | Pass | Score | Best | Rationale |"
            sep = "|---:|---|:-:|:-:|---:|:-:|---|"

        lines = [header, sep]
        for r in tail:
            d = r.digest
            m = d.metrics if d else {}
            m_cells = [
                self._format_metric_cell(col, m.get(col), units.get(col, ""))
                for col in metric_cols
            ]
            score_s = f"{d.scalar_score:.4g}" if d else "-"
            pass_s = "YES" if (d and d.all_hard_passed) else "NO"
            best_s = "*" if r.iter_id == best_id else ""
            rat = (r.rationale or "").replace("|", "/").replace("\n", " ")[:60]
            mid = (" " + " | ".join(m_cells) + " |") if m_cells else ""
            lines.append(
                f"| {r.iter_id} | {r.phase} | {'Y' if r.sim_ok else 'N'} | {pass_s} |"
                f"{mid} {score_s} | {best_s} | {rat} |"
            )
        return "\n".join(lines)

    def build_signoff_dashboard(self, *, title: str | None = None) -> Path:
        """Export ledger metrics into preview/data/ and render HTML signoff dashboard."""
        preview_data = self.root / "preview" / "data"
        preview_shots = self.root / "preview" / "shots"
        preview_data.mkdir(parents=True, exist_ok=True)
        preview_shots.mkdir(parents=True, exist_ok=True)

        records = self.load_records()
        sims_lines: list[str] = []
        err_lines: list[str] = []
        for r in records:
            sims_lines.append(
                json.dumps(
                    {
                        "netlist": r.artifacts.get("run_deck", f"iter_{r.iter_id:03d}/run.scs"),
                        "output_dir": r.artifacts.get("raw_dir", f"runs/iter_{r.iter_id:03d}"),
                        "ok": r.sim_ok,
                        "mode": r.sim_mode,
                        "iter_id": r.iter_id,
                        "phase": r.phase,
                        "all_hard_passed": bool(r.digest and r.digest.all_hard_passed),
                        "metrics": r.digest.metrics if r.digest else {},
                    }
                )
            )
            for err in r.sim_errors:
                err_lines.append(json.dumps({"iter_id": r.iter_id, "error": err}))

        (preview_data / "sims.jsonl").write_text("\n".join(sims_lines) + ("\n" if sims_lines else ""), encoding="utf-8")
        if err_lines:
            (preview_data / "errors.jsonl").write_text("\n".join(err_lines) + "\n", encoding="utf-8")

        # Export Markdown iteration summary for human review alongside signoff HTML
        (self.root / "HISTORY.md").write_text(
            f"# Iteration History — {self.root.name}\n\n" + self.format_history_table(limit=0) + "\n",
            encoding="utf-8",
        )

        # Invoke signoff dashboard builder scoped to this project's preview/
        from analog_agent.optimizer import signoff as signoff_mod

        self.signoff_dir.mkdir(parents=True, exist_ok=True)
        prev_preview = signoff_mod.PREVIEW
        prev_state = signoff_mod.STATE
        prev_notelog = signoff_mod.NOTELOG
        try:
            signoff_mod.PREVIEW = self.root / "preview"
            signoff_mod.STATE = preview_data / "signoff_state.json"
            signoff_mod.NOTELOG = preview_data / "errors.jsonl"
            signoff_mod.build(
                out=self.signoff_dir,
                title=title or f"Analog Design Review — {self.root.name}",
                wave=preview_data / "wave.json",
            )
        finally:
            signoff_mod.PREVIEW = prev_preview
            signoff_mod.STATE = prev_state
            signoff_mod.NOTELOG = prev_notelog

        return self.signoff_dir / "index.html"
