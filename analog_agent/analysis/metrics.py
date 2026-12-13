"""Universal PSF ASCII measurement, role-aware DC OP analysis, and Pareto conflict detection.

Provides circuit-agnostic metric extraction across DC operating points, DC sweeps,
AC / STB frequency responses, transient / PRBS eye diagrams, integrated noise,
and safe composite Figure-of-Merit expressions—so ``analog-agent`` works on any
CMOS analog topology (OTAs, op-amps, TIAs, limiting amplifiers, comparators,
bandgaps, current mirrors) without editing core framework code.
"""

from __future__ import annotations

import ast
import importlib.util
import math
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

from analog_agent.schemas import (
    MOS_REGION_NAMES,
    AnalysisDigest,
    DesignSpec,
    DeviceRoleSpec,
    MetricExtractorSpec,
    SpecMargin,
    TransistorOP,
)

_SAFE_MATH_FUNCS: dict[str, Callable[..., float]] = {
    "abs": abs,
    "min": min,
    "max": max,
    "sqrt": math.sqrt,
    "log10": math.log10,
    "log": math.log,
    "exp": math.exp,
    "pow": pow,
}


def find_first_psf_file(raw_dir: str | Path, candidates: Sequence[str]) -> Path | None:
    """Locate the first existing PSF ASCII file matching any candidate name under *raw_dir*."""
    from virtuoso_bridge.spectre.parsers import _spectre_psf_scan_root

    scan_root = _spectre_psf_scan_root(Path(raw_dir))
    for name in candidates:
        p = scan_root / name
        if p.is_file():
            return p
    return None


def resolve_psf_key(data: Mapping[str, Any], key: str) -> str | None:
    """Resolve a PSF signal/branch name handling ``:``/``.`` and ``\\<``/``\\>`` escapes."""
    escaped_bus = key.replace("<", r"\<").replace(">", r"\>")
    variants = (
        key,
        key.replace(":", "."),
        key.replace(".", ":"),
        escaped_bus,
        escaped_bus.replace(":", "."),
    )
    for cand in variants:
        if cand in data:
            return cand
    return None


def _read_signal_scalar(data: Mapping[str, Any], expr: str) -> float | None:
    """Read a scalar signal (or differential ``SIG_P-SIG_N``) from PSF dict *data*."""
    from virtuoso_bridge.spectre.psf import scalar

    if "-" in expr and resolve_psf_key(data, expr) is None:
        lhs, rhs = expr.split("-", 1)
        v1 = _read_signal_scalar(data, lhs.strip())
        v2 = _read_signal_scalar(data, rhs.strip())
        return (v1 - v2) if (v1 is not None and v2 is not None) else None

    k = resolve_psf_key(data, expr)
    if k is None:
        return None
    try:
        val = float(scalar(data, k))
        return val if math.isfinite(val) else None
    except Exception:
        raw = data.get(k)
        if isinstance(raw, (int, float)) and not isinstance(raw, bool) and math.isfinite(float(raw)):
            return float(raw)
        return None


def _read_signal_vector(data: Mapping[str, Any], expr: str) -> list[complex] | None:
    """Read a numeric/complex waveform vector (or differential ``SIG_P-SIG_N``) from PSF *data*."""
    from virtuoso_bridge.spectre.psf import vector

    if "-" in expr and resolve_psf_key(data, expr) is None:
        lhs, rhs = expr.split("-", 1)
        v1 = _read_signal_vector(data, lhs.strip())
        v2 = _read_signal_vector(data, rhs.strip())
        if v1 is None or v2 is None or len(v1) != len(v2):
            return None
        return [complex(a) - complex(b) for a, b in zip(v1, v2)]

    k = resolve_psf_key(data, expr)
    if k is None:
        return None
    try:
        vec = vector(data, k)
        return [complex(x) for x in vec]
    except Exception:
        return None


# ---------------------------------------------------------------------------
# 1. Universal Role-Aware DC Operating-Point Extraction
# ---------------------------------------------------------------------------


def _discover_mos_prefixes(op_data: Mapping[str, Any]) -> list[str]:
    """Auto-discover MOS instance names from flattened ``dcOpInfo.info`` struct keys."""
    prefixes: list[str] = []
    seen: set[str] = set()
    for k in op_data:
        for sep in (":", "."):
            if k.endswith(f"{sep}region") or k.endswith(f"{sep}vdsat"):
                inst = k.rsplit(sep, 1)[0]
                if inst and inst not in seen:
                    seen.add(inst)
                    prefixes.append(inst)
    return prefixes


