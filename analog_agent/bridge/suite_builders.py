"""Textbook Cadence Virtuoso schematic builders for the 10+1 Progressive Analog Test Suite.

Organizes all 11 circuits cleanly inside a dedicated Virtuoso OA library
(default ``analog_suite_10``) with 4 native Virtuoso Library Manager categories:

- ``01_Elementary_Stages``:
  - ``c01_diode_load``, ``c02_common_source``, ``c03_source_follower``, ``c04_common_gate``
- ``02_Biasing_Circuits``:
  - ``c05_current_mirror``, ``c06_cascode_mirror``, ``c07_beta_multiplier``
- ``03_Amplifier_Topologies``:
  - ``c08_diff_pair``
  - ``c09_telescopic_top`` + 3 leaf modules (``c09_telescopic_diff_in``, ``c09_telescopic_cascode``, ``c09_telescopic_pmos_load``)
  - ``c10_folded_top`` + 3 leaf modules (``c10_folded_diff_in``, ``c10_folded_fold_cas``, ``c10_folded_nmos_load``)
- ``04_Final_Benchmark``:
  - ``c11_subthreshold_2t_ref``
"""

from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Any, Mapping

from analog_agent.bridge.modular_builder import (
    HierarchicalCircuitPlan,
    SubBlockSpec,
    _mos_cdf_params,
    build_hierarchical_in_virtuoso,
)
from analog_agent.bridge.pdk import format_eng
from analog_agent.bridge.topology_builder import TopologySchematicBuilder
from analog_agent.bridge.viva_capture import (
    capture_hierarchy_schematics,
    export_clean_schematic_png,
    register_cells_in_virtuoso_category,
)
from analog_agent.schemas import PDKDeviceProfile, PDKProfile


def _devices(pdk: PDKProfile) -> tuple[PDKDeviceProfile, PDKDeviceProfile]:
    nmos = pdk.nmos or PDKDeviceProfile(lib="analogLib", cell="nmos4")
    pmos = pdk.pmos or PDKDeviceProfile(lib="analogLib", cell="pmos4")
    return nmos, pmos


def _min_l(val: float, floor_l: float = 130e-9) -> float:
    return max(float(val), floor_l)


# ---------------------------------------------------------------------------
# 01 · Elementary Stages (4 Flat Schematics)
# ---------------------------------------------------------------------------


def build_c01_diode_load(lib: str, cell: str, pdk: PDKProfile, params: Mapping[str, float]) -> TopologySchematicBuilder:
    nmos, pmos = _devices(pdk)
    cdf_n, pas_n = _mos_cdf_params(nmos, float(params.get("w_in", 16e-6)), _min_l(params.get("l_in", 150e-9)), nf=4)
    cdf_p, pas_p = _mos_cdf_params(pmos, float(params.get("w_ld", 2e-6)), _min_l(params.get("l_ld", 400e-9)), nf=2)

    tb = TopologySchematicBuilder(lib, cell)
    x_col = 2.0
    y_vss, y_n, y_p, y_vdd = 0.0, 1.25, 2.75, 4.0
    tb.add_rails(x_left=0.5, x_right=3.5, y_vdd=y_vdd, y_vss=y_vss, vdd_x_span=(0.5, x_col), vss_x_span=(0.5, x_col + 0.5))

    m_n = tb.add_mos(
        nmos.lib, nmos.cell, "MN_IN", x_col, y_n,
        polarity="nmos", gate_side="L", drain="VOUT", gate="VIN", source="VSS", bulk="VSS",
        params=cdf_n, run_pas_init=pas_n, wire_source_to_y=y_vss, bulk_tie_to_source=True,
    )
    m_p = tb.add_mos(
        pmos.lib, pmos.cell, "MP_DIODE", x_col, y_p,
        polarity="pmos", gate_side="L", drain="VOUT", gate="VOUT", source="VDD", bulk="VDD",
        params=cdf_p, run_pas_init=pas_p, wire_source_to_y=y_vdd, bulk_tie_to_source=True,
    )
    # Route diode strap on the outer-left of MP_DIODE down to the mid VOUT junction (never crossing body)
    tb.add_wire_term_to_pt(m_p, "G", (x_col - 0.5, 2.0), mode="hv", net="VOUT")
    tb.add_wire([(x_col - 0.5, 2.0), (x_col, 2.0)], net="VOUT")
    tb.add_pin("VIN", "input", 0.5, y_n, connect_to=(x_col - 0.25, y_n))
    tb.add_wire_terms(m_n, "D", m_p, "D", mode="vh", net="VOUT")
    tb.add_pin("VOUT", "output", 3.5, 2.0, connect_to=(x_col, 2.0))
    return tb


def build_c02_common_source(lib: str, cell: str, pdk: PDKProfile, params: Mapping[str, float]) -> TopologySchematicBuilder:
    nmos, pmos = _devices(pdk)
    cdf_n, pas_n = _mos_cdf_params(nmos, float(params.get("w_in", 8e-6)), _min_l(params.get("l_in", 180e-9)), nf=4)
    cdf_p, pas_p = _mos_cdf_params(pmos, float(params.get("w_load", 16e-6)), _min_l(params.get("l_load", 180e-9)), nf=4)

    tb = TopologySchematicBuilder(lib, cell)
    x_col = 2.0
    y_vss, y_n, y_p, y_vdd = 0.0, 1.25, 2.75, 4.0
    tb.add_rails(x_left=0.5, x_right=3.5, y_vdd=y_vdd, y_vss=y_vss, vdd_x_span=(0.5, x_col), vss_x_span=(0.5, x_col + 0.5))

    m_n = tb.add_mos(
        nmos.lib, nmos.cell, "MN_IN", x_col, y_n,
        polarity="nmos", gate_side="L", drain="VOUT", gate="VIN", source="VSS", bulk="VSS",
        params=cdf_n, run_pas_init=pas_n, wire_source_to_y=y_vss, bulk_tie_to_source=True,
    )
    m_p = tb.add_mos(
        pmos.lib, pmos.cell, "MP_LOAD", x_col, y_p,
        polarity="pmos", gate_side="L", drain="VOUT", gate="VBP", source="VDD", bulk="VDD",
        params=cdf_p, run_pas_init=pas_p, wire_source_to_y=y_vdd, bulk_tie_to_source=True,
    )
    tb.add_pin("VIN", "input", 0.5, y_n, connect_to=(x_col - 0.25, y_n))
    tb.add_pin("VBP", "input", 0.5, y_p, connect_to=(x_col - 0.25, y_p))
    tb.add_wire_terms(m_n, "D", m_p, "D", mode="vh", net="VOUT")
    tb.add_pin("VOUT", "output", 3.5, 2.0, connect_to=(x_col, 2.0))
    return tb


def build_c03_source_follower(lib: str, cell: str, pdk: PDKProfile, params: Mapping[str, float]) -> TopologySchematicBuilder:
    nmos, _ = _devices(pdk)
    cdf_sf, pas_sf = _mos_cdf_params(nmos, float(params.get("w_sf", 20e-6)), _min_l(params.get("l_sf", 130e-9)), nf=6)
    cdf_b, pas_b = _mos_cdf_params(nmos, float(params.get("w_bias", 14e-6)), _min_l(params.get("l_bias", 250e-9)), nf=4)

    tb = TopologySchematicBuilder(lib, cell)
    x_col = 2.0
    y_vss, y_b, y_sf, y_vdd = 0.0, 1.25, 2.75, 4.0
    tb.add_rails(x_left=0.5, x_right=3.5, y_vdd=y_vdd, y_vss=y_vss, vdd_x_span=(0.5, x_col), vss_x_span=(0.5, x_col + 0.5))

    m_b = tb.add_mos(
        nmos.lib, nmos.cell, "MN_BIAS", x_col, y_b,
        polarity="nmos", gate_side="L", drain="VOUT", gate="VBN", source="VSS", bulk="VSS",
        params=cdf_b, run_pas_init=pas_b, wire_source_to_y=y_vss, bulk_tie_to_source=True,
    )
    m_sf = tb.add_mos(
        nmos.lib, nmos.cell, "MN_SF", x_col, y_sf,
        polarity="nmos", gate_side="L", drain="VDD", gate="VIN", source="VOUT", bulk="VSS",
        params=cdf_sf, run_pas_init=pas_sf, wire_drain_to_y=y_vdd, bulk_tie_to_source=False,
    )
    tb.add_wire_term_to_pt(m_sf, "B", (x_col + 0.5, y_vss), mode="hv", net="VSS")
    tb.add_pin("VIN", "input", 0.5, y_sf, connect_to=(x_col - 0.25, y_sf))
    tb.add_pin("VBN", "input", 0.5, y_b, connect_to=(x_col - 0.25, y_b))
    tb.add_wire_terms(m_b, "D", m_sf, "S", mode="vh", net="VOUT")
    tb.add_pin("VOUT", "output", 3.5, 2.0, connect_to=(x_col, 2.0))
    return tb


