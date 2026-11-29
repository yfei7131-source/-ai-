"""Compute CAD deltas, dimensional catalog, and the decision record from actual exports."""
import argparse
import csv
from pathlib import Path

from trimesh.collision import CollisionManager

from fpc_material import PROJECT, write_json
from verify_fit import LIMIT, clash, load, pose, read, station

MAIN_NAMES = {f"{v}_R{a:02d}_L{a:02d}" for v in ("A0","A1","A2") for a in (0,45,90)}

# Engineering density assumptions, g/cm3. Parts with a vendor-specified mass are listed separately.
DENSITIES = {
    "FPC_DYN_FLEX": 2.40, "FPC_FIX_ANCHOR": 1.40, "FPC_MOV_ANCHOR": 1.40,
    "FPC_CASSETTE": 1.18, "HNG_PIN": 7.90, "CONN_8P_PINS": 8.45, "CONN_8P": 1.16,
    "HALO_LOCK": 7.90, "ORING_8P_RING": 1.18, "ORING_LID": 1.18,
    "PORT_CARRIER": 1.38, "PORT_LEG_FLANGE": 1.38, "PORT_BAND_FLANGE": 1.38,
    "PORT_LEG_TARGET": 1.85, "PORT_BAND_TARGET": 1.85, "PORT_TARGET_PADS": 8.45,
    "PORT_BLANK": 1.38, "SHL_TMP": 1.18, "LEG_BAT_SHL": 1.18,
    "NECK_ARM": 1.18, "NECK_TRAY": 1.18, "NECK_LID": 1.18,
    "NECK_HARNESS": 2.1, "NECK_PROTECTION_BOARD": 1.85, "NECK_BOARD_ENVELOPES": 1.75,
    "NECK_CELL_LEADS": 2.10, "NECK_CELL_TABS": 3.5, "NECK_CELL_SUPPORT": .35, "NECK_FASTENERS": 7.9,
}


def is_type(name, type_id):
    return name in (type_id, type_id+"_R", type_id+"_L")


def mass(name, item):
    if name == "NECK_CELL":
        return 12.1
    density = next((density for key, density in DENSITIES.items() if is_type(name,key)), None)
    if density is None:
        return None
    return item["mesh_mm3"]*density/1000


def cantilever(length, thickness, width, displacement, modulus):
    moment = width*thickness**3/12
    load_n = 3*modulus*moment*displacement/length**3
    root_stress_mpa = 6*load_n*length/(width*thickness**2)
    return {"assumed_free_length_mm":length,"section_mm":[thickness,width],
            "assumed_y_travel_mm":displacement,"assumed_modulus_MPa":modulus,
            "ideal_force_N":load_n,"ideal_root_stress_MPa":root_stress_mpa}


def mechanism_checks(base, out):
    results = {"stop_vs_leaf":[], "cover_and_snap":[], "neck_latch":[],
               "strength_screen_unmodified_stop":read(base/"STOP_STRENGTH_SCREEN.json")}
    for side in "RL":
        name = f"HNG_STOP_{side}"
        stator = load(out/"stl/parts"/f"{name}.stl")
        rotor_name = f"HNG_MOV_{side}"
        rotor = load(out/"stl/parts"/f"{rotor_name}.stl")
        fixed = CollisionManager()
        fixed.add_object("stator",stator)
        for a in (-1,-.25,0,.25,45,89.75,90,90.25,91):
            tf = pose(f"hinge_{side}",a)
            overlap = clash(station(out,name,"fixed",0),station(out,rotor_name,f"hinge_{side}",a))
            clearance = 0.0 if overlap > LIMIT else fixed.min_distance_single(rotor,transform=tf)
            results["stop_vs_leaf"].append({"side":side, "degrees":a, "intersection_mm3":overlap,
                                            "mesh_gap_mm":float(clearance)})
        for a,b in (("SHL_TMP","LID_TMP"),("LID_TMP","SNAP_LATCH"),
                    ("SHL_TMP","SNAP_LATCH"),("ORING_LID","SNAP_LATCH"),
                    ("PORT_CARRIER","ORING_8P_RING"),("ORING_8P_RING","PORT_BAND_FLANGE")):
            first, second = f"{a}_{side}",f"{b}_{side}"
            actual = clash(station(out,first,"fixed",0),station(out,second,"fixed",0))
            results["cover_and_snap"].append({"side":side,"parts":[first,second],"intersection_mm3":actual})
        tooth = f"HALO_LOCK_{side}"
        tongue = f"PORT_BAND_FLANGE_{side}"
        tests = []
        for offset in (0,.08,.16,.32,.64,1.0,1.4):
            contact = clash(station(out,tooth,"fixed",0),station(out,tongue,"fixed",0,(offset,0,0)))
            tests.append({"withdrawal_along_x_mm":offset,"positive_engagement_mm3":contact})
        results["neck_latch"].append({"side":side,"axial_engagement_screen":tests,
            "interpretation":"Positive overlap on extraction identifies geometric engagement with the undeformed latch. "
                             "Release force, retention, side loading, snap fatigue and gasket reaction need proof."})
    results["cover_snap_load_screen"] = {
        "same_as_inherited_geometry":True,
        "force_sensitivity": [cantilever(2.65,.25,.64,d,e) for d in (.10,.20,.35) for e in (2200.,193000.)],
        "assumptions":"Unreconciled polymer and steel modulus brackets; clamp and root details unqualified.",
        "force_life_status":"BLOCKED",
    }
    results["neck_lock_load_screen"] = {
        "pogo_midstroke_reaction_N_per_active_port":8*.050*9.80665,
        "total_midstroke_reaction_N":{"RIGHT_ONLY":8*.050*9.80665,"DUAL":16*.050*9.80665},
        "assumed_ideal_flex_snapshot":cantilever(1.64,.40,.86,.35,193000.),
        "elastic_interpretation":"Current short tooth and keeper are geometric retention only. "
                                 "The elastic deflection screen does not support a flex-to-release claim.",
        "additional_loads":"Seal reaction, vibration, pull-off, retention and release kinematics require evidence.",
        "load_and_actuation_status":"BLOCKED",
    }
    return results


