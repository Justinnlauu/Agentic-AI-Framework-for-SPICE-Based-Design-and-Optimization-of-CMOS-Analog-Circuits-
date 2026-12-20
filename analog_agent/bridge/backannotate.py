"""Outer-loop Virtuoso CDF back-annotation and GUI-equivalent verification.

Supports any CMOS analog circuit (current mirrors, OTAs, op-amps, TIAs, limiting
amplifiers, comparators) by driving updates generically from
``ParameterSpec.cdf_targets`` (``"<INST>:<cdf_param_or_shorthand>"`` or
``"<INST>@<device_alias>:<cdf_param_or_shorthand>"``), covering both MOS
transistors (with PDK shorthand & per-finger/total-width resolution) and passive
components (``res``, ``cap``, ``ind``).
"""

from __future__ import annotations

import math
import re
from typing import Any, Mapping

from analog_agent.circuits.current_mirror import _instance_cdf_values, _select_device
from analog_agent.bridge.pdk import format_eng, snap_params
from analog_agent.schemas import DesignSpec, PDKDeviceProfile, PDKProfile

_MOS_SHORTHANDS = frozenset({"w", "wf", "l", "nf", "m"})
_ENG_SCALE = {
    "a": 1e-18,
    "f": 1e-15,
    "p": 1e-12,
    "n": 1e-9,
    "u": 1e-6,
    "m": 1e-3,
    "k": 1e3,
    "meg": 1e6,
    "g": 1e9,
    "t": 1e12,
}
_ENG_NUM_RE = re.compile(r"^\s*([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)\s*([A-Za-z]*)\s*$")


def _parse_eng_value(raw: Any) -> float | None:
    """Parse a CDF numeric string such as ``'2u'``, ``'230n'``, ``'2'`` into a float."""
    if isinstance(raw, (int, float)) and not isinstance(raw, bool):
        val = float(raw)
        return val if math.isfinite(val) else None
    if not isinstance(raw, str):
        return None
    m = _ENG_NUM_RE.match(raw)
    if not m:
        return None
    num = float(m.group(1))
    sfx = m.group(2).lower()
    if not sfx:
        return num
    if sfx in _ENG_SCALE:
        return num * _ENG_SCALE[sfx]
    if len(sfx) > 1 and sfx[0] in _ENG_SCALE:
        return num * _ENG_SCALE[sfx[0]]
    return None


def _needs_pas_cdf_refresh(
    inst_name: str,
    spec: DesignSpec,
    pdk_profile: PDKProfile,
    cdf_vals: Mapping[str, str],
) -> bool:
    """Return True when the instance uses a Cadence PAS PDK CDF (e.g. SilTerra/TSMC PAS)."""
    if any(k in cdf_vals for k in ("fingerWidth", "fingerLength", "numFinger", "totalWidth")):
        return True
    dev = _lookup_device_for_instance(inst_name, None, spec, pdk_profile)
    if dev is None:
        return False
    return (
        "pasUpdateParamList" in dev.readonly_cdf
        or "fingerWidth" in dev.editable_cdf
    )


