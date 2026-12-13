# Canonical Analog Circuit Motifs & Coordinate Recipes

Use these reusable spatial patterns with `analog_agent.bridge.topology_builder.TopologySchematicBuilder` (grid unit = `0.0625`).

## 1. Symbol Pin Geometry Quick-Reference

Always verify new PDKs via `vbTopoPinCenter`, which computes exact transformed pin centers from `dbTransformBBox`. Typical reference offsets:

- **MOS (`silterraC13/{nm_*, pm_*}` and standard OA symbols, `mos_chan_dx = 0.25`)**:
  - `"R0"` (`gate_side="L"` at `(xc - 0.25, yc)`): `G = (xc - 0.25, yc)`, `B = (xc, yc)`, channel `D/S = (xc, yc ± 0.1875)`.
  - `"MY"` (`gate_side="R"` at `(xc + 0.25, yc)`): `G = (xc + 0.25, yc)`, `B = (xc, yc)`, channel `D/S = (xc, yc ± 0.1875)`.
  - `"R90"` (`gate_side="B"` at `(xc, yc)`): `G = (xc, yc)` (bottom), `B = (xc, yc + 0.25)` (top), `D/S = (xc ∓ 0.1875, yc + 0.25)` (horizontal pass channel).
- **2-Terminal Passives (`analogLib/{res, cap, ind, vdc, ipulse}`, `passive_len = 0.375`)**:
  - `"R0"`: `PLUS = (0, 0)` (top), `MINUS = (0, -0.375)` (bottom).
  - `"R180"`: `MINUS = (0, +0.375)` (top), `PLUS = (0, 0)` (bottom).
  - `"R90"`: `PLUS = (0, 0)` (left), `MINUS = (+0.375, 0)` (right).
  - `"R270"`: `MINUS = (-0.375, 0)` (left), `PLUS = (0, 0)` (right).

---

## 2. Motif Catalog

### Motif A: CMOS Inverter & Shunt-Feedback TIA Stage
- Place `MP` at `(xc, +1.625)` and `MN` at `(xc, -1.625)` with `gate_side="L"`.
- Run a vertical input gate bus at `xc - 1.25` from `-1.625` to `+1.625`, tapping both gates horizontally.
- Join `MP.D` and `MN.D` vertically along `x = xc` (`mid` node at `y = 0.0`).
- **Shunt feedback**: place horizontal `R_F` (`yc = +0.625`) and optional `"R90"` AGC pass-FET `MN_VGA` (`yc = -0.8125`, channel at `-0.5625`) directly inside the `[xc - 1.25, xc]` bay between the input gate bus and output drain column—zero wire crossings!

### Motif B: Symmetric Cascode Differential Amplifier + Active-Inductor Current Mirror
- Choose left column `xc_L = 2.0`, right column `xc_R = 4.5`, center `xc_M = 3.25` (`Δx = 2.5` prevents CDF text overlap).
- **Tail (`yc = -3.0`)**: `MN_TAIL` at `xc_M`, `S → y_vss`, `D → -2.0` feeding horizontal bridge `[(xc_L, -2.0), (xc_R, -2.0)]`.
- **Diff Pair (`yc = -1.125`)**: `MN_INP` (`gate_side="L"`, outward left to `VINP`) on `xc_L`; `MN_INN` (`gate_side="R"`, outward right to `VINN`) on `xc_R`.
- **Cascode Pair (`yc = +0.5`)**: `MN_CASP` (`gate_side="R"`) on `xc_L` and `MN_CASN` (`gate_side="L"`) on `xc_R`; tie inward gates with one short horizontal wire `[(xc_L + 0.25, +0.5), (xc_R - 0.25, +0.5)]` labeled `VCAS`.
- **Active-Inductor PMOS Mirror (`yc = +3.375`)**: `MP_MIR_REF` (`gate_side="R"`) on `xc_L`, `MP_MIR_OUT` (`gate_side="L"`) on `xc_R`. Place horizontal `R_GMIR` at `yc = +2.5` from `xc_L` (`d_mir`) into an L-wire up to `MP_MIR_REF.G` (`g_ref`), and route `d_mir` from `(xc_L, +1.75)` across the center gap up to `MP_MIR_OUT.G`.

### Motif C: Complementary Active-Inductor Peaking + Swing Clamps + Series R-L Peaking
- Run stage output bus `d_stg` horizontally at `y_bus` (e.g., `0.0` or `+1.75`).
- **Active peaking column (`xc_act`)**: tap `d_stg` vertically at `xc_act - 1.75` up to `+y_pk` and down to `-y_pk`; feed horizontal `R_ZP` into `MP_ACT.G` (top) and horizontal `R_ZN` into `MN_ACT.G` (bottom), with both `MP_ACT.D` and `MN_ACT.D` landing back on `(xc_act, y_bus)`.
- **Voltage clamps (`xc_cl`)**: NMOS high-clamp above `y_bus` (`D → y_vdd`, `S → y_bus`, `G = VCL_HI`, `B` stubbed `VSS` with `bulk_tie_to_source=False`); PMOS low-clamp below `y_bus` (`S → y_bus`, `D → y_vss`, `G = VCL_LO`, `B` stubbed `VDD` with `bulk_tie_to_source=False`).
- **Series R-L peaking**: place `R_SPK` and `L_SPK` horizontally (`add_passive_h`) along `y_bus` right before post-clamps and the right-hand `VOUT` pin.

### Motif D: Bias Ladders & Cascaded Multi-Stage Top Schematics
- Group resistor dividers (`R_TOP` / `R_MID` / `R_BOT`), diode-connected reference FETs (`G` wired to `D` via a short left-side U-turn), and shunt bypass caps on the **left** between `y_vdd` and `y_vss`.
- Generate stage symbols with `top_pins=[("VDD", "inputOutput")]` and `bot_pins=[("VSS", "inputOutput")]` so cascaded stages (`I_STG1` → `I_STG2` → `I_STG3`) wire straight up/down to the rails, with horizontal inter-stage wires (`VOUT → VINP`) and inline RC offset slicers (`R_SL` horizontal + `C_SL` vertical to `VSS` → `VINN`).
