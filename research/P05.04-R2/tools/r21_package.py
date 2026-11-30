"""Bind P05.04-R2.1 engineering results to the inherited scope and package their exact bytes."""
import argparse
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from compile_wp5 import ROOT, baseline_manifest, read, sha, write
from package_r2 import (GEMINI_NAME, GEMINI_SHA, ZIP_DATE, cad_patch, iter_files, json_bytes,
                        parse_manifest, prove_outputs,
                        register, unique_names, verify_zip)

BASE = "2be1098d5180746a4fd106977599b63aa90d71e0"
BASE_ZIP = "ZYD_HALO_P05.04_R2_Engineering_Closure_Package.zip"
BASE_ZIP_SHA = "2b8a9eafdd2d9be60769acf455af2fbd86ff0032224a892deb46e3d99ef90a44"
SUPPLIER_ZIP = "ZYD_HALO_P05.04_R2_Supplier_Evidence_Package.zip"
SUPPLIER_SHA = "c6bfcf56680ff9d1dc5b4d6d4cebccb4895ec70b8806e326b9aab4236974cad0"
NAME = "ZYD_HALO_P05_FINAL_Research_Closure_Package.zip"
ICD_PREVIOUS = "P05.04_SHARED_ICD_v1.6_R2_CANDIDATE.json"
ICD_CURRENT = "P05.04_SHARED_ICD_v1.7_R2.1_CANDIDATE.json"
CLEAR = "CERTIFIED_NOMINAL_CLEAR"


def check_nominal(base, run, manifest):
    audit = prove_outputs(base, run, manifest)
    if (audit["catalog_parts"] != 132 or audit["accepted_native_parts"] != 132
            or audit["native_assembly_records"] != 30 or audit["blocked_native_assemblies"]):
        raise ValueError("Candidate native part and assembly inventories must reconcile")
    parts = read(run / "PART_AUDIT.json")
    old = read(base / "PART_AUDIT.json")
    audit["changed_stl_hashes"] = sorted(k for k, r in parts.items() if r["mesh_sha256"] != old[k]["mesh_sha256"])
    fold = read(run / "FOLD_CCD.json")
    coverage = {variant: row["pair_status_counts"] for variant, row in fold["variants"].items()
                if "pair_status_counts" in row}
    delta = {variant: row["delta_pair_status"] for variant, row in fold["right_only_configurations"].items()
             if "delta_pair_status" in row}
    neck = read(run / "NECK_TRAJECTORY.json")
    terminal = read(run / "R2_1_STOP_TERMINAL_CCD.json")
    status = [*coverage.values(), *delta.values()]
    status += [row["status_counts"] for rows in neck["configuration_summary"].values() for row in rows]
    status += [row["count_by_status"] for row in terminal["rigid_terminal_domains"].values()]
    if len(coverage) != 2 or len(delta) != 2 or len(neck["scope"]) != 4 or any(set(x) - {CLEAR} for x in status):
        raise ValueError("Unresolved fold, attachment, or rigid terminal certification")
    if any(r.get("constant_overlap_witnesses") for r in fold["variants"].values()):
        raise ValueError("Unintended witness in the fixed/co-moving fold pairs")
    if any(r.get("delta_invariant_witnesses") for r in fold["right_only_configurations"].values()):
        raise ValueError("Unintended witness in right-only fold pairs")
    if not all(r["nominal_contact_sequence"] for r in terminal["nominal_face_contacts"]):
        raise ValueError("Missing prescribed outer stop contact witness")
    history = read(run / "HISTORICAL_18_PAIR_REPLAY.json")
    if len(history) != 18 or any(c["status"] != "CLEARED_NOMINAL" for row in history for c in row["checks"]):
        raise ValueError("Historical pair replay rejected a current mesh")
    probe = read(run / "PORT_NATIVE_SURFACE_MATCH.json")
    if len(probe) != 36 or not all(r["match_within_mesh_error_budget"] for r in probe):
        raise ValueError("Port draw meshes and deformation solver disagree")
    fixture = read(run / "R2_NATIVE_FIXTURE_READBACK.json")
    accepts, stock_rejects = [], []
    for label, rec in fixture["adjustment_cases"].items():
        if rec.get("accepted_native_fit"):
            mesh = rec["native"]["mesh"]
            if sha(run / rec["stl"]) != mesh["sha256"]:
                raise ValueError(f"Fixture STL bytes disagree with its check: {label}")
            accepts.append(label)
        elif label.endswith("_STOCK_R1_MODEL_LOW") and not rec["native"]["accepted"]:
            stock_rejects.append(label)
        else:
            raise ValueError(f"Unresolved native geometry fixture: {label}")
    if len(accepts) != 10 or len(stock_rejects) != 2:
        raise ValueError("Missing planned in-range and out-of-range adjustment tests")
    audit["adjustment_cases"] = {"native_fits": accepts, "out_of_range_stock_cases": stock_rejects}
    audit["fold"] = coverage | {name + "_RIGHT_ONLY_delta": row for name, row in delta.items()}
    audit["neck"] = {"scope": neck["scope"], "detach_phase_count": len(neck["detach_phases"])}
    audit["rigid_terminal"] = {k: r["count_by_status"] for k, r in terminal["rigid_terminal_domains"].items()}
    return audit


