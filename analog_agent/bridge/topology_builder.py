"""Topology-faithful schematic & symbol SKILL builder for CMOS analog circuits.

Unlike flat stub-grid placement, ``TopologySchematicBuilder`` arranges schematics
the way analog IC designers draw them in textbooks and IEEE papers:

1. **Vertical potential hierarchy**: continuous ``VDD`` rail at the top, ``VSS``
   rail at the bottom, PMOS pull-ups/loads near ``VDD``, cascodes/diff-pairs in
   the middle, and NMOS pull-downs/tail current sources near ``VSS``.
2. **Channel-aligned MOS stacking**: MOS devices are positioned by their
   **drain/source channel axis** ``xc`` and ``gate_side`` (``"L"`` -> ``"R0"``,
   ``"R"`` -> ``"MY"``) so stacked PMOS/NMOS branches align on an exact vertical
   column regardless of gate mirror orientation, and ``"R90"``/``"R270"`` pass
   transistors align horizontally across feedback paths.
3. **Orientation-aware passives**: shunt dividers, loads, and decoupling caps
   use vertical ``"R0"``/``"R180"`` orientations; series feedback resistors,
   series peaking R-L networks, RC offset slicers, and bondwires use horizontal
   ``"R90"``/``"R270"`` orientations in line with left-to-right signal flow.
4. **Real Manhattan wiring + clean bias taps**: signal paths, differential
   bridges, current-mirror gates, active-inductor loops, and supply drops are
   physically wired via pin-center-resolved ``schCreateWire`` segments, while
   peripheral bias references can use short pin-anchored stubs to avoid
   cluttered cross-sheet wire crossings.
"""

from __future__ import annotations

import math
from typing import Iterable, Literal, Mapping, Sequence

from virtuoso_bridge.virtuoso.ops import escape_skill_string, q

GRID_UNIT = 0.0625


def snap_grid(val: float, grid: float = GRID_UNIT) -> float:
    """Snap a schematic coordinate to the nearest Virtuoso schematic grid unit (0.0625)."""
    if not math.isfinite(val):
        raise ValueError(f"Non-finite coordinate: {val!r}")
    snapped = round(float(val) / grid) * grid
    return 0.0 if abs(snapped) < 1e-12 else float(f"{snapped:.6f}")


def _pt(x: float, y: float) -> str:
    return f"list({snap_grid(x):g} {snap_grid(y):g})"


def _pts(points: Iterable[tuple[float, float]]) -> str:
    items = " ".join(_pt(x, y) for x, y in points)
    return f"list({items})"


