"""Hierarchical modular CMOS analog circuit builder (Virtuoso schematic+symbol & Spectre subcircuits).

When a CMOS analog circuit grows beyond a single primitive stage (``N_MOS >= 6``,
Tier 2–3, or ``>= 2`` distinct functional stages), dumping all devices onto one
flat schematic makes both visual inspection and per-stage electrical debugging
difficult. ``ModularCircuitBuilder`` decomposes complex designs into clean,
reusable functional sub-blocks:

1. **Leaf module schematics**: Built via ``TopologySchematicBuilder`` with textbook
   symmetry, real Manhattan wiring, exact-span rails, and PDK CDF callbacks.
2. **Leaf module symbols**: Auto-generated cleanly from each leaf schematic's pin
   list (inputs on left, outputs on right, supplies top/bottom) via Virtuoso SKILL.
3. **Top-level hierarchical schematic**: Instantiates leaf symbols left-to-right on
   a wide readable grid and wires inter-stage nodes + top-level I/O pins explicitly.
4. **Modular Spectre subcircuits**: Emits clean per-block ``subckt`` files under
   ``netlist/dut/blocks/<block>.scs`` plus a readable structural top-level DUT
   ``netlist/dut/<top>.scs`` (passing Gate 2A netlist lint with zero errors).
5. **Architecture block-diagram PNG**: Renders a crisp, publication-grade modular
   topology diagram suitable for signoff dashboards and Google Docs Tab 1 reports.
"""

from __future__ import annotations

import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

from analog_agent.bridge.pdk import format_eng
from analog_agent.bridge.topology_builder import TopologySchematicBuilder, snap_grid
from analog_agent.schemas import DesignSpec, PDKDeviceProfile, PDKProfile


@dataclass(slots=True)
class SubBlockSpec:
    """Specification of a single reusable analog functional sub-block."""

    inst_name: str
    cell_name: str
    title: str
    role: str  # e.g. "input_stage", "gain_stage", "cascode_stage", "compensation", "bias_mirror", "reference_core"
    inputs: list[str] = field(default_factory=list)
    outputs: list[str] = field(default_factory=list)
    supplies: list[str] = field(default_factory=lambda: ["VDD", "VSS"])
    summary: str = ""
    devices: list[str] = field(default_factory=list)
    spectre_ports: list[str] = field(default_factory=list)
    spectre_params: dict[str, str] = field(default_factory=dict)
    spectre_body: list[str] = field(default_factory=list)
    build_leaf_fn: Callable[[str, str, PDKProfile, Mapping[str, float]], TopologySchematicBuilder] | None = None


@dataclass(slots=True)
class HierarchicalCircuitPlan:
    """Top-level modular architecture connecting leaf sub-blocks left-to-right."""

    top_cell: str
    circuit_type: str
    title: str
    blocks: list[SubBlockSpec]
    top_pins: list[tuple[str, str]]  # (pin_name, direction: input|output|inputOutput)
    connections: dict[str, dict[str, str]]  # inst_name -> {pin_name: top_net_name}
    inter_stage_nets: list[tuple[str, str, str]] = field(default_factory=list)  # (src_inst, dst_inst, net_label)
    params: dict[str, float] = field(default_factory=dict)
    notes: list[str] = field(default_factory=list)

    def to_summary_dict(self) -> dict[str, Any]:
        return {
            "top_cell": self.top_cell,
            "circuit_type": self.circuit_type,
            "title": self.title,
            "n_modules": len(self.blocks),
            "modules": [
                {
                    "inst": b.inst_name,
                    "cell": b.cell_name,
                    "title": b.title,
                    "role": b.role,
                    "inputs": list(b.inputs),
                    "outputs": list(b.outputs),
                    "supplies": list(b.supplies),
                    "devices": list(b.devices),
                    "summary": b.summary,
                }
                for b in self.blocks
            ],
            "inter_stage_nets": [
                {"from": s, "to": d, "net": n} for s, d, n in self.inter_stage_nets
            ],
            "notes": list(self.notes),
        }


def should_modularize(spec: DesignSpec) -> tuple[bool, str]:
    """Decide whether *spec* should be built hierarchically into reusable functional blocks."""
    n_roles = len(spec.device_roles)
    ct = spec.circuit_type.lower()
    if spec.tier in ("tier2", "tier3") or n_roles >= 6:
        return (
            True,
            f"Recommended modular hierarchy ({spec.tier}, {n_roles} devices, D={spec.tunable_dim_d}): "
            "separating into functional stages improves schematic readability, per-stage debugging, and reuse.",
        )
    if any(k in ct for k in ("opamp", "ota", "bandgap", "tia", "receiver", "cascode")):
        return (
            True,
            f"Recommended modular hierarchy for multi-stage topology '{spec.circuit_type}'.",
        )
    return (
        False,
        f"Single-stage primitive ({spec.tier}, {n_roles} devices): a flat TopologySchematicBuilder sheet is sufficient.",
    )


def _mos_cdf_params(
    dev: PDKDeviceProfile | None,
    w_total: float,
    l_val: float,
    nf: int = 4,
) -> tuple[dict[str, str], bool]:
    """Translate logical (W_total, L, nf) into PDK-specific CDF strings + PAS init flag."""
    if dev is None:
        return {"w": format_eng(w_total), "l": format_eng(l_val), "nf": str(nf)}, False
    run_pas = "fingerWidth" in dev.editable_cdf or "pasUpdateParamList" in dev.readonly_cdf
    nf_key = dev.shorthand_map.get("nf", "nf")
    l_key = dev.shorthand_map.get("l", "l")
    wf_key = dev.shorthand_map.get("wf")
    w_key = dev.shorthand_map.get("w", "w")
    w_finger = max(w_total / max(nf, 1), 120e-9)
    out: dict[str, str] = {l_key: format_eng(l_val), nf_key: str(max(1, nf))}
    if dev.width_is_per_finger is False and wf_key:
        out[wf_key] = format_eng(w_finger)
    elif dev.width_is_per_finger is True:
        out[w_key] = format_eng(w_finger)
    else:
        out[w_key] = format_eng(w_total)
    return out, run_pas


# ---------------------------------------------------------------------------
# Leaf Schematic Builders for Reusable Analog Building Blocks
# ---------------------------------------------------------------------------