def preserve_contract(base, run):
    inherited = read(base / "ssot" / ICD_PREVIOUS)
    old_audit = read(base / "PART_AUDIT.json")
    audit = read(run / "PART_AUDIT.json")
    names = sorted(n for n in audit if n.startswith(("OPT_", "FRM_OPT_POD_", "FRM_BEAM_", "FRM_BROW_",
                                                     "J1_B2B_", "FPC_BROW", "CAM_BROW")))
    for part in names:
        if any(audit[part][k] != old_audit[part][k] for k in ("dependencies", "mesh_sha256")):
            raise ValueError(f"Baseline optical reserve part changed: {part}")
    poses = read(ROOT / "ssot/R2_POSE_MATRICES.json")
    prior = read(base / "ssot/R2_POSE_MATRICES.json")
    if poses.keys() != prior.keys() or any(r["positive_witnesses"] for r in poses.values()):
        raise ValueError("Affected assembly pose catalog missing cases or contains positive overlaps")
    for pose, record in poses.items():
        old = prior[pose]
        if record["configuration"] != old["configuration"] or record["matrix"] != old["matrix"]:
            raise ValueError(f"Inherited pose or instance configuration unexpectedly changed: {pose}")
    requirements = "docs/DESIGN_REQUIREMENTS.md"
    gates = "docs/TECHNICAL_GATES.md"
    for ref in (requirements, gates):
        if sha(ROOT / ref) != sha(base / ref):
            raise ValueError(f"Hard constraints or inherited gates changed: {ref}")
    c = inherited["hard_constraints"]
    if (c["retain_gates"] != [f"G{i:02d}" for i in range(1, 13)]
            or not c["retain_binocular_full_color_ar_reservation"]):
        raise ValueError("G01 through G12 and binocular optical allowances are required")
    return inherited, {"hard_constraints": c, "pose_count": len(poses),
                       "preserved_native_optical_and_reservation_instances": names,
                       "files_sha256": {path: sha(ROOT / path) for path in (requirements, gates)}}


def current_icd(icd, iface):
    icd["inherited_icd"] = ICD_PREVIOUS
    icd["inherited_baseline"] = {"commit": BASE, "source": ICD_PREVIOUS,
                                "sha256": sha(ROOT / "ssot" / ICD_PREVIOUS), "native_part_count": 132}
    icd.update(schema_version="P05.04_SHARED_ICD_v1.7_R2.1_CANDIDATE", engineering_baseline=BASE,
               baseline_commit=BASE, research_endpoint="P05",
               validation="See ../R2_1_CLOSURE_EVIDENCE.json and the native certification records.")
    icd["r2"]["cad_and_analysis_parameter_sha256"] = sha(ROOT / "ssot/R2_INTERFACE_INPUTS.json")
    icd["r2"]["status"] = "ACTIVE_R2_1_PARAMETERS"
    icd["mechanical"]["stop_features"]["active_stator_face_angles_r2_1_deg"] = {
        "open": -16 + iface["stop"]["open_reserve_deg"], "closed": -124 - iface["stop"]["fold_reserve_deg"]}
    contact = iface["contact"]
    icd["mill_max_855"].update(
        dimensions_source="R2_INTERFACE_INPUTS.json",
        target_pad_d_mm=contact["nominal_target_d_mm"],
        nominal_working_strokes_mm={"normal": contact["working_stroke_mm"],
                                    "DET": round(contact["working_stroke_mm"] - contact["det_offset_mm"], 6)},
        sequencing="Nominal P7 last-make/first-break. Gauged range and as-worn qualification remain BLOCKED.")
    normal = contact["base_x_mm"] + contact["free_height_mm"] - contact["working_stroke_mm"]
    for pin in icd["mill_max_855"]["pin_assignment"]:
        pin["recess_mm"] = contact["det_offset_mm"] if pin["pin"] == 7 else 0.
        pin["mated_face_x_mm"] = round(normal + pin["recess_mm"], 6)
    icd["collision_ssot"]["verification_files"].append("../R2_1_STOP_TERMINAL_CCD.json")
    write(ROOT / "ssot" / ICD_CURRENT, icd)