def _refresh_pas_instance_cdf(
    client: Any,
    lib: str,
    cell: str,
    inst_name: str,
    cdf_vals: Mapping[str, str],
) -> bool:
    """Run PAS-compatible instance-CDF initialization and callbacks on *inst_name*.

    Standard ``set_instance_params`` evaluates callbacks against ``cCDF`` without
    calling ``PasCdfFormInit(iCDF)``. On Cadence PAS PDKs (such as SilTerra C13),
    that leaves derived parameters (``totalWidth``, ``as/ad/ps/pd``, ``nrs/nrd``)
    stale. This helper runs ``PasCdfFormInit(iCDF)`` + each modified parameter's
    callback on the instance CDF and commits with ``cdfUpdateInstParam``.
    """
    from virtuoso_bridge.virtuoso.ops import escape_skill_string, q

    kv_tokens = " ".join(f"{q(str(k))} {q(str(v))}" for k, v in cdf_vals.items())
    skill = (
        "let((cv inst cdf cdfgData cdfgForm kv pair pname pval p cb) "
        f'cv = dbOpenCellViewByType("{escape_skill_string(lib)}" "{escape_skill_string(cell)}" "schematic" "schematic" "a") '
        'unless(cv error("schematic cellview not found")) '
        "unwindProtect(progn("
        f'inst = car(setof(x cv~>instances x~>name == "{escape_skill_string(inst_name)}")) '
        'unless(inst error("instance not found")) '
        "cdf = cdfGetInstCDF(inst) "
        "when(cdf "
        "cdfgData = cdf "
        "cdfgForm = nil "
        f"kv = list({kv_tokens}) "
        "pair = kv "
        "while(pair "
        "pname = car(pair) pval = cadr(pair) "
        'dbReplaceProp(inst sprintf(nil "%s" pname) "string" pval) '
        "when(get(cdf pname) putprop(get(cdf pname) pval 'value)) "
        "pair = cddr(pair)) "
        "when(isCallable('PasCdfFormInit) errset(PasCdfFormInit(cdf) t)) "
        "pair = kv "
        "while(pair "
        "pname = car(pair) p = get(cdf pname) cb = when(p p~>callback) "
        'when(and(stringp(cb) cb != "") errset(evalstring(cb) t)) '
        "pair = cddr(pair)) "
        "when(isCallable('cdfUpdateInstParam) errset(cdfUpdateInstParam(inst) t))) "
        "schCheck(cv) dbSave(cv) t) "
        "when(cv dbClose(cv))))"
    )
    res = client.execute_skill(skill)
    return bool(getattr(res, "ok", False))


def _check_readback_consistency(
    updates_by_inst: Mapping[str, Mapping[str, str]],
    readback_instances: Mapping[str, Mapping[str, Any]],
) -> tuple[list[str], list[str]]:
    """Verify applied CDF values and derived ``totalWidth = fingerWidth * numFinger``.

    Returns ``(all_mismatches, derived_cdf_mismatches)``.
    """
    mismatches: list[str] = []
    derived_mismatches: list[str] = []
    for inst_name, expected in updates_by_inst.items():
        rb = readback_instances.get(inst_name)
        if not isinstance(rb, Mapping):
            mismatches.append(f"{inst_name}: missing from schematic readback")
            continue
        for key, exp_str in expected.items():
            if key not in rb:
                continue
            exp_f = _parse_eng_value(exp_str)
            act_f = _parse_eng_value(rb.get(key))
            if exp_f is not None and act_f is not None:
                tol = max(abs(exp_f) * 1e-2, 1e-15)
                if abs(act_f - exp_f) > tol:
                    mismatches.append(f"{inst_name}.{key}: expected {exp_str}, read back {rb.get(key)!r}")
            elif str(rb.get(key)).strip() != str(exp_str).strip():
                mismatches.append(f"{inst_name}.{key}: expected {exp_str!r}, read back {rb.get(key)!r}")

        # Derived width check for PAS / multi-finger PDKs (stale totalWidth -> netlist mismatch!)
        if "fingerWidth" in rb and "numFinger" in rb and "totalWidth" in rb:
            fw = _parse_eng_value(rb.get("fingerWidth"))
            nf = _parse_eng_value(rb.get("numFinger"))
            tw = _parse_eng_value(rb.get("totalWidth"))
            if fw is not None and nf is not None and tw is not None and fw > 0 and nf >= 1:
                exp_tw = fw * nf
                if abs(tw - exp_tw) > max(exp_tw * 1e-2, 1e-15):
                    msg = (
                        f"{inst_name}.totalWidth={rb.get('totalWidth')!r} stale "
                        f"(expected fingerWidth*numFinger = {format_eng(exp_tw)})"
                    )
                    mismatches.append(msg)
                    derived_mismatches.append(msg)
    return mismatches, derived_mismatches


def _lookup_device_for_instance(
    inst_name: str,
    dev_alias: str | None,
    spec: DesignSpec,
    pdk_profile: PDKProfile,
) -> PDKDeviceProfile | None:
    """Resolve the best matching PDKDeviceProfile for *inst_name* (None for passives)."""
    if dev_alias and dev_alias in pdk_profile.devices:
        return pdk_profile.devices[dev_alias]
    upper = inst_name.upper()
    if upper.startswith(("R", "C", "L", "V", "I")):
        return None
    if upper.startswith(("MP", "PM")) and pdk_profile.pmos is not None:
        return pdk_profile.pmos
    if upper.startswith(("MN", "NM")) and pdk_profile.nmos is not None:
        return pdk_profile.nmos
    if spec.polarity == "pmos" and pdk_profile.pmos is not None:
        return pdk_profile.pmos
    if pdk_profile.nmos is not None:
        return pdk_profile.nmos
    if pdk_profile.pmos is not None:
        return pdk_profile.pmos
    return next(iter(pdk_profile.devices.values()), None)


