"""Outer-loop Virtuoso CDF back-annotation and GUI-equivalent verification."""

from __future__ import annotations

from typing import Any, Mapping

from analog_agent.circuits.current_mirror import _instance_cdf_values, _select_device
from analog_agent.pdk import snap_params
from analog_agent.schemas import DesignSpec, PDKProfile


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

    Opens the schematic window, updates each transistor via ``set_instance_params``
    (executing real PDK/TSMC65 CDF callbacks so derived parameters like ``ad/as/pd/ps``
    match the Virtuoso GUI), runs ``check_and_save``, and reads back param evidence.
    """
    from virtuoso_bridge.virtuoso.schematic.params import set_instance_params

    if use_dialog_guard:
        client.dialogs.enable_guard(protect_inflight=True)

    dev = _select_device(pdk_profile, spec.polarity)
    snapped = snap_params(params, spec.parameters)

    inst_names = ["M_REF", "M_OUT"]
    if spec.circuit_type == "current_mirror_cascode":
        inst_names.extend(["M_CAS_REF", "M_CAS_OUT"])

    # Ensure target schematic is the active edit cellview for set_instance_params
    win_res = client.open_window(lib, cell, view="schematic")
    if not win_res.ok:
        raise RuntimeError(f"Failed to open schematic window {lib}/{cell}: {win_res.errors}")

    applied: dict[str, dict[str, str]] = {}
    for inst_name in inst_names:
        cdf_vals = _instance_cdf_values(inst_name, spec, snapped, dev)
        if cdf_vals:
            applied[inst_name] = set_instance_params(
                client, inst_name, param_filters=None, **cdf_vals
            )

    check_report = client.schematic.check_and_save(lib, cell)
    result: dict[str, Any] = {
        "lib": lib,
        "cell": cell,
        "snapped_params": snapped,
        "applied_cdf": applied,
        "check_ok": bool(check_report.ok),
        "check_status": str(check_report.status),
        "errors": check_report.check_error_count,
        "warnings": check_report.check_warning_count,
    }

    if verify_readback:
        readback = client.schematic.read(lib, cell, include_param_evidence=True)
        result["readback_instances"] = {
            inst.get("name"): inst.get("params", {})
            for inst in (readback.get("instances") or [])
            if isinstance(inst, dict) and inst.get("name") in inst_names
        }

    return result
