"""Agentic SPICE-based CMOS analog design and optimization layer on top of virtuoso-bridge."""

from __future__ import annotations

from analog_agent.analysis.metrics import (
    analyze_generic_psf,
    compute_eye_opening,
    detect_pareto_conflicts,
    evaluate_constraints,
    extract_ac_bode,
    extract_all_transistor_ops,
)
from analog_agent.schemas import (
    AnalysisDigest,
    DesignSpec,
    DeviceRoleSpec,
    IterationRecord,
    MetricExtractorSpec,
    ParameterSpec,
    PDKDeviceProfile,
    PDKProfile,
    SpecConstraint,
    SpecMargin,
    TransistorOP,
)
from analog_agent.bridge.topology_builder import (
    TopologySchematicBuilder,
    build_topology_symbol_skill,
)

__all__ = [
    "AnalysisDigest",
    "DesignSpec",
    "DeviceRoleSpec",
    "IterationRecord",
    "MetricExtractorSpec",
    "PDKDeviceProfile",
    "PDKProfile",
    "ParameterSpec",
    "SpecConstraint",
    "SpecMargin",
    "TopologySchematicBuilder",
    "TransistorOP",
    "analyze_generic_psf",
    "build_topology_symbol_skill",
    "compute_eye_opening",
    "detect_pareto_conflicts",
    "evaluate_constraints",
    "extract_ac_bode",
    "extract_all_transistor_ops",
]
