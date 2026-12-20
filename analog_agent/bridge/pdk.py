"""Live PDK introspection, engineering-unit parsing, and legal grid snapping."""

from __future__ import annotations

import math
import re
from pathlib import Path
from typing import Any, Mapping

from analog_agent.schemas import ParameterSpec, PDKDeviceProfile, PDKProfile

_ENG_SUFFIXES: dict[str, float] = {
    "a": 1e-18,
    "f": 1e-15,
    "p": 1e-12,
    "n": 1e-9,
    "u": 1e-6,
    "m": 1e-3,
    "k": 1e3,
    "K": 1e3,
    "M": 1e6,
    "meg": 1e6,
    "MEG": 1e6,
    "G": 1e9,
    "g": 1e9,
    "T": 1e12,
}

_ENG_RE = re.compile(
    r"^\s*([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)\s*(meg|MEG|[afpnumkKMGTg])?\s*$"
)

# Priority order mirrors virtuoso_bridge.virtuoso.schematic.params._SHORTHAND_CANDIDATES
# plus commercial 65nm ("wf", "wr") and SilTerra/PAS 130nm ("fingerWidth", "fingerLength", "numFinger", "totalWidth").
_PDK_SHORTHAND_CANDIDATES: dict[str, tuple[str, ...]] = {
    "w": ("w", "wt", "totalWidth", "W"),
    "wf": ("Wfg", "fingerWidth", "wf", "wr"),
    "l": ("l", "fingerLength", "L"),
    "nf": ("nf", "fingers", "numFinger"),
    "m": ("m", "simM", "multi"),
}


def parse_eng(value: str | float | int) -> float:
    """Parse a SPICE/Spectre engineering-notation number into a float."""
    if isinstance(value, bool):
        raise ValueError(f"Boolean is not a valid numeric value: {value!r}")
    if isinstance(value, (int, float)):
        fval = float(value)
        if not math.isfinite(fval):
            raise ValueError(f"Non-finite numeric value: {value!r}")
        return fval
    match = _ENG_RE.match(str(value))
    if not match:
        raise ValueError(f"Cannot parse engineering value: {value!r}")
    mantissa = float(match.group(1))
    suffix = match.group(2)
    scale = _ENG_SUFFIXES[suffix] if suffix else 1.0
    result = mantissa * scale
    if not math.isfinite(result):
        raise ValueError(f"Non-finite engineering value: {value!r}")
    return result


def format_eng(value: float, *, sig_figs: int = 4) -> str:
    """Format a float into compact Spectre-compatible engineering notation."""
    if not math.isfinite(value):
        raise ValueError(f"Cannot format non-finite value: {value!r}")
    if value == 0.0:
        return "0"
    abs_val = abs(value)
    scales = (
        (1e12, "T"),
        (1e9, "G"),
        (1e6, "M"),
        (1e3, "k"),
        (1.0, ""),
        (1e-3, "m"),
        (1e-6, "u"),
        (1e-9, "n"),
        (1e-12, "p"),
        (1e-15, "f"),
    )
    for factor, suffix in scales:
        if abs_val >= factor * (1.0 - 1e-12):
            scaled = value / factor
            text = f"{scaled:.{sig_figs}g}"
            # Avoid scientific notation inside engineering suffix (e.g. "1e+03n")
            if "e" not in text.lower():
                return f"{text}{suffix}"
    return f"{value:.{sig_figs}g}"


def snap_value(value: float, spec: ParameterSpec) -> float:
    """Clamp *value* to [min_val, max_val] and snap to its legal grid or integer step."""
    clamped = min(max(float(value), spec.min_val), spec.max_val)
    if spec.kind == "int":
        snapped = float(int(round(clamped)))
        return min(max(snapped, float(math.ceil(spec.min_val))), float(math.floor(spec.max_val)))
    if spec.grid is not None and spec.grid > 0:
        steps = round(clamped / spec.grid)
        snapped = steps * spec.grid
        # Eliminate binary floating-point representation noise (e.g. 1.2000000000000002e-6)
        snapped = float(f"{snapped:.12g}")
        return min(max(snapped, spec.min_val), spec.max_val)
    return float(f"{clamped:.12g}")


def snap_params(
    raw_params: Mapping[str, str | float | int],
    param_specs: list[ParameterSpec],
) -> dict[str, float]:
    """Parse and snap a parameter mapping against *param_specs*."""
    spec_map = {p.name: p for p in param_specs}
    snapped: dict[str, float] = {}
    for name, raw in raw_params.items():
        num = parse_eng(raw)
        if name in spec_map:
            snapped[name] = snap_value(num, spec_map[name])
        else:
            snapped[name] = num
    return snapped


def validate_params_against_spec(
    params: Mapping[str, str | float | int],
    param_specs: list[ParameterSpec],
) -> list[str]:
    """Return human-readable warnings for missing, out-of-bounds, or off-grid parameters."""
    warnings: list[str] = []
    for p in param_specs:
        if p.name not in params:
            warnings.append(f"Missing parameter {p.name!r}")
            continue
        try:
            val = parse_eng(params[p.name])
        except ValueError as exc:
            warnings.append(f"Invalid value for {p.name!r}: {exc}")
            continue
        if val < p.min_val - 1e-18 or val > p.max_val + 1e-18:
            warnings.append(
                f"Parameter {p.name!r}={val:g} out of bounds [{p.min_val:g}, {p.max_val:g}]"
            )
            continue
        snapped = snap_value(val, p)
        if abs(snapped - val) > max(abs(val) * 1e-9, 1e-15):
            warnings.append(
                f"Parameter {p.name!r}={val:g} is off-grid (nearest legal value {snapped:g})"
            )
    return warnings