def _build_diff_input_leaf(
    lib: str,
    cell: str,
    pdk: PDKProfile,
    params: Mapping[str, float],
) -> TopologySchematicBuilder:
    """Textbook 5T NMOS differential pair with active PMOS current-mirror load & tail source."""
    nmos = pdk.nmos or PDKDeviceProfile(lib="analogLib", cell="nmos4")
    pmos = pdk.pmos or PDKDeviceProfile(lib="analogLib", cell="pmos4")

    w_in = float(params.get("w_in", 12e-6))
    l_in = float(params.get("l_in", 180e-9))
    w_load = float(params.get("w_load", 10e-6))
    l_load = float(params.get("l_load", 250e-9))
    w_tail = float(params.get("w_tail", 14e-6))

    cdf_in, pas_n = _mos_cdf_params(nmos, w_in, l_in, nf=4)
    cdf_ld, pas_p = _mos_cdf_params(pmos, w_load, l_load, nf=4)
    cdf_tl, _ = _mos_cdf_params(nmos, w_tail, l_load, nf=4)

    tb = TopologySchematicBuilder(lib, cell)
    x_l, x_r = 2.0, 4.0
    x_mid = 3.0
    y_vss, y_tail, y_in, y_ld, y_vdd = 0.0, 1.25, 2.5, 4.0, 5.25

    tb.add_rails(x_left=0.5, x_right=5.5, y_vdd=y_vdd, y_vss=y_vss, vdd_x_span=(0.5, x_r), vss_x_span=(0.5, x_mid))

    # Tail current source centered at x_mid
    m_tail = tb.add_mos(
        nmos.lib, nmos.cell, "MN_TAIL", x_mid, y_tail,
        polarity="nmos", gate_side="L", drain="N_TAIL", gate="VBN", source="VSS", bulk="VSS",
        params=cdf_tl, run_pas_init=pas_n, wire_source_to_y=y_vss, bulk_tie_to_source=True,
    )
    tb.add_pin("VBN", "input", 0.5, y_tail, connect_to=(x_mid - 0.25, y_tail))

    # Differential input pair facing outward (VINP on left, VINN on right)
    m_inp = tb.add_mos(
        nmos.lib, nmos.cell, "MN_INP", x_l, y_in,
        polarity="nmos", gate_side="L", drain="N_MIR", gate="VINP", source="N_TAIL", bulk="VSS",
        params=cdf_in, run_pas_init=pas_n, bulk_tie_to_source=False,
    )
    m_inn = tb.add_mos(
        nmos.lib, nmos.cell, "MN_INN", x_r, y_in,
        polarity="nmos", gate_side="R", drain="VOUT1", gate="VINN", source="N_TAIL", bulk="VSS",
        params=cdf_in, run_pas_init=pas_n, bulk_tie_to_source=False,
    )
    tb.add_pin("VINP", "input", 0.5, y_in, connect_to=(x_l - 0.25, y_in))
    tb.add_pin("VINN", "input", 5.5, y_in, connect_to=(x_r + 0.25, y_in))
    # Shared tail bus connecting MN_INP.S, MN_INN.S, and MN_TAIL.D
    tb.add_wire_terms(m_inp, "S", m_inn, "S", mode="hv", net="N_TAIL")
    tb.add_wire_term_to_pt(m_tail, "D", (x_mid, y_in - 0.375), mode="vh", net="N_TAIL")

    # Active PMOS mirror load facing inward
    m_ld1 = tb.add_mos(
        pmos.lib, pmos.cell, "MP_LD1", x_l, y_ld,
        polarity="pmos", gate_side="R", drain="N_MIR", gate="N_MIR", source="VDD", bulk="VDD",
        params=cdf_ld, run_pas_init=pas_p, wire_source_to_y=y_vdd, bulk_tie_to_source=True,
    )
    m_ld2 = tb.add_mos(
        pmos.lib, pmos.cell, "MP_LD2", x_r, y_ld,
        polarity="pmos", gate_side="L", drain="VOUT1", gate="N_MIR", source="VDD", bulk="VDD",
        params=cdf_ld, run_pas_init=pas_p, wire_source_to_y=y_vdd, bulk_tie_to_source=True,
    )
    tb.add_wire_terms(m_ld1, "G", m_ld2, "G", mode="hv", net="N_MIR")
    tb.add_wire_terms(m_ld1, "D", m_ld1, "G", mode="hv", net="N_MIR")
    tb.add_wire_terms(m_inp, "D", m_ld1, "D", mode="vh", net="N_MIR")
    tb.add_wire_terms(m_inn, "D", m_ld2, "D", mode="vh", net="VOUT1")
    tb.add_pin("VOUT1", "output", 5.5, 3.25, connect_to=(x_r, 3.25))
    return tb


def _build_cs_output_leaf(
    lib: str,
    cell: str,
    pdk: PDKProfile,
    params: Mapping[str, float],
) -> TopologySchematicBuilder:
    """Class-A Common-Source PMOS output gain stage with NMOS active current sink."""
    nmos = pdk.nmos or PDKDeviceProfile(lib="analogLib", cell="nmos4")
    pmos = pdk.pmos or PDKDeviceProfile(lib="analogLib", cell="pmos4")

    w_op = float(params.get("w_out_p", 24e-6))
    w_on = float(params.get("w_out_n", 18e-6))
    l_ld = float(params.get("l_load", 250e-9))

    cdf_op, pas_p = _mos_cdf_params(pmos, w_op, l_ld, nf=8)
    cdf_on, pas_n = _mos_cdf_params(nmos, w_on, l_ld, nf=6)

    tb = TopologySchematicBuilder(lib, cell)
    x_col = 2.0
    y_vss, y_n, y_p, y_vdd = 0.0, 1.25, 2.75, 4.0
    tb.add_rails(x_left=0.5, x_right=3.5, y_vdd=y_vdd, y_vss=y_vss, vdd_x_span=(0.5, x_col), vss_x_span=(0.5, x_col))

    m_on = tb.add_mos(
        nmos.lib, nmos.cell, "MN_OUT", x_col, y_n,
        polarity="nmos", gate_side="L", drain="VOUT", gate="VBN", source="VSS", bulk="VSS",
        params=cdf_on, run_pas_init=pas_n, wire_source_to_y=y_vss, bulk_tie_to_source=True,
    )
    m_op = tb.add_mos(
        pmos.lib, pmos.cell, "MP_OUT", x_col, y_p,
        polarity="pmos", gate_side="L", drain="VOUT", gate="VIN_STG2", source="VDD", bulk="VDD",
        params=cdf_op, run_pas_init=pas_p, wire_source_to_y=y_vdd, bulk_tie_to_source=True,
    )
    tb.add_pin("VBN", "input", 0.5, y_n, connect_to=(x_col - 0.25, y_n))
    tb.add_pin("VIN_STG2", "input", 0.5, y_p, connect_to=(x_col - 0.25, y_p))
    tb.add_wire_terms(m_on, "D", m_op, "D", mode="vh", net="VOUT")
    tb.add_pin("VOUT", "output", 3.5, 2.0, connect_to=(x_col, 2.0))
    return tb


def _build_miller_comp_leaf(
    lib: str,
    cell: str,
    _pdk: PDKProfile,
    params: Mapping[str, float],
) -> TopologySchematicBuilder:
    """Miller RC pole-splitting + RHP-zero-nulling compensation network (analogLib cap + res)."""
    c_c = float(params.get("c_c", 1.0e-12))
    r_z = float(params.get("r_z", 1500.0))

    tb = TopologySchematicBuilder(lib, cell)
    y_sig = 1.5
    c_inst = tb.add_passive_h(
        "analogLib", "cap", "C_C", 1.75, y_sig,
        params={"c": format_eng(c_c)},
    )
    r_inst = tb.add_passive_h(
        "analogLib", "res", "R_Z", 3.25, y_sig,
        params={"r": format_eng(r_z)},
    )
    tb.add_wire_terms(c_inst, "MINUS", r_inst, "PLUS", mode="hv", net="N_RZ")
    tb.add_pin("IN_COMP", "inputOutput", 0.5, y_sig)
    tb.add_wire_term_to_pt(c_inst, "PLUS", (0.5, y_sig), mode="hv", net="IN_COMP")
    tb.add_pin("OUT_COMP", "inputOutput", 4.5, y_sig)
    tb.add_wire_term_to_pt(r_inst, "MINUS", (4.5, y_sig), mode="hv", net="OUT_COMP")
    return tb


