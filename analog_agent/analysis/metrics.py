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
import re
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

from analog_agent.schemas import (
    MOS_REGION_NAMES,
    AnalysisDigest,
    DesignSpec,
    DeviceRoleSpec,
    DiagnosticEntry,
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


_NON_MOS_PREFIXES = ("Q", "D", "R", "C", "L", "V", "I")


def _is_mos_instance(op_data: Mapping[str, Any], inst: str) -> bool:
    """Distinguish MOSFETs from BJTs/diodes (which also emit ``:region`` in Spectre ``dcOpInfo``)."""
    has_mos_key = any(
        f"{inst}{sep}{fld}" in op_data
        for sep in (":", ".")
        for fld in ("vdsat", "vds", "vgs", "vth", "gds")
    )
    if has_mos_key:
        return True
    has_bjt_key = any(
        f"{inst}{sep}{fld}" in op_data
        for sep in (":", ".")
        for fld in ("vbe", "vbc", "vce", "ic", "ib", "betaac", "betadc")
    )
    if has_bjt_key:
        return False
    leaf = inst.rsplit(".", 1)[-1].upper()
    return not leaf.startswith(_NON_MOS_PREFIXES)


def _discover_mos_prefixes(op_data: Mapping[str, Any]) -> list[str]:
    """Auto-discover MOS instance names from flattened ``dcOpInfo.info`` struct keys."""
    prefixes: list[str] = []
    seen: set[str] = set()
    for k in op_data:
        for sep in (":", "."):
            if k.endswith(f"{sep}region") or k.endswith(f"{sep}vdsat"):
                inst = k.rsplit(sep, 1)[0]
                if inst and inst not in seen and _is_mos_instance(op_data, inst):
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


def _is_saturation_region(
    region: int | None,
    id_a: float | None,
    sat_margin_v: float | None,
    min_margin_req: float | None,
) -> bool:
    """Return True for valid CMOS saturation: strong inversion (2) or conducting weak-inversion saturation (3)."""
    if region == 2:
        return True
    if region == 3:
        conducting = (id_a is None) or (abs(id_a) > 1e-11)
        margin_ok = (
            True
            if (min_margin_req is None or sat_margin_v is None)
            else (sat_margin_v >= min_margin_req)
        )
        return conducting and margin_ok
    return False


def _match_discovered_mos(discovered: Sequence[str], target_inst: str, op_data: Mapping[str, Any]) -> list[str]:
    """Match a schematic/role MOS name against discovered Spectre OP prefixes.

    Supports:
    - exact match: ``M_REF`` -> ``M_REF``
    - hierarchical DUT prefix: ``M_REF`` -> ``I_MIRROR.M_REF``
    - subcircuit-wrapped commercial PDK macro-models (SilTerra ``.mint``, TSMC ``.m1``,
      GF/SkyWater wrappers): ``M_REF`` -> ``I_MIRROR.M_REF.mint`` or ``M_REF.m1``
    """
    target_parts = tuple(p for p in target_inst.split(".") if p)
    if not target_parts:
        return []
    n = len(target_parts)
    ranked: list[tuple[int, int, float, str]] = []
    for cand in discovered:
        parts = tuple(p for p in cand.split(".") if p)
        if len(parts) < n:
            continue
        match_rank: int | None = None
        if parts == target_parts:
            match_rank = 0
        elif parts[-n:] == target_parts:
            match_rank = 1
        else:
            for idx in range(len(parts) - n):
                if parts[idx : idx + n] == target_parts:
                    match_rank = 2
                    break
        if match_rank is None:
            continue
        # Prefer primary core MOS (highest |ids| / gm) if a PDK macro wraps multiple MOS devices.
        id_val = _lookup_mos_field(op_data, (cand,), "ids")
        if id_val is None:
            id_val = _lookup_mos_field(op_data, (cand,), "id")
        gm_val = _lookup_mos_field(op_data, (cand,), "gm")
        strength = abs(id_val) if id_val is not None else (abs(gm_val) * 1e-3 if gm_val is not None else 0.0)
        ranked.append((match_rank, len(parts), -strength, cand))
    ranked.sort()
    return [item[3] for item in ranked]


def extract_all_transistor_ops(
    op_data: Mapping[str, Any],
    device_roles: Sequence[DeviceRoleSpec] = (),
    *,
    default_min_sat_margin_v: float = 0.05,
) -> tuple[list[TransistorOP], float | None, list[str]]:
    """Extract ``TransistorOP`` records and evaluate role legality across any MOS circuit."""
    discovered = _discover_mos_prefixes(op_data)
    role_map: dict[str, DeviceRoleSpec] = {r.inst: r for r in device_roles}

    # Build ordered list of (display_name, lookup_candidates, role_spec)
    targets: list[tuple[str, tuple[str, ...], DeviceRoleSpec | None]] = []
    matched_discovered: set[str] = set()

    for r in device_roles:
        matches = _match_discovered_mos(discovered, r.inst, op_data)
        for m in matches:
            matched_discovered.add(m)
        cands = tuple(dict.fromkeys([r.inst, *matches]))
        targets.append((r.inst, cands, r))

    for d in discovered:
        if d in matched_discovered:
            continue
        parts = d.split(".")
        short = parts[-1]
        role = role_map.get(d) or role_map.get(short)
        if role is None:
            for seg in reversed(parts[:-1]):
                if seg in role_map:
                    role = role_map[seg]
                    break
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
        w_m = _lookup_mos_field(op_data, cands, "weff")
        if w_m is None:
            w_m = _lookup_mos_field(op_data, cands, "w")
        l_m = _lookup_mos_field(op_data, cands, "leff")
        if l_m is None:
            l_m = _lookup_mos_field(op_data, cands, "l")
        nf_f = _lookup_mos_field(op_data, cands, "nf")
        m_f = _lookup_mos_field(op_data, cands, "m")
        nf_int = int(round(nf_f)) if nf_f is not None and nf_f > 0 else None
        m_int = int(round(m_f)) if m_f is not None and m_f > 0 else None
        gate_area_um2 = (
            w_m * l_m * float(m_int or 1) * 1e12
            if (w_m is not None and l_m is not None and w_m > 0 and l_m > 0)
            else None
        )

        vov_v = (abs(vgs_v) - abs(vth_v)) if (vgs_v is not None and vth_v is not None) else None
        sat_margin_v = (abs(vds_v) - abs(vdsat_v)) if (vds_v is not None and vdsat_v is not None) else None
        if sat_margin_v is None:
            sat_margin_v = _lookup_mos_field(op_data, cands, "vsat_marg")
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
            else (default_min_sat_margin_v if exp_reg == "saturation" else None)
        )

        role_ok: bool | None = None
        if region is not None:
            if exp_reg == "any":
                role_ok = True
            elif exp_reg == "saturation":
                if sat_margin_v is not None:
                    sat_margins.append(sat_margin_v)
                margin_ok = True if (min_margin_req is None or sat_margin_v is None) else (sat_margin_v >= min_margin_req)
                sat_region_ok = _is_saturation_region(region, id_a, sat_margin_v, min_margin_req)
                role_ok = sat_region_ok and margin_ok
                if not sat_region_ok:
                    diagnostics.append(
                        f"{disp_name} is in {region_name} (region={region}, Vds={vds_v}, Vdsat={vdsat_v}); "
                        "expected saturation (region=2 or conducting weak-inversion saturation region=3)."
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
                w_m=w_m,
                l_m=l_m,
                nf=nf_int,
                m=m_int,
                gate_area_um2=gate_area_um2,
            )
        )

    min_sat = min(sat_margins) if sat_margins else None
    return transistors, min_sat, diagnostics