_SKILL_PREAMBLE = r"""
procedure(vbTopoPinCenter(inst termName)
  let((trm bb)
    trm = car(setof(x inst~>master~>terminals lowerCase(x~>name) == lowerCase(termName)))
    unless(trm
      error(sprintf(nil "No terminal %s on %s (%s/%s); available=%L"
        termName inst~>name inst~>libName inst~>cellName inst~>master~>terminals~>name)))
    bb = dbTransformBBox(car(trm~>pins)~>fig~>bBox inst~>transform)
    list((xCoord(car(bb)) + xCoord(cadr(bb))) / 2.0
         (yCoord(car(bb)) + yCoord(cadr(bb))) / 2.0)))

procedure(vbTopoWire(cv pts @optional net labelPt just rot)
  let((w lp lj lr p0 p1 dx dy)
    w = schCreateWire(cv "draw" "full" pts 0.0625 0.0625 0.0)
    when(and(net w)
      p0 = car(pts)
      p1 = cadr(pts)
      dx = xCoord(p1) - xCoord(p0)
      dy = yCoord(p1) - yCoord(p0)
      lp = (labelPt || list(xCoord(p0) + 0.025 yCoord(p0) + 0.04375))
      lj = (just || "lowerLeft")
      lr = (rot || "R0")
      when(and(!labelPt abs(dy) > abs(dx))
        lp = list(xCoord(p0) - 0.04375 yCoord(p0) + if(dy >= 0 0.025 -0.025))
        lj = if(dy >= 0 "lowerLeft" "lowerRight")
        lr = "R90")
      when(and(!labelPt abs(dx) >= abs(dy) dx < 0)
        lp = list(xCoord(p0) - 0.025 yCoord(p0) + 0.04375)
        lj = "lowerRight"
        lr = "R0")
      schCreateWireLabel(cv car(w) lp net lj lr "stick" 0.0625 nil))
    w))

procedure(vbTopoStubTerm(cv inst termName net dx dy)
  let((c p2)
    c = vbTopoPinCenter(inst termName)
    p2 = list(xCoord(c) + dx yCoord(c) + dy)
    vbTopoWire(cv list(c p2) net)))

procedure(vbTopoWireTermToPt(cv inst termName targetPt mode @optional net)
  let((c mid pts)
    c = vbTopoPinCenter(inst termName)
    cond(
      (abs(xCoord(c) - xCoord(targetPt)) < 1e-6 || abs(yCoord(c) - yCoord(targetPt)) < 1e-6
        pts = list(c targetPt))
      (mode == "hv"
        mid = list(xCoord(targetPt) yCoord(c))
        pts = list(c mid targetPt))
      (t
        mid = list(xCoord(c) yCoord(targetPt))
        pts = list(c mid targetPt)))
    vbTopoWire(cv pts net)))

procedure(vbTopoWireTerms(cv i1 t1 i2 t2 mode @optional net)
  let((p1 p2 mid pts)
    p1 = vbTopoPinCenter(i1 t1)
    p2 = vbTopoPinCenter(i2 t2)
    cond(
      (abs(xCoord(p1) - xCoord(p2)) < 1e-6 || abs(yCoord(p1) - yCoord(p2)) < 1e-6
        pts = list(p1 p2))
      (mode == "hv"
        mid = list(xCoord(p2) yCoord(p1))
        pts = list(p1 mid p2))
      (mode == "vh"
        mid = list(xCoord(p1) yCoord(p2))
        pts = list(p1 mid p2))
      (t
        mid = list((xCoord(p1) + xCoord(p2)) / 2.0 yCoord(p1))
        pts = list(p1 mid list(xCoord(mid) yCoord(p2)) p2)))
    vbTopoWire(cv pts net)))

procedure(vbTopoApplyCdf(inst kvPairs runPasInit)
  let((cdf pair pname pval p cb)
    cdf = cdfGetInstCDF(inst)
    when(cdf
      cdfgData = cdf
      cdfgForm = nil
      pair = kvPairs
      while(pair
        pname = car(pair)
        pval = cadr(pair)
        dbReplaceProp(inst sprintf(nil "%s" pname) "string" pval)
        when(get(cdf pname)
          putprop(get(cdf pname) pval 'value))
        pair = cddr(pair))
      when(and(runPasInit isCallable('PasCdfFormInit))
        errset(PasCdfFormInit(cdf) t))
      pair = kvPairs
      while(pair
        pname = car(pair)
        p = get(cdf pname)
        cb = when(p p~>callback)
        when(and(stringp(cb) cb != "")
          errset(evalstring(cb) t))
        pair = cddr(pair))
      when(isCallable('cdfUpdateInstParam)
        errset(cdfUpdateInstParam(inst) t)))))
"""