def _build_tia_core_leaf(
    lib: str,
    cell: str,
    pdk: PDKProfile,
    params: Mapping[str, float],
) -> TopologySchematicBuilder:
    """Push-pull CMOS inverting core amplifier for wideband Shunt-Feedback TIA."""
    nmos = pdk.nmos or PDKDeviceProfile(lib="analogLib", cell="nmos4")
    pmos = pdk.pmos or PDKDeviceProfile(lib="analogLib", cell="pmos4")
    w_n = float(params.get("w_n_core", 24.0e-6))
    w_p = float(params.get("w_p_core", 36.0e-6))
    l_c = max(float(params.get("l_core", 130.0e-9)), 130.0e-9)

    cdf_n, pas_n = _mos_cdf_params(nmos, w_n, l_c, nf=6)
    cdf_p, pas_p = _mos_cdf_params(pmos, w_p, l_c, nf=8)

    tb = TopologySchematicBuilder(lib, cell)
    x_col = 2.25
    y_vss, y_n, y_p, y_vdd = 0.0, 1.25, 2.75, 4.0
    tb.add_rails(x_left=0.5, x_right=3.75, y_vdd=y_vdd, y_vss=y_vss, vdd_x_span=(0.5, x_col), vss_x_span=(0.5, x_col))

    m_n = tb.add_mos(
        nmos.lib, nmos.cell, "MN_CORE", x_col, y_n,
        polarity="nmos", gate_side="L", drain="N_CORE", gate="IIN", source="VSS", bulk="VSS",
        params=cdf_n, run_pas_init=pas_n, wire_source_to_y=y_vss, bulk_tie_to_source=True,
    )
    m_p = tb.add_mos(
        pmos.lib, pmos.cell, "MP_CORE", x_col, y_p,
        polarity="pmos", gate_side="L", drain="N_CORE", gate="IIN", source="VDD", bulk="VDD",
        params=cdf_p, run_pas_init=pas_p, wire_source_to_y=y_vdd, bulk_tie_to_source=True,
    )
    tb.add_wire_terms(m_n, "G", m_p, "G", mode="hv", net="IIN")
    tb.add_pin("IIN", "input", 0.5, 2.0, connect_to=(x_col - 0.5, 2.0))
    tb.add_wire_term_to_pt(m_n, "G", (x_col - 0.5, 2.0), mode="hv", net="IIN")
    tb.add_wire_terms(m_n, "D", m_p, "D", mode="vh", net="N_CORE")
    tb.add_pin("N_CORE", "output", 3.75, 2.0, connect_to=(x_col, 2.0))
    return tb


def _build_tia_fb_peak_leaf(
    lib: str,
    cell: str,
    _pdk: PDKProfile,
    params: Mapping[str, float],
) -> TopologySchematicBuilder:
    """Shunt feedback resistor R_FB + series peaking inductor L_PK (analogLib res + ind)."""
    r_fb = float(params.get("r_fb", 1200.0))
    l_pk = float(params.get("l_pk", 1.5e-9))

    tb = TopologySchematicBuilder(lib, cell)
    y_sig = 1.5
    r_inst = tb.add_passive_h(
        "analogLib", "res", "R_FB", 1.75, y_sig,
        params={"r": format_eng(r_fb)},
    )
    l_inst = tb.add_passive_h(
        "analogLib", "ind", "L_PK", 3.25, y_sig,
        params={"l": format_eng(l_pk)},
    )
    tb.add_wire_terms(r_inst, "MINUS", l_inst, "PLUS", mode="hv", net="N_FB")
    tb.add_pin("IN_FB", "inputOutput", 0.5, y_sig)
    tb.add_wire_term_to_pt(r_inst, "PLUS", (0.5, y_sig), mode="hv", net="IN_FB")
    tb.add_pin("OUT_FB", "inputOutput", 4.5, y_sig)
    tb.add_wire_term_to_pt(l_inst, "MINUS", (4.5, y_sig), mode="hv", net="OUT_FB")
    return tb


def _build_tia_out_buf_leaf(
    lib: str,
    cell: str,
    pdk: PDKProfile,
    params: Mapping[str, float],
) -> TopologySchematicBuilder:
    """NMOS source-follower output buffer + active bias sink (MN_BUF, MN_BSINK)."""
    nmos = pdk.nmos or PDKDeviceProfile(lib="analogLib", cell="nmos4")
    w_buf = float(params.get("w_buf", 20.0e-6))
    w_bsink = float(params.get("w_bsink", 16.0e-6))
    l_buf = max(float(params.get("l_buf", 130.0e-9)), 130.0e-9)

    cdf_buf, pas_b = _mos_cdf_params(nmos, w_buf, l_buf, nf=6)
    cdf_snk, pas_s = _mos_cdf_params(nmos, w_bsink, l_buf, nf=6)

    tb = TopologySchematicBuilder(lib, cell)
    x_col = 2.25
    y_vss, y_n, y_p, y_vdd = 0.0, 1.25, 2.75, 4.0
    tb.add_rails(x_left=0.5, x_right=3.75, y_vdd=y_vdd, y_vss=y_vss, vdd_x_span=(0.5, x_col), vss_x_span=(0.5, x_col))

    m_sink = tb.add_mos(
        nmos.lib, nmos.cell, "MN_BSINK", x_col, y_n,
        polarity="nmos", gate_side="L", drain="VOUT", gate="VBBUF", source="VSS", bulk="VSS",
        params=cdf_snk, run_pas_init=pas_s, wire_source_to_y=y_vss, bulk_tie_to_source=True,
    )
    m_buf = tb.add_mos(
        nmos.lib, nmos.cell, "MN_BUF", x_col, y_p,
        polarity="nmos", gate_side="L", drain="VDD", gate="VIN_BUF", source="VOUT", bulk="VSS",
        params=cdf_buf, run_pas_init=pas_b, wire_drain_to_y=y_vdd, bulk_tie_to_source=False,
    )
    tb.add_wire_term_to_pt(m_buf, "B", (x_col + 0.5, y_vss), mode="hv", net="VSS")
    tb.add_pin("VIN_BUF", "input", 0.5, y_p, connect_to=(x_col - 0.25, y_p))
    tb.add_pin("VBBUF", "input", 0.5, y_n, connect_to=(x_col - 0.25, y_n))
    tb.add_wire_terms(m_sink, "D", m_buf, "S", mode="vh", net="VOUT")
    tb.add_pin("VOUT", "output", 3.75, 2.0, connect_to=(x_col, 2.0))
    return tb


# ---------------------------------------------------------------------------
# Pre-Built Modular Architecture Plans (Tier 1-3 Complex Analog Circuits)
# ---------------------------------------------------------------------------


