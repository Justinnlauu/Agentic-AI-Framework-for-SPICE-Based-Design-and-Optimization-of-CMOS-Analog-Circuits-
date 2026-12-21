"""CMOS Current Mirror (2T & Cascode) schematic builder, deck generator, and PSF analyzer."""

from __future__ import annotations

import math
import re
from pathlib import Path
from typing import Any, Mapping

from analog_agent.bridge.pdk import format_eng, snap_params
from analog_agent.schemas import (
    MOS_REGION_NAMES,
    AnalysisDigest,
    DesignSpec,
    DeviceRoleSpec,
    FoMDefinition,
    ParameterSpec,
    PDKDeviceProfile,
    PDKProfile,
    ReferenceBaseline,
    SpecConstraint,
    SpecMargin,
    TransistorOP,
)


def default_current_mirror_spec(
    project_name: str,
    *,
    circuit_type: str = "current_mirror_2t",
    polarity: str = "nmos",
    vdd_v: float = 1.2,
    i_ref_a: float = 50e-6,
    target_ratio: float = 1.0,
    v_out_nom_v: float | None = None,
    grid_m: float = 5e-9,
    min_l_m: float = 60e-9,
) -> DesignSpec:
    """Create a sensible 65nm-class DesignSpec for a 2T or cascode current mirror."""
    if circuit_type not in ("current_mirror_2t", "current_mirror_cascode"):
        raise ValueError(f"Unsupported circuit_type: {circuit_type!r}")
    if polarity not in ("nmos", "pmos"):
        raise ValueError(f"Unsupported polarity: {polarity!r}")

    v_nom = v_out_nom_v if v_out_nom_v is not None else round(vdd_v * 0.5, 4)

    params: list[ParameterSpec] = [
        ParameterSpec(
            name="w_unit",
            min_val=200e-9,
            max_val=40e-6,
            grid=grid_m,
            kind="float",
            unit="m",
            cdf_targets=["M_REF:w", "M_OUT:w"],
        ),
        ParameterSpec(
            name="l_mir",
            min_val=min_l_m,
            max_val=4e-6,
            grid=grid_m,
            kind="float",
            unit="m",
            cdf_targets=["M_REF:l", "M_OUT:l"],
        ),
        ParameterSpec(
            name="nf_ref",
            min_val=1,
            max_val=32,
            grid=1,
            kind="int",
            unit="",
            cdf_targets=["M_REF:nf", "M_CAS_REF:nf"] if circuit_type == "current_mirror_cascode" else ["M_REF:nf"],
        ),
        ParameterSpec(
            name="nf_out",
            min_val=1,
            max_val=64,
            grid=1,
            kind="int",
            unit="",
            cdf_targets=["M_OUT:nf", "M_CAS_OUT:nf"] if circuit_type == "current_mirror_cascode" else ["M_OUT:nf"],
        ),
    ]

    initial: dict[str, float] = {
        "w_unit": 2.0e-6,
        "l_mir": 200e-9,
        "nf_ref": 2.0,
        "nf_out": float(max(1, round(2 * target_ratio))),
    }

    if circuit_type == "current_mirror_cascode":
        params.extend([
            ParameterSpec(
                name="w_cas",
                min_val=200e-9,
                max_val=40e-6,
                grid=grid_m,
                kind="float",
                unit="m",
                cdf_targets=["M_CAS_REF:w", "M_CAS_OUT:w"],
            ),
            ParameterSpec(
                name="l_cas",
                min_val=min_l_m,
                max_val=2e-6,
                grid=grid_m,
                kind="float",
                unit="m",
                cdf_targets=["M_CAS_REF:l", "M_CAS_OUT:l"],
            ),
            ParameterSpec(
                name="v_cas",
                min_val=0.25 * vdd_v,
                max_val=0.85 * vdd_v,
                grid=0.005,
                kind="float",
                unit="V",
                cdf_targets=[],
            ),
        ])
        initial["w_cas"] = 2.0e-6
        initial["l_cas"] = 120e-9
        initial["v_cas"] = round(0.65 * vdd_v if polarity == "nmos" else 0.35 * vdd_v, 3)

    r_out_target = 100e3 if circuit_type == "current_mirror_2t" else 2e6
    v_comp_target = 0.30 if circuit_type == "current_mirror_2t" else 0.45
    p_dc_nom_w = vdd_v * i_ref_a * (1.0 + target_ratio)
    p_dc_ceiling_w = round(p_dc_nom_w * 1.25, 9)

    nf_total = initial["nf_ref"] + initial["nf_out"]
    area_ref_um2 = nf_total * initial["w_unit"] * initial["l_mir"] * 1e12
    device_roles = [
        DeviceRoleSpec(inst="M_REF", expected_region="saturation", min_sat_margin_v=0.05, role_note="Diode-connected reference mirror device"),
        DeviceRoleSpec(inst="M_OUT", expected_region="saturation", min_sat_margin_v=0.05, role_note="Output current mirror device"),
    ]
    if circuit_type == "current_mirror_cascode":
        area_ref_um2 += nf_total * initial["w_cas"] * initial["l_cas"] * 1e12
        device_roles.extend([
            DeviceRoleSpec(inst="M_CAS_REF", expected_region="saturation", min_sat_margin_v=0.05, role_note="Reference-branch cascode device"),
            DeviceRoleSpec(inst="M_CAS_OUT", expected_region="saturation", min_sat_margin_v=0.05, role_note="Output-branch cascode device"),
        ])

    fom_ref_v = 0.25 if circuit_type == "current_mirror_2t" else 0.40
    fom_def = FoMDefinition(
        name="compliance_headroom_v",
        metric="v_out_min_v",
        sense="min",
        formula="v_out_min_v",
        unit="V",
    )
    ref_baseline = ReferenceBaseline(
        fom_ref=fom_ref_v,
        area_ref_um2=round(area_ref_um2, 6),
        params=dict(initial),
        metrics={
            "ratio_error_pct": 1.5,
            "r_out_dc_ohm": r_out_target,
            "v_out_min_v": fom_ref_v,
            "p_dc_w": round(p_dc_nom_w, 9),
            "min_sat_margin_v": 0.08,
        },
        notes="Hand-calculated 65nm-class textbook sizing baseline (nominal 27C, Vov~150mV, L=200nm).",
    )

    constraints = [
        SpecConstraint(metric="ratio_error_pct", op="<=", target=2.0, weight=2.0, hard=True, unit="%", category="ratio_error"),
        SpecConstraint(metric="r_out_dc_ohm", op=">=", target=r_out_target, weight=1.5, hard=True, unit="Ohm", category="output_resistance"),
        SpecConstraint(metric="v_out_min_v", op="<=", target=v_comp_target, weight=1.5, hard=True, unit="V", category="output_swing"),
        SpecConstraint(metric="p_dc_w", op="<=", target=p_dc_ceiling_w, weight=1.0, hard=True, unit="W", category="power_ceiling"),
        SpecConstraint(metric="min_sat_margin_v", op=">=", target=0.05, weight=3.0, hard=True, unit="V", category="min_sat_margin"),
    ]

    return DesignSpec(
        project_name=project_name,
        circuit_type=circuit_type,  # type: ignore[arg-type]
        tier="tier1",
        tunable_dim_d=len(params),
        nominal_only=True,
        polarity=polarity,  # type: ignore[arg-type]
        vdd_v=vdd_v,
        i_ref_a=i_ref_a,
        target_ratio=target_ratio,
        v_out_nom_v=v_nom,
        v_cas_bias_v=initial.get("v_cas"),
        temp_c=27.0,
        compliance_tol_pct=5.0,
        dut_netlist="netlist/dut/current_mirror.scs",
        tb_netlists=["netlist/tb/tb_current_mirror.scs"],
        run_netlist="netlist/runs/run_base.scs",
        device_roles=device_roles,
        parameters=params,
        constraints=constraints,
        objective_metric="v_out_min_v",
        objective_sense="min",
        fom_definition=fom_def,
        reference_baseline=ref_baseline,
        initial_params=initial,
    )


