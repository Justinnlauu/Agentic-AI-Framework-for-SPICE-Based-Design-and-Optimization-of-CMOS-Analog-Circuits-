"""Export pure-canvas Miller & TIA screenshots into `reports/05_additional_benchmarks/` and rebuild master `reports/README.md`."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from virtuoso_bridge import VirtuosoClient

from analog_agent.analysis.circuit_report import generate_circuit_report_bundle
from analog_agent.bridge.viva_capture import export_clean_schematic_png
from analog_agent.optimizer.ledger import ProjectLedger
from tools.run_progressive_suite_live import (
    GITHUB_RAW_BASE,
    HOST_ROOT,
    OPT_SUITE_ROOT,
    REPORTS_ROOT,
    REPO_ROOT,
    SUITE_CATALOG,
    VIRTUOSO_LIB,
    _summarize_key_metrics,
    _write_master_reports_readme,
)


def main() -> None:
    c = VirtuosoClient.from_env(profile="SILTERRA")
    c.dialogs.enable_guard(protect_inflight=True)

    # 1. Pure-canvas hiExportImage captures for Miller & TIA (zero OS chrome/hostname/sidebar!)
    miller_clean = REPO_ROOT / "optimization" / "live_modular_miller" / "shots_clean"
    miller_clean.mkdir(parents=True, exist_ok=True)
    for cell in ("vb_mod_miller_top", "vb_mod_miller_diff_in", "vb_mod_miller_comp", "vb_mod_miller_cs_out"):
        export_clean_schematic_png(c, "vb_c13_optical_rx", cell, miller_clean / f"{cell}.png")
    viva_m = REPO_ROOT / "optimization" / "live_modular_miller" / "shots" / "vb_adel_viva_miller_bode.png"
    corners_json = REPO_ROOT / "optimization" / "t65_corners" / "tsmc65_corners_summary.json"
    corners_rows = json.loads(corners_json.read_text(encoding="utf-8")) if corners_json.is_file() else []

    generate_circuit_report_bundle(
        REPO_ROOT / "optimization" / "t65_h2h" / "miller_opa_phys",
        output_dir=REPORTS_ROOT / "05_additional_benchmarks" / "miller_opamp",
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
    print("EXPORTED Miller clean repo report!", flush=True)

    tia_clean = REPO_ROOT / "optimization" / "t65_h2h" / "shunt_feed_phys" / "shots_clean"
    tia_clean.mkdir(parents=True, exist_ok=True)
    for cell in ("vb_mod_tia_top", "vb_mod_tia_core_amp", "vb_mod_tia_fb_peak", "vb_mod_tia_out_buf"):
        export_clean_schematic_png(c, "vb_c13_optical_rx", cell, tia_clean / f"{cell}.png")
    viva_t = REPO_ROOT / "optimization" / "t65_h2h" / "shunt_feed_phys" / "shots" / "vb_adel_viva_tia_bode.png"

    generate_circuit_report_bundle(
        REPO_ROOT / "optimization" / "t65_h2h" / "shunt_feed_phys",
        output_dir=REPORTS_ROOT / "05_additional_benchmarks" / "shunt_feedback_tia",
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
    print("EXPORTED TIA clean repo report!", flush=True)

    # 2. Rebuild complete 11-circuit `suite_summary.json` and master `reports/README.md`
    rows: list[dict[str, Any]] = []
    for item in SUITE_CATALOG:
        cat, key = item["cat"], item["key"]
        proj_dir = OPT_SUITE_ROOT / cat / key
        rep_dir = REPORTS_ROOT / cat / key
        man = json.loads((rep_dir / "report_manifest.json").read_text(encoding="utf-8"))
        ledger = ProjectLedger(proj_dir)
        spec = ledger.load_spec()
        recs = ledger.load_records()
        best_rec = ledger.get_best_record()
        best_metrics = (best_rec.digest.metrics if (best_rec and best_rec.digest) else {}) or {}

        # Verify live schCheck status on all Virtuoso cells for this circuit
        vcells = man.get("virtuoso_cells", [])
        virt_ok = True
        for vc in vcells:
            chk = c.schematic.check_and_save(VIRTUOSO_LIB, vc)
            if not chk.ok or chk.check_error_count > 0:
                virt_ok = False
        viva_ok = any("adel_viva" in str(f.get("file", "")) for f in man.get("figures", []))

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
            "min_vds_mv": round(best_rec.digest.min_vds_margin_mv, 1) if (best_rec and best_rec.digest and best_rec.digest.min_vds_margin_mv is not None) else None,
            "key_metrics_str": _summarize_key_metrics(spec, best_metrics),
            "n_figures": len(man.get("figures", [])),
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