def resolve_cdf_updates_from_spec(
    spec: DesignSpec,
    pdk_profile: PDKProfile,
    snapped_params: Mapping[str, float],
) -> dict[str, dict[str, str]]:
    """Translate ``spec.parameters[*].cdf_targets`` into ``{inst_name: {cdf_key: str_val}}``."""
    # First pass: collect raw logical assignments per instance
    raw_by_inst: dict[str, dict[str, tuple[float, str, str | None]]] = {}
    for p in spec.parameters:
        if p.name not in snapped_params:
            continue
        val = float(snapped_params[p.name])
        for target in p.cdf_targets:
            if ":" not in target:
                raise ValueError(
                    f"Invalid cdf_target {target!r} on parameter {p.name!r}; "
                    "expected '<INST>:<param>' or '<INST>@<device_alias>:<param>'"
                )
            inst_part, key_part = target.split(":", 1)
            if "@" in inst_part:
                inst_name, dev_alias = inst_part.split("@", 1)
            else:
                inst_name, dev_alias = inst_part, None
            inst_name = inst_name.strip()
            key_part = key_part.strip()
            raw_by_inst.setdefault(inst_name, {})[key_part] = (val, p.kind, dev_alias)

    # Legacy fallback if a current-mirror spec omitted cdf_targets
    if not raw_by_inst and spec.circuit_type in ("current_mirror_2t", "current_mirror_cascode"):
        dev = _select_device(pdk_profile, spec.polarity)
        inst_names = ["M_REF", "M_OUT"]
        if spec.circuit_type == "current_mirror_cascode":
            inst_names.extend(["M_CAS_REF", "M_CAS_OUT"])
        return {
            name: _instance_cdf_values(name, spec, snapped_params, dev)
            for name in inst_names
        }

    resolved: dict[str, dict[str, str]] = {}
    for inst_name, entries in raw_by_inst.items():
        # Pick device profile if any entry references a MOS shorthand or alias
        sample_alias = next((alias for (_v, _k, alias) in entries.values() if alias), None)
        dev = _lookup_device_for_instance(inst_name, sample_alias, spec, pdk_profile)
        nf_val = int(round(entries["nf"][0])) if "nf" in entries else 1

        inst_cdf: dict[str, str] = {}
        for key, (val, p_kind, entry_alias) in entries.items():
            eff_dev = (
                pdk_profile.devices.get(entry_alias, dev)
                if entry_alias
                else dev
            )
            if key in _MOS_SHORTHANDS and eff_dev is not None:
                if key in ("w", "wf"):
                    wf_key = eff_dev.shorthand_map.get("wf")
                    w_key = eff_dev.shorthand_map.get("w", "w")
                    if eff_dev.width_is_per_finger is False:
                        if wf_key:
                            inst_cdf[wf_key] = format_eng(val)
                        else:
                            inst_cdf[w_key] = format_eng(val * max(1, nf_val))
                    elif eff_dev.width_is_per_finger is True:
                        inst_cdf[w_key] = format_eng(val)
                    else:
                        target_w = wf_key if (key == "wf" and wf_key) else w_key
                        inst_cdf[target_w] = format_eng(val)
                elif key == "nf":
                    nf_key = eff_dev.shorthand_map.get("nf", "nf")
                    inst_cdf[nf_key] = str(max(1, int(round(val))))
                elif key == "m":
                    m_key = eff_dev.shorthand_map.get("m", "m")
                    inst_cdf[m_key] = str(max(1, int(round(val))))
                else:
                    mapped = eff_dev.shorthand_map.get(key, key)
                    inst_cdf[mapped] = (
                        str(int(round(val))) if p_kind == "int" else format_eng(val)
                    )
            else:
                inst_cdf[key] = (
                    str(int(round(val))) if p_kind == "int" else format_eng(val)
                )
        if inst_cdf:
            resolved[inst_name] = inst_cdf

    return resolved


