"""Export pure-canvas Miller & TIA screenshots into `reports/05_additional_benchmarks/` and rebuild master `reports/README.md`."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from virtuoso_bridge import VirtuosoClient

from analog_agent.analysis.circuit_report import _locate_winning_raw_dir, generate_circuit_report_bundle
from analog_agent.analysis.holistic_health import evaluate_holistic_health
from analog_agent.bridge.modular_builder import build_hierarchical_in_virtuoso, build_modular_plan_for_circuit
from analog_agent.bridge.suite_builders import build_and_capture_suite_circuit_in_virtuoso
from analog_agent.bridge.viva_capture import capture_adel_viva_graph, export_clean_schematic_png
from analog_agent.optimizer.ledger import ProjectLedger
from analog_agent.schemas import PDKProfile
from tools.run_progressive_suite_live import (
    GITHUB_RAW_BASE,
    HOST_ROOT_DISPLAY,
    OPT_SUITE_ROOT,
    REPORTS_ROOT,
    REPO_ROOT,
    SUITE_CATALOG,
    VIRTUOSO_LIB,
    _summarize_key_metrics,
    _write_master_reports_readme,
)


def _strip_local_batches(rep_dir: Path) -> None:
    for fn in ("tab1_batch.json", "tab1_text_batch.json", "tab2_batch.json", "tab2_text_batch.json"):
        (rep_dir / fn).unlink(missing_ok=True)


def main() -> None:
    c = VirtuosoClient.from_env(profile="SILTERRA")
    c.dialogs.enable_guard(protect_inflight=True)
    pdk_json = next((REPO_ROOT / "optimization" / "live_virtuoso_e2e").rglob("pdk*.json"))
    pdk = PDKProfile.model_validate(json.loads(pdk_json.read_text(encoding="utf-8")))

    # 1. Sync & export pure-canvas hiExportImage captures for Miller & TIA
    mil_proj = REPO_ROOT / "optimization" / "t65_h2h" / "miller_opa_phys"
    mil_led = ProjectLedger(mil_proj)
    mil_spec = mil_led.load_spec()
    mil_best = mil_led.get_best_record()
    mil_plan = build_modular_plan_for_circuit(mil_spec, mil_best.params if mil_best else None, cell_prefix="vb_mod_miller")
    build_hierarchical_in_virtuoso(c, "vb_c13_optical_rx", mil_plan, pdk, replace=True)

    miller_clean = REPO_ROOT / "optimization" / "live_modular_miller" / "shots_clean"
    miller_clean.mkdir(parents=True, exist_ok=True)
    for cell in ("vb_mod_miller_top", "vb_mod_miller_diff_in", "vb_mod_miller_comp", "vb_mod_miller_cs_out"):
        export_clean_schematic_png(c, "vb_c13_optical_rx", cell, miller_clean / f"{cell}.png")
    viva_m = REPO_ROOT / "optimization" / "live_modular_miller" / "shots" / "vb_adel_viva_miller_bode.png"
    corners_json = REPO_ROOT / "optimization" / "t65_corners" / "tsmc65_corners_summary.json"
    corners_rows = json.loads(corners_json.read_text(encoding="utf-8")) if corners_json.is_file() else []

    mil_rep_dir = REPORTS_ROOT / "05_additional_benchmarks" / "miller_opamp"
    for f in (mil_rep_dir / "figures").glob("*.png"):
        f.unlink(missing_ok=True)
    generate_circuit_report_bundle(
        mil_proj,
        output_dir=mil_rep_dir,
        pdk_label="65 nm CMOS GP",
        schematic_dir=miller_clean,
        viva_png=viva_m if viva_m.is_file() else None,
        corner_rows=corners_rows,
        corner_raw_dirs={
            "tt / 27C (+aps)": REPO_ROOT / "optimization" / "t65_corners" / "miller_opa_tt_aps",
            "ss / 85C": REPO_ROOT / "optimization" / "t65_corners" / "miller_opa_ss_85C",
            "ff / -40C": REPO_ROOT / "optimization" / "t65_corners" / "miller_opa_ff_m40C",
        },
        image_base_url=f"{GITHUB_RAW_BASE}/05_additional_benchmarks/miller_opamp/figures",
    )
    _strip_local_batches(mil_rep_dir)
    print("EXPORTED Miller clean repo report!", flush=True)

    tia_clean = REPO_ROOT / "optimization" / "t65_h2h" / "shunt_feed_phys" / "shots_clean"
    tia_clean.mkdir(parents=True, exist_ok=True)
    for cell in ("vb_mod_tia_top", "vb_mod_tia_core_amp", "vb_mod_tia_fb_peak", "vb_mod_tia_out_buf"):
        export_clean_schematic_png(c, "vb_c13_optical_rx", cell, tia_clean / f"{cell}.png")
    viva_t = REPO_ROOT / "optimization" / "t65_h2h" / "shunt_feed_phys" / "shots" / "vb_adel_viva_tia_bode.png"

    tia_rep_dir = REPORTS_ROOT / "05_additional_benchmarks" / "shunt_feedback_tia"
    for f in (tia_rep_dir / "figures").glob("*.png"):
        f.unlink(missing_ok=True)
    generate_circuit_report_bundle(
        REPO_ROOT / "optimization" / "t65_h2h" / "shunt_feed_phys",
        output_dir=tia_rep_dir,
        pdk_label="65 nm CMOS GP",
        schematic_dir=tia_clean,
        viva_png=viva_t if viva_t.is_file() else None,
        corner_rows=corners_rows,
        corner_raw_dirs={
            "tt / 27C (+aps)": REPO_ROOT / "optimization" / "t65_corners" / "shunt_feed_tt_aps",
            "ss / 85C": REPO_ROOT / "optimization" / "t65_corners" / "shunt_feed_ss_85C",
            "ff / -40C": REPO_ROOT / "optimization" / "t65_corners" / "shunt_feed_ff_m40C",
        },
        image_base_url=f"{GITHUB_RAW_BASE}/05_additional_benchmarks/shunt_feedback_tia/figures",
    )
    _strip_local_batches(tia_rep_dir)
    print("EXPORTED TIA clean repo report!", flush=True)

    # 2. Refresh Virtuoso schematics, ADE L / ViVA graphs (for polished circuits), and all 11 progressive report bundles!
    polished_keys = {"01_diode_load", "05_current_mirror", "07_beta_multiplier", "10_folded_cascode"}
    rows: list[dict[str, Any]] = []
    for item in SUITE_CATALOG:
        cat, key = item["cat"], item["key"]
        proj_dir = OPT_SUITE_ROOT / cat / key
        rep_dir = REPORTS_ROOT / cat / key
        shots_dir = proj_dir / "shots"
        shots_dir.mkdir(parents=True, exist_ok=True)

        ledger = ProjectLedger(proj_dir)
        spec = ledger.load_spec()
        recs = ledger.load_records()
        best_rec = ledger.get_best_record()
        raw_dir = _locate_winning_raw_dir(proj_dir, best_rec.iter_id if best_rec else None)

        if key in polished_keys and best_rec is not None:
            for old_png in shots_dir.glob("*.png"):
                if "adel_viva" not in old_png.name:
                    old_png.unlink(missing_ok=True)
            vres = build_and_capture_suite_circuit_in_virtuoso(
                c, key, VIRTUOSO_LIB, pdk, best_rec.params, shots_dir, replace=True
            )
            vcells = vres["cells"]
            virt_ok = vres["all_ok"]
            if raw_dir is not None and raw_dir.is_dir():
                an_name, sig_name, mag_lbl, ph_lbl, x_lbl, inv = item["viva"]
                capture_adel_viva_graph(
                    c, raw_dir, shots_dir / f"vb_adel_viva_{key}.png",
                    analysis=an_name, signal=sig_name,
                    title=f"ADE L / ViVA - {item['label']} (65nm CMOS GP)",
                    mag_label=mag_lbl, phase_label=ph_lbl or "Phase (deg)", x_label=x_lbl, invert_mag=inv,
                    remote_tmp_root="/tmp/analog_suite_viva",
                )
        else:
            old_man = json.loads((rep_dir / "report_manifest.json").read_text(encoding="utf-8"))
            vcells = old_man.get("virtuoso_cells", [])
            virt_ok = True
            for vc in vcells:
                chk = c.schematic.check_and_save(VIRTUOSO_LIB, vc)
                if not chk.ok or chk.check_error_count > 0:
                    virt_ok = False

        viva_png = shots_dir / f"vb_adel_viva_{key}.png"
        viva_ok = viva_png.is_file() and viva_png.stat().st_size > 2000

        if (rep_dir / "figures").is_dir():
            for f in (rep_dir / "figures").glob("*.png"):
                f.unlink(missing_ok=True)
        manifest = generate_circuit_report_bundle(
            proj_dir,
            output_dir=rep_dir,
            pdk_label="65 nm CMOS GP",
            schematic_dir=shots_dir,
            viva_png=viva_png if viva_ok else None,
            raw_dir_override=raw_dir,
            image_base_url=f"{GITHUB_RAW_BASE}/{cat}/{key}/figures",
        )
        _strip_local_batches(rep_dir)

        vcat_map = {
            "01_elementary_stages": "01_Elementary_Stages",
            "02_biasing_circuits": "02_Biasing_Circuits",
            "03_amplifier_topologies": "03_Amplifier_Topologies",
            "04_final_benchmark": "04_Final_Benchmark",
        }
        man_clean = {
            "doc_title": manifest["doc_title"],
            "circuit": manifest["circuit"],
            "circuit_type": manifest["circuit_type"],
            "pdk_label": manifest["pdk_label"],
            "category": cat,
            "cadence_host_dir": f"{HOST_ROOT_DISPLAY}/{cat}/{key}",
            "virtuoso_library": VIRTUOSO_LIB,
            "virtuoso_category": vcat_map[cat],
            "virtuoso_cells": vcells,
            "readme_md": "README.md",
            "html_report": "circuit_report.html",
            "tab1_md": "tab1_summary.md",
            "tab2_md": "tab2_iterations.md",
            "tab1_url_batch": "tab1_url_batch.json",
            "tab2_url_batch": "tab2_url_batch.json",
            "figures": [
                {"id": f.get("id"), "title": f["title"], "file": f"figures/{Path(f['path']).name}"}
                for f in manifest["figures"]
            ],
        }
        (rep_dir / "report_manifest.json").write_text(json.dumps(man_clean, indent=2), encoding="utf-8")

        sf_p = proj_dir / "preview" / "data" / "nominal_signoff.json"
        if not sf_p.is_file():
            sf_p = proj_dir / "nominal_signoff.json"
        sf_info = json.loads(sf_p.read_text(encoding="utf-8")) if sf_p.is_file() else None
        hh = evaluate_holistic_health(spec, best_rec.params if best_rec else {}, best_rec.digest if best_rec else None, signoff=sf_info)
        best_metrics = (best_rec.digest.metrics if (best_rec and best_rec.digest) else {}) or {}

        rows.append({
            "category": cat,
            "cat_title": item["cat_title"],
            "key": key,
            "label": item["label"],
            "modular": len(vcells) > 1,
            "virtuoso_cells": vcells,
            "virtuoso_ok": virt_ok,
            "viva_ok": viva_ok,
            "n_evals": len([r for r in recs if r.phase != "signoff"]),
            "best_svs": round(best_rec.svs, 4) if best_rec else None,
            "passed": bool(best_rec and best_rec.digest and best_rec.digest.all_hard_passed),
            "dhs_score": hh["dhs_score"],
            "dhs_grade": hh["grade"],
            "area_um2": hh["area_um2"],
            "min_vds_mv": hh["min_vds_margin_mv"],
            "key_metrics_str": _summarize_key_metrics(spec, best_metrics),
            "n_figures": len(man_clean["figures"]),
        })

    # Sanitize manifest absolute local paths in extra benchmarks too
    for extra in ("miller_opamp", "shunt_feedback_tia"):
        ep = REPORTS_ROOT / "05_additional_benchmarks" / extra / "report_manifest.json"
        if ep.is_file():
            em = json.loads(ep.read_text(encoding="utf-8"))
            clean_em = {
                "doc_title": em["doc_title"],
                "circuit": em["circuit"],
                "circuit_type": em["circuit_type"],
                "pdk_label": em["pdk_label"],
                "readme_md": "README.md",
                "html_report": "circuit_report.html",
                "tab1_md": "tab1_summary.md",
                "tab2_md": "tab2_iterations.md",
                "tab1_url_batch": "tab1_url_batch.json",
                "tab2_url_batch": "tab2_url_batch.json",
                "figures": [{"id": f.get("id"), "title": f["title"], "file": f"figures/{Path(f['path']).name}"} for f in em.get("figures", [])],
            }
            ep.write_text(json.dumps(clean_em, indent=2), encoding="utf-8")

    (REPORTS_ROOT / "suite_summary.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
    _write_master_reports_readme(rows)
    print(f"MERGED {len(rows)} circuits | virt_ok={sum(1 for r in rows if r['virtuoso_ok'])}/{len(rows)} | viva_ok={sum(1 for r in rows if r['viva_ok'])}/{len(rows)}")


if __name__ == "__main__":
    main()