def build_c04_common_gate(lib: str, cell: str, pdk: PDKProfile, params: Mapping[str, float]) -> TopologySchematicBuilder:
    nmos, pmos = _devices(pdk)
    cdf_n, pas_n = _mos_cdf_params(nmos, float(params.get("w_cg", 14e-6)), _min_l(params.get("l_cg", 150e-9)), nf=4)
    cdf_p, pas_p = _mos_cdf_params(pmos, float(params.get("w_ld", 16e-6)), _min_l(params.get("l_ld", 250e-9)), nf=4)

    tb = TopologySchematicBuilder(lib, cell)
    x_col = 2.0
    y_vss, y_n, y_p, y_vdd = 0.0, 1.5, 3.0, 4.25
    tb.add_rails(x_left=0.5, x_right=3.5, y_vdd=y_vdd, y_vss=y_vss, vdd_x_span=(0.5, x_col), vss_x_span=(0.5, x_col + 0.5))

    m_n = tb.add_mos(
        nmos.lib, nmos.cell, "MN_CG", x_col, y_n,
        polarity="nmos", gate_side="L", drain="VOUT", gate="VBG", source="VIN", bulk="VSS",
        params=cdf_n, run_pas_init=pas_n, bulk_tie_to_source=False,
    )
    m_p = tb.add_mos(
        pmos.lib, pmos.cell, "MP_LOAD", x_col, y_p,
        polarity="pmos", gate_side="L", drain="VOUT", gate="VBP", source="VDD", bulk="VDD",
        params=cdf_p, run_pas_init=pas_p, wire_source_to_y=y_vdd, bulk_tie_to_source=True,
    )
    tb.add_wire_term_to_pt(m_n, "B", (x_col + 0.5, y_vss), mode="hv", net="VSS")
    tb.add_pin("VIN", "input", 0.5, 0.75)
    tb.add_wire_term_to_pt(m_n, "S", (0.5, 0.75), mode="vh", net="VIN")
    tb.add_pin("VBG", "input", 0.5, y_n, connect_to=(x_col - 0.25, y_n))
    tb.add_pin("VBP", "input", 0.5, y_p, connect_to=(x_col - 0.25, y_p))
    tb.add_wire_terms(m_n, "D", m_p, "D", mode="vh", net="VOUT")
    tb.add_pin("VOUT", "output", 3.5, 2.25, connect_to=(x_col, 2.25))
    return tb


# ---------------------------------------------------------------------------
# 02 · Biasing Circuits (3 Flat Schematics)
# ---------------------------------------------------------------------------


def build_c05_current_mirror(lib: str, cell: str, pdk: PDKProfile, params: Mapping[str, float]) -> TopologySchematicBuilder:
    nmos, _ = _devices(pdk)
    w_u = float(params.get("w_unit", 2e-6))
    nf_r = int(round(float(params.get("nf_ref", 4))))
    nf_o = int(round(float(params.get("nf_out", 4))))
    l_m = _min_l(params.get("l_mir", 250e-9))
    cdf_r, pas_r = _mos_cdf_params(nmos, w_u * nf_r, l_m, nf=nf_r)
    cdf_o, pas_o = _mos_cdf_params(nmos, w_u * nf_o, l_m, nf=nf_o)

    tb = TopologySchematicBuilder(lib, cell)
    x_l, x_r = 1.5, 3.5
    y_vss, y_m = 0.0, 1.5
    tb.add_rails(x_left=0.5, x_right=4.5, y_vdd=None, y_vss=y_vss, vss_x_span=(0.5, x_r))

    m_r = tb.add_mos(
        nmos.lib, nmos.cell, "M_REF", x_l, y_m,
        polarity="nmos", gate_side="R", drain="IREF", gate="IREF", source="VSS", bulk="VSS",
        params=cdf_r, run_pas_init=pas_r, wire_source_to_y=y_vss, bulk_tie_to_source=True,
    )
    m_o = tb.add_mos(
        nmos.lib, nmos.cell, "M_OUT", x_r, y_m,
        polarity="nmos", gate_side="L", drain="IOUT", gate="IREF", source="VSS", bulk="VSS",
        params=cdf_o, run_pas_init=pas_o, wire_source_to_y=y_vss, bulk_tie_to_source=True,
    )
    tb.add_wire_terms(m_r, "G", m_o, "G", mode="hv", net="IREF")
    tb.add_wire_term_to_pt(m_r, "G", (x_l + 0.5, 2.5), mode="hv", net="IREF")
    tb.add_wire([(x_l + 0.5, 2.5), (x_l, 2.5)], net="IREF")
    tb.add_pin("IREF", "input", 0.5, 2.5)
    tb.add_wire_term_to_pt(m_r, "D", (0.5, 2.5), mode="vh", net="IREF")
    tb.add_pin("IOUT", "output", 4.5, 2.5)
    tb.add_wire_term_to_pt(m_o, "D", (4.5, 2.5), mode="vh", net="IOUT")
    return tb


def build_c06_cascode_mirror(lib: str, cell: str, pdk: PDKProfile, params: Mapping[str, float]) -> TopologySchematicBuilder:
    nmos, _ = _devices(pdk)
    w_u = float(params.get("w_unit", 2e-6))
    nf_r = int(round(float(params.get("nf_ref", 4))))
    nf_o = int(round(float(params.get("nf_out", 4))))
    l_m = _min_l(params.get("l_mir", 350e-9))
    l_c = _min_l(params.get("l_cas", 250e-9))
    cdf_mr, pas_mr = _mos_cdf_params(nmos, w_u * nf_r, l_m, nf=nf_r)
    cdf_mo, pas_mo = _mos_cdf_params(nmos, w_u * nf_o, l_m, nf=nf_o)
    cdf_cr, pas_cr = _mos_cdf_params(nmos, w_u * nf_r, l_c, nf=nf_r)
    cdf_co, pas_co = _mos_cdf_params(nmos, w_u * nf_o, l_c, nf=nf_o)

    tb = TopologySchematicBuilder(lib, cell)
    x_l, x_r = 2.0, 4.0
    x_mid = 3.0
    y_vss, y_bot, y_top = 0.0, 1.25, 2.75
    tb.add_rails(x_left=0.5, x_right=5.25, y_vdd=None, y_vss=y_vss, vss_x_span=(0.5, 4.75))

    m_ref = tb.add_mos(
        nmos.lib, nmos.cell, "M_REF", x_l, y_bot,
        polarity="nmos", gate_side="R", drain="N_REF", gate="IREF", source="VSS", bulk="VSS",
        params=cdf_mr, run_pas_init=pas_mr, wire_source_to_y=y_vss, bulk_tie_to_source=True,
    )
    m_out = tb.add_mos(
        nmos.lib, nmos.cell, "M_OUT", x_r, y_bot,
        polarity="nmos", gate_side="L", drain="N_OUT", gate="IREF", source="VSS", bulk="VSS",
        params=cdf_mo, run_pas_init=pas_mo, wire_source_to_y=y_vss, bulk_tie_to_source=True,
    )
    m_cr = tb.add_mos(
        nmos.lib, nmos.cell, "M_CAS_REF", x_l, y_top,
        polarity="nmos", gate_side="R", drain="IREF", gate="VCAS", source="N_REF", bulk="VSS",
        params=cdf_cr, run_pas_init=pas_cr, bulk_tie_to_source=False,
    )
    m_co = tb.add_mos(
        nmos.lib, nmos.cell, "M_CAS_OUT", x_r, y_top,
        polarity="nmos", gate_side="L", drain="IOUT", gate="VCAS", source="N_OUT", bulk="VSS",
        params=cdf_co, run_pas_init=pas_co, bulk_tie_to_source=False,
    )
    tb.add_wire_terms(m_ref, "G", m_out, "G", mode="hv", net="IREF")
    tb.add_wire_terms(m_cr, "G", m_co, "G", mode="hv", net="VCAS")
    tb.add_wire_terms(m_ref, "D", m_cr, "S", mode="vh", net="N_REF")
    tb.add_wire_terms(m_out, "D", m_co, "S", mode="vh", net="N_OUT")
    # Route cascode bodies outward cleanly to VSS rail (never crossing gate buses)
    tb.add_wire_term_to_pt(m_cr, "B", (x_l - 0.75, y_vss), mode="hv", net="VSS")
    tb.add_wire_term_to_pt(m_co, "B", (x_r + 0.75, y_vss), mode="hv", net="VSS")
    # Route IREF diode tie cleanly down left of M_CAS_REF (avoiding VCAS bus at x_mid)
    tb.add_wire_term_to_pt(m_cr, "D", (x_l, 3.625), mode="vh", net="IREF")
    tb.add_wire([(x_mid, 1.25), (x_mid, 2.0), (x_l - 0.5, 2.0), (x_l - 0.5, 3.625), (x_l, 3.625)], net="IREF")
    tb.add_pin("IREF", "input", 0.5, 3.625, connect_to=(x_l, 3.625))
    # Route VCAS pin cleanly above everything down into center midpoint x_mid (never crossing M_CAS_REF)
    tb.add_pin("VCAS", "input", 0.5, 4.125)
    tb.add_wire([(0.5, 4.125), (x_mid, 4.125), (x_mid, y_top)], net="VCAS")
    tb.add_pin("IOUT", "output", 5.25, 3.625)
    tb.add_wire_term_to_pt(m_co, "D", (5.25, 3.625), mode="vh", net="IOUT")
    return tb