def build_modular_plan_for_circuit(
    spec: DesignSpec,
    params: Mapping[str, float] | None = None,
    *,
    cell_prefix: str | None = None,
) -> HierarchicalCircuitPlan:
    """Build a readable modular decomposition plan for any benchmark or custom CMOS circuit."""
    p = dict(spec.initial_params)
    if params:
        p.update({k: float(v) for k, v in params.items()})
    ct = spec.circuit_type.lower()
    prefix = cell_prefix or f"mod_{spec.project_name}"

    if "miller" in ct:
        return HierarchicalCircuitPlan(
            top_cell=f"{prefix}_top",
            circuit_type=spec.circuit_type,
            title="Two-Stage Miller Op-Amp (3-Module Hierarchical Architecture)",
            blocks=[
                SubBlockSpec(
                    inst_name="I_DIFF_IN",
                    cell_name=f"{prefix}_diff_in",
                    title="Stage 1: Differential Input & Active Mirror",
                    role="input_stage",
                    inputs=["VINP", "VINN", "VBN"],
                    outputs=["VOUT1"],
                    supplies=["VDD", "VSS"],
                    devices=["MN_INP", "MN_INN", "MP_LD1", "MP_LD2", "MN_TAIL"],
                    summary="High-gm NMOS differential pair with PMOS current-mirror load and tail current source.",
                    spectre_ports=["vinp", "vinn", "vout1", "vbn", "vdd", "vss"],
                    spectre_params={"w_in": "12u", "l_in": "180n", "w_load": "10u", "l_load": "250n", "w_tail": "14u"},
                    spectre_body=[
                        "MN_INP (n_mir vinp n_tail vss) nch w=w_in l=l_in nf=4 m=1",
                        "MN_INN (vout1 vinn n_tail vss) nch w=w_in l=l_in nf=4 m=1",
                        "MP_LD1 (n_mir n_mir vdd vdd) pch w=w_load l=l_load nf=4 m=1",
                        "MP_LD2 (vout1 n_mir vdd vdd) pch w=w_load l=l_load nf=4 m=1",
                        "MN_TAIL (n_tail vbn vss vss) nch w=w_tail l=l_load nf=4 m=1",
                    ],
                    build_leaf_fn=_build_diff_input_leaf,
                ),
                SubBlockSpec(
                    inst_name="I_COMP",
                    cell_name=f"{prefix}_comp",
                    title="Miller RC Compensation Network",
                    role="compensation",
                    inputs=["IN_COMP"],
                    outputs=["OUT_COMP"],
                    supplies=[],
                    devices=["C_C", "R_Z"],
                    summary="Pole-splitting capacitance Cc with RHP-zero nulling resistor Rz.",
                    spectre_ports=["in_comp", "out_comp"],
                    spectre_params={"c_c": "1p", "r_z": "1.5k"},
                    spectre_body=[
                        "C_C (in_comp n_rz) capacitor c=c_c",
                        "R_Z (n_rz out_comp) resistor r=r_z",
                    ],
                    build_leaf_fn=_build_miller_comp_leaf,
                ),
                SubBlockSpec(
                    inst_name="I_CS_OUT",
                    cell_name=f"{prefix}_cs_out",
                    title="Stage 2: Class-A CS Output Stage",
                    role="gain_stage",
                    inputs=["VIN_STG2", "VBN"],
                    outputs=["VOUT"],
                    supplies=["VDD", "VSS"],
                    devices=["MP_OUT", "MN_OUT"],
                    summary="PMOS common-source output gain stage with NMOS active bias sink for rail-to-rail swing.",
                    spectre_ports=["vin_stg2", "vout", "vbn", "vdd", "vss"],
                    spectre_params={"w_out_p": "24u", "w_out_n": "18u", "l_load": "250n"},
                    spectre_body=[
                        "MP_OUT (vout vin_stg2 vdd vdd) pch w=w_out_p l=l_load nf=8 m=1",
                        "MN_OUT (vout vbn vss vss) nch w=w_out_n l=l_load nf=6 m=1",
                    ],
                    build_leaf_fn=_build_cs_output_leaf,
                ),
            ],
            top_pins=[
                ("VINP", "input"),
                ("VINN", "input"),
                ("VBN", "input"),
                ("VOUT", "output"),
                ("VDD", "inputOutput"),
                ("VSS", "inputOutput"),
            ],
            connections={
                "I_DIFF_IN": {"VINP": "VINP", "VINN": "VINN", "VBN": "VBN", "VOUT1": "N_STG1", "VDD": "VDD", "VSS": "VSS"},
                "I_COMP": {"IN_COMP": "N_STG1", "OUT_COMP": "VOUT"},
                "I_CS_OUT": {"VIN_STG2": "N_STG1", "VBN": "VBN", "VOUT": "VOUT", "VDD": "VDD", "VSS": "VSS"},
            },
            inter_stage_nets=[
                ("I_DIFF_IN", "I_CS_OUT", "N_STG1"),
                ("I_DIFF_IN", "I_COMP", "N_STG1"),
                ("I_COMP", "I_CS_OUT", "VOUT (Miller fb)"),
            ],
            params=p,
            notes=[
                "Stage 1 (I_DIFF_IN) and Stage 2 (I_CS_OUT) expose intermediate node N_STG1 at top level for direct open-loop/pole-split probing.",
                "Compensation module (I_COMP) is isolated so alternative compensation topologies (Ahuja, nested Miller) can drop in without re-drawing transistor stages.",
            ],
        )

    if "folded" in ct:
        return HierarchicalCircuitPlan(
            top_cell=f"{prefix}_top",
            circuit_type=spec.circuit_type,
            title="Folded-Cascode OTA (3-Module Hierarchical Architecture)",
            blocks=[
                SubBlockSpec(
                    inst_name="I_DIFF_IN",
                    cell_name=f"{prefix}_diff_in",
                    title="NMOS Differential Input & Tail",
                    role="input_stage",
                    inputs=["VINP", "VINN", "VBN"],
                    outputs=["N_F1", "N_F2"],
                    devices=["MN_INP", "MN_INN", "MN_TAIL"],
                    summary="High-gm input transconductor injecting differential current into folding nodes.",
                ),
                SubBlockSpec(
                    inst_name="I_FOLD_CAS",
                    cell_name=f"{prefix}_fold_cas",
                    title="PMOS Folding & Cascode Current Mirrors",
                    role="cascode_stage",
                    inputs=["N_F1", "N_F2", "VBPFOLD", "VBPCAS"],
                    outputs=["N_MIR", "VOUT"],
                    devices=["MP_FOLD1", "MP_FOLD2", "MP_CAS1", "MP_CAS2"],
                    summary="PMOS bias folding sources and high-ro cascode transistors.",
                ),
                SubBlockSpec(
                    inst_name="I_NMOS_LOAD",
                    cell_name=f"{prefix}_nmos_load",
                    title="Cascode NMOS Active Load Mirror",
                    role="bias_mirror",
                    inputs=["N_MIR", "VBNCAS"],
                    outputs=["VOUT"],
                    devices=["MN_CS1", "MN_CS2", "MN_MIR1", "MN_MIR2"],
                    summary="Cascode NMOS current mirror converting differential folded current to single-ended output.",
                ),
            ],
            top_pins=[
                ("VINP", "input"), ("VINN", "input"), ("VBN", "input"),
                ("VBPFOLD", "input"), ("VBPCAS", "input"), ("VBNCAS", "input"),
                ("VOUT", "output"), ("VDD", "inputOutput"), ("VSS", "inputOutput"),
            ],
            connections={
                "I_DIFF_IN": {"VINP": "VINP", "VINN": "VINN", "VBN": "VBN", "N_F1": "N_F1", "N_F2": "N_F2", "VDD": "VDD", "VSS": "VSS"},
                "I_FOLD_CAS": {"N_F1": "N_F1", "N_F2": "N_F2", "VBPFOLD": "VBPFOLD", "VBPCAS": "VBPCAS", "N_MIR": "N_MIR", "VOUT": "VOUT", "VDD": "VDD", "VSS": "VSS"},
                "I_NMOS_LOAD": {"N_MIR": "N_MIR", "VBNCAS": "VBNCAS", "VOUT": "VOUT", "VDD": "VDD", "VSS": "VSS"},
            },
            inter_stage_nets=[
                ("I_DIFF_IN", "I_FOLD_CAS", "N_F1 / N_F2"),
                ("I_FOLD_CAS", "I_NMOS_LOAD", "N_MIR / VOUT"),
            ],
            params=p,
            notes=["Folding nodes N_F1/N_F2 and mirror node N_MIR are cleanly exposed for per-branch DC headroom checks."],
        )

    if "telescopic" in ct:
        return HierarchicalCircuitPlan(
            top_cell=f"{prefix}_top",
            circuit_type=spec.circuit_type,
            title="Telescopic Cascode OTA (3-Module Hierarchical Architecture)",
            blocks=[
                SubBlockSpec(
                    inst_name="I_DIFF_IN",
                    cell_name=f"{prefix}_diff_in",
                    title="Stage 1: NMOS Differential Input & Tail",
                    role="input_stage",
                    inputs=["VINP", "VINN", "VBN"],
                    outputs=["N_SP", "N_SN"],
                    devices=["MN_INP", "MN_INN", "MN_TAIL"],
                    summary="Input differential pair stacked on NMOS tail current source.",
                ),
                SubBlockSpec(
                    inst_name="I_CASCODE",
                    cell_name=f"{prefix}_cascode",
                    title="Stage 2: Complementary Cascode Shield Stack",
                    role="cascode_stage",
                    inputs=["N_SP", "N_SN", "VBNCAS", "VBPCAS"],
                    outputs=["N_MIR", "VOUT"],
                    devices=["MN_CASP", "MN_CASN", "MP_CAS1", "MP_CAS2"],
                    summary="Dual NMOS/PMOS cascodes multiplying output impedance by gm*ro.",
                ),
                SubBlockSpec(
                    inst_name="I_PMOS_LOAD",
                    cell_name=f"{prefix}_pmos_load",
                    title="Stage 3: Matched PMOS Active Mirror Load",
                    role="bias_mirror",
                    inputs=["N_MIR", "VBP"],
                    outputs=["N_P1", "N_P2"],
                    devices=["MP_LD1", "MP_LD2", "R_BP_BLEED"],
                    summary="Matched PMOS load mirror converting differential current to single-ended output.",
                ),
            ],
            top_pins=[
                ("VINP", "input"), ("VINN", "input"), ("VBN", "input"),
                ("VBNCAS", "input"), ("VBPCAS", "input"), ("VBP", "input"),
                ("VOUT", "output"), ("VDD", "inputOutput"), ("VSS", "inputOutput"),
            ],
            connections={},
            inter_stage_nets=[
                ("I_DIFF_IN", "I_CASCODE", "N_SP / N_SN"),
                ("I_CASCODE", "I_PMOS_LOAD", "N_MIR / N_P1 / N_P2"),
            ],
            params=p,
        )

    if "beta_multiplier" in ct:
        return HierarchicalCircuitPlan(
            top_cell=f"{prefix}_top",
            circuit_type=spec.circuit_type,
            title="Self-Biased Wide-Swing Cascode Beta-Multiplier (3-Module Architecture)",
            blocks=[
                SubBlockSpec(
                    inst_name="I_WS_BIAS",
                    cell_name=f"{prefix}_ws_bias",
                    title="Stage 1: Wide-Swing Cascode Bias Generators",
                    role="bias_mirror",
                    inputs=["VBN", "VBP"],
                    outputs=["V_NCAS", "V_PCAS"],
                    devices=["MP_BN", "MN_BN", "MP_BP", "MN_BP"],
                    summary="Monotonic 1/12-aspect diode generators holding bottom mirrors 90+ mV above Vdsat across VDD.",
                ),
                SubBlockSpec(
                    inst_name="I_BM_CORE",
                    cell_name=f"{prefix}_bm_core",
                    title="Stage 2: Self-Biased Constant-gm Cascode Core (K=4)",
                    role="reference_core",
                    inputs=["V_NCAS", "V_PCAS"],
                    outputs=["VBN", "VBP"],
                    devices=["MP_1", "MP_2", "MP_C1", "MP_C2", "MN_C1", "MN_C2", "MN_1", "MN_2", "R_BIAS"],
                    summary="Dual wide-swing cascoded K=4 constant-gm regeneration loop with gm*ro supply shielding.",
                ),
                SubBlockSpec(
                    inst_name="I_OUT_MIR",
                    cell_name=f"{prefix}_out_mir",
                    title="Stage 3: Cascoded Reference Current Output",
                    role="gain_stage",
                    inputs=["VBP", "V_PCAS"],
                    outputs=["IOUT_SENS"],
                    devices=["MP_O1", "MP_OUT"],
                    summary="High-Rout cascoded PMOS output current source delivering supply-immune I_ref.",
                ),
            ],
            top_pins=[
                ("VBN", "output"), ("VBP", "output"), ("IOUT_SENS", "output"),
                ("VDD", "inputOutput"), ("VSS", "inputOutput"),
            ],
            connections={},
            inter_stage_nets=[
                ("I_BM_CORE", "I_WS_BIAS", "VBN / VBP"),
                ("I_WS_BIAS", "I_BM_CORE", "V_NCAS / V_PCAS"),
                ("I_BM_CORE", "I_OUT_MIR", "VBP / V_PCAS"),
            ],
            params=p,
        )

    if "bandgap" in ct:
        return HierarchicalCircuitPlan(
            top_cell=f"{prefix}_top",
            circuit_type=spec.circuit_type,
            title="Sub-1V Current-Mode Bandgap Reference (3-Module Architecture)",
            blocks=[
                SubBlockSpec(
                    inst_name="I_ERR_AMP",
                    cell_name=f"{prefix}_err_amp",
                    title="Feedback Error Amplifier",
                    role="gain_stage",
                    inputs=["N_X", "N_Y", "VBN"],
                    outputs=["N_GP"],
                    devices=["MN_A1", "MN_A2", "MP_A1", "MP_A2", "MN_TAIL"],
                    summary="High-gain differential error amplifier locking V(n_x) = V(n_y) across PVT.",
                ),
                SubBlockSpec(
                    inst_name="I_PMOS_BANK",
                    cell_name=f"{prefix}_pmos_bank",
                    title="Matched 1:1:1 PMOS Current Mirror Bank",
                    role="bias_mirror",
                    inputs=["N_GP"],
                    outputs=["N_X", "N_Y", "VREF"],
                    devices=["MP_B1", "MP_B2", "MP_BOUT"],
                    summary="Long-channel PMOS mirror array sourcing identical PTAT+CTAT currents into core & output.",
                ),
                SubBlockSpec(
                    inst_name="I_BGR_CORE",
                    cell_name=f"{prefix}_bgr_core",
                    title="PTAT/CTAT BJT + Resistor Summing Core",
                    role="reference_core",
                    inputs=["N_X", "N_Y", "VREF"],
                    outputs=["VREF"],
                    devices=["Q_1", "Q_N (1:8)", "R_PTAT", "R_CTAT1", "R_CTAT2", "R_OUT"],
                    summary="Substrate PNP pair (ratio N=8) with zero-TC PTAT/CTAT resistor network and R_out trim.",
                ),
            ],
            top_pins=[("VBN", "input"), ("VREF", "output"), ("VDD", "inputOutput"), ("VSS", "inputOutput")],
            connections={},
            inter_stage_nets=[
                ("I_ERR_AMP", "I_PMOS_BANK", "N_GP (Gate Control)"),
                ("I_PMOS_BANK", "I_BGR_CORE", "N_X / N_Y / VREF"),
                ("I_BGR_CORE", "I_ERR_AMP", "N_X / N_Y (Feedback)"),
            ],
            params=p,
        )

    if "tia" in ct:
        return HierarchicalCircuitPlan(
            top_cell=f"{prefix}_top",
            circuit_type=spec.circuit_type,
            title="Shunt-Feedback Broadband TIA (3-Module Hierarchical Architecture)",
            blocks=[
                SubBlockSpec(
                    inst_name="I_CORE_AMP",
                    cell_name=f"{prefix}_core_amp",
                    title="Stage 1: Inverting CMOS Push-Pull Core",
                    role="input_stage",
                    inputs=["IIN"],
                    outputs=["N_CORE"],
                    supplies=["VDD", "VSS"],
                    devices=["MN_CORE", "MP_CORE"],
                    summary="High-ft push-pull CMOS transconductance core driving wideband intermediate node N_CORE.",
                    spectre_ports=["iin", "n_core", "vdd", "vss"],
                    spectre_params={"w_n_core": "24u", "w_p_core": "36u", "l_core": "65n"},
                    spectre_body=[
                        "MN_CORE (n_core iin vss vss) nch w=w_n_core l=l_core nf=8 m=1",
                        "MP_CORE (n_core iin vdd vdd) pch w=w_p_core l=l_core nf=12 m=1",
                    ],
                    build_leaf_fn=_build_tia_core_leaf,
                ),
                SubBlockSpec(
                    inst_name="I_FB_PEAK",
                    cell_name=f"{prefix}_fb_peak",
                    title="Shunt Feedback & Inductive Peaking Network",
                    role="compensation",
                    inputs=["IN_FB"],
                    outputs=["OUT_FB"],
                    supplies=[],
                    devices=["R_FB", "L_PK"],
                    summary="Transimpedance feedback resistor R_fb + series peaking inductor L_pk extending bandwidth > 5 GHz.",
                    spectre_ports=["in_fb", "out_fb"],
                    spectre_params={"r_fb": "1.2k", "l_pk": "1.5n"},
                    spectre_body=[
                        "R_FB (in_fb n_fb) resistor r=r_fb",
                        "L_PK (n_fb out_fb) inductor l=l_pk",
                    ],
                    build_leaf_fn=_build_tia_fb_peak_leaf,
                ),
                SubBlockSpec(
                    inst_name="I_OUT_BUF",
                    cell_name=f"{prefix}_out_buf",
                    title="Stage 2: Source-Follower Output Buffer",
                    role="gain_stage",
                    inputs=["VIN_BUF", "VBBUF"],
                    outputs=["VOUT"],
                    supplies=["VDD", "VSS"],
                    devices=["MN_BUF", "MN_BSINK"],
                    summary="Low-Z NMOS source-follower output buffer isolating capacitive load from core TIA pole.",
                    spectre_ports=["vin_buf", "vbbuf", "vout", "vdd", "vss"],
                    spectre_params={"w_buf": "20u", "w_bsink": "16u", "l_buf": "100n"},
                    spectre_body=[
                        "MN_BUF (vdd vin_buf vout vss) nch w=w_buf l=l_buf nf=8 m=1",
                        "MN_BSINK (vout vbbuf vss vss) nch w=w_bsink l=l_buf nf=8 m=1",
                    ],
                    build_leaf_fn=_build_tia_out_buf_leaf,
                ),
            ],
            top_pins=[("IIN", "input"), ("VBBUF", "input"), ("VOUT", "output"), ("VDD", "inputOutput"), ("VSS", "inputOutput")],
            connections={
                "I_CORE_AMP": {"IIN": "IIN", "N_CORE": "N_CORE", "VDD": "VDD", "VSS": "VSS"},
                "I_FB_PEAK": {"IN_FB": "IIN", "OUT_FB": "N_CORE"},
                "I_OUT_BUF": {"VIN_BUF": "N_CORE", "VBBUF": "VBBUF", "VOUT": "VOUT", "VDD": "VDD", "VSS": "VSS"},
            },
            inter_stage_nets=[
                ("I_CORE_AMP", "I_OUT_BUF", "N_CORE"),
                ("I_CORE_AMP", "I_FB_PEAK", "IIN / N_CORE (Shunt FB)"),
            ],
            params=p,
            notes=[
                "Intermediate core node N_CORE is exposed at top level so peaking resonance and buffer isolation can be probed independently.",
                "Inductive-peaking shunt feedback module (I_FB_PEAK) is decoupled from the active core for rapid R_fb / L_pk bandwidth tuning.",
            ],
        )

    if spec.circuit_type.lower() == "subthreshold_2t_ref":
        return HierarchicalCircuitPlan(
            top_cell=f"{prefix}_top",
            circuit_type=spec.circuit_type,
            title="Picowatt Self-Cascoded 2T Voltage Reference (Cheah et al. Table 2 / Fig. 2a)",
            blocks=[
                SubBlockSpec(
                    inst_name="I_CAS_SHIELD",
                    cell_name=f"{prefix}_cas_shield",
                    title="Stage 1: Self-Biased Native Cascode Shield",
                    role="cascode_stage",
                    inputs=["VDD", "VREF (FB)"],
                    outputs=["N_MID"],
                    supplies=["VDD", "VSS"],
                    devices=["M_CAS"],
                    summary="Narrow long-L native NMOS (G=VREF) boosting PSRR (>80 dB) and line rejection (<0.05%/V) with zero headroom penalty.",
                ),
                SubBlockSpec(
                    inst_name="I_2T_CORE",
                    cell_name=f"{prefix}_2t_core",
                    title="Stage 2: Zero-TC 2T Subthreshold Core & C_OUT",
                    role="bias_mirror",
                    inputs=["N_MID"],
                    outputs=["VREF"],
                    supplies=["VSS"],
                    devices=["M_TOP", "M_BOT", "C_OUT"],
                    summary="Grounded-gate native NMOS (M_TOP) + diode enhancement NMOS (M_BOT) achieving untrimmed Zero-TC (<20 ppm/C) & native self-start.",
                ),
            ],
            top_pins=[("VREF", "output"), ("VDD", "inputOutput"), ("VSS", "inputOutput")],
            connections={
                "I_CAS_SHIELD": {"VDD": "VDD", "VREF": "VREF", "N_MID": "N_MID", "VSS": "VSS"},
                "I_2T_CORE": {"N_MID": "N_MID", "VREF": "VREF", "VSS": "VSS"},
            },
            inter_stage_nets=[
                ("I_CAS_SHIELD", "I_2T_CORE", "N_MID (Shielded Rail)"),
                ("I_2T_CORE", "I_CAS_SHIELD", "VREF (Self-Bias FB)"),
            ],
            params=p,
            notes=[
                "Follows Cheah et al. (IEEE ICS 2026) Table 2 & Fig. 2(a) [57] 65nm self-cascoded 2T topology.",
                "Native self-startup from V_REF(0)=0 V with no auxiliary startup circuit required.",
            ],
        )

    # Generic fallback plan for Tier-1 or custom topologies
    dev_names = [r.inst for r in spec.device_roles] or [spec.circuit_type]
    return HierarchicalCircuitPlan(
        top_cell=f"{prefix}_top",
        circuit_type=spec.circuit_type,
        title=f"{spec.project_name} ({spec.circuit_type})",
        blocks=[
            SubBlockSpec(
                inst_name="I_CORE",
                cell_name=f"{prefix}_core",
                title=f"Core Stage ({spec.circuit_type})",
                role="input_stage",
                inputs=["VIN / IREF"],
                outputs=["VOUT / IOUT"],
                devices=dev_names,
                summary=f"Single-stage CMOS {spec.circuit_type} core ({len(dev_names)} active devices).",
            )
        ],
        top_pins=[("IN", "input"), ("OUT", "output"), ("VDD", "inputOutput"), ("VSS", "inputOutput")],
        connections={},
        params=p,
    )


