---
name: analog-schematic-topology
description: "Draw textbook- and IEEE-style CMOS analog schematics in Cadence Virtuoso whose visual arrangement matches the true circuit topology. TRIGGER whenever creating, redrawing, importing, or cleaning up a Virtuoso schematic (TIA, LNA, OTA, op-amp, limiting amplifier, comparator, current mirror, bias network, or testbench) so devices are never dumped in flat stub-only rows."
---

# Topology-Faithful Analog Schematic Drawing

Never dump transistors and passives into flat, disconnected rows with net-stub labels alone. A schematic must visually communicate the circuit's **potential hierarchy, signal flow, symmetry, feedback loops, and stage boundaries** at a glance—matching how analog IC designers draw circuits in textbooks and IEEE papers.

## The 5 Laws of Topology-Faithful Schematics

1. **Vertical Potential Hierarchy (`VDD` Top, `VSS` Bottom, Zero Overhangs)**:
   - Draw continuous horizontal `VDD` (top) and `VSS` (bottom) supply rails spanning from the leftmost pin/source to the **exact `x` coordinate of the last connected branch** (`vdd_x_span` / `vss_x_span`)—an unconnected rail overhang triggers `Warning: Floating net` in `schCheck`.
   - Place PMOS pull-ups, current-mirror loads, and upper damping/bias resistors near `VDD`; place cascodes and signal-pair devices in the middle; place NMOS pull-downs, tail current sources, and decoupling capacitors near `VSS`.
2. **Left-to-Right Signal Flow**:
   - Place primary signal inputs (`IN`, `VINP`, `VINN`) on the far left and primary outputs (`OUT`, `VOUT`) on the far right (`basic/opin` in `"R0"` so its arrow points right).
   - Order cascaded stages (e.g., Stage 1 TIA → Stage 2 Post-Amp → Peaking Load → Output; or Bias Ladders → Stage 1 → Stage 2 → Stage 3) strictly left to right along a horizontal signal spine.
3. **Channel-Aligned MOS Stacking & Mirror Symmetry**:
   - Position vertical MOS devices by their **drain/source channel centerline `xc`** (`TopologySchematicBuilder.add_mos`), adjusting instance origin by `±mos_chan_dx` (`0.25` in SilTerra C13 / standard OA kits) so stacked PMOS/NMOS drains and sources form a dead-straight vertical line regardless of whether a gate faces left (`gate_side="L"` → `"R0"`) or right (`gate_side="R"` → `"MY"`).
   - **Differential pairs**: left input MOS `"R0"` (gate outward left), right input MOS `"MY"` (gate outward right), sources bridged horizontally over a centered tail current source (`xc_tail = (xc_L + xc_R) / 2`).
   - **Cascode pairs & current mirrors**: orient gates **inward** (`"MY"` on left branch, `"R0"` on right branch) so shared `VCAS` or mirror gate wires connect across the center gap with zero crossings.
   - **Shunt-feedback pass FETs**: use `"R90"` (`gate_side="B"`) horizontally across the feedback path with gate pointing down toward the control/AGC node.
   - **Body ties**: when `B == S` on a rail-connected MOS, draw a compact 3-segment local body-to-source loop onto the vertical source wire instead of repeating `"VDD"`/`"VSS"` text stubs on every transistor.
4. **Orientation-Aware Two-Terminal Passives**:
   - **Shunt elements, voltage dividers, & decoupling caps**: place **vertically** (`"R0"` if `PLUS` is higher potential, `"R180"` otherwise) via `add_passive_v`.
   - **Series elements** (shunt-feedback `R_F`, series inductive peaking `R_SPK` + `L_SPK` / `L_PK_O`, RC offset-cancellation slicers `R_SL`, bondwire inductors `L_BW`, active-inductor gate resistors `R_G` / `R_Z`): place **horizontally** (`"R90"` when `PLUS` is left, `"R270"` when `MINUS` is left) via `add_passive_h`.