def _build_bm_ws_bias_leaf(lib: str, cell: str, pdk: PDKProfile, params: Mapping[str, float]) -> TopologySchematicBuilder:
    """Beta-Multiplier Module 1: Monotonic wide-swing cascode bias generators (4 MOS)."""
    nmos, pmos = _devices(pdk)
    w_n = float(params.get("w_n", 2.2e-6))
    l_n = _min_l(params.get("l_n", 450e-9))
    w_p = float(params.get("w_p", 4.4e-6))
    l_p = _min_l(params.get("l_p", 450e-9))
    cdf_pbn, pas_pbn = _mos_cdf_params(pmos, w_p * 0.5, l_p, nf=1)
    cdf_nbn, pas_nbn = _mos_cdf_params(nmos, w_n * 0.5, l_n * 6.0, nf=1)
    cdf_pbp, pas_pbp = _mos_cdf_params(pmos, w_p * 0.5, l_p * 4.0, nf=1)
    cdf_nbp, pas_nbp = _mos_cdf_params(nmos, w_n * 0.5, l_n, nf=1)

    tb = TopologySchematicBuilder(lib, cell)
    x_l, x_r = 1.75, 4.25
    y_vss, y_n, y_p, y_vdd = 0.0, 1.25, 3.0, 4.25
    tb.add_rails(x_left=0.5, x_right=5.5, y_vdd=y_vdd, y_vss=y_vss, vdd_x_span=(0.5, x_r), vss_x_span=(0.5, x_r))

    mp_bn = tb.add_mos(pmos.lib, pmos.cell, "MP_BN", x_l, y_p, polarity="pmos", gate_side="L", drain="V_NCAS", gate="VBP", source="VDD", bulk="VDD", params=cdf_pbn, run_pas_init=pas_pbn, wire_source_to_y=y_vdd, bulk_tie_to_source=True)
    mn_bn = tb.add_mos(nmos.lib, nmos.cell, "MN_BN", x_l, y_n, polarity="nmos", gate_side="R", drain="V_NCAS", gate="V_NCAS", source="VSS", bulk="VSS", params=cdf_nbn, run_pas_init=pas_nbn, wire_source_to_y=y_vss, bulk_tie_to_source=True)
    mp_bp = tb.add_mos(pmos.lib, pmos.cell, "MP_BP", x_r, y_p, polarity="pmos", gate_side="L", drain="V_PCAS", gate="V_PCAS", source="VDD", bulk="VDD", params=cdf_pbp, run_pas_init=pas_pbp, wire_source_to_y=y_vdd, bulk_tie_to_source=True)
    mn_bp = tb.add_mos(nmos.lib, nmos.cell, "MN_BP", x_r, y_n, polarity="nmos", gate_side="L", drain="V_PCAS", gate="VBN", source="VSS", bulk="VSS", params=cdf_nbp, run_pas_init=pas_nbp, wire_source_to_y=y_vss, bulk_tie_to_source=True)

    tb.add_wire_terms(mp_bn, "D", mn_bn, "D", mode="vh", net="V_NCAS")
    tb.add_wire_term_to_pt(mn_bn, "G", (x_l + 0.5, 2.125), mode="hv", net="V_NCAS")
    tb.add_wire([(x_l + 0.5, 2.125), (x_l, 2.125)], net="V_NCAS")
    tb.add_wire_terms(mp_bp, "D", mn_bp, "D", mode="vh", net="V_PCAS")
    tb.add_wire_term_to_pt(mp_bp, "G", (x_r - 0.5, 2.125), mode="hv", net="V_PCAS")
    tb.add_wire([(x_r - 0.5, 2.125), (x_r, 2.125)], net="V_PCAS")

    tb.add_pin("VBP", "input", 0.5, y_p, connect_to=(x_l - 0.25, y_p))
    tb.add_pin("VBN", "input", 0.5, 0.625)
    tb.add_wire([(0.5, 0.625), (3.0, 0.625), (3.0, y_n)], net="VBN")
    tb.add_wire_term_to_pt(mn_bp, "G", (3.0, y_n), mode="hv", net="VBN")
    tb.add_pin("V_NCAS", "output", 5.5, 2.5)
    tb.add_wire([(x_l + 0.5, 2.125), (x_l + 0.5, 2.5), (5.5, 2.5)], net="V_NCAS")
    tb.add_pin("V_PCAS", "output", 5.5, 2.125, connect_to=(x_r, 2.125))
    return tb