# ---------------------------------------------------------------------------
# Modular Spectre Netlist Emitter & Virtuoso Hierarchical Builder
# ---------------------------------------------------------------------------


def emit_modular_spectre(plan: HierarchicalCircuitPlan, dut_dir: str | Path) -> dict[str, Any]:
    """Emit separate per-module ``blocks/<cell>.scs`` subcircuits + clean top-level DUT ``<top>.scs``."""
    base = Path(dut_dir)
    blocks_dir = base / "blocks"
    blocks_dir.mkdir(parents=True, exist_ok=True)

    emitted_blocks: list[Path] = []
    block_includes: list[str] = []
    top_inst_lines: list[str] = []
    top_param_map: dict[str, str] = {}

    for blk in plan.blocks:
        if not blk.spectre_body or not blk.spectre_ports:
            continue
        blk_path = blocks_dir / f"{blk.cell_name}.scs"
        lines = [
            f"// Modular sub-block: {blk.title} ({blk.role})",
            f"subckt {blk.cell_name} ({' '.join(blk.spectre_ports)})",
        ]
        if blk.spectre_params:
            ptoks = " ".join(f"{k}={v}" for k, v in blk.spectre_params.items())
            lines.append(f"parameters {ptoks}")
            top_param_map.update(blk.spectre_params)
        for body_ln in blk.spectre_body:
            lines.append(f"    {body_ln}")
        lines.append(f"ends {blk.cell_name}")
        lines.append("")
        blk_path.write_text("\n".join(lines), encoding="utf-8")
        emitted_blocks.append(blk_path)
        block_includes.append(f'include "blocks/{blk.cell_name}.scs"')

        conn = plan.connections.get(blk.inst_name, {})
        mapped_nets = [conn.get(port.upper(), port).lower() for port in blk.spectre_ports]
        p_pass = " ".join(f"{k}={k}" for k in blk.spectre_params)
        top_inst_lines.append(
            f"    {blk.inst_name} ({' '.join(mapped_nets)}) {blk.cell_name}"
            + (f" {p_pass}" if p_pass else "")
        )

    top_path = base / f"{plan.top_cell}.scs"
    top_ports = [name.lower() for name, _dir in plan.top_pins]
    top_lines = [
        f"// Hierarchical top-level DUT: {plan.title}",
        *block_includes,
        "",
        f"subckt {plan.top_cell} ({' '.join(top_ports)})",
    ]
    if top_param_map:
        top_lines.append("parameters " + " ".join(f"{k}={v}" for k, v in top_param_map.items()))
    top_lines.extend(top_inst_lines)
    top_lines.append(f"ends {plan.top_cell}")
    top_lines.append("")
    top_path.write_text("\n".join(top_lines), encoding="utf-8")

    return {
        "top_dut": str(top_path),
        "block_files": [str(p) for p in emitted_blocks],
        "n_blocks": len(emitted_blocks),
    }