_SUBCKT_PARAM_RE = re.compile(r"^\s*parameters\s+(.+)$")
_MOS_INST_RE = re.compile(r"^\s*(M\w+)\s+\([^)]+\)\s+\S+\s+(.+)$", re.IGNORECASE)
_KV_RE = re.compile(r"\b([A-Za-z_]\w*)\s*=\s*([^\s]+)")
_ENG_TOKEN_RE = re.compile(r"\b(\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)([afpnumkKMGTg])\b")
_ENG_SCALES: dict[str, float] = {
    "a": 1e-18,
    "f": 1e-15,
    "p": 1e-12,
    "n": 1e-9,
    "u": 1e-6,
    "m": 1e-3,
    "k": 1e3,
    "K": 1e3,
    "M": 1e6,
    "G": 1e9,
    "g": 1e9,
    "T": 1e12,
}
_ENG_LITERAL_RE = re.compile(r"^\s*([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)\s*([afpnumkKMGTg])?\s*$")


def _parse_eng_literal(text: str) -> float | None:
    m = _ENG_LITERAL_RE.match(text)
    if not m:
        return None
    mant = float(m.group(1))
    sfx = m.group(2)
    val = mant * (_ENG_SCALES[sfx] if sfx else 1.0)
    return val if math.isfinite(val) else None


def _eval_netlist_geom_expr(expr: str, env: Mapping[str, float]) -> float | None:
    """Evaluate a Spectre geometry expression (e.g. 'w_unit*nf_ref', '250n', '12u')."""
    lit = _parse_eng_literal(expr)
    if lit is not None:
        return lit

    def _repl_eng(match: re.Match[str]) -> str:
        val = _parse_eng_literal(match.group(0))
        return repr(val) if val is not None else match.group(0)

    normalized = _ENG_TOKEN_RE.sub(_repl_eng, expr)
    return eval_metric_expr(normalized, env)


_DUT_GEOM_CACHE: dict[tuple[str, int], tuple[dict[str, float], list[tuple[str, dict[str, str]]]]] = {}


def _parse_dut_mos_geometry(dut_path: Path) -> tuple[dict[str, float], list[tuple[str, dict[str, str]]]]:
    """Parse and cache default parameters and MOS W/L/m expressions from a DUT .scs file."""
    key = (str(dut_path.resolve()), dut_path.stat().st_mtime_ns)
    cached = _DUT_GEOM_CACHE.get(key)
    if cached is not None:
        return dict(cached[0]), cached[1]
    dut_env: dict[str, float] = {}
    mos_lines: list[tuple[str, dict[str, str]]] = []
    for raw_line in dut_path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw_line.split("//", 1)[0].strip()
        if not line:
            continue
        pm = _SUBCKT_PARAM_RE.match(line)
        if pm:
            for k, v in _KV_RE.findall(pm.group(1)):
                val = _eval_netlist_geom_expr(v, dut_env)
                if val is not None:
                    dut_env[k] = val
            continue
        mm = _MOS_INST_RE.match(line)
        if mm:
            inst_name = mm.group(1)
            kvs = dict(_KV_RE.findall(mm.group(2)))
            mos_lines.append((inst_name, kvs))
    _DUT_GEOM_CACHE[key] = (dict(dut_env), mos_lines)
    return dut_env, mos_lines


