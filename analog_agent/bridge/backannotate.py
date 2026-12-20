"""Outer-loop Virtuoso CDF back-annotation and GUI-equivalent verification.

Supports any CMOS analog circuit (current mirrors, OTAs, op-amps, TIAs, limiting
amplifiers, comparators) by driving updates generically from
``ParameterSpec.cdf_targets`` (``"<INST>:<cdf_param_or_shorthand>"`` or
``"<INST>@<device_alias>:<cdf_param_or_shorthand>"``), covering both MOS
transistors (with PDK shorthand & per-finger/total-width resolution) and passive
components (``res``, ``cap``, ``ind``).
"""

from __future__ import annotations

from typing import Any, Mapping

from analog_agent.circuits.current_mirror import _instance_cdf_values, _select_device
from analog_agent.bridge.pdk import format_eng, snap_params
from analog_agent.schemas import DesignSpec, PDKDeviceProfile, PDKProfile

_MOS_SHORTHANDS = frozenset({"w", "wf", "l", "nf", "m"})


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
    for inst_name, cdf_vals in updates_by_inst.items():
        if cdf_vals:
            try:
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
        "failed_instances": failed_instances,
        "check_ok": bool(check_report.ok) and not failed_instances,
        "check_status": str(check_report.status),
        "errors": check_report.check_error_count + len(failed_instances),
        "warnings": check_report.check_warning_count,
    }

    if verify_readback:
        readback = client.schematic.read(lib, cell, include_param_evidence=True)
        target_insts = set(updates_by_inst.keys())
        result["readback_instances"] = {
            inst.get("name"): inst.get("params", {})
            for inst in (readback.get("instances") or [])
            if isinstance(inst, dict) and inst.get("name") in target_insts
        }

    return result