def _select_device(pdk_profile: PDKProfile, polarity: str) -> PDKDeviceProfile:
    dev = pdk_profile.nmos if polarity == "nmos" else pdk_profile.pmos
    if dev is None:
        raise ValueError(
            f"PDKProfile for {pdk_profile.pdk_name!r} has no {polarity.upper()} device discovered. "
            "Run `analog-agent discover-pdk` first."
        )
    return dev


def _instance_cdf_values(
    inst_name: str,
    spec: DesignSpec,
    params: Mapping[str, float],
    dev: PDKDeviceProfile,
) -> dict[str, str]:
    """Translate logical current-mirror sizing parameters into editable PDK CDF kwargs."""
    is_ref = inst_name in ("M_REF", "M_CAS_REF")
    is_cas = inst_name in ("M_CAS_REF", "M_CAS_OUT")

    nf = int(round(params.get("nf_ref" if is_ref else "nf_out", 1)))
    w_unit = float(params.get("w_cas" if is_cas else "w_unit", 2e-6))
    l_val = float(params.get("l_cas" if is_cas else "l_mir", 200e-9))

    # If the PDK's 'w' represents total width (not per-finger), scale by nf
    if dev.width_is_per_finger is False:
        w_cdf_val = w_unit * nf
    else:
        w_cdf_val = w_unit

    cdf_kwargs: dict[str, str] = {}
    w_key = dev.shorthand_map.get("w")
    wf_key = dev.shorthand_map.get("wf")
    l_key = dev.shorthand_map.get("l")
    nf_key = dev.shorthand_map.get("nf")

    # Prefer finger-width param if PDK exposes it alongside fingers; else use w
    if wf_key and dev.width_is_per_finger is False and w_key:
        cdf_kwargs[wf_key] = format_eng(w_unit)
    elif w_key:
        cdf_kwargs[w_key] = format_eng(w_cdf_val)

    if l_key:
        cdf_kwargs[l_key] = format_eng(l_val)
    if nf_key:
        cdf_kwargs[nf_key] = str(max(1, nf))

    return cdf_kwargs