def _build_bm_core_leaf(lib: str, cell: str, pdk: PDKProfile, params: Mapping[str, float]) -> TopologySchematicBuilder:
    """Beta-Multiplier Module 2: Dual wide-swing cascoded K=4 constant-gm core (8 MOS + R_BIAS)."""
    nmos, pmos = _devices(pdk)
    w_n = float(params.get("w_n", 2.2e-6))
    l_n = _min_l(params.get("l_n", 450e-9))
    w_p = float(params.get("w_p", 4.4e-6))
    l_p = _min_l(params.get("l_p", 450e-9))
    r_b = float(params.get("r_bias", 4500.0))

    cdf_n1, pas_n1 = _mos_cdf_params(nmos, w_n, l_n, nf=2)
    cdf_n2, pas_n2 = _mos_cdf_params(nmos, w_n * 4.0, l_n, nf=8)
    cdf_nc, pas_nc = _mos_cdf_params(nmos, w_n * 2.5, l_n, nf=4)
    cdf_p, pas_p = _mos_cdf_params(pmos, w_p, l_p, nf=2)
    cdf_pc, pas_pc = _mos_cdf_params(pmos, w_p * 2.5, l_p, nf=4)

    tb = TopologySchematicBuilder(lib, cell)
    x_l, x_mid, x_r = 1.75, 3.0, 4.25
    y_vss, y_res, y_n, y_nc, y_pc, y_p, y_vdd = 0.0, 0.625, 1.625, 2.875, 4.375, 5.625, 6.75
    tb.add_rails(x_left=0.5, x_right=5.5, y_vdd=y_vdd, y_vss=y_vss, vdd_x_span=(0.5, x_r + 0.625), vss_x_span=(0.5, x_r + 0.625))

    mp1 = tb.add_mos(pmos.lib, pmos.cell, "MP_1", x_l, y_p, polarity="pmos", gate_side="R", drain="N_P1", gate="VBP", source="VDD", bulk="VDD", params=cdf_p, run_pas_init=pas_p, wire_source_to_y=y_vdd, bulk_tie_to_source=True)
    mp2 = tb.add_mos(pmos.lib, pmos.cell, "MP_2", x_r, y_p, polarity="pmos", gate_side="L", drain="N_P2", gate="VBP", source="VDD", bulk="VDD", params=cdf_p, run_pas_init=pas_p, wire_source_to_y=y_vdd, bulk_tie_to_source=True)
    mpc1 = tb.add_mos(pmos.lib, pmos.cell, "MP_C1", x_l, y_pc, polarity="pmos", gate_side="R", drain="VBN", gate="V_PCAS", source="N_P1", bulk="VDD", params=cdf_pc, run_pas_init=pas_pc, bulk_tie_to_source=False)
    mpc2 = tb.add_mos(pmos.lib, pmos.cell, "MP_C2", x_r, y_pc, polarity="pmos", gate_side="L", drain="VBP", gate="V_PCAS", source="N_P2", bulk="VDD", params=cdf_pc, run_pas_init=pas_pc, bulk_tie_to_source=False)
    mnc1 = tb.add_mos(nmos.lib, nmos.cell, "MN_C1", x_l, y_nc, polarity="nmos", gate_side="R", drain="VBN", gate="V_NCAS", source="N_N1", bulk="VSS", params=cdf_nc, run_pas_init=pas_nc, bulk_tie_to_source=False)
    mnc2 = tb.add_mos(nmos.lib, nmos.cell, "MN_C2", x_r, y_nc, polarity="nmos", gate_side="L", drain="VBP", gate="V_NCAS", source="N_N2", bulk="VSS", params=cdf_nc, run_pas_init=pas_nc, bulk_tie_to_source=False)
    mn1 = tb.add_mos(nmos.lib, nmos.cell, "MN_1", x_l, y_n, polarity="nmos", gate_side="R", drain="N_N1", gate="VBN", source="VSS", bulk="VSS", params=cdf_n1, run_pas_init=pas_n1, wire_source_to_y=y_vss, bulk_tie_to_source=True)
    mn2 = tb.add_mos(nmos.lib, nmos.cell, "MN_2", x_r, y_n, polarity="nmos", gate_side="L", drain="N_N2", gate="VBN", source="N_R", bulk="VSS", params=cdf_n2, run_pas_init=pas_n2, bulk_tie_to_source=False)
    r_inst = tb.add_passive_v("analogLib", "res", "R_BIAS", x_r, y_res, params={"r": format_eng(r_b)})

    tb.add_wire_terms(mp1, "D", mpc1, "S", mode="vh", net="N_P1")
    tb.add_wire_terms(mp2, "D", mpc2, "S", mode="vh", net="N_P2")
    tb.add_wire_terms(mpc1, "D", mnc1, "D", mode="vh", net="VBN")
    tb.add_wire_terms(mpc2, "D", mnc2, "D", mode="vh", net="VBP")
    tb.add_wire_terms(mnc1, "S", mn1, "D", mode="vh", net="N_N1")
    tb.add_wire_terms(mnc2, "S", mn2, "D", mode="vh", net="N_N2")
    tb.add_wire_terms(mn2, "S", r_inst, "PLUS", mode="vh", net="N_R")
    tb.add_wire_term_to_pt(r_inst, "MINUS", (x_r, y_vss), mode="vh", net="VSS")

    tb.add_wire_term_to_pt(mpc1, "B", (x_l - 0.625, y_vdd), mode="hv", net="VDD")
    tb.add_wire_term_to_pt(mpc2, "B", (x_r + 0.625, y_vdd), mode="hv", net="VDD")
    tb.add_wire_term_to_pt(mnc1, "B", (x_l - 0.625, y_vss), mode="hv", net="VSS")
    tb.add_wire_term_to_pt(mnc2, "B", (x_r + 0.625, y_vss), mode="hv", net="VSS")
    tb.add_wire_term_to_pt(mn2, "B", (x_r + 0.625, y_vss), mode="hv", net="VSS")

    tb.add_wire_terms(mp1, "G", mp2, "G", mode="hv", net="VBP")
    tb.add_wire_terms(mpc1, "G", mpc2, "G", mode="hv", net="V_PCAS")
    tb.add_wire_terms(mnc1, "G", mnc2, "G", mode="hv", net="V_NCAS")
    tb.add_wire_terms(mn1, "G", mn2, "G", mode="hv", net="VBN")

    # Clean non-crossing diode feedback routes via outer channels (x=1.25 for VBN, x=4.75 for VBP)
    tb.add_wire([(x_l, 3.625), (1.25, 3.625), (1.25, 2.25), (x_mid, 2.25), (x_mid, y_n)], net="VBN")
    tb.add_wire([(x_r, 3.625), (4.75, 3.625), (4.75, 5.0), (x_mid, 5.0), (x_mid, y_p)], net="VBP")

    tb.add_pin("V_PCAS", "input", 0.5, 4.0)
    tb.add_wire([(0.5, 4.0), (x_mid, 4.0), (x_mid, y_pc)], net="V_PCAS")
    tb.add_pin("V_NCAS", "input", 0.5, 3.25)
    tb.add_wire([(0.5, 3.25), (x_mid, 3.25), (x_mid, y_nc)], net="V_NCAS")
    tb.add_pin("VBN", "output", 0.5, 3.625, connect_to=(1.25, 3.625))
    tb.add_pin("VBP", "output", 5.5, 3.625, connect_to=(4.75, 3.625))
    return tb


def _build_bm_out_mir_leaf(lib: str, cell: str, pdk: PDKProfile, params: Mapping[str, float]) -> TopologySchematicBuilder:
    """Beta-Multiplier Module 3: Cascoded PMOS reference output current source (2 MOS)."""
    _, pmos = _devices(pdk)
    w_p = float(params.get("w_p", 4.4e-6))
    l_p = _min_l(params.get("l_p", 450e-9))
    cdf_p, pas_p = _mos_cdf_params(pmos, w_p, l_p, nf=2)
    cdf_pc, pas_pc = _mos_cdf_params(pmos, w_p * 2.5, l_p, nf=4)

    tb = TopologySchematicBuilder(lib, cell)
    x_col = 2.25
    y_out, y_pc, y_p, y_vdd = 0.75, 1.75, 3.25, 4.5
    tb.add_rails(x_left=0.5, x_right=4.0, y_vdd=y_vdd, y_vss=None, vdd_x_span=(0.5, x_col + 0.625))

    mp_o1 = tb.add_mos(pmos.lib, pmos.cell, "MP_O1", x_col, y_p, polarity="pmos", gate_side="L", drain="N_PO", gate="VBP", source="VDD", bulk="VDD", params=cdf_p, run_pas_init=pas_p, wire_source_to_y=y_vdd, bulk_tie_to_source=True)
    mp_out = tb.add_mos(pmos.lib, pmos.cell, "MP_OUT", x_col, y_pc, polarity="pmos", gate_side="L", drain="IOUT_SENS", gate="V_PCAS", source="N_PO", bulk="VDD", params=cdf_pc, run_pas_init=pas_pc, bulk_tie_to_source=False)
    tb.add_wire_terms(mp_o1, "D", mp_out, "S", mode="vh", net="N_PO")
    tb.add_wire_term_to_pt(mp_out, "B", (x_col + 0.625, y_vdd), mode="hv", net="VDD")
    tb.add_pin("VBP", "input", 0.5, y_p, connect_to=(x_col - 0.25, y_p))
    tb.add_pin("V_PCAS", "input", 0.5, y_pc, connect_to=(x_col - 0.25, y_pc))
    tb.add_pin("IOUT_SENS", "output", 4.0, y_out)
    tb.add_wire_term_to_pt(mp_out, "D", (4.0, y_out), mode="vh", net="IOUT_SENS")
    return tb