def _lookup_mos_field(op_data: Mapping[str, Any], inst_candidates: Sequence[str], field: str) -> float | None:
    for inst in inst_candidates:
        for key in (f"{inst}:{field}", f"{inst}.{field}"):
            if key in op_data:
                val = op_data[key]
                if isinstance(val, (int, float)) and not isinstance(val, bool) and math.isfinite(float(val)):
                    return float(val)
    return None


def extract_all_transistor_ops(
    op_data: Mapping[str, Any],
    device_roles: Sequence[DeviceRoleSpec] = (),
) -> tuple[list[TransistorOP], float | None, list[str]]:
    """Extract ``TransistorOP`` records and evaluate role legality across any MOS circuit."""
    discovered = _discover_mos_prefixes(op_data)
    role_map: dict[str, DeviceRoleSpec] = {r.inst: r for r in device_roles}

    # Build ordered list of (display_name, lookup_candidates, role_spec)
    targets: list[tuple[str, tuple[str, ...], DeviceRoleSpec | None]] = []
    matched_discovered: set[str] = set()

    for r in device_roles:
        suffix_matches = [
            d for d in discovered if d == r.inst or d.endswith(f".{r.inst}")
        ]
        for m in suffix_matches:
            matched_discovered.add(m)
        cands = tuple(dict.fromkeys([r.inst, *suffix_matches]))
        targets.append((r.inst, cands, r))

    for d in discovered:
        if d in matched_discovered:
            continue
        short = d.rsplit(".", 1)[-1]
        role = role_map.get(d) or role_map.get(short)
        targets.append((d, (d, short) if short != d else (d,), role))

    transistors: list[TransistorOP] = []
    sat_margins: list[float] = []
    diagnostics: list[str] = []

    for disp_name, cands, role in targets:
        region_f = _lookup_mos_field(op_data, cands, "region")
        region = int(round(region_f)) if region_f is not None else None
        region_name = MOS_REGION_NAMES.get(region, "unknown") if region is not None else "unknown"

        id_a = _lookup_mos_field(op_data, cands, "ids")
        if id_a is None:
            id_a = _lookup_mos_field(op_data, cands, "id")
        vgs_v = _lookup_mos_field(op_data, cands, "vgs")
        vth_v = _lookup_mos_field(op_data, cands, "vth")
        vds_v = _lookup_mos_field(op_data, cands, "vds")
        vdsat_v = _lookup_mos_field(op_data, cands, "vdsat")
        gm_s = _lookup_mos_field(op_data, cands, "gm")
        gds_s = _lookup_mos_field(op_data, cands, "gds")
        cgg_f = _lookup_mos_field(op_data, cands, "cgg")
        if cgg_f is None:
            cgg_f = _lookup_mos_field(op_data, cands, "cggbo")

        vov_v = (abs(vgs_v) - abs(vth_v)) if (vgs_v is not None and vth_v is not None) else None
        sat_margin_v = (abs(vds_v) - abs(vdsat_v)) if (vds_v is not None and vdsat_v is not None) else None
        gm_over_id = (
            abs(gm_s) / abs(id_a)
            if (gm_s is not None and id_a is not None and abs(id_a) > 1e-18)
            else None
        )
        intrinsic_gain = (
            abs(gm_s) / abs(gds_s)
            if (gm_s is not None and gds_s is not None and abs(gds_s) > 1e-18)
            else None
        )

        exp_reg = role.expected_region if role is not None else "saturation"
        min_margin_req = (
            role.min_sat_margin_v
            if (role is not None and role.min_sat_margin_v is not None)
            else (0.05 if exp_reg == "saturation" else None)
        )

        role_ok: bool | None = None
        if region is not None:
            if exp_reg == "any":
                role_ok = True
            elif exp_reg == "saturation":
                if sat_margin_v is not None:
                    sat_margins.append(sat_margin_v)
                margin_ok = True if (min_margin_req is None or sat_margin_v is None) else (sat_margin_v >= min_margin_req)
                role_ok = (region == 2) and margin_ok
                if region != 2:
                    diagnostics.append(
                        f"{disp_name} is in {region_name} (region={region}, Vds={vds_v}, Vdsat={vdsat_v}); "
                        "expected saturation (region=2)."
                    )
                elif not margin_ok and sat_margin_v is not None and min_margin_req is not None:
                    diagnostics.append(
                        f"{disp_name} has tight saturation margin ({sat_margin_v * 1e3:.1f} mV < {min_margin_req * 1e3:.0f} mV)."
                    )
            else:
                role_ok = region_name == exp_reg
                if not role_ok:
                    diagnostics.append(
                        f"{disp_name} is in {region_name} (region={region}); expected {exp_reg}."
                    )

        transistors.append(
            TransistorOP(
                inst=disp_name,
                region=region,
                region_name=region_name,
                expected_region=exp_reg,
                role_ok=role_ok,
                id_a=id_a,
                vgs_v=vgs_v,
                vth_v=vth_v,
                vov_v=vov_v,
                vds_v=vds_v,
                vdsat_v=vdsat_v,
                sat_margin_v=sat_margin_v,
                gm_s=gm_s,
                gds_s=gds_s,
                gm_over_id=gm_over_id,
                intrinsic_gain=intrinsic_gain,
                cgg_f=cgg_f,
            )
        )

    min_sat = min(sat_margins) if sat_margins else None
    return transistors, min_sat, diagnostics