def closure_record(base, run, audit, constraints):
    old = read(base / "R2_FEATURE_TOLERANCE_AND_READBACK.json")
    new = read(run / "R2_FEATURE_TOLERANCE_AND_READBACK.json")
    book = read(run / "mass/R2_MASS_COST_SUMMARY.json")
    bound_mass_inputs = {
        "part_audit": run / "PART_AUDIT.json",
        "part_ssot": ROOT / "ssot/R2_PART_GEOMETRY.json",
        "native_pose_matrices": ROOT / "ssot/R2_POSE_MATRICES.json",
        "native_echo": run / "ASSEMBLY_DEFINES_READBACK.json",
    }
    if book["design"] != "R2.1" or any(book["data_sha256"][k] != sha(path)
                                       for k, path in bound_mass_inputs.items()):
        raise ValueError("R2.1 mass book must bind to the current native STL and pose indices")
    if any(row["status"] != "NATIVE_NOMINAL_CONSISTENT"
           for key in ("seal_native", "contact_native") for row in new[key].values()):
        raise ValueError("Interface nominal design and STL measurements disagree")
    for path, digest in new["input_sha256"].items():
        candidates = [folder / path for folder in (ROOT / "ssot", ROOT / "upstream_evidence", run)]
        if not any(p.is_file() and sha(p) == digest for p in candidates):
            raise ValueError(f"Outdated tolerance report input {path}")
    fpc_wc = new["fpc_screen"]["continuous_wc_screened_lower_bound_mm"]
    if fpc_wc is None or fpc_wc <= 0:
        raise ValueError("FPC local continuous geometry has no positive inherited WC screen")
    stop = read(run / "R2_1_STOP_TERMINAL_CCD.json")
    width = lambda t: [t["seal"]["r2_cases"][name]["squeeze_pct"]["wc"] for name in (
        "generic_cnc_dry", "requested_precision_cnc_swell_sensitivity")]
    stock = lambda t: t["contact"]["independent_untrimmed_pad_sequence_mm"]["wc"][0]
    stop_wc = lambda t: {side: {name: end["conservative_translation_margin_mm"]["wc"][0]
                               for name, end in case["endpoints"].items()}
                         for side, case in t["stop_native_and_WC"].items()}
    with (run / "mass/R2_A0_QTY1_COST_LEDGER.csv").open(encoding="utf-8-sig") as ledger:
        bom_count = sum(1 for _ in ledger) - 1
    out = {
        "status": "NOT FOR FAB / NOT FROZEN", "research_endpoint": "P05",
        "baseline_commit": BASE, "baseline_package_sha256": BASE_ZIP_SHA,
        "supplier_archive_sha256": SUPPLIER_SHA, "native": audit, "protected_scope": constraints,
        "seal": {"R2_and_R2_1_squeeze_cnc_dry_and_requested_precision_wet_pct": [width(old), width(new)],
                 "R2_1_generic_swell_max_fill_with_root_debit_pct":
                     new["seal"]["r2_cases"]["generic_cnc_swell_sensitivity"]["fill_pct_with_root_radius_debit"]["wc"][1],
                 "matched_ring_selection_min_window_mm": new["seal"]["matched_ring_selection"]["min_envelope_width_mm"]},
        "DET": {"R2_and_R2_1_stock_independent_pad_min_mm": [stock(old), stock(new)],
                "R2_1_with_additional_differential_dispersion_min_mm":
                    new["contact"]["independent_sequence_with_additional_axial_sensitivity_mm"]["wc"][0],
                "R2_1_guarded_make_break_mm": new["contact"]["complete_lateral_budget"]
                    ["guarded_full_sweep_measurement_requirement"]["direct_make_and_break_guarded_mm"],
                "stock_untrimmed_windows": new["contact"]["available_uncorrelated_stroke_cases"]},
        "lateral": new["contact"]["complete_lateral_budget"],
        "FPC": {"R2_and_R2_1_sampled_net_WC_mm": [old["fpc_screen"]["gap_mm"]["wc"][0],
                                                new["fpc_screen"]["gap_mm"]["wc"][0]],
                "R2_1_certified_continuous_local_WC_lower_mm": fpc_wc},
        "stop": {"R2_and_R2_1_generic_wc_minima_mm": [stop_wc(old), stop_wc(new)],
                 "R2_1_conditional_assembled_angle_envelope_deg": stop["angle_ABS_overtravel_limits_deg"],
                 "status": "BLOCKED_SUPPLIER_OR_PHYSICAL_QUALIFICATION"},
        "mass_cost": {"data": "mass/R2_MASS_COST_SUMMARY.json",
                      "reused": book["incremental_readback"]["inherited_instance_rows"],
                      "recomputed": book["incremental_readback"]["recomputed_instance_rows"],
                      "BOM_row_count": bom_count},
        "release_gates": "BLOCKED.csv",
    }
    write(run / "R2_1_CLOSURE_EVIDENCE.json", out)