def emit_symbol_from_schematic_skill(lib: str, cell: str, blk: SubBlockSpec) -> str:
    """Emit deterministic SKILL generating a clean textbook box symbol for leaf *lib*/*cell*."""
    from virtuoso_bridge.virtuoso.ops import q

    left_pins = list(blk.inputs)
    right_pins = list(blk.outputs)
    top_pins = [p for p in blk.supplies if "VDD" in p.upper()]
    bot_pins = [p for p in blk.supplies if "VSS" in p.upper() or "GND" in p.upper()]

    n_side = max(len(left_pins), len(right_pins), 2)
    box_h = snap_grid(max(1.0, (n_side + 1) * 0.375))
    box_w = 1.75
    x0, x1 = 0.0, box_w
    y0, y1 = 0.0, box_h

    lines = [
        f';; Auto-generated clean modular symbol for {lib}/{cell} ({blk.title})',
        'let((cv symPinMaster pinCv term net pin fig)',
        f'  cv = dbOpenCellViewByType({q(lib)} {q(cell)} "symbol" "schematicSymbol" "w")',
        '  unless(cv error("Could not open symbol view for write"))',
        '  dbCreateRect(cv list("device" "drawing") list(list(0.0 0.0) list(' + f"{x1:g} {y1:g}" + ')))',
        f'  dbCreateLabel(cv list("instance" "label") list({x1/2:g} {y1+0.125:g}) "[@instanceName]" "lowerCenter" "R0" "stick" 0.0625)',
        f'  dbCreateLabel(cv list("device" "label") list({x1/2:g} {y1/2:g}) {q(blk.cell_name)} "centerCenter" "R0" "stick" 0.0625)',
        '  pinCv = dbOpenCellViewByType("basic" "sympin" "symbolNN" nil "r")',
    ]

    def _add_sym_pin(pname: str, direction: str, px: float, py: float, bx: float, by: float, just: str) -> None:
        lines.extend([
            f'  net = dbMakeNet(cv {q(pname)})',
            f'  term = dbCreateTerm(net {q(pname)} {q(direction)})',
            f'  dbCreateLine(cv list("pin" "drawing") list(list({px:g} {py:g}) list({bx:g} {by:g})))',
            f'  fig = dbCreateRect(cv list("pin" "drawing") list(list({px-0.025:g} {py-0.025:g}) list({px+0.025:g} {py+0.025:g})))',
            '  dbCreatePin(net fig nil term)',
            f'  dbCreateLabel(cv list("pin" "label") list({bx + (0.0625 if just == "centerLeft" else -0.0625 if just == "centerRight" else 0.0):g} {by + (0.0625 if just == "lowerCenter" else -0.0625 if just == "upperCenter" else 0.0):g}) {q(pname)} {q(just)} "R0" "stick" 0.05)',
        ])

    for i, pname in enumerate(left_pins):
        py = snap_grid(y1 - (i + 1) * (box_h / (len(left_pins) + 1)))
        _add_sym_pin(pname, "input", -0.25, py, 0.0, py, "centerLeft")
    for i, pname in enumerate(right_pins):
        py = snap_grid(y1 - (i + 1) * (box_h / (len(right_pins) + 1)))
        _add_sym_pin(pname, "output", x1 + 0.25, py, x1, py, "centerRight")
    for i, pname in enumerate(top_pins):
        px = snap_grid((i + 1) * (box_w / (len(top_pins) + 1)))
        _add_sym_pin(pname, "inputOutput", px, y1 + 0.25, px, y1, "upperCenter")
    for i, pname in enumerate(bot_pins):
        px = snap_grid((i + 1) * (box_w / (len(bot_pins) + 1)))
        _add_sym_pin(pname, "inputOutput", px, -0.25, px, 0.0, "lowerCenter")

    lines.extend([
        '  when(pinCv dbClose(pinCv))',
        '  dbSave(cv)',
        '  dbClose(cv)',
        '  t)',
    ])
    return "\n".join(lines) + "\n"