def verify_cdf_plan(
    spec: DesignSpec,
    pdk_profile: PDKProfile,
    params: Mapping[str, float],
) -> dict[str, Any]:
    """Offline dry-run verification of CDF target mappings before touching Virtuoso."""
    snapped = snap_params(params, spec.parameters)
    warnings: list[str] = []
    updates_by_inst = resolve_cdf_updates_from_spec(spec, pdk_profile, snapped)
    for p in spec.parameters:
        if p.name not in snapped:
            warnings.append(f"Parameter {p.name!r} missing from input params")
    return {
        "ok": len(warnings) == 0,
        "snapped_params": snapped,
        "updates_by_inst": updates_by_inst,
        "warnings": warnings,
    }


def sync_params_to_schematic(
    client: Any,
    lib: str,
    cell: str,
    spec: DesignSpec,
    pdk_profile: PDKProfile,
    params: Mapping[str, float],
    *,
    use_dialog_guard: bool = False,
    verify_readback: bool = True,
) -> dict[str, Any]:
    """Push winning sizing parameters back to a Virtuoso schematic with PDK CDF callbacks.

    Opens the schematic window, updates every targeted instance (MOS and passives)
    via ``set_instance_params`` (executing real PDK CDF callbacks so derived
    parameters like ``ad/as/pd/ps/totalWidth`` match the Virtuoso GUI), runs
    ``check_and_save``, and reads back parameter evidence.
    """
    from virtuoso_bridge.virtuoso.schematic.params import set_instance_params

    if use_dialog_guard:
        client.dialogs.enable_guard(protect_inflight=True)

    snapped = snap_params(params, spec.parameters)
    updates_by_inst = resolve_cdf_updates_from_spec(spec, pdk_profile, snapped)

    # Ensure target schematic is the active edit cellview for set_instance_params
    win_res = client.open_window(lib, cell, view="schematic")
    if not win_res.ok:
        raise RuntimeError(f"Failed to open schematic window {lib}/{cell}: {win_res.errors}")

    applied: dict[str, dict[str, str]] = {}
    failed_instances: dict[str, str] = {}
    pas_refreshed: list[str] = []
    for inst_name, cdf_vals in updates_by_inst.items():
        if cdf_vals:
            try:
                if (
                    hasattr(client, "execute_skill")
                    and _needs_pas_cdf_refresh(inst_name, spec, pdk_profile, cdf_vals)
                ):
                    # PAS PDK path: open target (lib, cell) directly (immune to multi-window
                    # geGetEditCellView focus drift) and execute PasCdfFormInit + iCDF callbacks.
                    if not _refresh_pas_instance_cdf(client, lib, cell, inst_name, cdf_vals):
                        raise RuntimeError(f"PAS CDF refresh failed for {inst_name} in {lib}/{cell}")
                    applied[inst_name] = dict(cdf_vals)
                    pas_refreshed.append(inst_name)
                else:
                    applied[inst_name] = set_instance_params(
                        client, inst_name, param_filters=None, **cdf_vals
                    )
            except Exception as exc:
                failed_instances[inst_name] = str(exc)

    check_report = client.schematic.check_and_save(lib, cell)
    result: dict[str, Any] = {
        "lib": lib,
        "cell": cell,
        "snapped_params": snapped,
        "applied_cdf": applied,
        "pas_refreshed": pas_refreshed,
        "failed_instances": failed_instances,
        "check_ok": bool(check_report.ok) and not failed_instances,
        "check_status": str(check_report.status),
        "errors": check_report.check_error_count + len(failed_instances),
        "warnings": check_report.check_warning_count,
    }

    if verify_readback:
        readback = client.schematic.read(lib, cell, include_param_evidence=True)
        target_insts = set(updates_by_inst.keys())
        rb_map = {
            inst.get("name"): inst.get("params", {})
            for inst in (readback.get("instances") or [])
            if isinstance(inst, dict) and inst.get("name") in target_insts
        }
        result["readback_instances"] = rb_map
        mismatches, derived_mismatches = _check_readback_consistency(updates_by_inst, rb_map)
        result["readback_mismatches"] = mismatches
        if derived_mismatches:
            result["check_ok"] = False

    return result