# ---------------------------------------------------------------------------
# 2. AC / Bode / Stability & Transient / Eye-Diagram Waveform Helpers
# ---------------------------------------------------------------------------


def unwrap_phase_deg(complex_vec: Sequence[complex]) -> list[float]:
    """Compute continuous unwrapped phase in degrees from complex frequency samples."""
    if not complex_vec:
        return []
    raw_rad = [math.atan2(c.imag, c.real) for c in complex_vec]
    unwrapped = [raw_rad[0]]
    offset = 0.0
    for prev, cur in zip(raw_rad, raw_rad[1:]):
        diff = cur - prev
        if diff > math.pi:
            offset -= 2.0 * math.pi
        elif diff < -math.pi:
            offset += 2.0 * math.pi
        unwrapped.append(cur + offset)
    return [math.degrees(r) for r in unwrapped]


def extract_ac_bode(
    ac_data: Mapping[str, Any],
    signal: str,
    ref_signal: str | None = None,
) -> tuple[list[float], list[float], list[float]] | None:
    """Return ``(freqs_hz, mag_db, unwrapped_phase_deg)`` for *signal* (/ *ref_signal*)."""
    from virtuoso_bridge.spectre.psf import frequency_hz

    if "freq" not in ac_data:
        return None
    freqs = frequency_hz(dict(ac_data))
    out_vec = _read_signal_vector(ac_data, signal)
    if out_vec is None or len(out_vec) != len(freqs):
        return None
    if ref_signal:
        ref_vec = _read_signal_vector(ac_data, ref_signal)
        if ref_vec is None or len(ref_vec) != len(freqs):
            return None
        tf = [
            o / r if abs(r) > 1e-30 else complex(0.0, 0.0)
            for o, r in zip(out_vec, ref_vec)
        ]
    else:
        tf = out_vec

    mag_db = [20.0 * math.log10(max(abs(c), 1e-30)) for c in tf]
    phase_deg = unwrap_phase_deg(tf)
    return freqs, mag_db, phase_deg


def _interp_log_freq_crossing(
    freqs: Sequence[float],
    vals: Sequence[float],
    target: float,
    *,
    start_idx: int = 0,
) -> tuple[float, int, float] | None:
    """Find first downward crossing through *target* and return ``(f_cross, idx, frac)``."""
    for idx in range(max(1, start_idx + 1), len(vals)):
        y0, y1 = vals[idx - 1], vals[idx]
        if y0 >= target >= y1 and y0 > y1:
            f0, f1 = freqs[idx - 1], freqs[idx]
            frac = (y0 - target) / (y0 - y1)
            if f0 > 0 and f1 > 0:
                f_cross = f0 * ((f1 / f0) ** frac)
            else:
                f_cross = f0 + frac * (f1 - f0)
            return f_cross, idx, frac
    return None