def package(base, run, output):
    manifest = baseline_manifest(base)
    verify_zip(ROOT / BASE_ZIP, expected=BASE_ZIP_SHA, count=1155)
    verify_zip(ROOT / "gemini_original" / GEMINI_NAME, expected=GEMINI_SHA, count=8)
    source = ROOT / "supplier_evidence" / SUPPLIER_ZIP
    receipt = verify_zip(source, expected=SUPPLIER_SHA, count=5)
    with ZipFile(source) as archive:
        receipt["original_manifest"] = parse_manifest(archive.read("SHA256SUMS.txt"))
    receipt["supplier_assertion_scope"] = "Byte preservation and internal manifest integrity"
    write(ROOT / "supplier_evidence" / "IMPORT_RECEIPT.json", receipt)

    audit = check_nominal(base, run, manifest)
    inherited, constraints = preserve_contract(base, run)
    current_icd(inherited, read(ROOT / "ssot/R2_INTERFACE_INPUTS.json"))
    closure_record(base, run, audit, constraints)
    registry = {}
    for name in ("README.md", "BLOCKED.csv", "requirements.txt"):
        register(registry, name, ROOT / name)
    for name in ("cad_scad", "ssot", "tools", "docs", "upstream_evidence", "supplier_evidence", "gemini_original"):
        for rel, path in iter_files(ROOT / name):
            register(registry, f"{name}/{rel}", path)
    register(registry, "gemini_original/SHA256SUMS.txt", ROOT / "gemini_original/SHA256SUMS.txt")
    register(registry, "upstream_evidence/R2_EXECUTION_SUMMARY.json", base / "R2_EXECUTION_SUMMARY.json")
    register(registry, "upstream_evidence/R2_FEATURE_TOLERANCE_AND_READBACK.json",
             base / "R2_FEATURE_TOLERANCE_AND_READBACK.json")
    for name, path in iter_files(run):
        register(registry, name, path)

    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="p05-final-", dir=output) as tmp:
        stage = Path(tmp)
        register(registry, "R2_to_R2.1_CAD.patch", cad_patch(base, stage))
        unique_names([*registry, "SHA256SUMS.txt"])
        stage_zip = stage / NAME
        with ZipFile(stage_zip, "w", compression=ZIP_DEFLATED, compresslevel=9) as archive:
            index = []
            for name, source in sorted(registry.items()):
                data = source.read_bytes() if isinstance(source, Path) else source
                info = ZipInfo(name, ZIP_DATE)
                info.compress_type = ZIP_DEFLATED
                archive.writestr(info, data, compresslevel=9)
                index.append(f"{hashlib.sha256(data).hexdigest()}  {name}\n")
            archive.writestr("SHA256SUMS.txt", "".join(index))
        verified = verify_zip(stage_zip, count=len(registry))
        stage_zip.replace(output / NAME)
    write(output / "FINAL_PACKAGE_INTEGRITY.json", verified | audit)
    (output / "FINAL_SHA256SUMS.txt").write_text(f"{verified['sha256']}  {NAME}\n", encoding="ascii", newline="\n")
    print(json_bytes(verified).decode(), end="")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("base", "run", "out"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    package(args.base, args.run, args.out)