5. **Real Orthogonal Wiring + Staggered 3-Way T-Junctions (Zero 4-Way `+` Dots)**:
   - Physically wire all signal spines, vertical stacks, feedback bridges, active-inductor loops, RC slicers, and `VDD`/`VSS` rail connections using pin-center-resolved Manhattan wires (`schCreateWire`).
   - **Terminate branches at buses—never shoot straight across**: An unbroken vertical wire crossing a horizontal bus without a vertex at the bus is a **non-connecting cross-over** in OpenAccess (`schCheck` leaves them on separate nets). Always start or end each vertical tap at the bus coordinate `(x_tap, y_bus)`.
   - **Stagger upper and lower taps by `>= 0.375` (`No 4-Way '+' Solder Dots`)**: Landing both an upper drop and a lower rise at the exact same `(x, y_bus)` on a continuous horizontal bus creates a 4-way `+` junction and triggers `Warning: Solder dot on cross over` in `schCheck`. Offset upper and lower shunt/clamp/peaking branches horizontally so every bus connection is a clean 3-way T-junction.
   - **Symbol pin figures**: Use exact `±0.025` pin rectangles around `(xe, ye)`—never quantize `xe ± 0.025` to the `0.0625` schematic grid, which collapses the rectangle to zero area (`nil`).
   - Reserve short pin-anchored labeled stubs (`0.375`–`0.5` units) **only** for peripheral DC bias taps (`VBIAS`, `VCAS`, `VCL_HI`, `VCL_LO`) where routing full-sheet bias buses would cross differential signal columns.
   - Build hierarchical block symbols with `build_topology_symbol_skill`: signal inputs on **left**, signal outputs on **right**, `VDD` on **top**, and `VSS` on **bottom**, so top-level cascades and testbenches wire straight to top/bottom supply rails.

## Standard Workflow

1. **Inspect Live Symbol Pin Offsets & PDK CDF First**:
   - Never guess pin coordinates or CDF parameter names. Query `sym~>terminals` pin bounding boxes and `cdfGetBaseCellCDF` on the target PDK (see [`analog-pdk-grounding`](../analog-pdk-grounding/SKILL.md)).
   - Note kit-specific CDF callbacks: e.g., TSMC uses `fingers`/`w`/`l`; SilTerra/PAS 130nm uses `fingerWidth`, `numFinger`, `fingerLength`, and requires `PasCdfFormInit(cdf)` before per-parameter callbacks (`TopologySchematicBuilder` handles both).
2. **Decompose Netlist into Functional Stages & Canonical Motifs**:
   - Consult [`references/topology-motifs.md`](references/topology-motifs.md) for exact coordinate recipes of CMOS inverters, shunt-feedback TIAs, cascode diff-pairs with active-inductor mirrors, complementary active peaking, voltage clamps, bias ladders, and multi-stage cascades.
3. **Construct via `TopologySchematicBuilder` (`analog_agent/bridge/topology_builder.py`)**:
   - Preserve existing user designs: write to a new cell (`*_topo`) unless overwriting is explicitly authorized.
   - Load and execute via `VirtuosoClient.load_il(...)`.
4. **Mandatory 3-Way Verification (Never Skip)**:
   - **DRC / `schCheck`**: `client.schematic.check_and_save(lib, cell)` must return **`0` errors and `0` warnings** (no floating wire ends, no overlapping collinear wires, no accidental 4-way solder shorts).
   - **Electrical Isomorphism**: When redrawing an existing schematic, read back both cells with `client.schematic.read(...)` and assert identical instance-to-terminal net mappings across every component.
   - **Visual PNG Inspection**: Open the schematic in read mode (`geOpen`), fit with `hiZoomIn(w w~>cellView~>bBox)`, capture a PNG via `client.screenshot(...)` (`hiWindowSaveImage`), and visually inspect the image to confirm zero overlapping labels and textbook-clear topology.