def compute_total_gate_area_um2(
    transistors: Sequence[TransistorOP],
    spec: DesignSpec,
    *,
    params: Mapping[str, float] | None = None,
    project_dir: str | Path | None = None,
) -> float | None:
    """Compute Total Active Gate Area (sum of W * L in um^2) across all MOSFETs.

    Priority order:
    1. Per-transistor PSF operating-point geometry (``TransistorOP.gate_area_um2``).
    2. Parameterized DUT netlist MOS geometry (``spec.dut_netlist`` + ``params``).
    3. ``spec.parameters[*].cdf_targets`` + ``params`` fallback.
    """
    op_areas = [t.gate_area_um2 for t in transistors if t.gate_area_um2 is not None]
    if op_areas and (not transistors or len(op_areas) == len(transistors)):
        return round(sum(op_areas), 6)

    env: dict[str, float] = dict(spec.initial_params)
    if params:
        env.update({k: float(v) for k, v in params.items()})

    # Try parsing DUT netlist for exact MOS W/L/m geometry
    if project_dir is not None and spec.dut_netlist:
        dut_path = Path(project_dir) / spec.dut_netlist
        if dut_path.is_file():
            dut_env, mos_lines = _parse_dut_mos_geometry(dut_path)
            dut_env.update(env)
            total_um2 = 0.0
            found_any = False
            for _inst_name, kvs in mos_lines:
                w_expr = kvs.get("w") or kvs.get("W")
                l_expr = kvs.get("l") or kvs.get("L")
                if not w_expr or not l_expr:
                    continue
                w_val = _eval_netlist_geom_expr(w_expr, dut_env)
                l_val = _eval_netlist_geom_expr(l_expr, dut_env)
                m_val = _eval_netlist_geom_expr(kvs.get("m", "1"), dut_env) or 1.0
                if w_val is not None and l_val is not None and w_val > 0 and l_val > 0:
                    total_um2 += w_val * l_val * max(1.0, m_val) * 1e12
                    found_any = True
            if found_any:
                return round(total_um2, 6)

    # Fallback: resolve from cdf_targets + params
    inst_geom: dict[str, dict[str, float]] = {}
    for p in spec.parameters:
        if p.name not in env:
            continue
        val = float(env[p.name])
        for target in p.cdf_targets:
            if ":" not in target:
                continue
            inst_part, key_part = target.split(":", 1)
            inst_name = inst_part.split("@", 1)[0].strip()
            if not inst_name.upper().startswith("M"):
                continue
            key = key_part.strip().lower()
            inst_geom.setdefault(inst_name, {})[key] = val

    if inst_geom:
        total_um2 = 0.0
        found_any = False
        for g in inst_geom.values():
            w_val = g.get("w") or g.get("wf")
            l_val = g.get("l")
            if w_val is None or l_val is None:
                continue
            nf_val = g.get("nf", 1.0)
            m_val = g.get("m", 1.0)
            # If nf is explicitly tuned alongside per-finger width (e.g., current mirror w_unit + nf), multiply by nf
            eff_w = w_val * nf_val if ("nf" in g and "wf" not in g) else (w_val * nf_val if "wf" in g else w_val)
            total_um2 += eff_w * l_val * max(1.0, m_val) * 1e12
            found_any = True
        if found_any:
            return round(total_um2, 6)

    if op_areas:
        return round(sum(op_areas), 6)
    return None


def compute_svs(margins: Sequence[SpecMargin]) -> float:
    """Compute Normalized Spec Violation Score (SVS): 0.0 iff all hard specs pass."""
    return float(sum(m.normalized_violation for m in margins if m.hard))