def generate(args):
    out, base = args.out, args.base
    old_parts = read(base/"PART_AUDIT.json")
    new_parts = read(out/"PART_AUDIT.json")
    assemblies = read(out/"ASSEMBLY_AUDIT.json")
    old_assemblies = read(base/"ASSEMBLY_AUDIT.json")
    inter = read(out/"INTERFERENCE.json")
    model = read(PROJECT/"ssot/FPC_MATERIAL_MOTION.json")
    dev = read(out/"FPC_NATIVE_SURFACE.json")
    fpc = read(out/"FPC_CLEARANCE.json")
    env = read(out/"ENVIRONMENT_AND_POWER.json")
    gemini = read(args.gemini/"P05.04_WP4_INTERFACE_ICD_CANDIDATE.json")
    assembly_summary = {}
    for name, entry in assemblies.items():
        m = entry.get("mesh", {})
        old = old_assemblies.get(name,{}).get("mesh",{})
        a = inter.get(name, {})
        assembly_summary[name] = {"valid_native_stl":entry["accepted"],"native_diagnostics":entry["diagnostics"],
                                  "instances":len(entry["instances"]), "degenerate_faces":m.get("degenerate_facets"),
                                  "non_manifold_edges":m.get("non_manifold_edges"),
                                  "non_manifold_vertices":m.get("non_manifold_vertices"),
                                  "before_volume_mm3":old.get("signed_volume_mm3"),
                                  "after_volume_mm3":m.get("signed_volume_mm3"),
                                  "paired_interference_new_or_increased":len(a.get("positive_new_or_increased",[])),
                                  "paired_interference_inherited_or_reduced":len(a.get("positive_inherited_or_reduced",[])),
                                  "solid_sha256":m.get("sha256")}
    fpc_summary = {key:model[key] for key in (
        "length_mm", "max_length_error_mm", "neutral_edge_material_length_delta_mm",
        "gaussian_curvature_per_mm2","min_radius_mm","max_solid_radius_mm",
        "peak_copper_bending_strain_percent","peak_copper_strain_percent_at_0_003mm_neutral_axis_uncertainty")}
    fpc_summary.update({"before_reported_local_edge_center_length_delta_percent_approx":65,
        "baseline_fpc_evidence":"WP2+WP3 FPC_MOTION_AUDIT.json and BEFORE_AFTER_QUANTITATIVE.json",
        "native_pose_count":len(dev["native_states"]),
        "max_native_polyline_chord_shortfall_mm":max(abs(row["neutral_polyline_length_mm"]-model["length_mm"])
                                                       for row in dev["native_states"]),
        "native_pose_valid_count":sum(row["native_accepted"] for row in dev["native_states"]),
        "max_native_vertex_error_mm":max(row["native_vertex_max_delta_mm"] for row in dev["native_states"]),
        "min_clearance_by_side_mm":{side:item["minima"][0] for side,item in fpc.items()},
        "fpc_contact_parts_by_side":{side:sorted(item["contact_screen"]) for side,item in fpc.items()}})
    write_json(out/"BEFORE_AFTER_QUANTITATIVE.json",{
        "status":"NOT FOR FAB", "original_commit":"1f1884726044d0d1ff5012e5d57e06011207c137",
        "parts":{"count":len(new_parts), "baseline_count":len(old_parts),
                 "inherited_mesh_byte_identical":sum(r["inherited"] for r in new_parts.values()),
                 "rerendered":sum(not r["inherited"] for r in new_parts.values()),
                 "native_or_hash_inherited_accepted":sum(r["accepted"] for r in new_parts.values()),
                 "failed":sorted(name for name,v in new_parts.items() if not v["accepted"]),
                 "new_part_ids":sorted(set(new_parts)-old_parts.keys())},
        "fpc":fpc_summary,
        "connector":{"old_insulator_yz_mm":gemini["connector_selection"]["body_envelope_xyz_mm"][1:],
                     "new_actual_insulator_yz_mm":list(new_parts["CONN_8P_R"]["size_mm"][1:]),
                     "old_det_recess_mm":.300, "new_det_recess_mm":env["connector_height_mm"]["nominal_recess_for_det_order_mm"],
                     "free_work_fully_compressed_mm":[env["connector_height_mm"][x] for x in
                                                     ("free","working","fully_compressed")]},
        "assemblies":assembly_summary,
        "main_valid_native_stl":sum(v["valid_native_stl"] for k,v in assembly_summary.items() if k in MAIN_NAMES),
        "main_pose_count":sum(k in MAIN_NAMES for k in assembly_summary),
    })

    keep = ["id","inherited","volume_before_mm3","volume_after_mm3","delta_mm3",
            "mesh_sha256","min_x","min_y","min_z","max_x","max_y","max_z",
            "density_screen_g_cm3","part_mass_screen_g"]
    with (PROJECT/"ssot/PART_GEOMETRY.csv").open("w",encoding="utf-8",newline="") as dst:
        writer = csv.DictWriter(dst,fieldnames=keep,lineterminator="\n")
        writer.writeheader()
        for name,item in sorted(new_parts.items()):
            ci = old_parts.get(name,{}).get("mesh_mm3")
            mesh = load(out/item["stl"])
            start,end = mesh.bounds
            writer.writerow(dict(zip(keep,[name,item["inherited"],ci,item["mesh_mm3"],item["mesh_mm3"]-(ci or 0),
                              item["mesh_sha256"],*start,*end,
                              next((d for k,d in DENSITIES.items() if is_type(name,k)),None),mass(name,item)],strict=True)))

    base_case = "A1_R00_L00"
    dual = {item["id"] for item in assemblies[base_case]["instances"]}
    right = {item["id"] for item in assemblies[base_case+"_RIGHT_ONLY"]["instances"]}
    dual_attached = {item["id"] for item in assemblies[base_case+"_NECK_DUAL"]["instances"]}
    right_attached = {item["id"] for item in assemblies[base_case+"_NECK_RIGHT_ONLY"]["instances"]}
    old_active = [k for k in old_parts if mass(k,old_parts[k]) is not None]
    old_local = sum(mass(k,old_parts[k]) for k in old_active)
    def subtotal(ids):
        return sum(mass(k,new_parts[k]) or 0. for k in ids)
    write_json(out/"MASS_AND_COST_DELTA.json",{
        "status":"ESTIMATES_ONLY / NOT FOR FAB",
        "measured_volume_input":"stl/parts. Densities are explicit engineering estimates; no physical weigh-in.",
        "reference_subset_legacy_g":old_local,
        "glass_side_dual_new_subset_g":subtotal(dual),
        "glass_side_right_only_new_subset_g":subtotal(right),
        "glass_side_dual_delta_g":subtotal(dual)-old_local,
        "glass_side_right_only_delta_g":subtotal(right)-old_local,
        "accessory_dual_g":subtotal(dual_attached-dual),
        "accessory_right_only_g":subtotal(right_attached-right),
        "change_at_wearer_with_dual_accessory_g":subtotal(dual_attached)-subtotal(dual),
        "change_at_wearer_with_right_accessory_g":subtotal(right_attached)-subtotal(right),
        "accessory_baseline_gemini_estimate_g":28.1,
        "cost_reference":"Gemini WP4 quantity-one historical estimate; not a fresh quote.",
        "cost_one_855_historical_usd":9.20,"archived_fx_cny_usd":7.2,
        "increment_right_active_to_dual_header_only_cny":66.24,
        "cost_after_inherited_right_only_cny_before_integration_mechanics":2976.16,
        "cost_after_inherited_dual_cny_before_integration_mechanics":3042.40,
        "new_mechanical_and_pack_cost_delta_cny":None,
        "body_g_limit":50,"a0_qty1_limit_cny":3000,
        "mass_gate":"BLOCKED: the complete A0/A1/A2 assembly has no weighed and reconciled BOM.",
        "cost_gate":"BLOCKED: seals, fixtures, BMS, verified high-rate battery and pack finishing lack qualified pricing.",
    })
    write_json(out/"WP3_MECHANICAL_READBACK.json",mechanism_checks(base,out))
    print("main native assemblies:",sum(v["valid_native_stl"] for k,v in assembly_summary.items() if k in MAIN_NAMES),
          "/9; complete geometry verification is recorded independently of physical qualification.")


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--base",required=True,type=Path)
    p.add_argument("--gemini",required=True,type=Path)
    p.add_argument("--out",required=True,type=Path)
    generate(p.parse_args())
