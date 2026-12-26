"""Generate the complete 10+1 Progressive Analog Test Suite under `benchmarks/progressive_suite/`.

Folder arrangement mirrors both the repository `reports/` tree and the Cadence host
`~/proj/analog_agent_suite/` + Virtuoso `analog_suite_10` Library Manager categories:

- 01_elementary_stages/
    - 01_diode_load
    - 02_common_source
    - 03_source_follower
    - 04_common_gate
- 02_biasing_circuits/
    - 05_current_mirror
    - 06_cascode_mirror
    - 07_beta_multiplier
- 03_amplifier_topologies/
    - 08_diff_pair
    - 09_telescopic_cascode
    - 10_folded_cascode
- 04_final_benchmark/
    - 11_subthreshold_2t_ref
"""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
SUITE_ROOT = REPO_ROOT / "benchmarks" / "progressive_suite"


def _write_deck(base: Path, *, dut_name: str, dut_scs: str, tb_scs: str, run_scs: str, spec: dict[str, Any]) -> None:
    (base / "netlist" / "dut").mkdir(parents=True, exist_ok=True)
    (base / "netlist" / "tb").mkdir(parents=True, exist_ok=True)
    (base / "netlist" / "runs").mkdir(parents=True, exist_ok=True)
    (base / "netlist" / "dut" / f"{dut_name}.scs").write_text(dut_scs.strip() + "\n", encoding="utf-8")
    (base / "netlist" / "tb" / f"tb_{dut_name}.scs").write_text(tb_scs.strip() + "\n", encoding="utf-8")
    (base / "netlist" / "runs" / "run_base.scs").write_text(run_scs.strip() + "\n", encoding="utf-8")
    (base / "spec.yaml").write_text(yaml.safe_dump(spec, sort_keys=False), encoding="utf-8")


def _copy_existing(src_dir: Path, dst_dir: Path, *, project_name: str, overrides: dict[str, Any] | None = None) -> None:
    if dst_dir.exists():
        shutil.rmtree(dst_dir)
    shutil.copytree(src_dir, dst_dir)
    spec_p = dst_dir / "spec.yaml"
    spec = yaml.safe_load(spec_p.read_text(encoding="utf-8"))
    spec["project_name"] = project_name
    if overrides:
        spec.update(overrides)
    spec_p.write_text(yaml.safe_dump(spec, sort_keys=False), encoding="utf-8")