def build_current_mirror_schematic(
    client: Any,
    lib: str,
    cell: str,
    spec: DesignSpec,
    pdk_profile: PDKProfile,
    params: Mapping[str, float],
    *,
    replace: bool = False,
) -> dict[str, Any]:
    """Create a topology-faithful 2T or cascode current mirror schematic in Virtuoso with PDK CDF callbacks."""
    import tempfile

    from analog_agent.bridge.topology_builder import TopologySchematicBuilder
    from virtuoso_bridge.virtuoso.ops import q

    dev = _select_device(pdk_profile, spec.polarity)
    snapped = snap_params(params, spec.parameters)
    is_nmos = spec.polarity == "nmos"
    rail = "VSS" if is_nmos else "VDD"
    run_pas_init = "fingerWidth" in dev.editable_cdf or "pasUpdateParamList" in dev.readonly_cdf

    if not replace:
        chk_exists = client.execute_skill(f'ddGetObj({q(lib)} {q(cell)} "schematic") != nil')
        if chk_exists.ok and str(chk_exists.output).strip().lower() == "t":
            raise RuntimeError(
                f"Schematic {lib}/{cell} already exists; pass replace=True with explicit authorization to overwrite."
            )

    tb = TopologySchematicBuilder(lib, cell)
    x_ref, x_out = 1.5, 3.5
    if is_nmos:
        tb.y_vss = 0.0
        y_rail = 0.0
        y_base = 1.25
        y_cas = 2.5
        y_top = 3.5 if spec.circuit_type == "current_mirror_cascode" else 2.25
    else:
        tb.y_vdd = 4.0 if spec.circuit_type == "current_mirror_cascode" else 3.0
        y_rail = tb.y_vdd
        y_base = y_rail - 1.25
        y_cas = y_rail - 2.5
        y_top = 0.5

    # Exact-span supply rail with zero overhang
    tb.add_pin(rail, "inputOutput", 0.5, y_rail, connect_to=(x_ref, y_rail))
    tb.add_wire([(x_ref, y_rail), (x_out, y_rail)], net=rail)

    applied: dict[str, dict[str, str]] = {}
    cdf_ref = _instance_cdf_values("M_REF", spec, snapped, dev)
    cdf_out = _instance_cdf_values("M_OUT", spec, snapped, dev)
    applied["M_REF"] = cdf_ref
    applied["M_OUT"] = cdf_out

    # Inward-facing mirror symmetry: M_REF gate faces right ("MY"), M_OUT gate faces left ("R0")
    m_ref = tb.add_mos(
        dev.lib,
        dev.cell,
        "M_REF",
        x_ref,
        y_base,
        polarity=spec.polarity,
        gate_side="R",
        drain="IREF" if spec.circuit_type == "current_mirror_2t" else "N_REF_MID",
        gate="IREF",
        source=rail,
        bulk=rail,
        params=cdf_ref,
        run_pas_init=run_pas_init,
        wire_source_to_y=y_rail,
        bulk_tie_to_source=True,
    )
    m_out = tb.add_mos(
        dev.lib,
        dev.cell,
        "M_OUT",
        x_out,
        y_base,
        polarity=spec.polarity,
        gate_side="L",
        drain="IOUT" if spec.circuit_type == "current_mirror_2t" else "N_OUT_MID",
        gate="IREF",
        source=rail,
        bulk=rail,
        params=cdf_out,
        run_pas_init=run_pas_init,
        wire_source_to_y=y_rail,
        bulk_tie_to_source=True,
    )

    # Real horizontal shared mirror gate wire
    tb.add_wire_terms(m_ref, "G", m_out, "G", mode="hv", net="IREF")

    if spec.circuit_type == "current_mirror_2t":
        # Clean diode strap on M_REF (D -> G) and top I/O pins
        tb.add_wire_terms(m_ref, "D", m_ref, "G", mode="hv", net="IREF")
        tb.add_pin("IREF", "input", 0.5, y_top, connect_to=(x_ref, y_top))
        tb.add_wire_term_to_pt(m_ref, "D", (x_ref, y_top), mode="vh", net="IREF")
        tb.add_pin("IOUT", "output", 4.5, y_top, connect_to=(x_out, y_top))
        tb.add_wire_term_to_pt(m_out, "D", (x_out, y_top), mode="vh", net="IOUT")
    else:
        cdf_cref = _instance_cdf_values("M_CAS_REF", spec, snapped, dev)
        cdf_cout = _instance_cdf_values("M_CAS_OUT", spec, snapped, dev)
        applied["M_CAS_REF"] = cdf_cref
        applied["M_CAS_OUT"] = cdf_cout

        m_cref = tb.add_mos(
            dev.lib,
            dev.cell,
            "M_CAS_REF",
            x_ref,
            y_cas,
            polarity=spec.polarity,
            gate_side="R",
            drain="IREF",
            gate="VB_CAS",
            source="N_REF_MID",
            bulk=rail,
            params=cdf_cref,
            run_pas_init=run_pas_init,
            bulk_tie_to_source=False,
        )
        m_cout = tb.add_mos(
            dev.lib,
            dev.cell,
            "M_CAS_OUT",
            x_out,
            y_cas,
            polarity=spec.polarity,
            gate_side="L",
            drain="IOUT",
            gate="VB_CAS",
            source="N_OUT_MID",
            bulk=rail,
            params=cdf_cout,
            run_pas_init=run_pas_init,
            bulk_tie_to_source=False,
        )
        tb.add_wire_terms(m_ref, "D", m_cref, "S", mode="vh", net="N_REF_MID")
        tb.add_wire_terms(m_out, "D", m_cout, "S", mode="vh", net="N_OUT_MID")
        tb.add_wire_terms(m_cref, "G", m_cout, "G", mode="hv", net="VB_CAS")
        tb.add_pin("VB_CAS", "input", 0.5, y_cas, stub_len=0.375)
        # Diode feedback from M_CAS_REF.D to mirror gate bus IREF via left corridor
        tb.add_pin("IREF", "input", 0.5, y_top, connect_to=(x_ref, y_top))
        tb.add_wire_term_to_pt(m_cref, "D", (x_ref, y_top), mode="vh", net="IREF")
        tb.add_wire([(x_ref, y_top), (x_ref + 0.75, y_top), (x_ref + 0.75, y_base)], net="IREF")
        tb.add_pin("IOUT", "output", 4.5, y_top, connect_to=(x_out, y_top))
        tb.add_wire_term_to_pt(m_cout, "D", (x_out, y_top), mode="vh", net="IOUT")

    skill_code = tb.emit_skill()
    with tempfile.NamedTemporaryFile("w", suffix=".il", delete=False, encoding="utf-8") as fh:
        fh.write(skill_code)
        tmp_il = Path(fh.name)
    try:
        il_res = client.load_il(str(tmp_il))
    finally:
        tmp_il.unlink(missing_ok=True)

    check_report = client.schematic.check_and_save(lib, cell)
    return {
        "lib": lib,
        "cell": cell,
        "circuit_type": spec.circuit_type,
        "applied_cdf": applied,
        "load_ok": bool(il_res.ok),
        "check_ok": bool(check_report.ok) and bool(il_res.ok),
        "check_status": str(check_report.status),
        "errors": check_report.check_error_count,
        "warnings": check_report.check_warning_count,
    }