class TopologySchematicBuilder:
    """Declarative topology-oriented schematic builder emitting deterministic SKILL."""

    def __init__(
        self,
        lib: str,
        cell: str,
        *,
        mos_chan_dx: float = 0.25,
        passive_len: float = 0.375,
    ) -> None:
        self.lib = lib
        self.cell = cell
        self.mos_chan_dx = mos_chan_dx
        self.passive_len = passive_len
        self._cmds: list[str] = []
        self._vars: set[str] = set()
        self.y_vdd: float | None = None
        self.y_vss: float | None = None

    def _reg_var(self, name: str) -> str:
        cleaned = name.strip()
        if not cleaned:
            raise ValueError("Instance or pin name must be non-empty")
        safe = "".join(ch if ch.isalnum() or ch == "_" else "_" for ch in cleaned)
        self._vars.add(safe)
        return safe

    @staticmethod
    def preamble_skill() -> str:
        """Return reusable SKILL helper procedures (load once per Virtuoso session or script)."""
        return _SKILL_PREAMBLE

    def raw(self, skill_line: str) -> None:
        """Append a raw SKILL statement."""
        self._cmds.append(skill_line)

    def add_rails(
        self,
        *,
        x_left: float,
        x_right: float,
        y_vdd: float | None,
        y_vss: float | None,
        vdd_net: str = "VDD",
        vss_net: str = "VSS",
        add_pins: bool = True,
        vdd_x_span: tuple[float, float] | None = None,
        vss_x_span: tuple[float, float] | None = None,
    ) -> None:
        """Draw continuous top ``VDD`` and/or bottom ``VSS`` supply rails without floating overhangs."""
        if y_vdd is not None:
            self.y_vdd = snap_grid(y_vdd)
            vdd_l, vdd_r = (
                (snap_grid(vdd_x_span[0]), snap_grid(vdd_x_span[1]))
                if vdd_x_span is not None
                else (snap_grid(x_left), snap_grid(x_right))
            )
            self._cmds.append(
                f'vbTopoWire(cv {_pts([(vdd_l, self.y_vdd), (vdd_r, self.y_vdd)])} {q(vdd_net)} '
                f'{_pt(vdd_l + 0.25, self.y_vdd + 0.0625)} "lowerLeft" "R0")'
            )
            if add_pins:
                self.add_pin(vdd_net, "inputOutput", vdd_l, self.y_vdd, connect_to=(vdd_l, self.y_vdd))
        if y_vss is not None:
            self.y_vss = snap_grid(y_vss)
            vss_l, vss_r = (
                (snap_grid(vss_x_span[0]), snap_grid(vss_x_span[1]))
                if vss_x_span is not None
                else (snap_grid(x_left), snap_grid(x_right))
            )
            self._cmds.append(
                f'vbTopoWire(cv {_pts([(vss_l, self.y_vss), (vss_r, self.y_vss)])} {q(vss_net)} '
                f'{_pt(vss_l + 0.25, self.y_vss + 0.0625)} "lowerLeft" "R0")'
            )
            if add_pins:
                self.add_pin(vss_net, "inputOutput", vss_l, self.y_vss, connect_to=(vss_l, self.y_vss))

    def add_pin(
        self,
        name: str,
        direction: Literal["input", "output", "inputOutput"],
        x: float,
        y: float,
        *,
        net: str | None = None,
        connect_to: tuple[float, float] | None = None,
        stub_len: float = 0.0,
    ) -> str:
        """Create a schematic pin and optionally wire or stub it onto the signal network."""
        mname = {"input": "ipin", "output": "opin", "inputOutput": "iopin"}[direction]
        var = self._reg_var(f"pin_{name}")
        px, py = snap_grid(x), snap_grid(y)
        self._cmds.append(
            f'{var} = schCreatePin(cv dbOpenCellViewByType("basic" {q(mname)} "symbol" "" "r") '
            f'{q(name)} {q(direction)} nil {_pt(px, py)} "R0")'
        )
        wire_net = net if net is not None else name
        if connect_to is not None:
            tx, ty = snap_grid(connect_to[0]), snap_grid(connect_to[1])
            self._cmds.append(
                f'let((pc) pc = vbTopoPinCenter({var} {q(mname)}) '
                f'when(abs(xCoord(pc) - {tx:g}) > 1e-6 || abs(yCoord(pc) - {ty:g}) > 1e-6 '
                f'vbTopoWireTermToPt(cv {var} {q(mname)} {_pt(tx, ty)} "hv" {q(wire_net)})))'
            )
        elif stub_len > 0:
            dx = -snap_grid(stub_len) if direction == "output" else snap_grid(stub_len)
            self._cmds.append(f"vbTopoStubTerm(cv {var} {q(mname)} {q(wire_net)} {dx:g} 0.0)")
        return var

    def add_wire(
        self,
        points: Sequence[tuple[float, float]],
        *,
        net: str | None = None,
        label_xy: tuple[float, float] | None = None,
    ) -> None:
        """Draw an explicit orthogonal wire polyline."""
        if len(points) < 2:
            raise ValueError("Wire requires at least 2 points")
        net_arg = q(net) if net else "nil"
        lbl_arg = _pt(*label_xy) if label_xy is not None else "nil"
        self._cmds.append(f"vbTopoWire(cv {_pts(points)} {net_arg} {lbl_arg})")

    def add_wire_terms(
        self,
        inst1: str,
        term1: str,
        inst2: str,
        term2: str,
        *,
        mode: Literal["hv", "vh", "z"] = "vh",
        net: str | None = None,
    ) -> None:
        """Connect two instance terminals via database-resolved pin centers."""
        net_arg = q(net) if net else "nil"
        self._cmds.append(
            f"vbTopoWireTerms(cv {inst1} {q(term1)} {inst2} {q(term2)} {q(mode)} {net_arg})"
        )

    def add_wire_term_to_pt(
        self,
        inst: str,
        term: str,
        target_xy: tuple[float, float],
        *,
        mode: Literal["hv", "vh"] = "vh",
        net: str | None = None,
    ) -> None:
        """Connect an instance terminal to an exact grid coordinate."""
        net_arg = q(net) if net else "nil"
        self._cmds.append(
            f"vbTopoWireTermToPt(cv {inst} {q(term)} {_pt(*target_xy)} {q(mode)} {net_arg})"
        )

    def add_mos(
        self,
        lib: str,
        cell: str,
        name: str,
        xc: float,
        yc: float,
        *,
        polarity: Literal["nmos", "pmos"],
        gate_side: Literal["L", "R", "B"] = "L",
        drain: str,
        gate: str,
        source: str,
        bulk: str,
        params: Mapping[str, str | int | float] | None = None,
        run_pas_init: bool = True,
        wire_source_to_y: float | None = None,
        wire_drain_to_y: float | None = None,
        gate_to_xy: tuple[float, float] | None = None,
        gate_stub_len: float | None = None,
        bulk_tie_to_source: bool = True,
        bulk_stub_len: float = 0.375,
    ) -> str:
        """Place a MOS transistor aligned to channel axis ``xc`` (or pass-FET at ``(xc, yc)``).

        - ``gate_side="L"`` uses ``"R0"`` (gate faces left, channel on ``xc``).
        - ``gate_side="R"`` uses ``"MY"`` (gate faces right, channel on ``xc``).
        - ``gate_side="B"`` uses ``"R90"`` (horizontal pass-transistor channel at ``yc + mos_chan_dx``,
          gate pointing down at ``(xc, yc)``).
        """
        var = self._reg_var(f"inst_{name}")
        xc_s, yc_s = snap_grid(xc), snap_grid(yc)
        if gate_side == "L":
            orient = "R0"
            ix, iy = snap_grid(xc_s - self.mos_chan_dx), yc_s
            bulk_dx = 0.1875
            stub_b_dx, stub_b_dy = snap_grid(bulk_stub_len), 0.0
            stub_g_dx, stub_g_dy = -snap_grid(gate_stub_len or 0.375), 0.0
        elif gate_side == "R":
            orient = "MY"
            ix, iy = snap_grid(xc_s + self.mos_chan_dx), yc_s
            bulk_dx = -0.1875
            stub_b_dx, stub_b_dy = -snap_grid(bulk_stub_len), 0.0
            stub_g_dx, stub_g_dy = snap_grid(gate_stub_len or 0.375), 0.0
        elif gate_side == "B":
            orient = "R90"
            ix, iy = xc_s, yc_s
            bulk_dx = 0.0
            stub_b_dx, stub_b_dy = 0.0, snap_grid(bulk_stub_len)
            stub_g_dx, stub_g_dy = 0.0, -snap_grid(gate_stub_len or 0.375)
        else:
            raise ValueError(f"Unsupported gate_side: {gate_side!r}")

        self._cmds.append(
            f"{var} = dbCreateInstByMasterName(cv {q(lib)} {q(cell)} \"symbol\" {q(name)} {_pt(ix, iy)} {q(orient)})"
        )

        # Drain & source wiring
        if wire_drain_to_y is not None:
            self.add_wire_term_to_pt(var, "D", (xc_s, wire_drain_to_y), mode="vh")
        if wire_source_to_y is not None:
            self.add_wire_term_to_pt(var, "S", (xc_s, wire_source_to_y), mode="vh")

        # Gate wiring
        if gate_to_xy is not None:
            self.add_wire_term_to_pt(var, "G", gate_to_xy, mode="hv")
        elif gate_stub_len is not None:
            self._cmds.append(f"vbTopoStubTerm(cv {var} \"G\" {q(gate)} {stub_g_dx:g} {stub_g_dy:g})")

        # Bulk connection: clean local body-to-source tie loop if B==S and vertical source wire exists
        can_loop_tie = (
            bulk_tie_to_source
            and bulk == source
            and gate_side in ("L", "R")
            and wire_source_to_y is not None
        )
        if can_loop_tie:
            # NMOS source is typically below center (or check actual wire_source_to_y direction)
            src_goes_up = float(wire_source_to_y) > yc_s  # type: ignore[arg-type]
            tie_y = snap_grid(yc_s + (0.25 if src_goes_up else -0.25))
            bx_out = snap_grid(xc_s + bulk_dx)
            self._cmds.append(
                f'let((bc) bc = vbTopoPinCenter({var} "B") '
                f'vbTopoWire(cv list(bc {_pt(bx_out, yc_s)} {_pt(bx_out, tie_y)} {_pt(xc_s, tie_y)})))'
            )
        else:
            self._cmds.append(f"vbTopoStubTerm(cv {var} \"B\" {q(bulk)} {stub_b_dx:g} {stub_b_dy:g})")

        # Apply CDF parameters + callbacks
        if params:
            kv_tokens: list[str] = []
            for k, v in params.items():
                kv_tokens.append(f"'{k}")
                kv_tokens.append(q(str(v)))
            pas_flag = "t" if run_pas_init else "nil"
            self._cmds.append(f"vbTopoApplyCdf({var} list({' '.join(kv_tokens)}) {pas_flag})")

        return var

    def add_passive_v(
        self,
        lib: str,
        cell: str,
        name: str,
        xc: float,
        yc: float,
        *,
        top_term: Literal["PLUS", "MINUS"] = "PLUS",
        params: Mapping[str, str | int | float] | None = None,
        wire_top_to_y: float | None = None,
        wire_bot_to_y: float | None = None,
        top_net_label: str | None = None,
        bot_net_label: str | None = None,
    ) -> str:
        """Place a vertical 2-terminal element centered near ``(xc, yc)``."""
        var = self._reg_var(f"inst_{name}")
        xc_s = snap_grid(xc)
        half = snap_grid(self.passive_len / 2.0)
        if top_term == "PLUS":
            orient = "R0"
            ix, iy = xc_s, snap_grid(yc + half)
            bot_term = "MINUS"
        else:
            orient = "R180"
            ix, iy = xc_s, snap_grid(yc - half)
            bot_term = "PLUS"

        self._cmds.append(
            f"{var} = dbCreateInstByMasterName(cv {q(lib)} {q(cell)} \"symbol\" {q(name)} {_pt(ix, iy)} {q(orient)})"
        )
        if wire_top_to_y is not None:
            self.add_wire_term_to_pt(var, top_term, (xc_s, wire_top_to_y), mode="vh", net=top_net_label)
        elif top_net_label:
            self._cmds.append(f"vbTopoStubTerm(cv {var} {q(top_term)} {q(top_net_label)} 0.0 0.25)")

        if wire_bot_to_y is not None:
            self.add_wire_term_to_pt(var, bot_term, (xc_s, wire_bot_to_y), mode="vh", net=bot_net_label)
        elif bot_net_label:
            self._cmds.append(f"vbTopoStubTerm(cv {var} {q(bot_term)} {q(bot_net_label)} 0.0 -0.25)")

        if params:
            kv = " ".join(f"'{k} {q(str(v))}" for k, v in params.items())
            self._cmds.append(f"vbTopoApplyCdf({var} list({kv}) nil)")
        return var

    def add_passive_h(
        self,
        lib: str,
        cell: str,
        name: str,
        xc: float,
        yc: float,
        *,
        left_term: Literal["PLUS", "MINUS"] = "PLUS",
        params: Mapping[str, str | int | float] | None = None,
        wire_left_to_x: float | None = None,
        wire_right_to_x: float | None = None,
        left_net_label: str | None = None,
        right_net_label: str | None = None,
    ) -> str:
        """Place a horizontal 2-terminal element along ``y = yc`` centered near ``xc``."""
        var = self._reg_var(f"inst_{name}")
        yc_s = snap_grid(yc)
        half = snap_grid(self.passive_len / 2.0)
        if left_term == "PLUS":
            # In R90 ((x,y)->(-y,x)): PLUS=(0,0) on left, MINUS=(+0.375, 0) on right
            orient = "R90"
            ix, iy = snap_grid(xc - half), yc_s
            right_term = "MINUS"
        else:
            # In R270 ((x,y)->(y,-x)): PLUS=(0,0) on right, MINUS=(-0.375, 0) on left
            orient = "R270"
            ix, iy = snap_grid(xc + half), yc_s
            right_term = "PLUS"

        self._cmds.append(
            f"{var} = dbCreateInstByMasterName(cv {q(lib)} {q(cell)} \"symbol\" {q(name)} {_pt(ix, iy)} {q(orient)})"
        )
        if wire_left_to_x is not None:
            self.add_wire_term_to_pt(var, left_term, (wire_left_to_x, yc_s), mode="hv", net=left_net_label)
        elif left_net_label:
            self._cmds.append(f"vbTopoStubTerm(cv {var} {q(left_term)} {q(left_net_label)} -0.25 0.0)")

        if wire_right_to_x is not None:
            self.add_wire_term_to_pt(var, right_term, (wire_right_to_x, yc_s), mode="hv", net=right_net_label)
        elif right_net_label:
            self._cmds.append(f"vbTopoStubTerm(cv {var} {q(right_term)} {q(right_net_label)} 0.25 0.0)")

        if params:
            kv = " ".join(f"'{k} {q(str(v))}" for k, v in params.items())
            self._cmds.append(f"vbTopoApplyCdf({var} list({kv}) nil)")
        return var

    def add_gnd(self, name: str, x: float, y: float, *, wire_to_y: float | None = None) -> str:
        """Place an ``analogLib/gnd`` symbol."""
        var = self._reg_var(f"inst_{name}")
        px, py = snap_grid(x), snap_grid(y)
        self._cmds.append(
            f'{var} = dbCreateInstByMasterName(cv "analogLib" "gnd" "symbol" {q(name)} {_pt(px, py)} "R0")'
        )
        if wire_to_y is not None:
            self.add_wire_term_to_pt(var, "gnd!", (px, wire_to_y), mode="vh", net="gnd!")
        return var

    def add_block(
        self,
        lib: str,
        cell: str,
        name: str,
        x: float,
        y: float,
        *,
        stub_pins: Mapping[str, tuple[str, float, float]] | None = None,
    ) -> str:
        """Instantiate a hierarchical block symbol and optionally attach stubs `(net, dx, dy)`."""
        var = self._reg_var(f"inst_{name}")
        px, py = snap_grid(x), snap_grid(y)
        self._cmds.append(
            f'{var} = dbCreateInstByMasterName(cv {q(lib)} {q(cell)} "symbol" {q(name)} {_pt(px, py)} "R0")'
        )
        if stub_pins:
            for pin_name, (net, dx, dy) in stub_pins.items():
                self._cmds.append(
                    f"vbTopoStubTerm(cv {var} {q(pin_name)} {q(net)} {snap_grid(dx):g} {snap_grid(dy):g})"
                )
        return var

    def emit_skill(self, *, include_preamble: bool = True) -> str:
        """Emit complete SKILL code to build, ``schCheck``, and ``dbSave`` this cellview."""
        body = "\n    ".join(self._cmds)
        pre = (_SKILL_PREAMBLE + "\n") if include_preamble else ""
        local_vars = " ".join(["cv", "chk"] + sorted(self._vars))
        return (
            f"{pre}"
            f"let(({local_vars})\n"
            f'  cv = dbOpenCellViewByType({q(self.lib)} {q(self.cell)} "schematic" "schematic" "w")\n'
            '  unless(cv error("Failed to open target schematic in write mode"))\n'
            "  unwindProtect(progn(\n"
            f"    {body}\n"
            "    chk = schCheck(cv)\n"
            "    dbSave(cv)\n"
            f'    printf("@@TOPO_CHECK %s %L\\n" {q(self.cell)} chk)\n'
            "    chk\n"
            "  ) when(cv dbClose(cv))))\n"
        )