def build_all_progressive_decks() -> list[Path]:
    SUITE_ROOT.mkdir(parents=True, exist_ok=True)
    built: list[Path] = []

    # -----------------------------------------------------------------------
    # 01 · ELEMENTARY STAGES (4 Circuits)
    # -----------------------------------------------------------------------

    # 01_diode_load — Diode-Loaded Common-Source Amplifier
    d01 = SUITE_ROOT / "01_elementary_stages" / "01_diode_load"
    _write_deck(
        d01,
        dut_name="diode_load",
        dut_scs="""
// Progressive Suite 01: Diode-Loaded Common-Source Amplifier
subckt diode_load (vin vout vdd vss)
parameters w_in=16u l_in=150n w_ld=2u l_ld=400n
    MN_IN (vout vin vss vss) nch w=w_in l=l_in nf=4 m=1
    MP_DIODE (vout vout vdd vdd) pch w=w_ld l=l_ld nf=2 m=1
ends diode_load
""",
        tb_scs="""
// Testbench: Diode-Loaded CS Amplifier (DC OP + AC Bode)
V_VDD (vdd 0) vsource dc=vdd_val type=dc
V_VSS (vss 0) vsource dc=0 type=dc
V_IN (vin 0) vsource dc=v_in_cm mag=1 type=dc
C_LOAD (vout 0) capacitor c=c_load
I_DUT (vin vout vdd vss) diode_load w_in=w_in l_in=l_in w_ld=w_ld l_ld=l_ld

simulatorOptions options reltol=1e-4 vabstol=1e-6 iabstol=1e-12 temp=temp_c tnom=27
dcOp dc write="spectre.dc" maxiters=150 maxsteps=10000 annotate=status
dcOpInfo info what=oppoint where=rawfile
ac ac start=1k stop=50G dec=20 annotate=status
save vin vout V_VDD:p I_DUT.MN_IN:oppoint I_DUT.MP_DIODE:oppoint
saveOptions options save=selected
""",
        run_scs="""
simulator lang=spectre
global 0

parameters vdd_val=1.2 v_in_cm=0.45 c_load=250f temp_c=27 w_in=12u l_in=120n w_ld=1u l_ld=800n

model nch bsim4 type=n
model pch bsim4 type=p

include "../dut/diode_load.scs"
include "../tb/tb_diode_load.scs"
""",
        spec={
            "project_name": "suite_01_diode_load",
            "circuit_type": "diode_load_cs",
            "tier": "tier1",
            "tunable_dim_d": 5,
            "nominal_only": True,
            "polarity": "nmos",
            "vdd_v": 1.2,
            "i_ref_a": 1.0e-4,
            "target_ratio": 1.0,
            "v_out_nom_v": 0.6,
            "temp_c": 27.0,
            "dut_netlist": "netlist/dut/diode_load.scs",
            "tb_netlists": ["netlist/tb/tb_diode_load.scs"],
            "run_netlist": "netlist/runs/run_base.scs",
            "testbench_vars": {"vdd_val": 1.2, "c_load": 2.5e-13, "temp_c": 27.0},
            "device_roles": [
                {"inst": "MN_IN", "expected_region": "saturation", "min_sat_margin_v": 0.05, "role_note": "NMOS CS input driver"},
                {"inst": "MP_DIODE", "expected_region": "saturation", "min_sat_margin_v": 0.05, "role_note": "PMOS diode-connected active load"},
            ],
            "metric_extractors": [
                {"name": "gain_db", "kind": "ac_gain_db", "signal": "vout"},
                {"name": "bw_3db_hz", "kind": "ac_bw_3db_hz", "signal": "vout"},
                {"name": "ugbw_hz", "kind": "ac_ugbw_hz", "signal": "vout"},
                {"name": "p_dc_w", "kind": "dc_power_w", "signal": "V_VDD:p"},
                {"name": "fom_gbw_per_mw", "kind": "expr", "options": {"formula": "(ugbw_hz / 1e6) / max(p_dc_w * 1e3, 1e-6)"}},
            ],
            "parameters": [
                {"name": "w_in", "min_val": 4.0e-7, "max_val": 6.0e-5, "grid": 5.0e-9, "kind": "float", "unit": "m", "cdf_targets": ["MN_IN:w"]},
                {"name": "l_in", "min_val": 6.5e-8, "max_val": 1.0e-6, "grid": 5.0e-9, "kind": "float", "unit": "m", "cdf_targets": ["MN_IN:l"]},
                {"name": "w_ld", "min_val": 2.5e-7, "max_val": 2.0e-5, "grid": 5.0e-9, "kind": "float", "unit": "m", "cdf_targets": ["MP_DIODE:w"]},
                {"name": "l_ld", "min_val": 1.0e-7, "max_val": 4.0e-6, "grid": 5.0e-9, "kind": "float", "unit": "m", "cdf_targets": ["MP_DIODE:l"]},
                {"name": "v_in_cm", "min_val": 0.35, "max_val": 0.75, "grid": 0.005, "kind": "float", "unit": "V", "cdf_targets": []},
            ],
            "constraints": [
                {"metric": "gain_db", "op": ">=", "target": 10.0, "weight": 2.0, "hard": True, "unit": "dB", "category": "dc_gain"},
                {"metric": "bw_3db_hz", "op": ">=", "target": 8.0e7, "weight": 1.5, "hard": True, "unit": "Hz", "category": "ugbw"},
                {"metric": "p_dc_w", "op": "<=", "target": 3.5e-4, "weight": 1.5, "hard": True, "unit": "W", "category": "power_ceiling"},
                {"metric": "min_sat_margin_v", "op": ">=", "target": 0.05, "weight": 3.0, "hard": True, "unit": "V", "category": "min_sat_margin"},
            ],
            "objective_metric": "fom_gbw_per_mw",
            "objective_sense": "max",
            "initial_params": {"w_in": 1.2e-5, "l_in": 1.2e-7, "w_ld": 1.0e-6, "l_ld": 8.0e-7, "v_in_cm": 0.45},
        },
    )
    built.append(d01)

    # 02_common_source — Active-Load Common-Source Amplifier
    d02 = SUITE_ROOT / "01_elementary_stages" / "02_common_source"
    _copy_existing(REPO_ROOT / "benchmarks" / "tier1" / "common_source", d02, project_name="suite_02_common_source")
    built.append(d02)

    # 03_source_follower — NMOS Source Follower (Common-Drain Wideband Buffer)
    d03 = SUITE_ROOT / "01_elementary_stages" / "03_source_follower"
    _write_deck(
        d03,
        dut_name="source_follower",
        dut_scs="""
// Progressive Suite 03: NMOS Source Follower (Common-Drain Buffer)
subckt source_follower (vin vout vbn vdd vss)
parameters w_sf=20u l_sf=120n w_bias=14u l_bias=250n
    MN_SF (vdd vin vout vss) nch w=w_sf l=l_sf nf=6 m=1
    MN_BIAS (vout vbn vss vss) nch w=w_bias l=l_bias nf=4 m=1
ends source_follower
""",
        tb_scs="""
// Testbench: Source Follower Buffer (DC OP + AC Gain/BW + Output Impedance)
V_VDD (vdd 0) vsource dc=vdd_val type=dc
V_VSS (vss 0) vsource dc=0 type=dc
V_IN (vin 0) vsource dc=v_in_cm mag=1 type=dc
V_BN (vbn 0) vsource dc=v_bn type=dc
C_LOAD (vout 0) capacitor c=c_load
I_DUT (vin vout vbn vdd vss) source_follower w_sf=w_sf l_sf=l_sf w_bias=w_bias l_bias=l_bias

simulatorOptions options reltol=1e-4 vabstol=1e-6 iabstol=1e-12 temp=temp_c tnom=27
dcOp dc write="spectre.dc" maxiters=150 maxsteps=10000 annotate=status
dcOpInfo info what=oppoint where=rawfile
ac ac start=1k stop=50G dec=20 annotate=status
save vin vout V_VDD:p I_DUT.MN_SF:oppoint I_DUT.MN_BIAS:oppoint
saveOptions options save=selected
""",
        run_scs="""
simulator lang=spectre
global 0

parameters vdd_val=1.2 v_in_cm=0.95 c_load=300f temp_c=27 w_sf=20u l_sf=120n w_bias=14u l_bias=250n v_bn=0.45

model nch bsim4 type=n
model pch bsim4 type=p

include "../dut/source_follower.scs"
include "../tb/tb_source_follower.scs"
""",
        spec={
            "project_name": "suite_03_source_follower",
            "circuit_type": "source_follower",
            "tier": "tier1",
            "tunable_dim_d": 5,
            "nominal_only": True,
            "polarity": "nmos",
            "vdd_v": 1.2,
            "i_ref_a": 1.5e-4,
            "target_ratio": 1.0,
            "v_out_nom_v": 0.45,
            "temp_c": 27.0,
            "dut_netlist": "netlist/dut/source_follower.scs",
            "tb_netlists": ["netlist/tb/tb_source_follower.scs"],
            "run_netlist": "netlist/runs/run_base.scs",
            "testbench_vars": {"vdd_val": 1.2, "v_in_cm": 0.95, "c_load": 3.0e-13, "temp_c": 27.0},
            "device_roles": [
                {"inst": "MN_SF", "expected_region": "saturation", "min_sat_margin_v": 0.05, "role_note": "NMOS source-follower buffer"},
                {"inst": "MN_BIAS", "expected_region": "saturation", "min_sat_margin_v": 0.05, "role_note": "NMOS tail bias current sink"},
            ],
            "metric_extractors": [
                {"name": "gain_db", "kind": "ac_gain_db", "signal": "vout"},
                {"name": "bw_3db_hz", "kind": "ac_bw_3db_hz", "signal": "vout"},
                {"name": "p_dc_w", "kind": "dc_power_w", "signal": "V_VDD:p"},
                {"name": "fom_bw_per_mw", "kind": "expr", "options": {"formula": "(bw_3db_hz / 1e6) / max(p_dc_w * 1e3, 1e-6)"}},
            ],
            "parameters": [
                {"name": "w_sf", "min_val": 2.0e-6, "max_val": 8.0e-5, "grid": 5.0e-9, "kind": "float", "unit": "m", "cdf_targets": ["MN_SF:w"]},
                {"name": "l_sf", "min_val": 6.5e-8, "max_val": 5.0e-7, "grid": 5.0e-9, "kind": "float", "unit": "m", "cdf_targets": ["MN_SF:l"]},
                {"name": "w_bias", "min_val": 1.0e-6, "max_val": 5.0e-5, "grid": 5.0e-9, "kind": "float", "unit": "m", "cdf_targets": ["MN_BIAS:w"]},
                {"name": "l_bias", "min_val": 1.0e-7, "max_val": 1.0e-6, "grid": 5.0e-9, "kind": "float", "unit": "m", "cdf_targets": ["MN_BIAS:l"]},
                {"name": "v_bn", "min_val": 0.30, "max_val": 0.65, "grid": 0.005, "kind": "float", "unit": "V", "cdf_targets": []},
            ],
            "constraints": [
                {"metric": "gain_db", "op": ">=", "target": -2.5, "weight": 2.0, "hard": True, "unit": "dB", "category": "dc_gain"},
                {"metric": "bw_3db_hz", "op": ">=", "target": 5.0e8, "weight": 2.0, "hard": True, "unit": "Hz", "category": "ugbw"},
                {"metric": "p_dc_w", "op": "<=", "target": 4.0e-4, "weight": 1.5, "hard": True, "unit": "W", "category": "power_ceiling"},
                {"metric": "min_sat_margin_v", "op": ">=", "target": 0.05, "weight": 3.0, "hard": True, "unit": "V", "category": "min_sat_margin"},
            ],
            "objective_metric": "fom_bw_per_mw",
            "objective_sense": "max",
            "initial_params": {"w_sf": 2.0e-5, "l_sf": 1.2e-7, "w_bias": 1.4e-5, "l_bias": 2.5e-7, "v_bn": 0.45},
        },
    )
    built.append(d03)

    # 04_common_gate — Common-Gate Wideband Amplifier
    d04 = SUITE_ROOT / "01_elementary_stages" / "04_common_gate"
    _write_deck(
        d04,
        dut_name="common_gate",
        dut_scs="""
// Progressive Suite 04: Common-Gate Amplifier with Active PMOS Load
subckt common_gate (vin vout vbg vbp vdd vss)
parameters w_cg=14u l_cg=150n w_ld=16u l_ld=250n
    MN_CG (vout vbg vin vss) nch w=w_cg l=l_cg nf=4 m=1
    MP_LOAD (vout vbp vdd vdd) pch w=w_ld l=l_ld nf=4 m=1
ends common_gate
""",
        tb_scs="""
// Testbench: Common-Gate Amplifier (Source-driven AC voltage gain + BW)
V_VDD (vdd 0) vsource dc=vdd_val type=dc
V_VSS (vss 0) vsource dc=0 type=dc
V_IN (vin_src 0) vsource dc=v_in_dc mag=1 type=dc
R_SRC (vin_src vin) resistor r=100
V_BG (vbg 0) vsource dc=v_bg type=dc
V_BP (vbp 0) vsource dc=v_bp type=dc
C_LOAD (vout 0) capacitor c=c_load
I_DUT (vin vout vbg vbp vdd vss) common_gate w_cg=w_cg l_cg=l_cg w_ld=w_ld l_ld=l_ld

simulatorOptions options reltol=1e-4 vabstol=1e-6 iabstol=1e-12 temp=temp_c tnom=27
dcOp dc write="spectre.dc" maxiters=150 maxsteps=10000 annotate=status
dcOpInfo info what=oppoint where=rawfile
ac ac start=1k stop=50G dec=20 annotate=status
save vin vout V_VDD:p I_DUT.MN_CG:oppoint I_DUT.MP_LOAD:oppoint
saveOptions options save=selected
""",
        run_scs="""
simulator lang=spectre
global 0

parameters vdd_val=1.2 v_in_dc=0.18 c_load=300f temp_c=27 w_cg=14u l_cg=150n w_ld=16u l_ld=250n v_bg=0.68 v_bp=0.68

model nch bsim4 type=n
model pch bsim4 type=p

include "../dut/common_gate.scs"
include "../tb/tb_common_gate.scs"
""",
        spec={
            "project_name": "suite_04_common_gate",
            "circuit_type": "common_gate",
            "tier": "tier1",
            "tunable_dim_d": 6,
            "nominal_only": True,
            "polarity": "nmos",
            "vdd_v": 1.2,
            "i_ref_a": 1.2e-4,
            "target_ratio": 1.0,
            "v_out_nom_v": 0.65,
            "temp_c": 27.0,
            "dut_netlist": "netlist/dut/common_gate.scs",
            "tb_netlists": ["netlist/tb/tb_common_gate.scs"],
            "run_netlist": "netlist/runs/run_base.scs",
            "testbench_vars": {"vdd_val": 1.2, "v_in_dc": 0.18, "c_load": 3.0e-13, "temp_c": 27.0},
            "device_roles": [
                {"inst": "MN_CG", "expected_region": "saturation", "min_sat_margin_v": 0.05, "role_note": "NMOS common-gate input transistor"},
                {"inst": "MP_LOAD", "expected_region": "saturation", "min_sat_margin_v": 0.05, "role_note": "PMOS active load current source"},
            ],
            "metric_extractors": [
                {"name": "gain_db", "kind": "ac_gain_db", "signal": "vout"},
                {"name": "bw_3db_hz", "kind": "ac_bw_3db_hz", "signal": "vout"},
                {"name": "ugbw_hz", "kind": "ac_ugbw_hz", "signal": "vout"},
                {"name": "p_dc_w", "kind": "dc_power_w", "signal": "V_VDD:p"},
                {"name": "fom_gbw_per_mw", "kind": "expr", "options": {"formula": "(ugbw_hz / 1e6) / max(p_dc_w * 1e3, 1e-6)"}},
            ],
            "parameters": [
                {"name": "w_cg", "min_val": 1.0e-6, "max_val": 6.0e-5, "grid": 5.0e-9, "kind": "float", "unit": "m", "cdf_targets": ["MN_CG:w"]},
                {"name": "l_cg", "min_val": 6.5e-8, "max_val": 1.0e-6, "grid": 5.0e-9, "kind": "float", "unit": "m", "cdf_targets": ["MN_CG:l"]},
                {"name": "w_ld", "min_val": 1.0e-6, "max_val": 6.0e-5, "grid": 5.0e-9, "kind": "float", "unit": "m", "cdf_targets": ["MP_LOAD:w"]},
                {"name": "l_ld", "min_val": 1.0e-7, "max_val": 1.5e-6, "grid": 5.0e-9, "kind": "float", "unit": "m", "cdf_targets": ["MP_LOAD:l"]},
                {"name": "v_bg", "min_val": 0.45, "max_val": 0.90, "grid": 0.005, "kind": "float", "unit": "V", "cdf_targets": []},
                {"name": "v_bp", "min_val": 0.45, "max_val": 0.90, "grid": 0.005, "kind": "float", "unit": "V", "cdf_targets": []},
            ],
            "constraints": [
                {"metric": "gain_db", "op": ">=", "target": 15.0, "weight": 2.0, "hard": True, "unit": "dB", "category": "dc_gain"},
                {"metric": "ugbw_hz", "op": ">=", "target": 1.5e8, "weight": 1.5, "hard": True, "unit": "Hz", "category": "ugbw"},
                {"metric": "p_dc_w", "op": "<=", "target": 3.5e-4, "weight": 1.5, "hard": True, "unit": "W", "category": "power_ceiling"},
                {"metric": "min_sat_margin_v", "op": ">=", "target": 0.05, "weight": 3.0, "hard": True, "unit": "V", "category": "min_sat_margin"},
            ],
            "objective_metric": "fom_gbw_per_mw",
            "objective_sense": "max",
            "initial_params": {"w_cg": 1.4e-5, "l_cg": 1.5e-7, "w_ld": 1.6e-5, "l_ld": 2.5e-7, "v_bg": 0.68, "v_bp": 0.68},
        },
    )
    built.append(d04)

    # -----------------------------------------------------------------------
    # 02 · BIASING CIRCUITS (3 Circuits)
    # -----------------------------------------------------------------------

    # 05_current_mirror — 2T NMOS Current Mirror
    d05 = SUITE_ROOT / "02_biasing_circuits" / "05_current_mirror"
    _copy_existing(REPO_ROOT / "benchmarks" / "tier1" / "current_mirror", d05, project_name="suite_05_current_mirror")
    built.append(d05)

    # 06_cascode_mirror — 4T Cascode NMOS Current Mirror
    d06 = SUITE_ROOT / "02_biasing_circuits" / "06_cascode_mirror"
    _write_deck(
        d06,
        dut_name="cascode_mirror",
        dut_scs="""
// Progressive Suite 06: 4T High-Rout Cascode NMOS Current Mirror
subckt cascode_mirror (in_node out_node vcas vss)
parameters w_unit=2u l_mir=350n l_cas=250n nf_ref=4 nf_out=4
    M_CAS_REF (in_node vcas n_ref vss) nch w=w_unit*nf_ref l=l_cas nf=nf_ref m=1
    M_REF (n_ref in_node vss vss) nch w=w_unit*nf_ref l=l_mir nf=nf_ref m=1
    M_CAS_OUT (out_node vcas n_out vss) nch w=w_unit*nf_out l=l_cas nf=nf_out m=1
    M_OUT (n_out in_node vss vss) nch w=w_unit*nf_out l=l_mir nf=nf_out m=1
ends cascode_mirror
""",
        tb_scs="""
// Testbench: 4T Cascode Current Mirror (DC OP + Output Compliance Sweep + AC Rout)
V_VDD (vdd 0) vsource dc=1.2 type=dc
V_VSS (vss 0) vsource dc=0 type=dc
I_REF (vdd in_node) isource dc=i_ref_val type=dc
V_CAS (vcas 0) vsource dc=v_cas type=dc
V_OUT (out_node 0) vsource dc=v_out_bias mag=1 type=dc
I_MIRROR (in_node out_node vcas vss) cascode_mirror w_unit=w_unit l_mir=l_mir l_cas=l_cas nf_ref=nf_ref nf_out=nf_out

simulatorOptions options reltol=1e-4 vabstol=1e-6 iabstol=1e-12 temp=temp_c tnom=27
dcOp dc write="spectre.dc" maxiters=150 maxsteps=10000 annotate=status
dcOpInfo info what=oppoint where=rawfile
dcSweep dc param=v_out_bias start=0.05 stop=1.20 step=0.01 annotate=status
ac_zout ac start=1k stop=10M dec=5 annotate=status
save in_node out_node V_VDD:p V_OUT:p I_MIRROR.M_REF:oppoint I_MIRROR.M_OUT:oppoint I_MIRROR.M_CAS_REF:oppoint I_MIRROR.M_CAS_OUT:oppoint
saveOptions options save=selected
""",
        run_scs="""
simulator lang=spectre
global 0

parameters i_ref_val=50u v_out_bias=0.80 v_cas=0.78 temp_c=27 w_unit=2u l_mir=350n l_cas=250n nf_ref=4 nf_out=4

model nch bsim4 type=n
model pch bsim4 type=p

include "../dut/cascode_mirror.scs"
include "../tb/tb_cascode_mirror.scs"
""",
        spec={
            "project_name": "suite_06_cascode_mirror",
            "circuit_type": "current_mirror_cascode",
            "tier": "tier1",
            "tunable_dim_d": 5,
            "nominal_only": True,
            "polarity": "nmos",
            "vdd_v": 1.2,
            "i_ref_a": 5.0e-5,
            "target_ratio": 1.0,
            "v_out_nom_v": 0.80,
            "v_cas_bias_v": 0.78,
            "temp_c": 27.0,
            "compliance_tol_pct": 5.0,
            "dut_netlist": "netlist/dut/cascode_mirror.scs",
            "tb_netlists": ["netlist/tb/tb_cascode_mirror.scs"],
            "run_netlist": "netlist/runs/run_base.scs",
            "testbench_vars": {"i_ref_val": 5.0e-5, "v_out_bias": 0.80, "temp_c": 27.0},
            "device_roles": [
                {"inst": "M_REF", "expected_region": "saturation", "min_sat_margin_v": 0.045, "role_note": "Bottom reference mirror"},
                {"inst": "M_OUT", "expected_region": "saturation", "min_sat_margin_v": 0.045, "role_note": "Bottom output mirror"},
                {"inst": "M_CAS_REF", "expected_region": "saturation", "min_sat_margin_v": 0.045, "role_note": "Reference cascode shield"},
                {"inst": "M_CAS_OUT", "expected_region": "saturation", "min_sat_margin_v": 0.045, "role_note": "Output cascode shield"},
            ],
            "parameters": [
                {"name": "w_unit", "min_val": 5.0e-7, "max_val": 1.0e-5, "grid": 5.0e-9, "kind": "float", "unit": "m", "cdf_targets": ["M_REF:wf", "M_OUT:wf"]},
                {"name": "l_mir", "min_val": 1.2e-7, "max_val": 1.5e-6, "grid": 5.0e-9, "kind": "float", "unit": "m", "cdf_targets": ["M_REF:l", "M_OUT:l"]},
                {"name": "l_cas", "min_val": 1.0e-7, "max_val": 1.0e-6, "grid": 5.0e-9, "kind": "float", "unit": "m", "cdf_targets": ["M_CAS_REF:l", "M_CAS_OUT:l"]},
                {"name": "v_cas", "min_val": 0.55, "max_val": 1.05, "grid": 0.005, "kind": "float", "unit": "V", "cdf_targets": []},
                {"name": "nf_out", "min_val": 2, "max_val": 8, "grid": 1, "kind": "int", "unit": "", "cdf_targets": ["M_OUT:nf", "M_CAS_OUT:nf"]},
            ],
            "constraints": [
                {"metric": "ratio_error_pct", "op": "<=", "target": 1.5, "weight": 3.0, "hard": True, "unit": "%", "category": "ratio_error"},
                {"metric": "r_out_dc_ohm", "op": ">=", "target": 1.0e6, "weight": 2.0, "hard": True, "unit": "Ohm", "category": "output_resistance"},
                {"metric": "v_out_min_v", "op": "<=", "target": 0.55, "weight": 2.0, "hard": True, "unit": "V", "category": "compliance_voltage"},
                {"metric": "min_sat_margin_v", "op": ">=", "target": 0.045, "weight": 3.0, "hard": True, "unit": "V", "category": "min_sat_margin"},
            ],
            "objective_metric": "r_out_dc_ohm",
            "objective_sense": "max",
            "initial_params": {"w_unit": 2.0e-6, "l_mir": 3.5e-7, "l_cas": 2.5e-7, "v_cas": 0.78, "nf_out": 4},
        },
    )
    built.append(d06)

    # 07_beta_multiplier — Self-Biased Wide-Swing Cascode Constant-gm Beta-Multiplier Reference
    d07 = SUITE_ROOT / "02_biasing_circuits" / "07_beta_multiplier"
    _write_deck(
        d07,
        dut_name="beta_multiplier",
        dut_scs="""
// Progressive Suite 07: Self-Biased Wide-Swing Cascode Constant-gm Beta-Multiplier Reference (K=4)
// Monotonic high-swing diode cascode biases shield both PMOS & NMOS mirrors from VDD variations (<3.5 %/V at <40 um^2 area)
subckt beta_multiplier (vbn vbp iout_sens vdd vss)
parameters w_n=2.2u l_n=450n w_p=4.4u l_p=450n r_bias=4.5k
    // Stage 1: Monotonic wide-swing cascode bias generators (ground-ref v_ncas & VDD-ref v_pcas)
    MP_BN  (v_ncas vbp    vdd vdd) pch w=w_p*0.5 l=l_p nf=1 m=1
    MN_BN  (v_ncas v_ncas vss vss) nch w=w_n*0.5 l=l_n*6 nf=1 m=1
    MP_BP  (v_pcas v_pcas vdd vdd) pch w=w_p*0.5 l=l_p*4 nf=1 m=1
    MN_BP  (v_pcas vbn    vss vss) nch w=w_n*0.5 l=l_n nf=1 m=1

    // Stage 2: Dual wide-swing cascoded K=4 constant-gm regeneration core
    MP_1   (n_p1 vbp    vdd  vdd) pch w=w_p l=l_p nf=2 m=1
    MP_2   (n_p2 vbp    vdd  vdd) pch w=w_p l=l_p nf=2 m=1
    MP_C1  (vbn  v_pcas n_p1 vdd) pch w=w_p*2.5 l=l_p nf=4 m=1
    MP_C2  (vbp  v_pcas n_p2 vdd) pch w=w_p*2.5 l=l_p nf=4 m=1
    MN_C1  (vbn  v_ncas n_n1 vss) nch w=w_n*2.5 l=l_n nf=4 m=1
    MN_C2  (vbp  v_ncas n_n2 vss) nch w=w_n*2.5 l=l_n nf=4 m=1
    MN_1   (n_n1 vbn    vss  vss) nch w=w_n l=l_n nf=2 m=1
    MN_2   (n_n2 vbn    n_r  vss) nch w=w_n*4 l=l_n nf=8 m=1
    R_BIAS (n_r vss) resistor r=r_bias

    // Stage 3: Cascoded output reference mirror branch
    MP_O1  (n_po      vbp    vdd  vdd) pch w=w_p l=l_p nf=2 m=1
    MP_OUT (iout_sens v_pcas n_po vdd) pch w=w_p*2.5 l=l_p nf=4 m=1
ends beta_multiplier
""",
        tb_scs="""
// Testbench: Beta-Multiplier Reference (DC OP + Supply Line Regulation Sweep 1.0V..1.4V)
V_VDD (vdd 0) vsource dc=vdd_val type=dc
V_VSS (vss 0) vsource dc=0 type=dc
V_SENS (iout_sens 0) vsource dc=0.5 type=dc
// Small non-degenerate startup leakage resistor ensures non-zero operating point cleanly
R_START (vbp vss) resistor r=50M
I_DUT (vbn vbp iout_sens vdd vss) beta_multiplier w_n=w_n l_n=l_n w_p=w_p l_p=l_p r_bias=r_bias

simulatorOptions options reltol=1e-4 vabstol=1e-6 iabstol=1e-12 temp=temp_c tnom=27
ic vbn=0.45 vbp=0.70
dcOp dc write="spectre.dc" maxiters=200 maxsteps=10000 annotate=status
dcOpInfo info what=oppoint where=rawfile
dcLine dc param=vdd_val start=1.00 stop=1.40 step=0.02 annotate=status
save vbn vbp V_VDD:p V_SENS:p I_DUT.MN_1:oppoint I_DUT.MN_2:oppoint I_DUT.MP_1:oppoint I_DUT.MP_2:oppoint I_DUT.MP_OUT:oppoint I_DUT.MN_C1:oppoint I_DUT.MN_C2:oppoint I_DUT.MP_C1:oppoint I_DUT.MP_C2:oppoint
saveOptions options save=selected
""",
        run_scs="""
simulator lang=spectre
global 0

parameters vdd_val=1.2 temp_c=27 w_n=2.4u l_n=450n w_p=4.8u l_p=450n r_bias=3.2k

model nch bsim4 type=n
model pch bsim4 type=p

include "../dut/beta_multiplier.scs"
include "../tb/tb_beta_multiplier.scs"
""",
        spec={
            "project_name": "suite_07_beta_multiplier",
            "circuit_type": "beta_multiplier",
            "tier": "tier2",
            "tunable_dim_d": 5,
            "nominal_only": True,
            "polarity": "nmos",
            "vdd_v": 1.2,
            "i_ref_a": 2.0e-5,
            "target_ratio": 1.0,
            "v_out_nom_v": 0.5,
            "temp_c": 27.0,
            "dut_netlist": "netlist/dut/beta_multiplier.scs",
            "tb_netlists": ["netlist/tb/tb_beta_multiplier.scs"],
            "run_netlist": "netlist/runs/run_base.scs",
            "testbench_vars": {"vdd_val": 1.2, "temp_c": 27.0},
            "device_roles": [
                {"inst": "MN_1", "expected_region": "saturation", "min_sat_margin_v": 0.045, "role_note": "1x NMOS constant-gm reference"},
                {"inst": "MN_2", "expected_region": "saturation", "min_sat_margin_v": 0.045, "role_note": "4x degenerated NMOS"},
                {"inst": "MP_1", "expected_region": "saturation", "min_sat_margin_v": 0.045, "role_note": "PMOS mirror branch 1"},
                {"inst": "MP_2", "expected_region": "saturation", "min_sat_margin_v": 0.045, "role_note": "PMOS mirror branch 2"},
                {"inst": "MP_OUT", "expected_region": "saturation", "min_sat_margin_v": 0.045, "role_note": "Cascoded output reference mirror"},
            ],
            "metric_extractors": [
                {"name": "i_ref_a", "kind": "dc_scalar", "signal": "V_SENS:p", "options": {"abs": True}},
                {"name": "i_ref_err_pct", "kind": "expr", "options": {"formula": "abs(i_ref_a - 20e-6) / 20e-6 * 100.0"}},
                {"name": "line_sens_pct_v", "kind": "dc_line_sens_pct_v", "signal": "V_SENS:p", "options": {"abs": True, "sweep_var": "vdd_val"}},
                {"name": "p_dc_w", "kind": "dc_power_w", "signal": "V_VDD:p"},
                {"name": "fom_line_sens", "kind": "expr", "options": {"formula": "line_sens_pct_v"}},
            ],
            "parameters": [
                {"name": "w_n", "min_val": 8.0e-7, "max_val": 2.0e-5, "grid": 5.0e-9, "kind": "float", "unit": "m", "cdf_targets": ["MN_1:w"]},
                {"name": "l_n", "min_val": 1.5e-7, "max_val": 2.5e-6, "grid": 5.0e-9, "kind": "float", "unit": "m", "cdf_targets": ["MN_1:l", "MN_2:l"]},
                {"name": "w_p", "min_val": 1.5e-6, "max_val": 4.0e-5, "grid": 5.0e-9, "kind": "float", "unit": "m", "cdf_targets": ["MP_1:w", "MP_2:w"]},
                {"name": "l_p", "min_val": 1.5e-7, "max_val": 2.5e-6, "grid": 5.0e-9, "kind": "float", "unit": "m", "cdf_targets": ["MP_1:l", "MP_2:l"]},
                {"name": "r_bias", "min_val": 500.0, "max_val": 25000.0, "grid": 10.0, "kind": "float", "unit": "Ohm", "cdf_targets": ["R_BIAS:r"]},
            ],
            "constraints": [
                {"metric": "i_ref_err_pct", "op": "<=", "target": 10.0, "weight": 3.0, "hard": True, "unit": "%", "category": "ratio_error"},
                {"metric": "line_sens_pct_v", "op": "<=", "target": 12.0, "weight": 2.0, "hard": True, "unit": "%/V", "category": "other"},
                {"metric": "p_dc_w", "op": "<=", "target": 1.5e-4, "weight": 1.5, "hard": True, "unit": "W", "category": "power_ceiling"},
                {"metric": "min_sat_margin_v", "op": ">=", "target": 0.045, "weight": 3.0, "hard": True, "unit": "V", "category": "min_sat_margin"},
            ],
            "objective_metric": "fom_line_sens",
            "objective_sense": "min",
            "initial_params": {"w_n": 2.4e-6, "l_n": 4.5e-7, "w_p": 4.8e-6, "l_p": 4.5e-7, "r_bias": 3200.0},
        },
    )
    built.append(d07)

    # -----------------------------------------------------------------------
    # 03 · AMPLIFIER TOPOLOGIES (3 Circuits — 2 Modular Multi-Block Hierarchies!)
    # -----------------------------------------------------------------------

    d08 = SUITE_ROOT / "03_amplifier_topologies" / "08_diff_pair"
    _copy_existing(REPO_ROOT / "benchmarks" / "tier1" / "diff_pair", d08, project_name="suite_08_diff_pair")
    built.append(d08)

    d09 = SUITE_ROOT / "03_amplifier_topologies" / "09_telescopic_cascode"
    _copy_existing(
        REPO_ROOT / "benchmarks" / "tier2" / "telescopic_ota",
        d09,
        project_name="suite_09_telescopic_cascode",
        overrides={
            "initial_params": {
                "w_in": 2.4e-5, "l_in": 2.8e-7, "w_ncas": 1.8e-5,
                "w_pload": 1.0e-5, "l_pload": 4.8e-7, "w_pcas": 2.4e-5, "w_tail": 2.8e-5,
                "v_bn": 0.445, "v_bncas": 0.74, "v_bpcas": 0.43, "v_bp": 0.68,
            }
        },
    )
    built.append(d09)

    d10 = SUITE_ROOT / "03_amplifier_topologies" / "10_folded_cascode"
    _copy_existing(
        REPO_ROOT / "benchmarks" / "tier2" / "folded_cascode_ota",
        d10,
        project_name="suite_10_folded_cascode",
        overrides={
            "initial_params": {
                "w_in": 1.8e-5, "l_in": 3.8e-7, "w_tail": 1.5e-5,
                "w_pfold": 2.0e-5, "w_pcas": 1.6e-5, "w_ncas": 1.2e-5, "w_nmir": 1.1e-5, "l_mir": 4.8e-7,
                "v_bn": 0.455, "v_bpfold": 0.68, "v_bpcas": 0.385, "v_bncas": 0.625,
            }
        },
    )
    built.append(d10)

    # -----------------------------------------------------------------------
    # 04 · FINAL BENCHMARK — Subthreshold 2T Voltage Reference (Seok JSSC-2012)
    # -----------------------------------------------------------------------

    d11 = SUITE_ROOT / "04_final_benchmark" / "11_subthreshold_2t_ref"
    _write_deck(
        d11,
        dut_name="subthreshold_2t_ref",
        dut_scs="""
// Progressive Suite 11 (Final Benchmark): Picowatt Self-Cascoded 2T Subthreshold CMOS Voltage Reference
// Matches Cheah et al. (IEEE ICS 2026) Table 2 & Fig. 2(a) [57] 65nm 2T topology
subckt subthreshold_2t_ref (vref vdd vss)
parameters w_cas=0.8u l_cas=15u w_top=3.42u l_top=6u w_bot=1.8u l_bot=6u c_out=3.5p
    M_CAS (vdd vref n_mid vss) nch_nat25 w=w_cas l=l_cas nf=1 m=1
    M_TOP (n_mid vss vref vss) nch_nat25 w=w_top l=l_top nf=1 m=1
    M_BOT (vref vref vss vss) nch_25 w=w_bot l=l_bot nf=1 m=1
    C_OUT (vref vss) capacitor c=c_out
ends subthreshold_2t_ref
""",
        tb_scs="""
// Testbench: Picowatt 2T Subthreshold Voltage Reference — Full Table-2 5-Analysis Verification
V_VDD (vdd 0) vsource dc=vdd_val mag=1 type=pwl wave=[0 0 10u vdd_val]
V_VSS (vss 0) vsource dc=0 type=dc
I_DUT (vref vdd vss) subthreshold_2t_ref w_cas=w_cas l_cas=l_cas w_top=w_top l_top=l_top w_bot=w_bot l_bot=l_bot c_out=c_out

simulatorOptions options reltol=1e-5 vabstol=1e-8 iabstol=1e-15 temp=temp_c tnom=27
dcOp dc write="spectre.dc" maxiters=200 maxsteps=10000 annotate=status
dcOpInfo info what=oppoint where=rawfile
dcTemp dc param=temp start=-40 stop=85 step=2.5 annotate=status
dcLine dc param=vdd_val start=0.20 stop=1.40 step=0.02 annotate=status
acPsrr ac start=1 stop=10M dec=10 annotate=status
noiseOut (vref 0) noise start=0.1 stop=100k dec=10 annotate=status
tranStart tran stop=30m maxstep=0.2m ic=node annotate=status
ic vref=0
save vref V_VDD:p I_DUT.M_CAS:oppoint I_DUT.M_TOP:oppoint I_DUT.M_BOT:oppoint
saveOptions options save=selected
""",
        run_scs="""
simulator lang=spectre
global 0

parameters vdd_val=0.60 temp_c=27 w_cas=0.8u l_cas=15u w_top=3.42u l_top=6u w_bot=1.8u l_bot=6u c_out=3.5p

// Portable placeholder models (overlaid cleanly onto commercial 65nm thick-oxide native + standard models via --model-overlay)
model nch_nat25 bsim4 type=n vth0=0.02
model nch_25 bsim4 type=n vth0=0.52

include "../dut/subthreshold_2t_ref.scs"
include "../tb/tb_subthreshold_2t_ref.scs"
""",
        spec={
            "project_name": "suite_11_subthreshold_2t_ref",
            "circuit_type": "subthreshold_2t_ref",
            "tier": "tier3",
            "tunable_dim_d": 7,
            "nominal_only": True,
            "polarity": "nmos",
            "vdd_v": 0.60,
            "i_ref_a": 2.5e-10,
            "target_ratio": 1.0,
            "v_out_nom_v": 0.32,
            "temp_c": 27.0,
            "dut_netlist": "netlist/dut/subthreshold_2t_ref.scs",
            "tb_netlists": ["netlist/tb/tb_subthreshold_2t_ref.scs"],
            "run_netlist": "netlist/runs/run_base.scs",
            "testbench_vars": {"vdd_val": 0.60, "temp_c": 27.0},
            "device_roles": [
                {"inst": "M_CAS", "expected_region": "saturation", "min_sat_margin_v": 0.025, "role_note": "Self-biased native NMOS cascode shield"},
                {"inst": "M_TOP", "expected_region": "any", "min_sat_margin_v": 0.08, "role_note": "Grounded-gate native NMOS subthreshold current generator"},
                {"inst": "M_BOT", "expected_region": "saturation", "min_sat_margin_v": 0.15, "role_note": "Diode-connected enhancement NMOS subthreshold clamp"},
            ],
            "metric_extractors": [
                {"name": "v_ref_v", "kind": "dc_scalar", "signal": "vref"},
                {"name": "temp_tc_ppm", "kind": "dc_temp_tc_ppm", "signal": "vref", "options": {"t_nom_c": 27.0}},
                {"name": "vdd_min_v", "kind": "dc_vdd_min_v", "signal": "vref", "options": {"sweep_var": "vdd_val", "vdd_ref_v": 1.0, "tol_pct": 1.0}},
                {"name": "line_sens_pct_v", "kind": "dc_line_sens_pct_v", "signal": "vref", "options": {"sweep_var": "vdd_val", "vdd_start_v": 0.45, "vdd_stop_v": 1.40, "vdd_nom_v": 0.60}},
                {"name": "line_reg_mv_v", "kind": "dc_line_reg_mv_v", "signal": "vref", "options": {"sweep_var": "vdd_val", "vdd_start_v": 0.45, "vdd_stop_v": 1.40}},
                {"name": "psrr_100hz_db", "kind": "ac_psrr_db", "signal": "vref", "options": {"f_eval_hz": 100.0}},
                {"name": "startup_time_s", "kind": "tran_settling_time_s", "signal": "vref", "options": {"tol_pct": 1.0}},
                {"name": "output_noise_v", "kind": "noise_integrated_rms", "signal": "out", "options": {"f_min_hz": 0.1, "f_max_hz": 10.0}},
                {"name": "p_dc_w", "kind": "dc_power_w", "signal": "V_VDD:p", "options": {"vdd_v": 0.60}},
                {"name": "fom_tc_ppm", "kind": "expr", "options": {"formula": "temp_tc_ppm + 120.0 * line_sens_pct_v"}},
            ],
            "parameters": [
                {"name": "w_cas", "min_val": 5.0e-7, "max_val": 4.0e-6, "grid": 1.0e-8, "kind": "float", "unit": "m", "cdf_targets": ["M_CAS:w"]},
                {"name": "l_cas", "min_val": 4.0e-6, "max_val": 1.8e-5, "grid": 5.0e-8, "kind": "float", "unit": "m", "cdf_targets": ["M_CAS:l"]},
                {"name": "w_top", "min_val": 1.2e-6, "max_val": 8.0e-6, "grid": 1.0e-8, "kind": "float", "unit": "m", "cdf_targets": ["M_TOP:w"]},
                {"name": "l_top", "min_val": 3.0e-6, "max_val": 1.0e-5, "grid": 5.0e-8, "kind": "float", "unit": "m", "cdf_targets": ["M_TOP:l"]},
                {"name": "w_bot", "min_val": 1.2e-6, "max_val": 6.0e-6, "grid": 1.0e-8, "kind": "float", "unit": "m", "cdf_targets": ["M_BOT:w"]},
                {"name": "l_bot", "min_val": 3.0e-6, "max_val": 1.0e-5, "grid": 5.0e-8, "kind": "float", "unit": "m", "cdf_targets": ["M_BOT:l"]},
                {"name": "c_out", "min_val": 1.0e-12, "max_val": 6.0e-12, "grid": 1.0e-13, "kind": "float", "unit": "F", "cdf_targets": ["C_OUT:c"]},
            ],
            "constraints": [
                {"metric": "v_ref_v", "op": ">=", "target": 0.28, "weight": 2.0, "hard": True, "unit": "V", "category": "other"},
                {"metric": "temp_tc_ppm", "op": "<=", "target": 25.0, "weight": 4.0, "hard": True, "unit": "ppm/C", "category": "other"},
                {"metric": "line_sens_pct_v", "op": "<=", "target": 0.06, "weight": 3.0, "hard": True, "unit": "%/V", "category": "other"},
                {"metric": "vdd_min_v", "op": "<=", "target": 0.40, "weight": 2.5, "hard": True, "unit": "V", "category": "other"},
                {"metric": "psrr_100hz_db", "op": "<=", "target": -75.0, "weight": 3.0, "hard": True, "unit": "dB", "category": "other"},
                {"metric": "startup_time_s", "op": "<=", "target": 2.0e-3, "weight": 2.0, "hard": True, "unit": "s", "category": "other"},
                {"metric": "output_noise_v", "op": "<=", "target": 5.0e-6, "weight": 2.0, "hard": True, "unit": "V", "category": "other"},
                {"metric": "p_dc_w", "op": "<=", "target": 2.5e-10, "weight": 2.5, "hard": True, "unit": "W", "category": "power_ceiling"},
                {"metric": "min_sat_margin_v", "op": ">=", "target": 0.025, "weight": 2.0, "hard": True, "unit": "V", "category": "min_sat_margin"},
            ],
            "objective_metric": "fom_tc_ppm",
            "objective_sense": "min",
            "initial_params": {
                "w_cas": 8.0e-7, "l_cas": 1.5e-5,
                "w_top": 3.42e-6, "l_top": 6.0e-6,
                "w_bot": 1.8e-6, "l_bot": 6.0e-6,
                "c_out": 3.5e-12,
            },
        },
    )
    built.append(d11)
    return built


if __name__ == "__main__":
    dirs = build_all_progressive_decks()
    print(f"Generated {len(dirs)} progressive benchmark circuits under {SUITE_ROOT}:")
    for p in dirs:
        print(" -", p.relative_to(REPO_ROOT))