def build_beta_multiplier_modular_plan(params: Mapping[str, float], cell_prefix: str = "c07_bm") -> HierarchicalCircuitPlan:
    return HierarchicalCircuitPlan(
        top_cell=f"{cell_prefix}_top",
        circuit_type="beta_multiplier",
        title="Self-Biased Wide-Swing Cascode Beta-Multiplier (3-Module Architecture)",
        blocks=[
            SubBlockSpec(
                inst_name="I_WS_BIAS",
                cell_name=f"{cell_prefix}_ws_bias",
                title="Stage 1: Wide-Swing Cascode Bias Generators",
                role="bias_mirror",
                inputs=["VBN", "VBP"],
                outputs=["V_NCAS", "V_PCAS"],
                supplies=["VDD", "VSS"],
                devices=["MP_BN", "MN_BN", "MP_BP", "MN_BP"],
                summary="Monotonic high-swing diode bias branches setting Vds_bottom ~ 230 mV across VDD.",
                build_leaf_fn=_build_bm_ws_bias_leaf,
            ),
            SubBlockSpec(
                inst_name="I_BM_CORE",
                cell_name=f"{cell_prefix}_bm_core",
                title="Stage 2: Self-Biased Constant-gm Cascode Core (K=4)",
                role="reference_core",
                inputs=["V_NCAS", "V_PCAS"],
                outputs=["VBN", "VBP"],
                supplies=["VDD", "VSS"],
                devices=["MP_1", "MP_2", "MP_C1", "MP_C2", "MN_C1", "MN_C2", "MN_1", "MN_2", "R_BIAS"],
                summary="Dual wide-swing cascoded K=4 constant-gm regeneration loop with gm*ro supply shielding.",
                build_leaf_fn=_build_bm_core_leaf,
            ),
            SubBlockSpec(
                inst_name="I_OUT_MIR",
                cell_name=f"{cell_prefix}_out_mir",
                title="Stage 3: Cascoded Reference Current Output",
                role="gain_stage",
                inputs=["VBP", "V_PCAS"],
                outputs=["IOUT_SENS"],
                supplies=["VDD"],
                devices=["MP_O1", "MP_OUT"],
                summary="High-Rout cascoded PMOS output current source delivering supply-immune I_ref.",
                build_leaf_fn=_build_bm_out_mir_leaf,
            ),
        ],
        top_pins=[
            ("VBN", "output"), ("VBP", "output"), ("IOUT_SENS", "output"),
            ("VDD", "inputOutput"), ("VSS", "inputOutput"),
        ],
        connections={
            "I_WS_BIAS": {"VBN": "VBN", "VBP": "VBP", "V_NCAS": "V_NCAS", "V_PCAS": "V_PCAS", "VDD": "VDD", "VSS": "VSS"},
            "I_BM_CORE": {"V_NCAS": "V_NCAS", "V_PCAS": "V_PCAS", "VBN": "VBN", "VBP": "VBP", "VDD": "VDD", "VSS": "VSS"},
            "I_OUT_MIR": {"VBP": "VBP", "V_PCAS": "V_PCAS", "IOUT_SENS": "IOUT_SENS", "VDD": "VDD"},
        },
        inter_stage_nets=[
            ("I_BM_CORE", "I_WS_BIAS", "VBN / VBP"),
            ("I_WS_BIAS", "I_BM_CORE", "V_NCAS / V_PCAS"),
            ("I_BM_CORE", "I_OUT_MIR", "VBP / V_PCAS"),
        ],
        params=dict(params),
    )


def build_c07_beta_multiplier(lib: str, cell: str, pdk: PDKProfile, params: Mapping[str, float]) -> TopologySchematicBuilder:
    return _build_bm_core_leaf(lib, cell, pdk, params)


# ---------------------------------------------------------------------------
# 03 · Amplifier Topologies (Diff Pair Flat + Telescopic & Folded 3-Module Hierarchies)
# ---------------------------------------------------------------------------


def build_c08_diff_pair(lib: str, cell: str, pdk: PDKProfile, params: Mapping[str, float]) -> TopologySchematicBuilder:
    from analog_agent.bridge.modular_builder import _build_diff_input_leaf

    return _build_diff_input_leaf(lib, cell, pdk, params)


def _build_tele_diff_tail_leaf(lib: str, cell: str, pdk: PDKProfile, params: Mapping[str, float]) -> TopologySchematicBuilder:
    """Telescopic OTA Module 1: NMOS diff input pair + tail current source (VINP, VINN, VBN -> N_D1, N_D2)."""
    nmos, _ = _devices(pdk)
    cdf_in, pas_in = _mos_cdf_params(nmos, float(params.get("w_in", 16e-6)), _min_l(params.get("l_in", 180e-9)), nf=4)
    cdf_tl, pas_tl = _mos_cdf_params(nmos, float(params.get("w_tail", 20e-6)), _min_l(params.get("l_cas", 250e-9)), nf=4)

    tb = TopologySchematicBuilder(lib, cell)
    x_l, x_c, x_r = 1.75, 3.0, 4.25
    y_vss, y_tail, y_in = 0.0, 1.0, 2.5
    tb.add_rails(x_left=0.5, x_right=5.5, y_vdd=None, y_vss=y_vss, vss_x_span=(0.5, x_r + 0.75))

    m_tl = tb.add_mos(
        nmos.lib, nmos.cell, "MN_TAIL", x_c, y_tail,
        polarity="nmos", gate_side="L", drain="N_TAIL", gate="VBN", source="VSS", bulk="VSS",
        params=cdf_tl, run_pas_init=pas_tl, wire_source_to_y=y_vss, bulk_tie_to_source=True,
    )
    m_ip = tb.add_mos(
        nmos.lib, nmos.cell, "MN_INP", x_l, y_in,
        polarity="nmos", gate_side="L", drain="N_D1", gate="VINP", source="N_TAIL", bulk="VSS",
        params=cdf_in, run_pas_init=pas_in, bulk_tie_to_source=False,
    )
    m_in = tb.add_mos(
        nmos.lib, nmos.cell, "MN_INN", x_r, y_in,
        polarity="nmos", gate_side="R", drain="N_D2", gate="VINN", source="N_TAIL", bulk="VSS",
        params=cdf_in, run_pas_init=pas_in, bulk_tie_to_source=False,
    )
    tb.add_wire_terms(m_ip, "S", m_in, "S", mode="hv", net="N_TAIL")
    tb.add_wire_term_to_pt(m_tl, "D", (x_c, y_in - 0.375), mode="vh", net="N_TAIL")
    # Tie diff-pair bodies cleanly to labeled VSS stubs on their inner side (zero wire crossings!)
    tb.add_wire_term_to_pt(m_ip, "B", (x_l + 0.375, y_in), mode="hv", net="VSS")
    tb.add_wire_term_to_pt(m_in, "B", (x_r - 0.375, y_in), mode="hv", net="VSS")
    tb.add_pin("VINP", "input", 0.5, y_in, connect_to=(x_l - 0.25, y_in))
    tb.add_pin("VINN", "input", 5.5, y_in, connect_to=(x_r + 0.25, y_in))
    tb.add_pin("VBN", "input", 0.5, y_tail, connect_to=(x_c - 0.25, y_tail))
    tb.add_pin("N_D1", "output", 0.5, 3.5)
    tb.add_wire_term_to_pt(m_ip, "D", (0.5, 3.5), mode="vh", net="N_D1")
    tb.add_pin("N_D2", "output", 5.5, 3.5)
    tb.add_wire_term_to_pt(m_in, "D", (5.5, 3.5), mode="vh", net="N_D2")
    return tb