def build_hierarchical_in_virtuoso(
    client: Any,
    lib: str,
    plan: HierarchicalCircuitPlan,
    pdk: PDKProfile,
    *,
    replace: bool = False,
) -> dict[str, Any]:
    """Build every leaf schematic + symbol and assemble the top-level hierarchical schematic in Virtuoso."""
    from virtuoso_bridge.virtuoso.ops import q

    leaf_reports: list[dict[str, Any]] = []
    buildable_blocks = [b for b in plan.blocks if b.build_leaf_fn is not None]
    if not buildable_blocks:
        raise ValueError(f"Hierarchical plan {plan.top_cell!r} has no Virtuoso leaf builders attached.")

    def _run_il(code: str) -> Any:
        with tempfile.NamedTemporaryFile("w", suffix=".il", delete=False, encoding="utf-8") as fh:
            fh.write(code)
            tmp = Path(fh.name)
        try:
            return client.load_il(str(tmp))
        finally:
            tmp.unlink(missing_ok=True)

    # 1. Build every leaf schematic + clean box symbol
    for blk in buildable_blocks:
        if not replace:
            chk = client.execute_skill(f'ddGetObj({q(lib)} {q(blk.cell_name)} "schematic") != nil')
            if chk.ok and str(chk.output).strip().lower() == "t":
                raise RuntimeError(f"Leaf cell {lib}/{blk.cell_name} already exists; pass replace=True.")
        assert blk.build_leaf_fn is not None
        tb_leaf = blk.build_leaf_fn(lib, blk.cell_name, pdk, plan.params)
        sch_res = _run_il(tb_leaf.emit_skill())
        sym_res = _run_il(emit_symbol_from_schematic_skill(lib, blk.cell_name, blk))
        chk_leaf = client.schematic.check_and_save(lib, blk.cell_name)
        leaf_reports.append({
            "inst": blk.inst_name,
            "cell": blk.cell_name,
            "sch_ok": bool(sch_res.ok),
            "sym_ok": bool(sym_res.ok),
            "check_ok": bool(chk_leaf.ok) and bool(sch_res.ok) and bool(sym_res.ok),
            "errors": chk_leaf.check_error_count,
            "warnings": chk_leaf.check_warning_count,
        })

    # 2. Build clean left-to-right top-level hierarchical schematic instantiating all leaf symbols
    tb_top = TopologySchematicBuilder(lib, plan.top_cell)
    x_step = 3.5
    x_start = 1.5
    y_block = 1.5
    y_vdd = 4.25
    y_vss = 0.0
    x_right = x_start + len(buildable_blocks) * x_step + 0.5

    tb_top.add_rails(x_left=0.25, x_right=x_right, y_vdd=y_vdd, y_vss=y_vss)

    inst_handles: dict[str, str] = {}
    for idx, blk in enumerate(buildable_blocks):
        bx = x_start + idx * x_step
        by = y_block + (1.25 if blk.role == "compensation" else 0.0)
        conn = plan.connections.get(blk.inst_name, {})
        stub_pins: dict[str, tuple[str, float, float]] = {}
        supply_pins: list[tuple[str, str]] = []
        for pin_name, net_name in conn.items():
            if net_name.upper() in ("VDD", "VSS"):
                supply_pins.append((pin_name, net_name.upper()))
            else:
                dx = -0.375 if pin_name in blk.inputs else 0.375
                stub_pins[pin_name] = (net_name, dx, 0.0)
        h = tb_top.add_block(lib, blk.cell_name, blk.inst_name, bx, by, stub_pins=stub_pins)
        inst_handles[blk.inst_name] = h
        for pin_name, rail_net in supply_pins:
            y_target = y_vdd if rail_net == "VDD" else y_vss
            tb_top.add_wire_term_to_pt(h, pin_name, (bx + 0.875, y_target), mode="vh", net=rail_net)

    # Top-level I/O pins cleanly placed along left (inputs) & right (outputs) edges
    in_pins = [(n, d) for n, d in plan.top_pins if d == "input"]
    out_pins = [(n, d) for n, d in plan.top_pins if d == "output"]
    for i, (pname, pdir) in enumerate(in_pins):
        py = snap_grid(3.25 - i * 0.5)
        tb_top.add_pin(pname, pdir, 0.25, py, stub_len=0.375)
    for i, (pname, pdir) in enumerate(out_pins):
        py = snap_grid(2.5 - i * 0.5)
        tb_top.add_pin(pname, pdir, x_right, py, stub_len=-0.375)

    top_res = _run_il(tb_top.emit_skill())
    chk_top = client.schematic.check_and_save(lib, plan.top_cell)

    all_ok = bool(chk_top.ok) and bool(top_res.ok) and all(r["check_ok"] for r in leaf_reports)
    return {
        "lib": lib,
        "top_cell": plan.top_cell,
        "all_ok": all_ok,
        "top_check_ok": bool(chk_top.ok) and bool(top_res.ok),
        "top_errors": chk_top.check_error_count,
        "top_warnings": chk_top.check_warning_count,
        "leaves": leaf_reports,
    }