def compute_eye_opening(
    t_vec: Sequence[float],
    v_vec: Sequence[float],
    *,
    ui_s: float,
    t_start_s: float = 0.0,
    v_th: float | None = None,
    n_bins: int = 64,
) -> tuple[float | None, float | None]:
    """Compute inner vertical eye height (V) and horizontal eye width (s) from a transient waveform."""
    if ui_s <= 0 or len(t_vec) < 8 or len(t_vec) != len(v_vec):
        return None, None

    # Slice after startup
    pts = [(t, v) for t, v in zip(t_vec, v_vec) if t >= t_start_s]
    if len(pts) < 8:
        return None, None

    t0 = pts[0][0]
    t_end = pts[-1][0]
    n_ui = int((t_end - t0) // ui_s)
    if n_ui < 2:
        return None, None

    ts = [p[0] for p in pts]
    vs = [p[1] for p in pts]
    thresh = v_th if v_th is not None else 0.5 * (max(vs) + min(vs))

    # Linear interpolator over monotonic ts
    cursor = 0
    n_pts = len(ts)

    def _sample(t_q: float) -> float:
        nonlocal cursor
        while cursor + 1 < n_pts and ts[cursor + 1] < t_q:
            cursor += 1
        if cursor + 1 >= n_pts:
            return vs[-1]
        ta, tb = ts[cursor], ts[cursor + 1]
        if tb <= ta:
            return vs[cursor]
        w = (t_q - ta) / (tb - ta)
        return vs[cursor] + w * (vs[cursor + 1] - vs[cursor])

    ones_traces: list[list[float]] = []
    zeros_traces: list[list[float]] = []
    mid_bin = n_bins // 2

    for ui_idx in range(n_ui):
        base_t = t0 + ui_idx * ui_s
        seg = [_sample(base_t + (b / n_bins) * ui_s) for b in range(n_bins)]
        if seg[mid_bin] >= thresh:
            ones_traces.append(seg)
        else:
            zeros_traces.append(seg)

    if not ones_traces or not zeros_traces:
        return None, None

    openings = [
        min(tr[b] for tr in ones_traces) - max(tr[b] for tr in zeros_traces)
        for b in range(n_bins)
    ]
    best_bin = max(range(n_bins), key=lambda b: openings[b])
    eye_h = openings[best_bin]
    if eye_h <= 0:
        return 0.0, 0.0

    # Contiguous positive eye opening around best_bin -> horizontal eye width
    left_b = float(best_bin)
    for b in range(best_bin, 0, -1):
        if openings[b - 1] <= 0:
            frac = openings[b] / max(openings[b] - openings[b - 1], 1e-18)
            left_b = b - frac
            break
    else:
        left_b = 0.0

    right_b = float(best_bin)
    for b in range(best_bin, n_bins - 1):
        if openings[b + 1] <= 0:
            frac = openings[b] / max(openings[b] - openings[b + 1], 1e-18)
            right_b = b + frac
            break
    else:
        right_b = float(n_bins)

    eye_w = max(0.0, (right_b - left_b) / n_bins * ui_s)
    return eye_h, eye_w


# ---------------------------------------------------------------------------
# 3. Safe Expression Evaluator for Composite FoMs
# ---------------------------------------------------------------------------


def eval_metric_expr(expr: str, metrics: Mapping[str, float | None]) -> float | None:
    """Safely evaluate a mathematical expression over extracted *metrics*."""

    def _eval_node(node: ast.AST) -> float:
        if isinstance(node, ast.Expression):
            return _eval_node(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return float(node.value)
        if isinstance(node, ast.Name):
            if node.id == "pi":
                return math.pi
            val = metrics.get(node.id)
            if val is None or not math.isfinite(val):
                raise ValueError(f"Metric {node.id!r} is unavailable")
            return float(val)
        if isinstance(node, ast.UnaryOp):
            operand = _eval_node(node.operand)
            if isinstance(node.op, ast.UAdd):
                return +operand
            if isinstance(node.op, ast.USub):
                return -operand
        if isinstance(node, ast.BinOp):
            left = _eval_node(node.left)
            right = _eval_node(node.right)
            if isinstance(node.op, ast.Add):
                return left + right
            if isinstance(node.op, ast.Sub):
                return left - right
            if isinstance(node.op, ast.Mult):
                return left * right
            if isinstance(node.op, ast.Div):
                if abs(right) < 1e-30:
                    raise ZeroDivisionError("Division by zero in metric expression")
                return left / right
            if isinstance(node.op, ast.Pow):
                return float(left ** right)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            fn = _SAFE_MATH_FUNCS.get(node.func.id)
            if fn is None:
                raise ValueError(f"Unsupported function {node.func.id!r}")
            args = [_eval_node(a) for a in node.args]
            return float(fn(*args))
        raise ValueError(f"Unsupported AST syntax in metric expression: {expr!r}")

    try:
        tree = ast.parse(expr, mode="eval")
        out = _eval_node(tree)
        return out if math.isfinite(out) else None
    except Exception:
        return None


# ---------------------------------------------------------------------------
# 4. Declarative Metric Extractor Execution & Constraint Scoring
# ---------------------------------------------------------------------------


def evaluate_constraints(
    metrics: Mapping[str, float | None],
    spec: DesignSpec,
) -> tuple[list[SpecMargin], bool, float, float]:
    """Compute signed SpecMargins, hard pass/fail, total violation, and scalar score."""
    margins: list[SpecMargin] = []
    all_hard_passed = True
    total_violation = 0.0

    for c in spec.constraints:
        actual = metrics.get(c.metric)
        if actual is None or not math.isfinite(actual):
            margins.append(
                SpecMargin(
                    metric=c.metric,
                    op=c.op,
                    actual=None,
                    target=c.target,
                    margin=None,
                    normalized_violation=10.0 * c.weight,
                    passed=False,
                    hard=c.hard,
                    unit=c.unit,
                )
            )
            if c.hard:
                all_hard_passed = False
            total_violation += 10.0 * c.weight
            continue

        denom = max(abs(c.target), 1e-12)
        if c.op == ">=":
            margin = actual - c.target
            passed = actual >= c.target - c.tolerance
            norm_viol = max(0.0, (c.target - actual) / denom)
        elif c.op == "<=":
            margin = c.target - actual
            passed = actual <= c.target + c.tolerance
            norm_viol = max(0.0, (actual - c.target) / denom)
        else:
            margin = c.tolerance - abs(actual - c.target)
            passed = abs(actual - c.target) <= c.tolerance
            norm_viol = max(0.0, (abs(actual - c.target) - c.tolerance) / denom)

        if c.hard and not passed:
            all_hard_passed = False
        total_violation += c.weight * (norm_viol ** 2)

        margins.append(
            SpecMargin(
                metric=c.metric,
                op=c.op,
                actual=actual,
                target=c.target,
                margin=margin,
                normalized_violation=norm_viol,
                passed=passed,
                hard=c.hard,
                unit=c.unit,
            )
        )

    obj_val = metrics.get(spec.objective_metric)
    if obj_val is None or not math.isfinite(obj_val):
        obj_term = 1.0
    else:
        obj_term = obj_val if spec.objective_sense == "min" else -obj_val
    scalar_score = 1e3 * total_violation + obj_term
    return margins, all_hard_passed, total_violation, scalar_score


def _run_one_extractor(
    ext: MetricExtractorSpec,
    psf_cache: dict[Path, dict[str, Any]],
    raw_path: Path,
    spec: DesignSpec,
    current_metrics: Mapping[str, float | None],
) -> float | None:
    from virtuoso_bridge.spectre.psf import read_psf_ascii

    def _load(default_candidates: tuple[str, ...]) -> dict[str, Any]:
        cands = (ext.analysis_file,) if ext.analysis_file else default_candidates
        fp = find_first_psf_file(raw_path, cands)
        if fp is None:
            return {}
        if fp not in psf_cache:
            psf_cache[fp] = read_psf_ascii(fp)
        return psf_cache[fp]

    opts = ext.options
    kind = ext.kind

    if kind == "expr":
        expr_str = str(opts.get("expr") or ext.signal)
        return eval_metric_expr(expr_str, current_metrics)

    if kind in ("dc_scalar", "dc_power_w"):
        dc_data = _load(("dcOp.dc", "dc.dc", "spectre.dc"))
        if not dc_data:
            return None
        if kind == "dc_scalar":
            val = _read_signal_scalar(dc_data, ext.signal)
            if val is not None and opts.get("abs", False):
                val = abs(val)
            return val
        # dc_power_w: vdd * |I_supply|
        vdd = float(opts.get("vdd_v", spec.vdd_v))
        branch = ext.signal or str(opts.get("supply_branch", "V_VDD:p"))
        i_sup = _read_signal_scalar(dc_data, branch)
        return (vdd * abs(i_sup)) if i_sup is not None else None

    if kind == "dc_swing_compliance_v":
        sw_data = _load(("dcSweep.dc", "sweep.dc"))
        if not sw_data:
            return None
        sw_key = str(opts.get("sweep_var", "dc"))
        v_vec_c = _read_signal_vector(sw_data, sw_key)
        y_vec_c = _read_signal_vector(sw_data, ext.signal)
        if not v_vec_c or not y_vec_c or len(v_vec_c) != len(y_vec_c):
            return None
        v_vec = [c.real for c in v_vec_c]
        y_vec = [abs(c.real) for c in y_vec_c]
        v_nom = float(opts.get("v_nom", spec.v_out_nom_v))
        tol_frac = float(opts.get("tol_pct", spec.compliance_tol_pct)) / 100.0
        nom_idx = min(range(len(v_vec)), key=lambda i: abs(v_vec[i] - v_nom))
        ref_y = y_vec[nom_idx]
        if ref_y <= 1e-18:
            return None
        for v_pt, y_pt in zip(v_vec, y_vec):
            if abs(y_pt - ref_y) / ref_y <= tol_frac:
                return v_pt
        return None

    if kind.startswith("ac_"):
        ac_data = _load(("ac.ac", "ac.ac.ac", "ac_zout.ac", "stb.stb", "loopgain.stb"))
        bode = extract_ac_bode(ac_data, ext.signal, ext.ref_signal)
        if bode is None:
            return None
        freqs, mag_db, phase_deg = bode
        if not freqs:
            return None

        # Reference midband or DC index
        ref_idx = 0
        if "f_eval_hz" in opts:
            f_eval = float(opts["f_eval_hz"])
            ref_idx = min(range(len(freqs)), key=lambda i: abs(freqs[i] - f_eval))
        elif opts.get("from_peak", False):
            ref_idx = max(range(len(mag_db)), key=lambda i: mag_db[i])

        if kind == "ac_gain_db":
            return mag_db[ref_idx]

        if kind == "ac_peaking_db":
            return max(0.0, max(mag_db[ref_idx:]) - mag_db[ref_idx])

        if kind == "ac_bw_3db_hz":
            target_db = mag_db[ref_idx] - 3.0102999566
            crossed = _interp_log_freq_crossing(freqs, mag_db, target_db, start_idx=ref_idx)
            return crossed[0] if crossed is not None else None

        if kind in ("ac_ugbw_hz", "ac_phase_margin_deg"):
            crossed = _interp_log_freq_crossing(freqs, mag_db, 0.0, start_idx=ref_idx)
            if crossed is None:
                return None
            f_ugbw, idx, frac = crossed
            if kind == "ac_ugbw_hz":
                return f_ugbw
            p_ugbw = phase_deg[idx - 1] + frac * (phase_deg[idx] - phase_deg[idx - 1])
            # Normalize relative to DC phase branch (0 deg or +/-180 deg)
            dc_branch = round(phase_deg[ref_idx] / 180.0) * 180.0
            delta_phase = p_ugbw - dc_branch
            return 180.0 + delta_phase

        if kind == "ac_group_delay_ripple_s":
            if len(freqs) < 3:
                return None
            f_min = float(opts.get("f_min_hz", freqs[0]))
            f_max = float(opts.get("f_max_hz", freqs[-1]))
            gd_vals: list[float] = []
            for i in range(1, len(freqs)):
                f_mid = 0.5 * (freqs[i - 1] + freqs[i])
                if f_min <= f_mid <= f_max and freqs[i] > freqs[i - 1]:
                    dphi_rad = math.radians(phase_deg[i] - phase_deg[i - 1])
                    dw = 2.0 * math.pi * (freqs[i] - freqs[i - 1])
                    gd_vals.append(-dphi_rad / dw)
            return (max(gd_vals) - min(gd_vals)) if len(gd_vals) >= 2 else None

    if kind.startswith("tran_"):
        tr_data = _load(("tran.tran.tran", "tran.tran"))
        if not tr_data:
            return None
        t_c = _read_signal_vector(tr_data, "time")
        v_c = _read_signal_vector(tr_data, ext.signal)
        if not t_c or not v_c or len(t_c) != len(v_c):
            return None
        t_all = [c.real for c in t_c]
        v_all = [c.real for c in v_c]
        t_start = float(opts.get("t_start_s", t_all[0]))
        t_stop = float(opts.get("t_stop_s", t_all[-1]))
        pairs = [(t, v) for t, v in zip(t_all, v_all) if t_start <= t <= t_stop]
        if len(pairs) < 2:
            return None
        ts = [p[0] for p in pairs]
        vs = [p[1] for p in pairs]

        if kind == "tran_pp":
            return max(vs) - min(vs)

        if kind == "tran_overshoot_pct":
            v0, vf = vs[0], vs[-1]
            step = vf - v0
            if abs(step) < 1e-12:
                return 0.0
            peak_exc = (max(vs) - vf) if step > 0 else (vf - min(vs))
            return max(0.0, peak_exc / abs(step) * 100.0)

        if kind == "tran_slew_rate_v_per_s":
            vmin, vmax = min(vs), max(vs)
            span = vmax - vmin
            if span < 1e-12:
                return 0.0
            v10 = vmin + 0.1 * span
            v90 = vmin + 0.9 * span
            edge = str(opts.get("edge", "rising"))
            t10: float | None = None
            t90: float | None = None
            if edge == "rising":
                for i in range(1, len(vs)):
                    if t10 is None and vs[i - 1] <= v10 <= vs[i] and vs[i] > vs[i - 1]:
                        t10 = ts[i - 1] + (v10 - vs[i - 1]) / (vs[i] - vs[i - 1]) * (ts[i] - ts[i - 1])
                    if t10 is not None and vs[i - 1] <= v90 <= vs[i] and vs[i] > vs[i - 1]:
                        t90 = ts[i - 1] + (v90 - vs[i - 1]) / (vs[i] - vs[i - 1]) * (ts[i] - ts[i - 1])
                        break
            else:
                for i in range(1, len(vs)):
                    if t90 is None and vs[i - 1] >= v90 >= vs[i] and vs[i - 1] > vs[i]:
                        t90 = ts[i - 1] + (vs[i - 1] - v90) / (vs[i - 1] - vs[i]) * (ts[i] - ts[i - 1])
                    if t90 is not None and vs[i - 1] >= v10 >= vs[i] and vs[i - 1] > vs[i]:
                        t10 = ts[i - 1] + (vs[i - 1] - v10) / (vs[i - 1] - vs[i]) * (ts[i] - ts[i - 1])
                        break
            if t10 is not None and t90 is not None and abs(t90 - t10) > 1e-21:
                return (0.8 * span) / abs(t90 - t10)
            return None

        if kind == "tran_settling_time_s":
            v0, vf = vs[0], vs[-1]
            step = abs(vf - v0)
            if step < 1e-12:
                return 0.0
            band = (float(opts.get("tol_pct", 1.0)) / 100.0) * step
            last_outside = ts[0]
            for t_pt, v_pt in zip(ts, vs):
                if abs(v_pt - vf) > band:
                    last_outside = t_pt
            return max(0.0, last_outside - ts[0])

        if kind in ("tran_eye_height_v", "tran_eye_width_s"):
            ui_s = float(opts["ui_s"])
            v_th_opt = float(opts["v_th"]) if "v_th" in opts else None
            eh, ew = compute_eye_opening(
                t_all, v_all, ui_s=ui_s, t_start_s=t_start, v_th=v_th_opt
            )
            return eh if kind == "tran_eye_height_v" else ew

    if kind == "noise_integrated_rms":
        from virtuoso_bridge.spectre.psf import frequency_hz

        ns_data = _load(("noise.noise", "noise.noise.noise"))
        if not ns_data or "freq" not in ns_data:
            return None
        freqs = frequency_hz(dict(ns_data))
        n_vec = _read_signal_vector(ns_data, ext.signal or "in")
        if n_vec is None or len(n_vec) != len(freqs):
            return None
        f_min = float(opts.get("f_min_hz", freqs[0]))
        f_max = float(opts.get("f_max_hz", freqs[-1]))
        # Spectre noise PSF stores either V/sqrt(Hz) or V^2/Hz depending on key; default assumes V/sqrt(Hz) unless squared=True
        is_psd = bool(opts.get("is_power_spectral_density", False))
        psd = [(abs(c) if is_psd else (abs(c) ** 2)) for c in n_vec]
        integ = 0.0
        for i in range(1, len(freqs)):
            f0, f1 = freqs[i - 1], freqs[i]
            if f1 <= f_min or f0 >= f_max:
                continue
            integ += 0.5 * (psd[i - 1] + psd[i]) * (min(f1, f_max) - max(f0, f_min))
        return math.sqrt(max(0.0, integ))

    return None


def analyze_generic_psf(
    raw_dir: str | Path,
    spec: DesignSpec,
    *,
    sim_ok: bool = True,
    extra_metrics: Mapping[str, float | None] | None = None,
    extra_diagnostics: Sequence[str] = (),
) -> AnalysisDigest:
    """Universal PSF analyzer driven by ``spec.device_roles`` and ``spec.metric_extractors``."""
    from virtuoso_bridge.spectre.psf import read_psf_ascii

    if not sim_ok:
        return AnalysisDigest(
            circuit_type=spec.circuit_type,
            sim_ok=False,
            all_hard_passed=False,
            total_violation=1e6,
            scalar_score=1e6,
            diagnostics=["Simulation failed (result.ok is False); metrics not extracted."],
        )

    raw_path = Path(raw_dir)
    psf_cache: dict[Path, dict[str, Any]] = {}

    # 1. Auto-discover and role-check MOS DC operating points
    op_merged: dict[str, Any] = {}
    for cands in (("dcOp.dc", "dc.dc", "spectre.dc"), ("dcOpInfo.info", "oppoint.info")):
        fp = find_first_psf_file(raw_path, cands)
        if fp is not None:
            psf_cache[fp] = read_psf_ascii(fp)
            op_merged.update(psf_cache[fp])

    transistors, min_sat_margin_v, diagnostics = extract_all_transistor_ops(
        op_merged, spec.device_roles
    )
    diagnostics.extend(extra_diagnostics)

    metrics: dict[str, float | None] = {}
    if min_sat_margin_v is not None:
        metrics["min_sat_margin_v"] = min_sat_margin_v
    if extra_metrics:
        metrics.update(extra_metrics)

    # 2. Run declarative extractors (non-expr first, then expr so FoMs see base metrics)
    base_exts = [e for e in spec.metric_extractors if e.kind != "expr"]
    expr_exts = [e for e in spec.metric_extractors if e.kind == "expr"]
    for ext in base_exts + expr_exts:
        metrics[ext.name] = _run_one_extractor(ext, psf_cache, raw_path, spec, metrics)

    margins, all_hard_passed, total_violation, scalar_score = evaluate_constraints(metrics, spec)
    return AnalysisDigest(
        circuit_type=spec.circuit_type,
        sim_ok=True,
        transistors=transistors,
        metrics=metrics,
        margins=margins,
        all_hard_passed=all_hard_passed,
        total_violation=total_violation,
        scalar_score=scalar_score,
        diagnostics=diagnostics,
    )


def load_and_run_custom_analyzer(
    analyzer_spec: str,
    project_dir: Path,
    raw_dir: str | Path,
    spec: DesignSpec,
    *,
    sim_ok: bool = True,
) -> AnalysisDigest:
    """Load a project-local ``measure.py[:func]`` plugin and return an ``AnalysisDigest``."""
    if ":" in analyzer_spec and not Path(analyzer_spec).drive:
        rel_path, func_name = analyzer_spec.rsplit(":", 1)
    else:
        rel_path, func_name = analyzer_spec, "analyze"

    mod_path = (project_dir / rel_path).resolve() if not Path(rel_path).is_absolute() else Path(rel_path)
    if not mod_path.is_file():
        raise FileNotFoundError(f"Custom analyzer script not found: {mod_path}")

    mod_spec = importlib.util.spec_from_file_location("analog_agent_custom_measure", mod_path)
    if mod_spec is None or mod_spec.loader is None:
        raise RuntimeError(f"Could not load module spec from {mod_path}")
    module = importlib.util.module_from_spec(mod_spec)
    mod_spec.loader.exec_module(module)

    fn = getattr(module, func_name, None)
    if not callable(fn):
        raise AttributeError(f"{mod_path} does not define a callable {func_name!r}")

    if not sim_ok:
        return analyze_generic_psf(raw_dir, spec, sim_ok=False)

    out = fn(Path(raw_dir), spec)
    if isinstance(out, AnalysisDigest):
        return out
    if isinstance(out, Mapping):
        # Allow measure.py to return either {"metric_a": 1.2, ...} or {"metrics": {...}, "diagnostics": [...]}
        if "metrics" in out and isinstance(out["metrics"], Mapping):
            extra_m = {str(k): v for k, v in out["metrics"].items()}
            extra_d = [str(x) for x in (out.get("diagnostics") or [])]
        else:
            extra_m = {str(k): v for k, v in out.items()}
            extra_d = []
        return analyze_generic_psf(
            raw_dir, spec, sim_ok=True, extra_metrics=extra_m, extra_diagnostics=extra_d
        )
    raise TypeError(
        f"Custom analyzer {mod_path}:{func_name} must return a dict of metrics or AnalysisDigest"
    )


# ---------------------------------------------------------------------------
# 5. Generalized Pareto Trade-Off / Topology Wall Detector
# ---------------------------------------------------------------------------


def detect_pareto_conflicts(
    sensitivity_rows: Sequence[Mapping[str, Any]],
    margins: Sequence[SpecMargin],
    *,
    min_elasticity: float = 0.05,
) -> list[str]:
    """Detect pairs of failing hard constraints that conflict across all sensitive parameters."""
    failed = [m for m in margins if m.hard and not m.passed and m.actual is not None]
    if len(failed) < 2 or not sensitivity_rows:
        return []

    def _desired_dir(m: SpecMargin) -> float:
        if m.op == ">=":
            return 1.0
        if m.op == "<=":
            return -1.0
        return 1.0 if (m.actual is not None and m.actual < m.target) else -1.0

    conflicts: list[str] = []
    for i in range(len(failed)):
        for j in range(i + 1, len(failed)):
            m1, m2 = failed[i], failed[j]
            d1, d2 = _desired_dir(m1), _desired_dir(m2)
            opposing_params: list[str] = []
            decoupled_params: list[str] = []

            for row in sensitivity_rows:
                elast = row.get("elasticities") or {}
                dm = row.get("metric_deltas") or {}
                dp = float(row.get("rel_delta_param") or 0.0)
                if abs(dp) < 1e-12:
                    continue
                e1 = elast.get(m1.metric)
                e2 = elast.get(m2.metric)
                # Fall back to sign of metric_delta / rel_delta_param when baseline was near zero
                s1 = e1 if e1 is not None else ((dm.get(m1.metric) or 0.0) / dp)
                s2 = e2 if e2 is not None else ((dm.get(m2.metric) or 0.0) / dp)

                active1 = abs(s1) >= min_elasticity
                active2 = abs(s2) >= min_elasticity
                if active1 and active2:
                    if (s1 * d1) * (s2 * d2) < 0:
                        opposing_params.append(str(row["param"]))
                    else:
                        decoupled_params.append(str(row["param"]))
                elif active1 or active2:
                    decoupled_params.append(str(row["param"]))

            if opposing_params and not decoupled_params:
                conflicts.append(
                    f"Pareto wall between failing specs '{m1.metric} {m1.op} {m1.target:g}' "
                    f"and '{m2.metric} {m2.op} {m2.target:g}': every sensitive parameter "
                    f"({', '.join(opposing_params)}) improves one while degrading the other. "
                    "Add an orthogonal tuning knob or escalate circuit topology."
                )
    return conflicts
