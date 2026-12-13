"""Pydantic v2 data contracts for agentic CMOS analog design and optimization."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal

from pydantic import BaseModel, Field


MOS_REGION_NAMES: dict[int, str] = {
    0: "cutoff",
    1: "triode",
    2: "saturation",
    3: "subthreshold",
    4: "breakdown",
}


def utc_now_iso() -> str:
    """Return an ISO-8601 UTC timestamp."""
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


class PDKDeviceProfile(BaseModel):
    """Observed PDK device metadata discovered from a live Virtuoso library."""

    lib: str
    cell: str
    view: str = "symbol"
    terminals: list[str] = Field(default_factory=lambda: ["D", "G", "S", "B"])
    editable_cdf: dict[str, str] = Field(default_factory=dict)
    readonly_cdf: list[str] = Field(default_factory=list)
    shorthand_map: dict[str, str] = Field(default_factory=dict)
    grid_m: float = 5e-9
    min_l_m: float = 60e-9
    min_w_m: float = 120e-9
    max_w_m: float = 100e-6
    model_name: str | None = None
    width_is_per_finger: bool | None = None


class PDKProfile(BaseModel):
    """Project-local PDK profile stored strictly inside gitignored workspace dirs."""

    pdk_name: str = "tsmc65"
    lib: str
    nmos: PDKDeviceProfile | None = None
    pmos: PDKDeviceProfile | None = None
    devices: dict[str, PDKDeviceProfile] = Field(default_factory=dict)
    model_includes: list[str] = Field(default_factory=list)
    default_corner: str = "tt"
    discovered_at: str = Field(default_factory=utc_now_iso)
    source: Literal["live_virtuoso", "manual"] = "live_virtuoso"
    notes: list[str] = Field(default_factory=list)


class ParameterSpec(BaseModel):
    """Bounds, grid, and CDF mapping for one tunable circuit parameter.

    ``cdf_targets`` entries follow ``"<INST>:<param_or_shorthand>"``, e.g.
    ``"MN_INP:wf"``, ``"M_REF:nf"``, ``"R_F1:r"``, ``"L_PK_O:l"``.
    """

    name: str
    min_val: float
    max_val: float
    grid: float | None = None
    kind: Literal["float", "int"] = "float"
    unit: str = ""
    cdf_targets: list[str] = Field(default_factory=list)


class SpecConstraint(BaseModel):
    """A single electrical specification target."""

    metric: str
    op: Literal[">=", "<=", "=="]
    target: float
    weight: float = 1.0
    hard: bool = True
    unit: str = ""
    tolerance: float = 0.0


class DeviceRoleSpec(BaseModel):
    """Expected DC operating-point role for one transistor instance."""

    inst: str
    expected_region: Literal["saturation", "triode", "cutoff", "subthreshold", "any"] = "saturation"
    min_sat_margin_v: float | None = 0.05
    role_note: str = ""


ExtractorKind = Literal[
    "ac_gain_db",
    "ac_bw_3db_hz",
    "ac_ugbw_hz",
    "ac_phase_margin_deg",
    "ac_peaking_db",
    "ac_group_delay_ripple_s",
    "dc_scalar",
    "dc_power_w",
    "dc_swing_compliance_v",
    "tran_pp",
    "tran_overshoot_pct",
    "tran_slew_rate_v_per_s",
    "tran_settling_time_s",
    "tran_eye_height_v",
    "tran_eye_width_s",
    "noise_integrated_rms",
    "expr",
]


class MetricExtractorSpec(BaseModel):
    """Declarative PSF metric extraction rule stored in ``spec.yaml``."""

    name: str
    kind: ExtractorKind
    signal: str = ""
    ref_signal: str | None = None
    analysis_file: str | None = None
    options: dict[str, Any] = Field(default_factory=dict)


class DesignSpec(BaseModel):
    """Machine-readable design specification contract for any CMOS analog block."""

    project_name: str
    circuit_type: str = "current_mirror_2t"
    polarity: Literal["nmos", "pmos"] = "nmos"
    vdd_v: float = 1.2
    i_ref_a: float = 50e-6
    target_ratio: float = 1.0
    v_out_nom_v: float = 0.6
    v_cas_bias_v: float | None = None
    temp_c: float = 27.0
    compliance_tol_pct: float = 5.0
    dut_netlist: str | None = None
    tb_netlists: list[str] = Field(default_factory=list)
    run_netlist: str = "netlist/runs/run_base.scs"
    testbench_vars: dict[str, float] = Field(default_factory=dict)
    device_roles: list[DeviceRoleSpec] = Field(default_factory=list)
    metric_extractors: list[MetricExtractorSpec] = Field(default_factory=list)
    custom_analyzer: str | None = None
    parameters: list[ParameterSpec] = Field(default_factory=list)
    constraints: list[SpecConstraint] = Field(default_factory=list)
    objective_metric: str = "p_dc_w"
    objective_sense: Literal["min", "max"] = "min"
    initial_params: dict[str, float] = Field(default_factory=dict)


class TransistorOP(BaseModel):
    """Compact DC operating-point summary for a single MOS transistor."""

    inst: str
    region: int | None = None
    region_name: str = "unknown"
    expected_region: str | None = None
    role_ok: bool | None = None
    id_a: float | None = None
    vgs_v: float | None = None
    vth_v: float | None = None
    vov_v: float | None = None
    vds_v: float | None = None
    vdsat_v: float | None = None
    sat_margin_v: float | None = None
    gm_s: float | None = None
    gds_s: float | None = None
    gm_over_id: float | None = None
    intrinsic_gain: float | None = None
    cgg_f: float | None = None


class SpecMargin(BaseModel):
    """Signed evaluation of one SpecConstraint against simulated metrics."""

    metric: str
    op: Literal[">=", "<=", "=="]
    actual: float | None = None
    target: float
    margin: float | None = None
    normalized_violation: float = 0.0
    passed: bool = False
    hard: bool = True
    unit: str = ""


class AnalysisDigest(BaseModel):
    """Deterministic Python measurement digest handed to the coding agent."""

    circuit_type: str
    sim_ok: bool
    transistors: list[TransistorOP] = Field(default_factory=list)
    metrics: dict[str, float | None] = Field(default_factory=dict)
    margins: list[SpecMargin] = Field(default_factory=list)
    all_hard_passed: bool = False
    total_violation: float = 0.0
    scalar_score: float = 1e6
    diagnostics: list[str] = Field(default_factory=list)
    pareto_conflicts: list[str] = Field(default_factory=list)


class IterationRecord(BaseModel):
    """One append-only experiment iteration entry in iterations.jsonl."""

    iter_id: int
    parent_iter_id: int | None = None
    timestamp: str = Field(default_factory=utc_now_iso)
    phase: Literal[
        "smoke",
        "physics",
        "sensitivity",
        "optimizer",
        "cdf_verify",
        "signoff",
    ] = "physics"
    params: dict[str, float] = Field(default_factory=dict)
    param_diff: dict[str, dict[str, float | None]] = Field(default_factory=dict)
    rationale: str = ""
    expected_effects: str = ""
    netlist_sha256: str | None = None
    sim_mode: str = "ax"
    sim_ok: bool = False
    sim_errors: list[str] = Field(default_factory=list)
    digest: AnalysisDigest | None = None
    is_best: bool = False
    virtuoso_synced: bool = False
    artifacts: dict[str, str] = Field(default_factory=dict)
    metadata: dict[str, Any] = Field(default_factory=dict)