def render_hierarchy_diagram(plan: HierarchicalCircuitPlan, out_png: str | Path) -> Path:
    """Render a crisp, publication-grade modular block diagram PNG for reports & Google Docs."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.patches as patches
    import matplotlib.pyplot as plt

    role_colors = {
        "input_stage": ("#e8f0fe", "#1a73e8"),
        "gain_stage": ("#e6f4ea", "#137333"),
        "cascode_stage": ("#fef7e0", "#b06000"),
        "compensation": ("#f3e8fd", "#7627bb"),
        "bias_mirror": ("#fce8e6", "#c5221f"),
        "reference_core": ("#e4f7fb", "#007b83"),
    }

    n = max(1, len(plan.blocks))
    fig_w = max(8.5, 3.2 * n + 1.5)
    fig, ax = plt.subplots(figsize=(fig_w, 4.4), dpi=180)
    ax.set_xlim(-0.5, 3.2 * n + 0.5)
    ax.set_ylim(-0.7, 4.35)
    ax.axis("off")

    ax.text(
        (3.2 * n) / 2.0,
        4.05,
        plan.title,
        ha="center",
        va="center",
        fontsize=13,
        fontweight="bold",
        color="#202124",
    )

    centers: dict[str, tuple[float, float]] = {}
    box_w, box_h = 2.45, 2.25
    for idx, blk in enumerate(plan.blocks):
        cx = 1.6 + idx * 3.1
        cy = 1.65
        centers[blk.inst_name] = (cx, cy)
        fc, ec = role_colors.get(blk.role, ("#f1f3f4", "#5f6368"))
        rect = patches.FancyBboxPatch(
            (cx - box_w / 2, cy - box_h / 2),
            box_w,
            box_h,
            boxstyle="round,pad=0.06,rounding_size=0.12",
            facecolor=fc,
            edgecolor=ec,
            linewidth=2.0,
        )
        ax.add_patch(rect)
        ax.text(cx, cy + 0.80, blk.inst_name, ha="center", va="center", fontsize=10, fontweight="bold", color=ec)
        ax.text(cx, cy + 0.45, blk.title, ha="center", va="center", fontsize=8.5, fontweight="bold", color="#202124", wrap=True)
        devs_txt = ", ".join(blk.devices[:5]) + ("..." if len(blk.devices) > 5 else "")
        ax.text(cx, cy - 0.05, f"Devices: {devs_txt}", ha="center", va="center", fontsize=7.5, color="#3c4043")
        io_txt = f"In: {', '.join(blk.inputs[:3])}\nOut: {', '.join(blk.outputs[:3])}"
        ax.text(cx, cy - 0.68, io_txt, ha="center", va="center", fontsize=7.2, color="#5f6368", family="monospace")

    # Draw inter-stage signal arrows:
    # - Adjacent left->right: straight horizontal arrow in the inter-box corridor
    # - Non-adjacent forward jump: clean curved arc ABOVE the boxes (never crosses intermediate boxes!)
    # - Feedback (right->left): clean curved arc BELOW the boxes
    idx_map = {b.inst_name: i for i, b in enumerate(plan.blocks)}
    top_arc_idx = 0
    bot_arc_idx = 0
    for src, dst, label in plan.inter_stage_nets:
        if src not in centers or dst not in centers:
            continue
        x1, y1 = centers[src]
        x2, y2 = centers[dst]
        i1, i2 = idx_map[src], idx_map[dst]
        if i2 == i1 + 1:
            ax.annotate(
                "",
                xy=(x2 - box_w / 2 - 0.06, y2),
                xytext=(x1 + box_w / 2 + 0.06, y1),
                arrowprops={"arrowstyle": "->", "color": "#202124", "lw": 2.0},
            )
            ax.text(
                0.5 * (x1 + x2),
                y1 + 0.14,
                label,
                ha="center",
                va="bottom",
                fontsize=7.2,
                fontweight="bold",
                color="#1a73e8",
                bbox={"boxstyle": "round,pad=0.14", "facecolor": "white", "edgecolor": "#dadce0"},
            )
        elif i2 > i1 + 1:
            y_arc = y1 + box_h / 2 + 0.08
            ax.annotate(
                "",
                xy=(x2, y_arc),
                xytext=(x1, y_arc),
                arrowprops={
                    "arrowstyle": "->",
                    "color": "#137333",
                    "lw": 1.8,
                    "connectionstyle": f"arc3,rad={-0.18 - 0.05 * top_arc_idx}",
                },
            )
            ax.text(
                0.5 * (x1 + x2),
                y_arc + 0.42 + 0.20 * top_arc_idx,
                label,
                ha="center",
                va="bottom",
                fontsize=7.4,
                fontweight="bold",
                color="#137333",
                bbox={"boxstyle": "round,pad=0.14", "facecolor": "white", "edgecolor": "#ceead6"},
            )
            top_arc_idx += 1
        else:
            y_bot = y1 - box_h / 2 - 0.08
            ax.annotate(
                "",
                xy=(x2, y_bot),
                xytext=(x1, y_bot),
                arrowprops={
                    "arrowstyle": "->",
                    "color": "#7627bb",
                    "lw": 1.8,
                    "connectionstyle": f"arc3,rad={0.20 + 0.05 * bot_arc_idx}",
                },
            )
            ax.text(
                0.5 * (x1 + x2),
                y_bot - 0.36 - 0.18 * bot_arc_idx,
                label,
                ha="center",
                va="top",
                fontsize=7.4,
                fontweight="bold",
                color="#7627bb",
                bbox={"boxstyle": "round,pad=0.14", "facecolor": "white", "edgecolor": "#e9d2fd"},
            )
            bot_arc_idx += 1

    out_path = Path(out_png)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(out_path, dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return out_path