def extract_model_includes_from_raw_netlist(raw_netlist_path: str | Path) -> tuple[list[str], str | None]:
    """Extract `include ...` lines and first MOS model name from a Virtuoso-exported input.scs."""
    text = Path(raw_netlist_path).read_text(encoding="utf-8", errors="replace")
    includes: list[str] = []
    model_name: str | None = None
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("include "):
            includes.append(stripped)
        elif model_name is None:
            m = re.match(r"^(?:M_REF|M_OUT|M\w*)\s+\([^)]+\)\s+([A-Za-z_][A-Za-z0-9_]*)\b", stripped)
            if m:
                model_name = m.group(1)
    return includes, model_name


def generate_current_mirror_decks(
    project_dir: str | Path,
    spec: DesignSpec,
    pdk_profile: PDKProfile,
    params: Mapping[str, float] | None = None,
    *,
    raw_netlist_path: str | Path | None = None,
) -> dict[str, Path]:
    """Generate cleanly separated dut/, tb/, and runs/run_base.scs Spectre decks."""
    base = Path(project_dir)
    dut_dir = base / "netlist" / "dut"
    tb_dir = base / "netlist" / "tb"
    runs_dir = base / "netlist" / "runs"
    for d in (dut_dir, tb_dir, runs_dir):
        d.mkdir(parents=True, exist_ok=True)

    dev = _select_device(pdk_profile, spec.polarity)
    snapped = snap_params(params or spec.initial_params, spec.parameters)

    includes = list(pdk_profile.model_includes)
    model_name = dev.model_name or ("nch" if spec.polarity == "nmos" else "pch")

    if raw_netlist_path is not None and Path(raw_netlist_path).is_file():
        raw_inc, raw_model = extract_model_includes_from_raw_netlist(raw_netlist_path)
        if raw_inc:
            includes = raw_inc
        if raw_model:
            model_name = raw_model

    rail = "vss" if spec.polarity == "nmos" else "vdd"

    # 1. Clean DUT subckt (zero supplies, analyses, or saves — passes check_spectre_netlist --mode dut)
    if spec.circuit_type == "current_mirror_2t":
        dut_lines = [
            "// Curated DUT subcircuit: 2-transistor CMOS current mirror",
            "// MOS terminal order: D G S B (drain gate source bulk/body)",
            f"subckt current_mirror (iref iout {rail})",
            "parameters w_unit=2u l_mir=200n nf_ref=2 nf_out=2",
            f"    M_REF (iref iref {rail} {rail}) {model_name} w=w_unit*nf_ref l=l_mir nf=nf_ref m=1",
            f"    M_OUT (iout iref {rail} {rail}) {model_name} w=w_unit*nf_out l=l_mir nf=nf_out m=1",
            "ends current_mirror",
            "",
        ]
        dut_inst_line = f"I_MIRROR (iref_node out_node {rail}) current_mirror w_unit=w_unit l_mir=l_mir nf_ref=nf_ref nf_out=nf_out"
        mos_save_targets = ["I_MIRROR.M_REF:oppoint", "I_MIRROR.M_OUT:oppoint"]
    else:
        dut_lines = [
            "// Curated DUT subcircuit: Cascode CMOS current mirror",
            "// MOS terminal order: D G S B (drain gate source bulk/body)",
            f"subckt current_mirror (iref iout vb_cas {rail})",
            "parameters w_unit=2u l_mir=200n nf_ref=2 nf_out=2 w_cas=2u l_cas=120n",
            f"    M_REF (n_ref_mid iref {rail} {rail}) {model_name} w=w_unit*nf_ref l=l_mir nf=nf_ref m=1",
            f"    M_OUT (n_out_mid iref {rail} {rail}) {model_name} w=w_unit*nf_out l=l_mir nf=nf_out m=1",
            f"    M_CAS_REF (iref vb_cas n_ref_mid {rail}) {model_name} w=w_cas*nf_ref l=l_cas nf=nf_ref m=1",
            f"    M_CAS_OUT (iout vb_cas n_out_mid {rail}) {model_name} w=w_cas*nf_out l=l_cas nf=nf_out m=1",
            "ends current_mirror",
            "",
        ]
        dut_inst_line = (
            f"I_MIRROR (iref_node out_node vb_cas {rail}) current_mirror "
            "w_unit=w_unit l_mir=l_mir nf_ref=nf_ref nf_out=nf_out w_cas=w_cas l_cas=l_cas"
        )
        mos_save_targets = [
            "I_MIRROR.M_REF:oppoint",
            "I_MIRROR.M_OUT:oppoint",
            "I_MIRROR.M_CAS_REF:oppoint",
            "I_MIRROR.M_CAS_OUT:oppoint",
        ]

    dut_path = dut_dir / "current_mirror.scs"
    dut_path.write_text("\n".join(dut_lines), encoding="utf-8")

    # 2. Testbench deck (supplies, stimulus, probes, analyses, save=selected)
    tb_lines = [
        "// Testbench for CMOS Current Mirror (DC OP + Output Sweep + AC Zout)",
        "V_VDD (vdd 0) vsource dc=vdd_val type=dc",
        "V_VSS (vss 0) vsource dc=0 type=dc",
    ]
    if spec.polarity == "nmos":
        # Current injected into NMOS iref_node from VDD; output biased by V_OUT
        tb_lines.append("I_REF (vdd iref_node) isource dc=i_ref_val type=dc")
        tb_lines.append("V_OUT (out_node 0) vsource dc=v_out_bias mag=1 type=dc")
    else:
        # Current pulled from PMOS iref_node to VSS; output biased by V_OUT
        tb_lines.append("I_REF (iref_node vss) isource dc=i_ref_val type=dc")
        tb_lines.append("V_OUT (out_node 0) vsource dc=v_out_bias mag=1 type=dc")

    if spec.circuit_type == "current_mirror_cascode":
        tb_lines.append("V_CAS (vb_cas 0) vsource dc=v_cas type=dc")

    tb_lines.extend([
        dut_inst_line,
        "",
        "simulatorOptions options reltol=1e-4 vabstol=1e-6 iabstol=1e-12 temp=temp_c tnom=27",
        "dcOp dc write=\"spectre.dc\" maxiters=150 maxsteps=10000 annotate=status",
        "dcOpInfo info what=oppoint where=rawfile",
        f"dcSweep dc param=v_out_bias start=0 stop={spec.vdd_v:.6g} step={spec.vdd_v / 100.0:.6g}",
        "ac_zout ac start=1k stop=10G dec=20 annotate=status",
        f"save iref_node out_node V_OUT:p I_REF:p {' '.join(mos_save_targets)}",
        "saveOptions options save=selected",
        "",
    ])
    tb_path = tb_dir / "tb_current_mirror.scs"
    tb_path.write_text("\n".join(tb_lines), encoding="utf-8")

    # 3. Top-level run deck (parameters declared ONCE in place — avoids Spectre eager-bind gotcha)
    param_tokens = [
        f"vdd_val={spec.vdd_v:.6g}",
        f"i_ref_val={format_eng(spec.i_ref_a)}",
        f"v_out_bias={spec.v_out_nom_v:.6g}",
        f"temp_c={spec.temp_c:.6g}",
    ]
    for p in spec.parameters:
        val = snapped.get(p.name, spec.initial_params.get(p.name, p.min_val))
        formatted = str(int(round(val))) if p.kind == "int" else format_eng(val)
        param_tokens.append(f"{p.name}={formatted}")

    run_lines = [
        "simulator lang=spectre",
        "global 0",
        "",
        f"parameters {' '.join(param_tokens)}",
        "",
    ]
    if includes:
        run_lines.extend(includes)
        run_lines.append("")
    else:
        run_lines.extend([
            f"// Fallback placeholder model (replace via discover-pdk / export-and-split for live {pdk_profile.pdk_name})",
            f"model {model_name} bsim4 type={'n' if spec.polarity == 'nmos' else 'p'}",
            "",
        ])

    run_lines.extend([
        'include "../dut/current_mirror.scs"',
        'include "../tb/tb_current_mirror.scs"',
        "",
    ])
    run_path = runs_dir / "run_base.scs"
    run_path.write_text("\n".join(run_lines), encoding="utf-8")

    return {"dut": dut_path, "tb": tb_path, "run": run_path}


