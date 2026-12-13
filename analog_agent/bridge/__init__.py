"""EDA & SPICE bridge layer: PDK introspection, Spectre runner, CDF back-annotation, and schematic topology builder."""

from __future__ import annotations

from analog_agent.bridge.backannotate import resolve_cdf_updates_from_spec, sync_params_to_schematic
from analog_agent.bridge.pdk import (
    discover_pdk_device,
    format_eng,
    parse_eng,
    resolve_shorthand_map,
    snap_params,
    snap_value,
)
from analog_agent.bridge.runner import (
    analyze_circuit_raw,
    render_run_deck,
    run_sensitivity_probe,
)
from analog_agent.bridge.topology_builder import (
    TopologySchematicBuilder,
    build_topology_symbol_skill,
    snap_grid,
)

__all__ = [
    "TopologySchematicBuilder",
    "analyze_circuit_raw",
    "build_topology_symbol_skill",
    "discover_pdk_device",
    "format_eng",
    "parse_eng",
    "render_run_deck",
    "resolve_cdf_updates_from_spec",
    "resolve_shorthand_map",
    "run_sensitivity_probe",
    "snap_grid",
    "snap_params",
    "snap_value",
    "sync_params_to_schematic",
]
