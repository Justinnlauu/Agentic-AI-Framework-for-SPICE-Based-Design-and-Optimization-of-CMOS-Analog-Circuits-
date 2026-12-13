"""Unit tests for TopologySchematicBuilder and build_topology_symbol_skill."""

from __future__ import annotations

import pytest

from analog_agent.bridge.pdk import resolve_shorthand_map
from analog_agent.bridge.topology_builder import (
    TopologySchematicBuilder,
    build_topology_symbol_skill,
    snap_grid,
)


def test_snap_grid_quantizes_to_virtuoso_00625() -> None:
    assert snap_grid(0.0) == 0.0
    assert snap_grid(0.1875) == 0.1875
    assert snap_grid(1.249) == 1.25
    assert snap_grid(-0.374) == -0.375
    with pytest.raises(ValueError):
        snap_grid(float("nan"))


def test_silterra_pas_shorthand_mapping() -> None:
    editable = {
        "fingerWidth": "Finger Width",
        "fingerLength": "Finger Length",
        "numFinger": "Number of Fingers",
        "m": "Multiplier",
    }
    resolved = resolve_shorthand_map(editable)
    assert resolved["wf"] == "fingerWidth"
    assert resolved["l"] == "fingerLength"
    assert resolved["nf"] == "numFinger"
    assert resolved["m"] == "m"


def test_channel_aligned_mos_orientations_and_local_vars() -> None:
    b = TopologySchematicBuilder("testLib", "diff_stage_topo")
    b.add_rails(x_left=-2.0, x_right=6.0, y_vdd=3.5, y_vss=-3.5)
    b.add_mos(
        "silterraC13", "nm_hpl", "MN_INP", 2.0, -1.0,
        polarity="nmos", gate_side="L",
        drain="cp", gate="VINP", source="tail", bulk="VSS",
        params={"fingerWidth": "4u", "numFinger": 8},
        wire_source_to_y=-2.0, bulk_tie_to_source=False,
    )
    b.add_mos(
        "silterraC13", "nm_hpl", "MN_INN", 4.0, -1.0,
        polarity="nmos", gate_side="R",
        drain="cn", gate="VINN", source="tail", bulk="VSS",
        params={"fingerWidth": "4u", "numFinger": 8},
        wire_source_to_y=-2.0, bulk_tie_to_source=False,
    )
    b.add_mos(
        "silterraC13", "nm_hp", "MN_TAIL", 3.0, -2.5,
        polarity="nmos", gate_side="L",
        drain="tail", gate="VBIAS", source="VSS", bulk="VSS",
        params={"fingerWidth": "4u", "numFinger": 16},
        wire_source_to_y=-3.5, bulk_tie_to_source=True,
    )
    b.add_passive_h(
        "analogLib", "res", "R_F", 1.5, 0.5,
        left_term="MINUS", params={"r": "500"},
        wire_left_to_x=0.5, wire_right_to_x=2.5,
    )
    skill = b.emit_skill(include_preamble=True)

    # MN_INP (gate_side="L" -> R0) sits at xc - 0.25 = 1.75; MN_INN (gate_side="R" -> MY) sits at xc + 0.25 = 4.25
    assert '"MN_INP" list(1.75 -1) "R0"' in skill
    assert '"MN_INN" list(4.25 -1) "MY"' in skill
    # Horizontal resistor with left_term="MINUS" uses R270
    assert '"R_F" list(1.6875 0.5) "R270"' in skill
    # MN_TAIL has B == S == VSS with vertical source wire -> local 3-segment body-tie loop
    assert 'bc = vbTopoPinCenter(inst_MN_TAIL "B")' in skill
    # All generated variables are scoped inside let((...))
    assert "let((cv chk inst_MN_INN inst_MN_INP inst_MN_TAIL inst_R_F pin_VDD pin_VSS)" in skill


def test_build_topology_symbol_skill_places_top_and_bottom_supply_pins() -> None:
    sym = build_topology_symbol_skill(
        "testLib", "amp_topo",
        left_pins=[("IN", "input")],
        right_pins=[("OUT", "output")],
        top_pins=[("VDD", "inputOutput")],
        bot_pins=[("VSS", "inputOutput")],
        width=2.0,
    )
    assert '"amp_topo" "symbol" "schematicSymbol" "w"' in sym
    assert 'dbCreateTerm(net "VDD" "inputOutput")' in sym
    assert 'dbCreateTerm(net "VSS" "inputOutput")' in sym
    assert 'dbCreateTerm(net "IN" "input")' in sym
    assert 'dbCreateTerm(net "OUT" "output")' in sym