def _find_first_file(raw_dir: Path, candidates: tuple[str, ...]) -> Path | None:
    """Locate the first existing PSF ASCII file matching any candidate name under raw_dir."""
    from virtuoso_bridge.spectre.parsers import _spectre_psf_scan_root

    scan_root = _spectre_psf_scan_root(raw_dir)
    for name in candidates:
        p = scan_root / name
        if p.is_file():
            return p
    return None


def _extract_transistor_op(op_data: Mapping[str, Any], inst_name: str) -> TransistorOP:
    """Extract a single transistor operating point, supporting subcircuit-wrapped PDK macro-models."""
    from analog_agent.analysis.metrics import extract_all_transistor_ops
    from analog_agent.schemas import DeviceRoleSpec

    ops, _, _ = extract_all_transistor_ops(
        op_data,
        [DeviceRoleSpec(inst=inst_name, expected_region="saturation", min_sat_margin_v=0.05)],
    )
    for t in ops:
        if t.inst == inst_name:
            return t
    return TransistorOP(inst=inst_name)


def _evaluate_constraints(
    metrics: Mapping[str, float | None],
    spec: DesignSpec,
) -> tuple[list[SpecMargin], bool, float, float]:
    """Compute signed SpecMargins, hard pass/fail, total violation, and scalar score."""
    margins: list[SpecMargin] = []
    all_hard_passed = True
    total_violation = 0.0

    for c in spec.constraints:
        actual = metrics.get(c.metric)
        if actual is None or not math.isfinite(actual):
            margins.append(
                SpecMargin(
                    metric=c.metric,
                    op=c.op,
                    actual=None,
                    target=c.target,
                    margin=None,
                    normalized_violation=10.0 * c.weight,
                    passed=False,
                    hard=c.hard,
                    unit=c.unit,
                )
            )
            if c.hard:
                all_hard_passed = False
            total_violation += 10.0 * c.weight
            continue

        denom = max(abs(c.target), 1e-12)
        fp_eps = 1e-12 * max(1.0, abs(c.target))
        if c.op == ">=":
            margin = actual - c.target
            passed = actual >= c.target - c.tolerance - fp_eps
            norm_viol = 0.0 if passed else max(0.0, (c.target - actual) / denom)
        elif c.op == "<=":
            margin = c.target - actual
            passed = actual <= c.target + c.tolerance + fp_eps
            norm_viol = 0.0 if passed else max(0.0, (actual - c.target) / denom)
        else:
            margin = c.tolerance - abs(actual - c.target)
            passed = abs(actual - c.target) <= c.tolerance + fp_eps
            norm_viol = 0.0 if passed else max(0.0, (abs(actual - c.target) - c.tolerance) / denom)

        if c.hard and not passed:
            all_hard_passed = False
        total_violation += c.weight * (norm_viol ** 2)

        margins.append(
            SpecMargin(
                metric=c.metric,
                op=c.op,
                actual=actual,
                target=c.target,
                margin=margin,
                normalized_violation=norm_viol,
                passed=passed,
                hard=c.hard,
                unit=c.unit,
            )
        )

    # Scalar score for minimization: hard violation penalty dominates, then objective tie-breaker
    obj_val = metrics.get(spec.objective_metric)
    if obj_val is None or not math.isfinite(obj_val):
        obj_term = 1.0
    else:
        obj_term = obj_val if spec.objective_sense == "min" else -obj_val
    scalar_score = 1e3 * total_violation + obj_term
    return margins, all_hard_passed, total_violation, scalar_score


