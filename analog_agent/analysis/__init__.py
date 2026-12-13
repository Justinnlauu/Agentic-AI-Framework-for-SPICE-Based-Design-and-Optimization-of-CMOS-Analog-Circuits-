"""Universal PSF ASCII metric extraction, role-aware DC OP checks, and Pareto conflict detection."""

from __future__ import annotations

from analog_agent.analysis.metrics import (
    analyze_generic_psf,
    detect_pareto_conflicts,
    load_and_run_custom_analyzer,
)

__all__ = [
    "analyze_generic_psf",
    "detect_pareto_conflicts",
    "load_and_run_custom_analyzer",
]