def _build_tele_cascode_leaf(lib: str, cell: str, pdk: PDKProfile, params: Mapping[str, float]) -> TopologySchematicBuilder:
    """Telescopic OTA Module 2: NMOS + PMOS complementary cascode shield stack (4 MOS)."""
    nmos, pmos = _devices(pdk)
    l_c = _min_l(params.get("l_cas", 250e-9))
    cdf_nc, pas_nc = _mos_cdf_params(nmos, float(params.get("w_ncas", 12e-6)), l_c, nf=4)
    cdf_pc, pas_pc = _mos_cdf_params(pmos, float(params.get("w_pcas", 16e-6)), l_c, nf=4)

    tb = TopologySchematicBuilder(lib, cell)
    x_l, x_r = 1.75, 4.25
    y_vss, y_nc, y_pc, y_vdd = 0.0, 1.5, 3.25, 4.75
    tb.add_rails(x_left=0.5, x_right=5.5, y_vdd=y_vdd, y_vss=y_vss, vdd_x_span=(0.5, x_r + 0.625), vss_x_span=(0.5, x_r + 0.625))

    nc1 = tb.add_mos(nmos.lib, nmos.cell, "MN_CAS1", x_l, y_nc, polarity="nmos", gate_side="R", drain="N_MID1", gate="VBNCAS", source="N_D1", bulk="VSS", params=cdf_nc, run_pas_init=pas_nc, bulk_tie_to_source=False)
    nc2 = tb.add_mos(nmos.lib, nmos.cell, "MN_CAS2", x_r, y_nc, polarity="nmos", gate_side="L", drain="VOUT", gate="VBNCAS", source="N_D2", bulk="VSS", params=cdf_nc, run_pas_init=pas_nc, bulk_tie_to_source=False)
    pc1 = tb.add_mos(pmos.lib, pmos.cell, "MP_CAS1", x_l, y_pc, polarity="pmos", gate_side="R", drain="N_MID1", gate="VBPCAS", source="N_P1", bulk="VDD", params=cdf_pc, run_pas_init=pas_pc, bulk_tie_to_source=False)
    pc2 = tb.add_mos(pmos.lib, pmos.cell, "MP_CAS2", x_r, y_pc, polarity="pmos", gate_side="L", drain="VOUT", gate="VBPCAS", source="N_P2", bulk="VDD", params=cdf_pc, run_pas_init=pas_pc, bulk_tie_to_source=False)

    tb.add_wire_terms(nc1, "G", nc2, "G", mode="hv", net="VBNCAS")
    tb.add_wire_terms(pc1, "G", pc2, "G", mode="hv", net="VBPCAS")
    tb.add_wire_terms(nc1, "D", pc1, "D", mode="vh", net="N_MID1")
    tb.add_wire_terms(nc2, "D", pc2, "D", mode="vh", net="VOUT")
    tb.add_wire_term_to_pt(nc1, "B", (x_l - 0.625, y_vss), mode="hv", net="VSS")
    tb.add_wire_term_to_pt(nc2, "B", (x_r + 0.625, y_vss), mode="hv", net="VSS")
    tb.add_wire_term_to_pt(pc1, "B", (x_l - 0.625, y_vdd), mode="hv", net="VDD")
    tb.add_wire_term_to_pt(pc2, "B", (x_r + 0.625, y_vdd), mode="hv", net="VDD")

    tb.add_pin("N_D1", "input", 0.5, 0.75)
    tb.add_wire_term_to_pt(nc1, "S", (0.5, 0.75), mode="vh", net="N_D1")
    tb.add_pin("N_D2", "input", 5.5, 0.75)
    tb.add_wire_term_to_pt(nc2, "S", (5.5, 0.75), mode="vh", net="N_D2")
    # Route bias pins via center column x=3.0 (avoiding left transistor bodies!)
    tb.add_pin("VBNCAS", "input", 0.5, 2.0)
    tb.add_wire([(0.5, 2.0), (3.0, 2.0), (3.0, y_nc)], net="VBNCAS")
    tb.add_pin("VBPCAS", "input", 0.5, 2.75)
    tb.add_wire([(0.5, 2.75), (3.0, 2.75), (3.0, y_pc)], net="VBPCAS")
    tb.add_pin("N_P1", "inputOutput", 0.5, 4.0)
    tb.add_wire_term_to_pt(pc1, "S", (0.5, 4.0), mode="vh", net="N_P1")
    tb.add_pin("N_P2", "inputOutput", 5.5, 4.0)
    tb.add_wire_term_to_pt(pc2, "S", (5.5, 4.0), mode="vh", net="N_P2")
    tb.add_pin("N_MID1", "output", 0.5, 2.375, connect_to=(x_l, 2.375))
    tb.add_pin("VOUT", "output", 5.5, 2.375, connect_to=(x_r, 2.375))
    return tb


def _build_tele_pload_leaf(lib: str, cell: str, pdk: PDKProfile, params: Mapping[str, float]) -> TopologySchematicBuilder:
    """Telescopic OTA Module 3: Matched PMOS active current-mirror load pair."""
    _, pmos = _devices(pdk)
    cdf_pl, pas_pl = _mos_cdf_params(pmos, float(params.get("w_pload", 16e-6)), _min_l(params.get("l_cas", 250e-9)), nf=4)

    tb = TopologySchematicBuilder(lib, cell)
    x_l, x_r = 1.75, 3.75
    y_p, y_vdd = 1.5, 3.0
    tb.add_rails(x_left=0.5, x_right=5.0, y_vdd=y_vdd, y_vss=None, vdd_x_span=(0.5, x_r))

    p1 = tb.add_mos(pmos.lib, pmos.cell, "MP_LD1", x_l, y_p, polarity="pmos", gate_side="R", drain="N_P1", gate="N_MID1", source="VDD", bulk="VDD", params=cdf_pl, run_pas_init=pas_pl, wire_source_to_y=y_vdd, bulk_tie_to_source=True)
    p2 = tb.add_mos(pmos.lib, pmos.cell, "MP_LD2", x_r, y_p, polarity="pmos", gate_side="L", drain="N_P2", gate="N_MID1", source="VDD", bulk="VDD", params=cdf_pl, run_pas_init=pas_pl, wire_source_to_y=y_vdd, bulk_tie_to_source=True)
    tb.add_wire_terms(p1, "G", p2, "G", mode="hv", net="N_MID1")
    tb.add_pin("N_MID1", "input", 0.5, 0.875)
    tb.add_wire([(0.5, 0.875), (2.75, 0.875), (2.75, y_p)], net="N_MID1")
    tb.add_pin("N_P1", "output", 0.5, 0.5)
    tb.add_wire_term_to_pt(p1, "D", (0.5, 0.5), mode="vh", net="N_P1")
    tb.add_pin("N_P2", "output", 5.0, 0.5)
    tb.add_wire_term_to_pt(p2, "D", (5.0, 0.5), mode="vh", net="N_P2")
    return tb


def _build_folded_foldcas_leaf(lib: str, cell: str, pdk: PDKProfile, params: Mapping[str, float]) -> TopologySchematicBuilder:
    """Folded-Cascode Module 2: PMOS folding current sources + PMOS cascode stack (4 MOS)."""
    _, pmos = _devices(pdk)
    l_c = _min_l(params.get("l_cas", 250e-9))
    cdf_pf, pas_pf = _mos_cdf_params(pmos, float(params.get("w_pfold", 24e-6)), l_c, nf=6)
    cdf_pc, pas_pc = _mos_cdf_params(pmos, float(params.get("w_pcas", 18e-6)), l_c, nf=4)

    tb = TopologySchematicBuilder(lib, cell)
    x_l, x_r = 1.75, 4.25
    y_pc, y_pf, y_vdd = 1.5, 3.25, 4.5
    tb.add_rails(x_left=0.5, x_right=5.5, y_vdd=y_vdd, y_vss=None, vdd_x_span=(0.5, x_r + 0.625))

    pf1 = tb.add_mos(pmos.lib, pmos.cell, "MP_FOLD1", x_l, y_pf, polarity="pmos", gate_side="R", drain="N_F1", gate="VBPFOLD", source="VDD", bulk="VDD", params=cdf_pf, run_pas_init=pas_pf, wire_source_to_y=y_vdd, bulk_tie_to_source=True)
    pf2 = tb.add_mos(pmos.lib, pmos.cell, "MP_FOLD2", x_r, y_pf, polarity="pmos", gate_side="L", drain="N_F2", gate="VBPFOLD", source="VDD", bulk="VDD", params=cdf_pf, run_pas_init=pas_pf, wire_source_to_y=y_vdd, bulk_tie_to_source=True)
    pc1 = tb.add_mos(pmos.lib, pmos.cell, "MP_CAS1", x_l, y_pc, polarity="pmos", gate_side="R", drain="N_MIR", gate="VBPCAS", source="N_F1", bulk="VDD", params=cdf_pc, run_pas_init=pas_pc, bulk_tie_to_source=False)
    pc2 = tb.add_mos(pmos.lib, pmos.cell, "MP_CAS2", x_r, y_pc, polarity="pmos", gate_side="L", drain="VOUT", gate="VBPCAS", source="N_F2", bulk="VDD", params=cdf_pc, run_pas_init=pas_pc, bulk_tie_to_source=False)

    tb.add_wire_terms(pf1, "G", pf2, "G", mode="hv", net="VBPFOLD")
    tb.add_wire_terms(pc1, "G", pc2, "G", mode="hv", net="VBPCAS")
    tb.add_wire_terms(pf1, "D", pc1, "S", mode="vh", net="N_F1")
    tb.add_wire_terms(pf2, "D", pc2, "S", mode="vh", net="N_F2")
    tb.add_wire_term_to_pt(pc1, "B", (x_l - 0.625, y_vdd), mode="hv", net="VDD")
    tb.add_wire_term_to_pt(pc2, "B", (x_r + 0.625, y_vdd), mode="hv", net="VDD")

    tb.add_pin("N_F1", "input", 0.5, 2.375, connect_to=(x_l, 2.375))
    tb.add_pin("N_F2", "input", 5.5, 2.375, connect_to=(x_r, 2.375))
    # Route bias pins via center column x=3.0 (never crossing left transistor bodies!)
    tb.add_pin("VBPFOLD", "input", 0.5, 3.875)
    tb.add_wire([(0.5, 3.875), (3.0, 3.875), (3.0, y_pf)], net="VBPFOLD")
    tb.add_pin("VBPCAS", "input", 0.5, 0.875)
    tb.add_wire([(0.5, 0.875), (3.0, 0.875), (3.0, y_pc)], net="VBPCAS")
    tb.add_pin("N_MIR", "output", 0.5, 0.5)
    tb.add_wire_term_to_pt(pc1, "D", (0.5, 0.5), mode="vh", net="N_MIR")
    tb.add_pin("VOUT", "output", 5.5, 0.5)
    tb.add_wire_term_to_pt(pc2, "D", (5.5, 0.5), mode="vh", net="VOUT")
    return tb