def analyze_current_mirror(
    raw_dir: str | Path,
    spec: DesignSpec,
    *,
    sim_ok: bool = True,
    params: Mapping[str, float] | None = None,
    project_dir: str | Path | None = None,
) -> AnalysisDigest:
    """Deterministically extract DC OP, sweep compliance/r_out, and AC Z_out from PSF ASCII."""
    from analog_agent.analysis.metrics import (
        build_structured_diagnostics,
        compute_svs,
        compute_total_gate_area_um2,
    )
    from virtuoso_bridge.spectre.psf import frequency_hz, read_psf_ascii, scalar, vector

    diagnostics: list[str] = []
    if not sim_ok:
        return AnalysisDigest(
            circuit_type=spec.circuit_type,
            sim_ok=False,
            all_hard_passed=False,
            svs=1e6,
            total_violation=1e6,
            scalar_score=1e6,
            diagnostics=["Simulation failed (result.ok is False); metrics not extracted."],
            structured_diagnostics=build_structured_diagnostics([], [], sim_ok=False),
        )

    raw_path = Path(raw_dir)
    dc_op_file = _find_first_file(raw_path, ("dcOp.dc", "dc.dc", "spectre.dc"))
    op_info_file = _find_first_file(raw_path, ("dcOpInfo.info", "oppoint.info"))
    dc_sweep_file = _find_first_file(raw_path, ("dcSweep.dc", "sweep.dc"))
    ac_file = _find_first_file(raw_path, ("ac_zout.ac", "ac.ac", "ac.ac.ac"))

    # 1. DC Operating Point (node/branch + MOS OP structs)
    dc_data: dict[str, Any] = read_psf_ascii(dc_op_file) if dc_op_file else {}
    op_data: dict[str, Any] = dict(dc_data)
    if op_info_file:
        op_data.update(read_psf_ascii(op_info_file))

    from analog_agent.analysis.metrics import extract_all_transistor_ops
    from analog_agent.schemas import DeviceRoleSpec

    inst_names = ["M_REF", "M_OUT"]
    if spec.circuit_type == "current_mirror_cascode":
        inst_names.extend(["M_CAS_REF", "M_CAS_OUT"])

    role_specs = [
        DeviceRoleSpec(inst=name, expected_region="saturation", min_sat_margin_v=0.05)
        for name in inst_names
    ]
    extracted_ops, min_sat_margin_v, op_diags = extract_all_transistor_ops(op_data, role_specs)
    op_by_inst = {t.inst: t for t in extracted_ops}
    transistors = [op_by_inst.get(name, TransistorOP(inst=name)) for name in inst_names]
    diagnostics.extend(op_diags)

    # Branch currents from dcOp (V_OUT:p is current leaving + terminal of V_OUT into out_node)
    i_out_nom_a: float | None = None
    i_ref_actual_a: float | None = None
    for key in ("V_OUT:p", "V_OUT.p"):
        if key in dc_data:
            i_out_nom_a = abs(scalar(dc_data, key))
            break
    if i_out_nom_a is None:
        m_out_op = next((t for t in transistors if t.inst == "M_OUT"), None)
        if m_out_op and m_out_op.id_a is not None:
            i_out_nom_a = abs(m_out_op.id_a)

    for key in ("I_REF:p", "I_REF.p"):
        if key in dc_data:
            i_ref_actual_a = abs(scalar(dc_data, key))
            break
    if i_ref_actual_a is None:
        i_ref_actual_a = spec.i_ref_a

    # 2. DC Output Voltage Sweep -> compliance V_out_min & large-signal r_out_dc
    r_out_dc_ohm: float | None = None
    v_out_min_v: float | None = None
    if dc_sweep_file is not None:
        sw_data = read_psf_ascii(dc_sweep_file)
        sweep_key = next(
            (k for k in ("v_out_bias", "dc", "sweep", "V_OUT") if k in sw_data and isinstance(sw_data[k], list)),
            None,
        )
        i_key = next(
            (k for k in ("V_OUT:p", "V_OUT.p") if k in sw_data and isinstance(sw_data[k], list)),
            None,
        )
        if sweep_key and i_key:
            v_vec = [float(x.real) for x in vector(sw_data, sweep_key)]
            i_vec = [abs(float(x.real)) for x in vector(sw_data, i_key)]
            if len(v_vec) >= 3 and len(v_vec) == len(i_vec):
                # Find index closest to nominal V_out
                nom_idx = min(range(len(v_vec)), key=lambda idx: abs(v_vec[idx] - spec.v_out_nom_v))
                if i_out_nom_a is None:
                    i_out_nom_a = i_vec[nom_idx]

                # Central difference around nom_idx for large-signal output resistance
                lo = max(0, nom_idx - 1)
                hi = min(len(v_vec) - 1, nom_idx + 1)
                dv = v_vec[hi] - v_vec[lo]
                di = i_vec[hi] - i_vec[lo]
                if abs(di) > 1e-18 and abs(dv) > 0:
                    r_out_dc_ohm = abs(dv / di)
                elif abs(dv) > 0:
                    r_out_dc_ohm = 1e12

                # Compliance voltage: smallest headroom from rail where |I - I_nom| / I_nom <= tol
                # Use linear interpolation between adjacent sweep points to avoid staircase quantization plateaus.
                ref_i = i_vec[nom_idx]
                if ref_i > 1e-18:
                    tol_frac = spec.compliance_tol_pct / 100.0
                    if spec.polarity == "nmos":
                        # Sweep increasing from 0 -> VDD; find lowest V_out meeting tolerance
                        for idx, (v_pt, i_pt) in enumerate(zip(v_vec, i_vec)):
                            err = abs(i_pt - ref_i) / ref_i
                            if err <= tol_frac:
                                if idx > 0:
                                    v_prev = v_vec[idx - 1]
                                    err_prev = abs(i_vec[idx - 1] - ref_i) / ref_i
                                    if err_prev > tol_frac and err_prev > err:
                                        frac = (err_prev - tol_frac) / (err_prev - err)
                                        v_out_min_v = v_prev + frac * (v_pt - v_prev)
                                    else:
                                        v_out_min_v = v_pt
                                else:
                                    v_out_min_v = v_pt
                                break
                    else:
                        # PMOS: compliance headroom is (VDD - V_out_max)
                        rev_v = list(reversed(v_vec))
                        rev_i = list(reversed(i_vec))
                        for idx, (v_pt, i_pt) in enumerate(zip(rev_v, rev_i)):
                            err = abs(i_pt - ref_i) / ref_i
                            if err <= tol_frac:
                                v_cross = v_pt
                                if idx > 0:
                                    v_prev = rev_v[idx - 1]
                                    err_prev = abs(rev_i[idx - 1] - ref_i) / ref_i
                                    if err_prev > tol_frac and err_prev > err:
                                        frac = (err_prev - tol_frac) / (err_prev - err)
                                        v_cross = v_prev + frac * (v_pt - v_prev)
                                v_out_min_v = max(0.0, spec.vdd_v - v_cross)
                                break

    # 3. AC Output Impedance -> r_out_ac & -3 dB output pole bandwidth
    r_out_ac_ohm: float | None = None
    zout_bw_hz: float | None = None
    c_out_f: float | None = None
    if ac_file is not None:
        ac_data = read_psf_ascii(ac_file)
        if "freq" in ac_data and ("V_OUT:p" in ac_data or "V_OUT.p" in ac_data):
            freqs = frequency_hz(ac_data)
            i_ac_key = "V_OUT:p" if "V_OUT:p" in ac_data else "V_OUT.p"
            i_ac = vector(ac_data, i_ac_key)
            # V_OUT has mag=1V, so |Z_out(f)| = 1 / |I_ac(f)|
            z_mag = [1.0 / max(abs(c), 1e-24) for c in i_ac]
            if z_mag:
                r_out_ac_ohm = z_mag[0]
                target_z = r_out_ac_ohm / math.sqrt(2.0)
                for idx in range(1, len(z_mag)):
                    if z_mag[idx] <= target_z:
                        # Log-linear interpolation between idx-1 and idx
                        z0, z1 = z_mag[idx - 1], z_mag[idx]
                        f0, f1 = freqs[idx - 1], freqs[idx]
                        if z0 > z1 and f0 > 0 and f1 > 0:
                            frac = (z0 - target_z) / (z0 - z1)
                            zout_bw_hz = f0 * ((f1 / f0) ** frac)
                        else:
                            zout_bw_hz = freqs[idx]
                        break
                if r_out_ac_ohm > 0 and zout_bw_hz is not None and zout_bw_hz > 0:
                    c_out_f = 1.0 / (2.0 * math.pi * r_out_ac_ohm * zout_bw_hz)

    mirror_ratio: float | None = None
    ratio_error_pct: float | None = None
    if i_out_nom_a is not None and i_ref_actual_a is not None and i_ref_actual_a > 1e-18:
        mirror_ratio = i_out_nom_a / i_ref_actual_a
        ratio_error_pct = abs(mirror_ratio - spec.target_ratio) / max(spec.target_ratio, 1e-12) * 100.0

    p_dc_w: float | None = None
    if i_out_nom_a is not None and i_ref_actual_a is not None:
        p_dc_w = spec.vdd_v * (i_ref_actual_a + i_out_nom_a)

    # Fallback r_out_dc to r_out_ac if sweep was omitted (e.g. dcOp+ac smoke test)
    if r_out_dc_ohm is None and r_out_ac_ohm is not None:
        r_out_dc_ohm = r_out_ac_ohm

    total_gate_area_um2 = compute_total_gate_area_um2(
        transistors, spec, params=params, project_dir=project_dir
    )
    min_vds_margin_mv = (min_sat_margin_v * 1e3) if min_sat_margin_v is not None else None

    metrics: dict[str, float | None] = {
        "i_ref_a": i_ref_actual_a,
        "i_out_nom_a": i_out_nom_a,
        "mirror_ratio": mirror_ratio,
        "ratio_error_pct": ratio_error_pct,
        "r_out_dc_ohm": r_out_dc_ohm,
        "r_out_ac_ohm": r_out_ac_ohm,
        "v_out_min_v": v_out_min_v,
        "zout_bw_hz": zout_bw_hz,
        "c_out_f": c_out_f,
        "p_dc_w": p_dc_w,
        "min_sat_margin_v": min_sat_margin_v,
        "min_vds_margin_mv": min_vds_margin_mv,
        "total_gate_area_um2": total_gate_area_um2,
    }

    margins, all_hard_passed, total_violation, scalar_score = _evaluate_constraints(metrics, spec)
    svs = compute_svs(margins)
    structured_diagnostics = build_structured_diagnostics(
        transistors, margins, spec.device_roles, sim_ok=True
    )

    # Topology escalation diagnostic for 2T mirrors hitting high-r_out + low-V_out_min wall
    if spec.circuit_type == "current_mirror_2t" and not all_hard_passed:
        ro_fail = any(m.metric == "r_out_dc_ohm" and not m.passed for m in margins)
        vcomp_fail = any(m.metric == "v_out_min_v" and not m.passed for m in margins)
        if ro_fail and vcomp_fail:
            diagnostics.append(
                "Both r_out_dc_ohm and v_out_min_v failed simultaneously on 2T mirror: "
                "increasing L raises r_out but increases Vdsat (headroom). Consider widening W_unit "
                "or escalating to `current_mirror_cascode`."
            )

    return AnalysisDigest(
        circuit_type=spec.circuit_type,
        sim_ok=True,
        transistors=transistors,
        metrics=metrics,
        margins=margins,
        all_hard_passed=all_hard_passed,
        svs=svs,
        total_violation=total_violation,
        total_gate_area_um2=total_gate_area_um2,
        min_vds_margin_mv=min_vds_margin_mv,
        scalar_score=scalar_score,
        diagnostics=diagnostics,
        structured_diagnostics=structured_diagnostics,
    )