def build_topology_symbol_skill(
    lib: str,
    cell: str,
    *,
    left_pins: Sequence[tuple[str, str]],
    right_pins: Sequence[tuple[str, str]],
    top_pins: Sequence[tuple[str, str]] = (),
    bot_pins: Sequence[tuple[str, str]] = (),
    width: float = 2.0,
    pin_pitch: float = 0.375,
) -> str:
    """Build a clean topology-oriented block symbol (inputs left, outputs right, VDD top, VSS bottom)."""
    n_side = max(len(left_pins), len(right_pins), 1)
    height = snap_grid(pin_pitch * (n_side + 1))
    n_horiz = max(len(top_pins), len(bot_pins), 1)
    box_w = snap_grid(max(width, pin_pitch * (n_horiz + 2)))

    lines: list[str] = [
        "let((sym net trm fig lbl)",
        f'  sym = dbOpenCellViewByType({q(lib)} {q(cell)} "symbol" "schematicSymbol" "w")',
        '  unless(sym error("Failed to create symbol view"))',
        "  unwindProtect(progn(",
        f'    dbCreateRect(sym list("device" "drawing") list(list(0.0 0.0) {_pt(box_w, height)}))',
        f'    dbCreateRect(sym list("instance" "drawing") list(list(-0.25 -0.25) {_pt(box_w + 0.25, height + 0.25)}))',
    ]

    def _emit_sym_pin(name: str, direction: str, x0: float, y0: float, xe: float, ye: float, lx: float, ly: float, just: str) -> None:
        x0s, y0s = snap_grid(x0), snap_grid(y0)
        xes, yes = snap_grid(xe), snap_grid(ye)
        lines.extend([
            f'    dbCreateLine(sym list("device" "drawing") list({_pt(x0s, y0s)} {_pt(xes, yes)}))',
            f'    net = dbMakeNet(sym {q(name)})',
            f'    trm = dbCreateTerm(net {q(name)} {q(direction)})',
            f'    fig = dbCreateRect(sym list("pin" "drawing") list(list({xes - 0.025:g} {yes - 0.025:g}) list({xes + 0.025:g} {yes + 0.025:g})))',
            f'    dbCreatePin(net fig {q(name)})',
            f'    dbCreateLabel(sym list("pin" "drawing") {_pt(lx, ly)} {q(name)} {q(just)} "R0" "stick" 0.0625)',
        ])

    for idx, (pname, pdir) in enumerate(left_pins):
        py = snap_grid(height - pin_pitch * (idx + 1))
        _emit_sym_pin(pname, pdir, 0.0, py, -0.25, py, 0.0625, py, "centerLeft")

    for idx, (pname, pdir) in enumerate(right_pins):
        py = snap_grid(height - pin_pitch * (idx + 1))
        _emit_sym_pin(pname, pdir, box_w, py, box_w + 0.25, py, box_w - 0.0625, py, "centerRight")

    for idx, (pname, pdir) in enumerate(top_pins):
        px = snap_grid((box_w / (len(top_pins) + 1)) * (idx + 1))
        _emit_sym_pin(pname, pdir, px, height, px, height + 0.25, px, height - 0.09375, "upperCenter")

    for idx, (pname, pdir) in enumerate(bot_pins):
        px = snap_grid((box_w / (len(bot_pins) + 1)) * (idx + 1))
        _emit_sym_pin(pname, pdir, px, 0.0, px, -0.25, px, 0.09375, "lowerCenter")

    lines.extend([
        f'    lbl = dbCreateLabel(sym list("annotate" "drawing7") {_pt(0.0, height + 0.3125)} "[@instanceName]" "lowerLeft" "R0" "stick" 0.0625)',
        '    lbl~>labelType = "NLPLabel"',
        f'    lbl = dbCreateLabel(sym list("annotate" "drawing") {_pt(box_w / 2.0, -0.3125)} "[@cellName]" "upperCenter" "R0" "stick" 0.0625)',
        '    lbl~>labelType = "NLPLabel"',
        "    dbSave(sym)",
        "  ) when(sym dbClose(sym))))",
    ])
    return "\n".join(lines) + "\n"