def _build_folded_nload_leaf(lib: str, cell: str, pdk: PDKProfile, params: Mapping[str, float]) -> TopologySchematicBuilder:
    """Folded-Cascode Module 3: Cascode NMOS active current-mirror load (4 MOS)."""
    return build_c06_cascode_mirror(lib, cell, pdk, params)


# ---------------------------------------------------------------------------
# 04 · Final Benchmark — Subthreshold 2T Voltage Reference
# ---------------------------------------------------------------------------


def build_c11_subthreshold_2t_ref(lib: str, cell: str, pdk: PDKProfile, params: Mapping[str, float]) -> TopologySchematicBuilder:
    """Picowatt Self-Cascoded 2T Voltage Reference (Cheah et al. Fig. 2(a) [57]): M_CAS + M_TOP + M_BOT + C_OUT."""
    nmos, _ = _devices(pdk)
    cdf_cas, pas_cas = _mos_cdf_params(nmos, float(params.get("w_cas", 0.8e-6)), float(params.get("l_cas", 15e-6)), nf=1)
    cdf_top, pas_top = _mos_cdf_params(nmos, float(params.get("w_top", 3.42e-6)), float(params.get("l_top", 6e-6)), nf=1)
    cdf_bot, pas_bot = _mos_cdf_params(nmos, float(params.get("w_bot", 1.8e-6)), float(params.get("l_bot", 6e-6)), nf=1)
    c_out = float(params.get("c_out", 3.5e-12))

    tb = TopologySchematicBuilder(lib, cell)
    x_col, x_cap = 2.5, 4.0
    y_vss, y_bot, y_top, y_cas, y_vdd = 0.0, 1.25, 2.75, 4.25, 5.5
    tb.add_rails(x_left=0.5, x_right=5.25, y_vdd=y_vdd, y_vss=y_vss, vdd_x_span=(0.5, x_col), vss_x_span=(0.5, x_cap))

    m_bot = tb.add_mos(
        nmos.lib, nmos.cell, "M_BOT", x_col, y_bot,
        polarity="nmos", gate_side="L", drain="VREF", gate="VREF", source="VSS", bulk="VSS",
        params=cdf_bot, run_pas_init=pas_bot, wire_source_to_y=y_vss, bulk_tie_to_source=True,
    )
    m_top = tb.add_mos(
        nmos.lib, nmos.cell, "M_TOP", x_col, y_top,
        polarity="nmos", gate_side="L", drain="N_MID", gate="VSS", source="VREF", bulk="VSS",
        params=cdf_top, run_pas_init=pas_top, bulk_tie_to_source=False,
    )
    m_cas = tb.add_mos(
        nmos.lib, nmos.cell, "M_CAS", x_col, y_cas,
        polarity="nmos", gate_side="L", drain="VDD", gate="VREF", source="N_MID", bulk="VSS",
        params=cdf_cas, run_pas_init=pas_cas, wire_drain_to_y=y_vdd, bulk_tie_to_source=False,
    )
    # Route floating bulks of M_TOP and M_CAS cleanly down right side x=3.125 to VSS rail
    tb.add_wire_term_to_pt(m_top, "B", (x_col + 0.625, y_vss), mode="hv", net="VSS")
    tb.add_wire_term_to_pt(m_cas, "B", (x_col + 0.625, y_vss), mode="hv", net="VSS")
    # Stack drains/sources
    tb.add_wire_terms(m_bot, "D", m_top, "S", mode="vh", net="VREF")
    tb.add_wire_terms(m_top, "D", m_cas, "S", mode="vh", net="N_MID")
    # Grounded gate on M_TOP routed cleanly down inner-left x=1.5 to VSS rail
    tb.add_wire_term_to_pt(m_top, "G", (1.5, y_vss), mode="hv", net="VSS")
    # VREF self-bias bus on outer-left x=1.0 feeding M_BOT gate (y=1.25), midpoint (y=2.0), and M_CAS gate (y=4.25)
    tb.add_wire_term_to_pt(m_bot, "G", (1.0, 2.0), mode="hv", net="VREF")
    tb.add_wire([(1.0, 2.0), (x_col, 2.0)], net="VREF")
    tb.add_wire_term_to_pt(m_cas, "G", (1.0, 2.0), mode="hv", net="VREF")
    # Output decoupling capacitor C_OUT from VREF to VSS + output pin
    c_inst = tb.add_passive_v(
        "analogLib", "cap", "C_OUT", x_cap, 1.0,
        top_term="PLUS", params={"c": f"{c_out * 1e12:.3g}p"},
        wire_top_to_y=2.0, wire_bot_to_y=y_vss,
    )
    tb.add_wire([(x_col, 2.0), (x_cap, 2.0)], net="VREF")
    tb.add_pin("VREF", "output", 5.25, 2.0, connect_to=(x_cap, 2.0))
    return tb


# ---------------------------------------------------------------------------
# Hierarchical Plans for Telescopic & Folded-Cascode Op-Amps (3 Modules Each)
# ---------------------------------------------------------------------------


def build_telescopic_modular_plan(params: Mapping[str, float], cell_prefix: str = "c09_telescopic") -> HierarchicalCircuitPlan:
    return HierarchicalCircuitPlan(
        top_cell=f"{cell_prefix}_top",
        circuit_type="telescopic_cascode_ota",
        title="Telescopic Cascode Op-Amp (3-Module Hierarchical Architecture)",
        blocks=[
            SubBlockSpec(
                inst_name="I_DIFF_IN",
                cell_name=f"{cell_prefix}_diff_in",
                title="Stage 1: NMOS Differential Input & Tail",
                role="input_stage",
                inputs=["VINP", "VINN", "VBN"],
                outputs=["N_D1", "N_D2"],
                supplies=["VSS"],
                devices=["MN_INP", "MN_INN", "MN_TAIL"],
                summary="High-gm NMOS differential pair with active tail current source.",
                build_leaf_fn=_build_tele_diff_tail_leaf,
            ),
            SubBlockSpec(
                inst_name="I_CASCODE",
                cell_name=f"{cell_prefix}_cascode",
                title="Stage 2: Complementary Cascode Shield Stack",
                role="cascode_stage",
                inputs=["N_D1", "N_D2", "VBNCAS", "VBPCAS"],
                outputs=["N_MID1", "VOUT", "N_P1", "N_P2"],
                supplies=["VDD", "VSS"],
                devices=["MN_CAS1", "MN_CAS2", "MP_CAS1", "MP_CAS2"],
                summary="NMOS + PMOS cascode transistors multiplying output impedance to gm*ro^2.",
                build_leaf_fn=_build_tele_cascode_leaf,
            ),
            SubBlockSpec(
                inst_name="I_PMOS_LOAD",
                cell_name=f"{cell_prefix}_pmos_load",
                title="Stage 3: Matched PMOS Active Mirror Load",
                role="bias_mirror",
                inputs=["N_MID1"],
                outputs=["N_P1", "N_P2"],
                supplies=["VDD"],
                devices=["MP_LD1", "MP_LD2"],
                summary="Matched PMOS active load converting differential cascode current to single-ended output.",
                build_leaf_fn=_build_tele_pload_leaf,
            ),
        ],
        top_pins=[
            ("VINP", "input"), ("VINN", "input"), ("VBN", "input"),
            ("VBNCAS", "input"), ("VBPCAS", "input"),
            ("VOUT", "output"), ("VDD", "inputOutput"), ("VSS", "inputOutput"),
        ],
        connections={
            "I_DIFF_IN": {"VINP": "VINP", "VINN": "VINN", "VBN": "VBN", "N_D1": "N_D1", "N_D2": "N_D2", "VSS": "VSS"},
            "I_CASCODE": {"N_D1": "N_D1", "N_D2": "N_D2", "VBNCAS": "VBNCAS", "VBPCAS": "VBPCAS", "N_MID1": "N_MID1", "VOUT": "VOUT", "N_P1": "N_P1", "N_P2": "N_P2", "VDD": "VDD", "VSS": "VSS"},
            "I_PMOS_LOAD": {"N_MID1": "N_MID1", "N_P1": "N_P1", "N_P2": "N_P2", "VDD": "VDD"},
        },
        inter_stage_nets=[
            ("I_DIFF_IN", "I_CASCODE", "N_D1 / N_D2"),
            ("I_CASCODE", "I_PMOS_LOAD", "N_P1 / N_P2 / N_MID1"),
        ],
        params=dict(params),
    )