def build_structured_diagnostics(
    transistors: Sequence[TransistorOP],
    margins: Sequence[SpecMargin],
    device_roles: Sequence[DeviceRoleSpec] = (),
    *,
    sim_ok: bool = True,
    sim_errors: Sequence[str] = (),
    default_min_sat_margin_v: float = 0.05,
) -> list[DiagnosticEntry]:
    """Emit structured diagnostics pinpointing off-region transistors and missed specs."""
    entries: list[DiagnosticEntry] = []
    if not sim_ok:
        entries.append(
            DiagnosticEntry(
                kind="sim_failure",
                severity="error",
                target="spectre",
                message="; ".join(sim_errors) if sim_errors else "Spectre simulation failed.",
            )
        )
        return entries

    role_map = {r.inst: r for r in device_roles}
    for t in transistors:
        role = role_map.get(t.inst) or role_map.get(t.inst.rsplit(".", 1)[-1])
        exp_reg = t.expected_region or (role.expected_region if role else "saturation")
        min_margin_req = (
            role.min_sat_margin_v
            if (role is not None and role.min_sat_margin_v is not None)
            else (default_min_sat_margin_v if exp_reg == "saturation" else None)
        )
        if t.region is not None and exp_reg != "any":
            if exp_reg == "saturation" and not _is_saturation_region(
                t.region, t.id_a, t.sat_margin_v, min_margin_req
            ):
                entries.append(
                    DiagnosticEntry(
                        kind="transistor_region",
                        severity="error",
                        target=t.inst,
                        message=(
                            f"{t.inst} left saturation: in {t.region_name} (region={t.region}, "
                            f"Vds={t.vds_v}, Vdsat={t.vdsat_v})."
                        ),
                        actual=(t.sat_margin_v * 1e3) if t.sat_margin_v is not None else None,
                        expected="saturation",
                        margin=(t.sat_margin_v * 1e3) if t.sat_margin_v is not None else None,
                        unit="mV",
                    )
                )
            elif exp_reg != "saturation" and t.region_name != exp_reg:
                entries.append(
                    DiagnosticEntry(
                        kind="transistor_region",
                        severity="error",
                        target=t.inst,
                        message=f"{t.inst} is in {t.region_name} (region={t.region}); expected {exp_reg}.",
                        expected=exp_reg,
                    )
                )
            elif (
                exp_reg == "saturation"
                and t.sat_margin_v is not None
                and min_margin_req is not None
                and t.sat_margin_v < min_margin_req
            ):
                entries.append(
                    DiagnosticEntry(
                        kind="sat_margin",
                        severity="warning",
                        target=t.inst,
                        message=(
                            f"{t.inst} saturation margin {t.sat_margin_v * 1e3:.1f} mV "
                            f"< {min_margin_req * 1e3:.0f} mV."
                        ),
                        actual=t.sat_margin_v * 1e3,
                        expected=min_margin_req * 1e3,
                        margin=(t.sat_margin_v - min_margin_req) * 1e3,
                        unit="mV",
                    )
                )

    for m in margins:
        if not m.passed:
            actual_str = "missing" if m.actual is None else f"{m.actual:g}"
            unit_suffix = f" {m.unit}" if m.unit else ""
            entries.append(
                DiagnosticEntry(
                    kind="spec_violation",
                    severity="error" if m.hard else "warning",
                    target=m.metric,
                    message=f"Spec '{m.metric} {m.op} {m.target:g}{unit_suffix}': actual={actual_str}.",
                    actual=m.actual,
                    expected=m.target,
                    margin=m.margin,
                    unit=m.unit,
                )
            )

    return entries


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
        fp_eps = 1e-12 * max(1.0, abs(c.target))
        if c.op == ">=":
            margin = actual - c.target
            passed = actual >= c.target - c.tolerance - fp_eps
            norm_viol = 0.0 if passed else max(0.0, (c.target - actual) / denom)
        elif c.op == "<=":
            margin = c.target - actual
            passed = actual <= c.target + c.tolerance + fp_eps
            norm_viol = 0.0 if passed else max(0.0, (actual - c.target) / denom)
        else:
            margin = c.tolerance - abs(actual - c.target)
            passed = abs(actual - c.target) <= c.tolerance + fp_eps
            norm_viol = 0.0 if passed else max(0.0, (abs(actual - c.target) - c.tolerance) / denom)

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
        expr_str = str(opts.get("expr") or opts.get("formula") or ext.signal)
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

    if kind == "dc_temp_tc_ppm":
        sw_data = _load(("dcTemp.dc", "temp.dc", "temp_sweep.dc"))
        if not sw_data:
            return None
        t_key = str(opts.get("sweep_var", "temp"))
        t_vec_c = _read_signal_vector(sw_data, t_key) or _read_signal_vector(sw_data, "temp")
        v_vec_c = _read_signal_vector(sw_data, ext.signal)
        if not t_vec_c or not v_vec_c or len(t_vec_c) < 2 or len(t_vec_c) != len(v_vec_c):
            return None
        ts = [c.real for c in t_vec_c]
        vs = [c.real for c in v_vec_c]
        dt = max(ts) - min(ts)
        if dt <= 1e-6:
            return None
        nom_t = float(opts.get("t_nom_c", 27.0))
        nom_idx = min(range(len(ts)), key=lambda i: abs(ts[i] - nom_t))
        v_nom = abs(vs[nom_idx])
        if v_nom <= 1e-9:
            return None
        return ((max(vs) - min(vs)) / (v_nom * dt)) * 1e6

    if kind == "dc_vdd_min_v":
        sw_data = _load(("dcLine.dc", "line.dc", "vdd_sweep.dc"))
        if not sw_data:
            return None
        x_key = str(opts.get("sweep_var", "vdd_val"))
        x_vec_c = _read_signal_vector(sw_data, x_key) or _read_signal_vector(sw_data, "vdd_val") or _read_signal_vector(sw_data, "dc")
        y_vec_c = _read_signal_vector(sw_data, ext.signal)
        if not x_vec_c or not y_vec_c or len(x_vec_c) < 2 or len(x_vec_c) != len(y_vec_c):
            return None
        xs = [c.real for c in x_vec_c]
        ys = [abs(c.real) if opts.get("abs", False) else c.real for c in y_vec_c]
        ref_x = float(opts.get("vdd_ref_v", max(spec.vdd_v, 0.9)))
        ref_idx = min(range(len(xs)), key=lambda i: abs(xs[i] - ref_x))
        y_ref = abs(ys[ref_idx])
        if y_ref <= 1e-12:
            return None
        tol_frac = float(opts.get("tol_pct", 1.0)) / 100.0
        for x_pt, y_pt in zip(xs, ys):
            if abs(abs(y_pt) - y_ref) / y_ref <= tol_frac:
                return x_pt
        return xs[-1]

    if kind in ("dc_line_reg_mv_v", "dc_line_sens_pct_v"):
        sw_data = _load(("dcLine.dc", "line.dc", "vdd_sweep.dc"))
        if not sw_data:
            return None
        x_key = str(opts.get("sweep_var", "vdd_val"))
        x_vec_c = _read_signal_vector(sw_data, x_key) or _read_signal_vector(sw_data, "vdd_val") or _read_signal_vector(sw_data, "dc")
        y_vec_c = _read_signal_vector(sw_data, ext.signal)
        if not x_vec_c or not y_vec_c or len(x_vec_c) < 2 or len(x_vec_c) != len(y_vec_c):
            return None
        xs_all = [c.real for c in x_vec_c]
        ys_all = [abs(c.real) if opts.get("abs", False) else c.real for c in y_vec_c]
        x_lo = float(opts.get("vdd_start_v", xs_all[0]))
        x_hi = float(opts.get("vdd_stop_v", xs_all[-1]))
        pts = [(x, y) for x, y in zip(xs_all, ys_all) if x_lo - 1e-9 <= x <= x_hi + 1e-9]
        if len(pts) < 2:
            pts = list(zip(xs_all, ys_all))
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        dx = max(xs) - min(xs)
        if dx <= 1e-9:
            return None
        dy = max(ys) - min(ys)
        if kind == "dc_line_reg_mv_v":
            return (dy / dx) * 1e3
        nom_x = float(opts.get("vdd_nom_v", spec.vdd_v))
        nom_idx = min(range(len(xs)), key=lambda i: abs(xs[i] - nom_x))
        y_nom = abs(ys[nom_idx])
        if y_nom <= 1e-18:
            return None
        return (dy / (y_nom * dx)) * 100.0

    if kind == "ac_rout_ohm":
        ac_data = _load(("ac_rout.ac", "ac_zout.ac", "ac.ac"))
        bode = extract_ac_bode(ac_data, ext.signal, ext.ref_signal)
        if bode is None or not bode[0]:
            return None
        freqs, mag_db, _ = bode
        f_eval = float(opts.get("f_eval_hz", freqs[0]))
        idx = min(range(len(freqs)), key=lambda i: abs(freqs[i] - f_eval))
        mag_lin = 10.0 ** (mag_db[idx] / 20.0)
        # If measured via 1V AC source current (`invert: true`), Rout = 1 / |I_ac|
        if opts.get("invert", False):
            return (1.0 / mag_lin) if mag_lin > 1e-18 else None
        return mag_lin

    if kind.startswith("ac_"):
        ac_data = _load(("ac.ac", "ac.ac.ac", "acPsrr.ac", "ac_zout.ac", "stb.stb", "loopgain.stb"))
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

        if kind == "ac_psrr_db":
            f_eval = float(opts.get("f_eval_hz", 100.0))
            p_idx = min(range(len(freqs)), key=lambda i: abs(freqs[i] - f_eval))
            # Negative dB convention (e.g. -70 dB = 70 dB rejection) matching IEEE Table 2
            return mag_db[p_idx]

        if kind == "ac_gain_db":
            gain_val = mag_db[ref_idx]
            return -gain_val if opts.get("negate", False) else gain_val

        if kind == "ac_peaking_db":
            return max(0.0, max(mag_db[ref_idx:]) - mag_db[ref_idx])

        if kind == "ac_f_peak_hz":
            sub_mag = mag_db[ref_idx:]
            if not sub_mag:
                return None
            rel_i = max(range(len(sub_mag)), key=lambda i: sub_mag[i])
            return freqs[ref_idx + rel_i]

        if kind == "ac_bw_3db_hz":
            target_db = mag_db[ref_idx] - 3.0102999566
            crossed = _interp_log_freq_crossing(freqs, mag_db, target_db, start_idx=ref_idx)
            return crossed[0] if crossed is not None else None

        if kind == "ac_gain_margin_db":
            # Gain margin = -mag_db at the frequency where phase drops 180 deg below DC branch
            dc_branch = round(phase_deg[ref_idx] / 180.0) * 180.0
            rel_phase = [p - dc_branch for p in phase_deg]
            crossed = _interp_log_freq_crossing(freqs, rel_phase, -180.0, start_idx=ref_idx)
            if crossed is None:
                return None
            _f_pi, idx, frac = crossed
            mag_at_pi = mag_db[idx - 1] + frac * (mag_db[idx] - mag_db[idx - 1])
            return -mag_at_pi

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
        tr_data = _load(("tran.tran.tran", "tran.tran", "tranStart.tran.tran", "tranStart.tran"))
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

        ns_data = _load(("noise.noise", "noise.noise.noise", "noiseOut.noise"))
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
    params: Mapping[str, float] | None = None,
    project_dir: str | Path | None = None,
) -> AnalysisDigest:
    """Universal PSF analyzer driven by ``spec.device_roles`` and ``spec.metric_extractors``."""
    from virtuoso_bridge.spectre.psf import read_psf_ascii

    if not sim_ok:
        return AnalysisDigest(
            circuit_type=spec.circuit_type,
            sim_ok=False,
            all_hard_passed=False,
            svs=1e6,
            total_violation=1e6,
            scalar_score=1e6,
            diagnostics=["Simulation failed (result.ok is False); metrics not extracted."],
            structured_diagnostics=build_structured_diagnostics([], [], sim_ok=False),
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

    spec_sat_req = next(
        (float(c.target) for c in spec.constraints if c.metric == "min_sat_margin_v"),
        0.05,
    )
    transistors, min_sat_margin_v, diagnostics = extract_all_transistor_ops(
        op_merged, spec.device_roles, default_min_sat_margin_v=spec_sat_req
    )
    diagnostics.extend(extra_diagnostics)

    total_gate_area_um2 = compute_total_gate_area_um2(
        transistors, spec, params=params, project_dir=project_dir
    )
    min_vds_margin_mv = (min_sat_margin_v * 1e3) if min_sat_margin_v is not None else None

    metrics: dict[str, float | None] = {}
    if min_sat_margin_v is not None:
        metrics["min_sat_margin_v"] = min_sat_margin_v
    if min_vds_margin_mv is not None:
        metrics["min_vds_margin_mv"] = min_vds_margin_mv
    if total_gate_area_um2 is not None:
        metrics["total_gate_area_um2"] = total_gate_area_um2
    if extra_metrics:
        metrics.update(extra_metrics)

    # 2. Run declarative extractors (non-expr first, then expr so FoMs see base metrics)
    base_exts = [e for e in spec.metric_extractors if e.kind != "expr"]
    expr_exts = [e for e in spec.metric_extractors if e.kind == "expr"]
    for ext in base_exts + expr_exts:
        metrics[ext.name] = _run_one_extractor(ext, psf_cache, raw_path, spec, metrics)

    margins, all_hard_passed, total_violation, scalar_score = evaluate_constraints(metrics, spec)
    svs = compute_svs(margins)
    structured_diagnostics = build_structured_diagnostics(
        transistors,
        margins,
        spec.device_roles,
        sim_ok=True,
        default_min_sat_margin_v=spec_sat_req,
    )
    return AnalysisDigest(
        circuit_type=spec.circuit_type,
        sim_ok=True,
        transistors=transistors,
        metrics=metrics,
        margins=margins,
        all_hard_passed=all_hard_passed,
        svs=svs,
        total_violation=total_violation,
        total_gate_area_um2=total_gate_area_um2,
        min_vds_margin_mv=min_vds_margin_mv,
        scalar_score=scalar_score,
        diagnostics=diagnostics,
        structured_diagnostics=structured_diagnostics,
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


# ---------------------------------------------------------------------------
# 6. First-Principles gm/Id & Small-Signal Physics-Guided Decision Heuristics
# ---------------------------------------------------------------------------


def _match_params_by_role(spec: DesignSpec, tokens: Sequence[str]) -> list[str]:
    matched: list[str] = []
    seen: set[str] = set()
    for tok in tokens:
        for p in spec.parameters:
            if p.name not in seen and tok in p.name.lower():
                seen.add(p.name)
                matched.append(p.name)
    return matched


def generate_physics_guidance(
    digest: AnalysisDigest,
    spec: DesignSpec,
    sensitivity_rows: Sequence[Mapping[str, Any]] = (),
    *,
    params: Mapping[str, float] | None = None,
) -> dict[str, Any]:
    """Generate structured first-principles gm/Id and small-signal sizing recommendations."""
    pareto = list(digest.pareto_conflicts)
    if sensitivity_rows:
        for msg in detect_pareto_conflicts(sensitivity_rows, digest.margins):
            if msg not in pareto:
                pareto.append(msg)

    recommendations: list[dict[str, Any]] = []
    primary_target = ""

    # Priority 1: Operating-region legality (saturation margin / triode / cutoff)
    sat_spec_passed = any(
        m.hard and m.passed and m.metric == "min_sat_margin_v" for m in digest.margins
    )
    off_region = [
        d
        for d in digest.structured_diagnostics
        if d.kind == "transistor_region" or (d.kind == "sat_margin" and not sat_spec_passed)
    ]
    power_failing = any(
        m.hard and not m.passed and m.metric == "p_dc_w" for m in digest.margins
    )
    if off_region:
        primary_target = "min_sat_margin_v"
        w_knobs = _match_params_by_role(spec, ("w_", "wf_", "w_unit"))
        bias_knobs = _match_params_by_role(spec, ("v_b", "v_cas"))
        for diag in off_region:
            tgt_u = (diag.target or "").upper()
            in_triode = diag.kind == "transistor_region" or (
                diag.actual is not None and float(diag.actual) < 0.0
            )
            targeted_w: list[str] = []
            if "TAIL" in tgt_u:
                targeted_w = _match_params_by_role(spec, ("w_in", "w_tail"))
            elif "LD" in tgt_u or "LOAD" in tgt_u:
                targeted_w = _match_params_by_role(spec, ("w_pload", "w_load"))
            elif "CAS" in tgt_u or "CS" in tgt_u:
                targeted_w = _match_params_by_role(spec, ("w_ncas", "w_pcas", "w_cas"))
            elif "OUT" in tgt_u:
                targeted_w = _match_params_by_role(spec, ("w_out", "w_unit"))
            elif "IN" in tgt_u:
                targeted_w = _match_params_by_role(spec, ("w_in", "w_tail"))
            elif "FOLD" in tgt_u:
                targeted_w = _match_params_by_role(spec, ("w_pfold",))
            elif "MIR" in tgt_u:
                targeted_w = _match_params_by_role(spec, ("w_nmir", "w_pmir", "w_unit"))

            # When power is ALSO over ceiling or a stacked device is in deep triode,
            # lower tail bias v_bn FIRST (fixes both triode headroom & power in 1 step!)
            # instead of widening transistors and burning more current.
            if (power_failing or in_triode) and bias_knobs:
                sat_knobs = list(dict.fromkeys(bias_knobs + targeted_w + w_knobs))
            else:
                sat_knobs = list(dict.fromkeys(targeted_w + bias_knobs + w_knobs))

            knob_dirs: dict[str, int] = {}
            for k in sat_knobs:
                kl = k.lower()
                if kl == "v_bn":
                    knob_dirs[k] = -1  # Lower NMOS tail Vbn reduces Id -> frees headroom across whole stack
                elif kl == "w_tail" and (power_failing or in_triode):
                    knob_dirs[k] = -1  # Narrowing an over-driven tail cuts Id & frees Vds headroom
                elif kl.startswith("v_bp") and power_failing:
                    knob_dirs[k] = +1  # Higher PMOS Vbp cuts excess PMOS current
                else:
                    knob_dirs[k] = +1
            recommendations.append(
                {
                    "priority": 1,
                    "target_metric": "min_sat_margin_v",
                    "offending_instance": diag.target,
                    "suggested_knobs": sat_knobs or [p.name for p in spec.parameters[:2]],
                    "direction": +1,
                    "knob_directions": knob_dirs,
                    "physics_rule": (
                        f"{diag.target} violates saturation ({diag.message}): relieve excess stack current "
                        "(lower v_bn) or widen headroom-limited device to restore Vds - Vdsat >= 50 mV."
                    ),
                }
            )

    # Priority 2: Hard electrical spec violations ranked by normalized_violation
    failed_margins = sorted(
        [m for m in digest.margins if m.hard and not m.passed],
        key=lambda m: m.normalized_violation,
        reverse=True,
    )
    cat_by_metric = {c.metric: c.category for c in spec.constraints}

    for m in failed_margins:
        if not primary_target:
            primary_target = m.metric
        cat = cat_by_metric.get(m.metric) or "other"
        knobs: list[str] = []
        direction = +1
        rule = ""

        if cat in ("dc_gain", "output_resistance"):
            knobs = _match_params_by_role(spec, ("l_", "r_fb", "w_in", "w_n_core", "v_bn"))
            direction = +1
            rule = (
                f"{m.metric} below target ({m.actual} vs {m.target}): increase channel length L to boost "
                "output resistance ro = 1/gds (intrinsic gain gm/gds), or widen input stage for higher gm."
            )
        elif cat == "ugbw":
            knobs = _match_params_by_role(spec, ("w_in", "v_bn", "w_tail", "l_pk", "w_n_core", "l_"))
            direction = +1
            rule = (
                f"{m.metric} below target ({m.actual} vs {m.target}): increase gm (widen input/core or raise "
                "bias current) or shorten L / reduce compensation capacitance Cc to push dominant pole higher."
            )
        elif cat == "phase_margin":
            knobs = _match_params_by_role(spec, ("c_c", "r_z", "w_out"))
            direction = +1
            rule = (
                f"{m.metric} below target ({m.actual} vs {m.target}): increase Miller capacitance Cc, tune "
                "nulling resistor Rz (~1/gm2) to cancel RHP zero, or increase stage-2 gm2 to push non-dominant pole."
            )
        elif cat == "power_ceiling":
            knobs = _match_params_by_role(spec, ("v_bn", "v_bpfold", "v_bp", "w_tail", "w_out", "w_bsink", "w_load", "w_pmir"))
            direction = -1
            rule = (
                f"{m.metric} exceeds ceiling ({m.actual} vs {m.target}): reduce tail/output bias current "
                "(lower NMOS Vbn or raise PMOS Vbp) or narrow high-current stage widths while maintaining saturation margin."
            )
        elif cat in ("output_swing", "compliance_voltage"):
            knobs = _match_params_by_role(spec, ("w_unit", "l_mir", "w_out", "w_in", "v_bp", "v_bn"))
            direction = +1
            rule = (
                f"{m.metric} missed target ({m.actual} vs {m.target}): widen output/mirror devices to lower "
                "Vov/Vdsat headroom, adjust L to balance ro vs Vdsat, and center quiescent Vout near VDD/2."
            )
        elif cat == "ratio_error":
            ratio_aligned = False
            if params and "nf_out" in params and "nf_ref" in params and params["nf_ref"] > 0:
                ratio_aligned = abs((params["nf_out"] / params["nf_ref"]) - spec.target_ratio) <= 1e-3
            knobs = (
                _match_params_by_role(spec, ("l_mir", "w_unit"))
                if ratio_aligned
                else _match_params_by_role(spec, ("nf_out", "nf_ref", "l_mir", "w_unit"))
            )
            direction = +1
            rule = (
                f"{m.metric} above target ({m.actual} vs {m.target}): "
                + (
                    "integer finger ratio already matched; lengthen L to suppress channel-length modulation (lambda)."
                    if ratio_aligned
                    else "align integer nf_out/nf_ref to target_ratio first, then lengthen L to suppress channel-length modulation (lambda)."
                )
            )
        elif m.metric == "v_ref_err_mv":
            knobs = _match_params_by_role(spec, ("r_out", "r_ptat", "r_ctat"))
            v_ref_act = digest.metrics.get("v_ref_v")
            v_ref_tgt = float(spec.v_out_nom_v or 0.60)
            direction = +1 if (v_ref_act is not None and v_ref_act < v_ref_tgt) else -1
            rule = (
                f"v_ref_err_mv above target ({m.actual} mV vs {m.target} mV; Vref={v_ref_act}): "
                "trim R_out linearly (R_out * Vref_tgt / Vref_act) to lock Vref without disturbing TC."
            )
        elif m.metric == "peaking_db":
            knobs = _match_params_by_role(spec, ("l_pk", "r_fb", "w_n_core"))
            direction = -1
            rule = (
                f"peaking_db exceeds limit ({m.actual} dB vs {m.target} dB): decrease peaking inductor L_pk "
                "to damp RLC Q-factor and suppress passband ringing."
            )
        else:
            r_knobs = _match_params_by_role(spec, ("r_", "l_pk", "c_"))
            knobs = r_knobs or [p.name for p in spec.parameters[:3]]
            direction = +1 if m.op == ">=" else -1
            rule = (
                f"{m.metric} missed target ({m.actual} {m.op} {m.target}): perturb dominant sensitivity knobs "
                "in the constraint-improving direction."
            )

        # Build per-knob signed directions (respecting PMOS Vbp inverse polarity & inverse L/Cc effects)
        knob_directions: dict[str, int] = {}
        for k in knobs or [p.name for p in spec.parameters[:2]]:
            kl = k.lower()
            kdir = direction
            if cat == "power_ceiling" and (kl.startswith("v_bp") or kl.startswith("r_")):
                kdir = +1  # Higher PMOS gate bias Vbp/Vbpfold or larger bias resistor lowers current/power
            elif cat == "dc_gain" and kl == "v_bn":
                kdir = -1  # Lower NMOS bias lowers Id -> higher gm/Id & higher ro -> higher DC gain
            elif cat == "compliance_voltage" and kl == "l_mir":
                # Distinguish Vdsat-headroom limit vs Early-voltage (ro) droop limit on real silicon:
                # if M_OUT Vdsat is already well below compliance target, finite ro causes the droop -> lengthen L!
                vdsats = [abs(t.vdsat_v) for t in digest.transistors if t.vdsat_v is not None]
                max_vdsat = max(vdsats) if vdsats else None
                if max_vdsat is not None and max_vdsat < 0.65 * m.target:
                    kdir = +1  # Early-voltage droop limited -> lengthen L to raise ro
                else:
                    kdir = -1  # Headroom/Vdsat limited -> shorten L to reduce Vdsat
            elif cat == "ugbw" and (kl.startswith("l_") and kl != "l_pk" or kl == "c_c"):
                kdir = -1  # Shorter L or smaller Cc increases UGBW/BW
            elif cat == "output_swing" and kl == "v_bp":
                vout_act = digest.metrics.get("v_out_dc_v")
                if vout_act is not None:
                    kdir = +1 if vout_act > 0.5 * spec.vdd_v else -1
            elif m.metric == "peaking_db" and kl == "r_fb":
                kdir = +1
            knob_directions[k] = kdir

        recommendations.append(
            {
                "priority": 2,
                "target_metric": m.metric,
                "category": cat,
                "suggested_knobs": knobs or [p.name for p in spec.parameters[:2]],
                "direction": direction,
                "knob_directions": knob_directions,
                "physics_rule": rule,
            }
        )

    # Priority 3: All hard specs pass -> optimize FoM
    if not primary_target:
        primary_target = spec.objective_metric
        recommendations.append(
            {
                "priority": 3,
                "target_metric": spec.objective_metric,
                "suggested_knobs": [p.name for p in spec.parameters],
                "direction": -1 if spec.objective_sense == "min" else +1,
                "physics_rule": (
                    f"All nominal hard specs passed (SVS=0). Fine-tune {spec.objective_metric} "
                    f"({spec.objective_sense}) while preserving saturation margin and active gate area."
                ),
            }
        )

    return {
        "primary_target": primary_target,
        "recommendations": recommendations,
        "pareto_conflicts": pareto,
    }