def resolve_shorthand_map(editable_cdf: Mapping[str, str]) -> dict[str, str]:
    """Map logical MOS parameter shorthands to actual editable CDF names."""
    resolved: dict[str, str] = {}
    for short, candidates in _PDK_SHORTHAND_CANDIDATES.items():
        for cand in candidates:
            if cand in editable_cdf:
                resolved[short] = cand
                break
    return resolved


def _detect_width_per_finger(editable_cdf: Mapping[str, str], shorthand_map: Mapping[str, str]) -> bool | None:
    """Infer from CDF prompt whether 'w' means total width or finger width."""
    w_key = shorthand_map.get("w")
    if not w_key:
        return None
    prompt = editable_cdf.get(w_key, "").lower()
    if "total" in prompt:
        return False
    if "finger" in prompt or "per finger" in prompt:
        return True
    # Kits like tsmcN65 label w="w (M)" and wf="total_width(M)" -> w is per-finger
    wf_key = shorthand_map.get("wf")
    if wf_key and "total" in editable_cdf.get(wf_key, "").lower():
        return True
    return None


def discover_pdk_device(
    client: Any,
    lib: str,
    cell: str,
    *,
    view: str = "symbol",
    grid_m: float = 5e-9,
    min_l_m: float = 60e-9,
    min_w_m: float = 120e-9,
) -> PDKDeviceProfile:
    """Inspect a live Virtuoso PDK cell for symbol pins and editable CDF parameters.

    Read-only: queries ``cdfGetBaseCellCDF`` / ``cdfGetCellCDF`` and
    ``symbol.read_ports`` without creating or modifying any design cellview.
    """
    from virtuoso_bridge.virtuoso.ops import escape_skill_string
    from virtuoso_bridge.virtuoso.skill_output import parse_sexpr

    # 1. Inspect symbol terminals
    terminals: list[str] = ["D", "G", "S", "B"]
    try:
        ports = client.symbol.read_ports(lib, cell, view=view)
        if isinstance(ports, dict):
            port_order = ports.get("termOrder") or ports.get("portOrder") or ports.get("pinOrder")
            if isinstance(port_order, list) and port_order:
                terminals = [str(t) for t in port_order]
            elif isinstance(ports.get("terms"), list) and ports["terms"]:
                terminals = [str(t["name"]) for t in ports["terms"] if isinstance(t, dict) and "name" in t]
    except Exception:
        pass

    # 2. Inspect base cell CDF (name, prompt, editable, defValue)
    s_lib = escape_skill_string(lib)
    s_cell = escape_skill_string(cell)
    skill = (
        "let((dd cdf) "
        f'dd = ddGetObj("{s_lib}" "{s_cell}") '
        'unless(dd error("cell not found in library")) '
        "cdf = cdfGetBaseCellCDF(dd) "
        "unless(cdf cdf = cdfGetCellCDF(dd)) "
        'unless(cdf error("cell has no CDF")) '
        "mapcar(lambda((p) list(p~>name p~>prompt p~>editable p~>defValue)) cdf~>parameters))"
    )
    res = client.execute_skill(skill, timeout=30)
    if not res.ok:
        err = "; ".join(res.errors) if res.errors else "unknown SKILL error"
        raise RuntimeError(f"Failed to inspect CDF for {lib}/{cell}: {err}")

    parsed = parse_sexpr((res.output or "").strip())
    if not isinstance(parsed, list):
        raise RuntimeError(f"Unexpected CDF payload for {lib}/{cell}: {res.output!r}")

    editable_cdf: dict[str, str] = {}
    readonly_cdf: list[str] = []
    model_name: str | None = None

    for entry in parsed:
        if not isinstance(entry, list) or not entry or not isinstance(entry[0], str):
            continue
        name = entry[0]
        prompt = entry[1] if len(entry) > 1 and isinstance(entry[1], str) else ""
        editable_raw = entry[2] if len(entry) > 2 else None
        def_val = entry[3] if len(entry) > 3 else None

        if name == "model" and isinstance(def_val, str) and def_val.strip():
            model_name = def_val.strip()

        is_editable = editable_raw != "nil"
        if is_editable:
            editable_cdf[name] = prompt
        else:
            readonly_cdf.append(name)

    shorthand_map = resolve_shorthand_map(editable_cdf)
    width_is_per_finger = _detect_width_per_finger(editable_cdf, shorthand_map)

    return PDKDeviceProfile(
        lib=lib,
        cell=cell,
        view=view,
        terminals=terminals,
        editable_cdf=editable_cdf,
        readonly_cdf=sorted(readonly_cdf),
        shorthand_map=shorthand_map,
        grid_m=grid_m,
        min_l_m=min_l_m,
        min_w_m=min_w_m,
        model_name=model_name,
        width_is_per_finger=width_is_per_finger,
    )


def save_pdk_profile(profile: PDKProfile, path: str | Path) -> Path:
    """Persist a PDKProfile to a JSON file (must be inside a gitignored directory)."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(profile.model_dump_json(indent=2), encoding="utf-8")
    return target


def load_pdk_profile(path: str | Path) -> PDKProfile:
    """Load a PDKProfile from JSON."""
    return PDKProfile.model_validate_json(Path(path).read_text(encoding="utf-8"))