def build_folded_modular_plan(params: Mapping[str, float], cell_prefix: str = "c10_folded") -> HierarchicalCircuitPlan:
    return HierarchicalCircuitPlan(
        top_cell=f"{cell_prefix}_top",
        circuit_type="folded_cascode_ota",
        title="Folded-Cascode Op-Amp (3-Module Hierarchical Architecture)",
        blocks=[
            SubBlockSpec(
                inst_name="I_DIFF_IN",
                cell_name=f"{cell_prefix}_diff_in",
                title="Stage 1: NMOS Differential Input & Tail",
                role="input_stage",
                inputs=["VINP", "VINN", "VBN"],
                outputs=["N_D1", "N_D2"],
                supplies=["VSS"],
                devices=["MN_INP", "MN_INN", "MN_TAIL"],
                summary="High-gm NMOS differential transconductor injecting current into folding nodes.",
                build_leaf_fn=_build_tele_diff_tail_leaf,
            ),
            SubBlockSpec(
                inst_name="I_FOLD_CAS",
                cell_name=f"{cell_prefix}_fold_cas",
                title="Stage 2: PMOS Folding Sources & Cascode Stack",
                role="cascode_stage",
                inputs=["N_F1", "N_F2", "VBPFOLD", "VBPCAS"],
                outputs=["N_MIR", "VOUT"],
                supplies=["VDD"],
                devices=["MP_FOLD1", "MP_FOLD2", "MP_CAS1", "MP_CAS2"],
                summary="PMOS bias folding sources and high-ro cascode shield transistors.",
                build_leaf_fn=_build_folded_foldcas_leaf,
            ),
            SubBlockSpec(
                inst_name="I_NMOS_LOAD",
                cell_name=f"{cell_prefix}_nmos_load",
                title="Stage 3: Cascode NMOS Active Load Mirror",
                role="bias_mirror",
                inputs=["IREF", "VCAS"],
                outputs=["IOUT"],
                supplies=["VSS"],
                devices=["M_REF", "M_OUT", "M_CAS_REF", "M_CAS_OUT"],
                summary="Cascode NMOS current mirror converting folded differential current to single-ended output.",
                build_leaf_fn=_build_folded_nload_leaf,
            ),
        ],
        top_pins=[
            ("VINP", "input"), ("VINN", "input"), ("VBN", "input"),
            ("VBPFOLD", "input"), ("VBPCAS", "input"), ("VBNCAS", "input"),
            ("VOUT", "output"), ("VDD", "inputOutput"), ("VSS", "inputOutput"),
        ],
        connections={
            "I_DIFF_IN": {"VINP": "VINP", "VINN": "VINN", "VBN": "VBN", "N_D1": "N_F1", "N_D2": "N_F2", "VSS": "VSS"},
            "I_FOLD_CAS": {"N_F1": "N_F1", "N_F2": "N_F2", "VBPFOLD": "VBPFOLD", "VBPCAS": "VBPCAS", "N_MIR": "N_MIR", "VOUT": "VOUT", "VDD": "VDD"},
            "I_NMOS_LOAD": {"IREF": "N_MIR", "VCAS": "VBNCAS", "IOUT": "VOUT", "VSS": "VSS"},
        },
        inter_stage_nets=[
            ("I_DIFF_IN", "I_FOLD_CAS", "N_F1 / N_F2"),
            ("I_FOLD_CAS", "I_NMOS_LOAD", "N_MIR / VOUT"),
        ],
        params=dict(params),
    )


FLAT_BUILDERS = {
    "01_diode_load": ("01_Elementary_Stages", "c01_diode_load", build_c01_diode_load),
    "02_common_source": ("01_Elementary_Stages", "c02_common_source", build_c02_common_source),
    "03_source_follower": ("01_Elementary_Stages", "c03_source_follower", build_c03_source_follower),
    "04_common_gate": ("01_Elementary_Stages", "c04_common_gate", build_c04_common_gate),
    "05_current_mirror": ("02_Biasing_Circuits", "c05_current_mirror", build_c05_current_mirror),
    "06_cascode_mirror": ("02_Biasing_Circuits", "c06_cascode_mirror", build_c06_cascode_mirror),
    "07_beta_multiplier": ("02_Biasing_Circuits", "c07_beta_multiplier", build_c07_beta_multiplier),
    "08_diff_pair": ("03_Amplifier_Topologies", "c08_diff_pair", build_c08_diff_pair),
    "11_subthreshold_2t_ref": ("04_Final_Benchmark", "c11_subthreshold_2t_ref", build_c11_subthreshold_2t_ref),
}


def build_and_capture_suite_circuit_in_virtuoso(
    client: Any,
    circuit_key: str,
    lib: str,
    pdk: PDKProfile,
    params: Mapping[str, float],
    shots_dir: str | Path,
    *,
    replace: bool = True,
) -> dict[str, Any]:
    """Build one suite circuit (flat or 3-module hierarchical), register in Library Manager Category, and capture pure-canvas PNG(s)."""
    out_dir = Path(shots_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    if circuit_key in ("07_beta_multiplier", "09_telescopic_cascode", "10_folded_cascode"):
        if circuit_key == "07_beta_multiplier":
            plan = build_beta_multiplier_modular_plan(params)
            vcat = "02_Biasing_Circuits"
        elif circuit_key == "09_telescopic_cascode":
            plan = build_telescopic_modular_plan(params)
            vcat = "03_Amplifier_Topologies"
        else:
            plan = build_folded_modular_plan(params)
            vcat = "03_Amplifier_Topologies"
        res = build_hierarchical_in_virtuoso(client, lib, plan, pdk, replace=replace)
        cells = [plan.top_cell, *[b.cell_name for b in plan.blocks]]
        register_cells_in_virtuoso_category(client, lib, vcat, cells)
        caps = capture_hierarchy_schematics(client, lib, plan, out_dir, pure_canvas=True)
        return {
            "circuit": circuit_key,
            "modular": True,
            "category": vcat,
            "cells": cells,
            "all_ok": res["all_ok"],
            "top_errors": res["top_errors"],
            "leaves": [(l["cell"], l["errors"], l["sym_ok"]) for l in res["leaves"]],
            "screenshots": [c["path"] for c in caps],
        }

    cat, cell, fn = FLAT_BUILDERS[circuit_key]
    tb = fn(lib, cell, pdk, params)
    if replace:
        client.execute_skill(
            f'let((obj) obj = ddGetObj("{lib}" "{cell}" "schematic") when(obj ddDeleteObj(obj)))'
        )
    skill = tb.emit_skill()
    with tempfile.NamedTemporaryFile("w", suffix=".il", delete=False, encoding="utf-8") as tf:
        tf.write(skill)
        il_path = Path(tf.name)
    try:
        load_res = client.load_il(str(il_path))
    finally:
        il_path.unlink(missing_ok=True)
    chk = client.schematic.check_and_save(lib, cell)
    register_cells_in_virtuoso_category(client, lib, cat, [cell])
    png_path = export_clean_schematic_png(client, lib, cell, out_dir / f"{cell}.png")
    return {
        "circuit": circuit_key,
        "modular": False,
        "category": cat,
        "cells": [cell],
        "all_ok": bool(chk.ok and chk.check_error_count == 0 and not load_res.errors),
        "errors": chk.check_error_count,
        "warnings": chk.check_warning_count,
        "screenshots": [str(png_path.resolve())],
    }
