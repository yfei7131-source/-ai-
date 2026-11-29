#!/usr/bin/env python3
"""Build and check the WP2+WP3 engineering delivery with its measured CAD manifest."""
import argparse
import csv
import hashlib
import json
from pathlib import Path, PurePosixPath
import tempfile
import zipfile

import numpy as np

ROOT=Path(__file__).resolve().parents[1]
NAME="ZYD_HALO_P05.04_WP2_WP3_Engineering_Package.zip"
MANIFEST="SHA256SUMS.txt"


def checksum(data):
    return hashlib.sha256(data).hexdigest()


def json_to(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,indent=2,allow_nan=False,ensure_ascii=False)+"\n",encoding="utf-8",newline="\n")


def json_from(path):
    return json.loads(path.read_bytes())


def baseline_path_change(icd):
    t,w=np.polynomial.legendre.leggauss(48)
    t=(1+t[:,None])/2
    result={}
    for side in "RL":
        lengths={}
        for angle,record in icd["fpc_control_points_by_angle"].items():
            points=np.asarray(record[f"fpc_control_points_{side}_mm"])
            diff=np.diff(points,axis=0)
            v=3*((1-t)**2*diff[0]+2*(1-t)*t*diff[1]+t*t*diff[2])
            lengths[angle]=float(np.linalg.norm(v,axis=1)@w/2)
        result[side]={"lengths_mm":lengths,
                      "variation_open_to_closed_pct":100*(lengths["90"]/lengths["0"]-1)}
    return result


def publish_data(validation,wp1,coord,out):
    summary=json_from(validation/"WP2_WP3_EXECUTION_SUMMARY.json")
    current=json_from(validation/"PART_AUDIT.json")
    pre=json_from(wp1/"ssot/P05.04_SHARED_ICD_v1.0.json")
    reference=json_from(coord/"P05.04_SHARED_ICD_v1.1_CANDIDATE.json")
    model=json_from(ROOT/"ssot/FPC_PATH_SSOT.json")
    masters=json_from(validation/"ASSEMBLY_AUDIT.json")
    actual_native=json_from(validation/"FPC_NATIVE_SURFACE_AUDIT.json")
    fpc_motion=json_from(validation/"FPC_MOTION_AUDIT.json")
    stops=json_from(validation/"STOP_CONTACT_AUDIT.json")
    fit=json_from(validation/"WP3_TARGETED_INTERFACE_FIT.json")
    cell=[]
    for pid,v in current.items():
        before=pre["parts"][pid]
        after_bounds=before["bounds_mm"] if v["inherited"] else v["native"]["mesh"]["bounds_mm"]
        cell.append({
            "part_id":pid,"inherited_exact_wp1_stl":v["inherited"],"mesh":v["stl"],
            "mesh_sha256":v["mesh_sha256"],"source_sha256":v["source_sha256"],
            "bounds_open_mm":after_bounds,"size_mm":v["size_mm"],
            "volume_mm3":v["mesh_mm3"],"wp1_volume_mm3":before["signed_volume_mm3"],
            "volume_delta_mm3":v["mesh_mm3"]-before["signed_volume_mm3"],
        })

    density_g_mm3=.00775
    stop_system_delta=sum(r["volume_delta_mm3"] for r in cell
                          if r["part_id"].startswith(("HNG_FIX","HNG_STOP","HNG_MOV")))
    baseline_changes=baseline_path_change(pre)
    fpc_bounds={s:[np.min([r["sampled_surface_bounds_mm"][0] for r in fpc_motion if r["side"]==s],axis=0).tolist(),
                   np.max([r["sampled_surface_bounds_mm"][1] for r in fpc_motion if r["side"]==s],axis=0).tolist()]
                for s in "RL"}
    pass_blocked={
        "FPC_LAMINATE_AND_FATIGUE":"BLOCKED",
        "FPC_LOCAL_EDGE_METRIC_AND_REAL_STRAIN":"BLOCKED",
        "CONTINUOUS_MIXED_FOLD_PAIR_CCD":"BLOCKED",
        "STOP_MATERIAL_FEA_FIXATION_AND_ABUSE_TEST":"BLOCKED",
        "COVER_GASKET_MATERIAL_ENVIRONMENT_AND_IP65":"BLOCKED",
        "SNAP_RETENTION_LOAD_AND_CYCLE_LIFE":"BLOCKED",
        "POGO_SKU_DIMENSIONS_AND_8PIN_FINAL_GROOVE":"BLOCKED",
        "WP4_PINOUT_POWER_CONFLICT_IN_COORDINATION_CANDIDATE":"BLOCKED",
        "BUDGET_A0_CASH_3000_AND_BODY_50G":"BLOCKED",
        "FORMAL_ICD_RELEASE":"BLOCKED",
    }
    if summary["assembly_warnings"] or any(summary["assembly_degenerate_facets"].values()):
        pass_blocked["COMBINED_CGAL_MESH_WARNINGS"]="BLOCKED"
    if fit["stop_vs_other_stock"]:
        pass_blocked["HINGE_STOP_TO_ADJACENT_SHELL"]="BLOCKED"
    if summary["fpc_sampled_collision_count"] or summary["minimum_fpc_vs_hardware_clearance_mm"]<.30:
        pass_blocked["FPC_SAMPLED_CLEARANCE"]="BLOCKED"
    by_variant={}
    for k,state in masters.items():
        old_pose=pre["poses"][k]
        a=old_pose["fold_angle_left_deg"]
        entries=[]
        for i in old_pose["component_preserving_instances"]:
            row=dict(i)
            pid=row["part_id"]
            dynamic=pid.startswith("FPC_DYN_FLEX_")
            row["mesh"]=actual_native[f"{pid[-1]}_{a:02}"]["path"] if dynamic else current[pid]["stl"]
            row["mesh_sha256"]=(
                actual_native[f"{pid[-1]}_{a:02}"]["native"]["mesh"]["sha256"] if dynamic else current[pid]["mesh_sha256"]
            )
            row.pop("native_at_pose_sha256",None)
            row.pop("native_at_pose_accepted",None)
            entries.append(row)
        mesh=(Path("stl/master")/(k+".stl")).as_posix()
        by_variant[k]={"fold_angle_deg_both":a,"component_preserving_instances":entries,
                       "mesh":mesh,"sha256":state["mesh"]["sha256"],"warnings":state["warnings"],
                       "degenerate_faces":state["mesh"]["degenerate_facets"]}

    target=out/"ssot"
    target.mkdir(parents=True,exist_ok=True)
    with (target/"CAD_PARTS_BEFORE_AFTER.csv").open("w",encoding="utf-8",newline="") as f:
        table=csv.DictWriter(f,cell[0].keys(),lineterminator="\n")
        table.writeheader()
        table.writerows(cell)
    icd={
        "schema_version":"P05.04_SHARED_ICD_v1.2_CANDIDATE",
        "release_status":"NOT FOR FAB / CANDIDATE / NOT FROZEN",
        "baseline_commit":reference["baseline"]["wp1_commit_sha"],
        "coordination_package_sha256":"5da466f1f3f5dde524552565ce66f27b165ae8c29987c823e502b26adfbbcd40",
        "hard_constraints":{**reference["hard_constraints"],"integration_target":"Apple-class integration"},
        "coordinate_system":reference["coordinate_system"],
        "hinge_datum":model["sides"],
        "hinge_choice":{"right_axis":model["axis_unit"],"left_axis":model["axis_unit"],
            "reason":"Sampled cross-temple overlap on mirrored branch using native WP1 meshes. See AXIS_COMPARISON.json.",
            "same_cant_retained":True,"pin_diameter_mm":1,"bore_diameter_mm":1.05},
        "fpc":{"model":"ssot/FPC_PATH_SSOT.json",
            "model_sha256":checksum((ROOT/"ssot/FPC_PATH_SSOT.json").read_bytes()),
            "length_mm":model["neutral_length_mm"],"width_mm":model["width_mm"],"thickness_mm":model["thickness_mm"],
            "swept_bounds_world_mm_0p25deg":fpc_bounds,"wp1_centerline_readback":baseline_changes,
            "sampled_min_radius_mm":summary["min_fpc_radius_mm"],
            "sampled_min_clearance_mm":summary["minimum_fpc_vs_hardware_clearance_mm"],
            "max_modelled_local_edge_length_relative_change":summary["max_local_fpc_edge_length_relative_change"],
            "laminate_status":"BLOCKED_REAL_LAMINATE_DEVELOPABILITY_AND_FATIGUE"},
        "stop_cover_and_mechanical_features":summary["scad_geometry_parameters"],
        "stop_pair_contact_at_boundaries":[x for x in stops if x["angle_deg"] in [-1,0,90,91]],
        "hinge_hardware_volume_increment_mm3":stop_system_delta,
        "estimated_steel_volume_only_mass_increment_g":stop_system_delta*density_g_mm3,
        "connector_8pin":{
            "housing_nominal_R_mm":reference["connector_8pin_interface_wp4"]["wp1_housing_bounds_R_mm"],
            "reserved_overall_x_mm":[83.2,87.45],"reserved_housing_extent_yz_mm":[4,6],
            "studies":"1.27 mm 2x4 candidate, maximum nominal 0.68 mm barrel. Pending actual Gemini SKU confirmation.",
            "power_functions":"Inherited WP4 power/charge functions retained; this CAD carries forward native WP1 electrical envelope geometry.",
            "unreleased_pinout_candidates":"v1.1 marks Pin1/2 VBUS and Pin8 BAT_ID, while pre-engineering WP4 marks Pin1/2 VBAT_EXT and Pin8 VBUS. WP2/WP3 do not adopt either disputed mapping.",
            "guide_relief":{"diameter_mm":1.0,"axis_xyz":[1,0,0],"z_centers_mm":[-3.55,3.55],
                "nominal_free_gap_to_connector_z_mm":.05},
            "cover_gasket_and_8pin_gasket":"Independent parts. 8-Pin final sealing sizes remain blocked on vendor interface.",
        },
        "parts":cell,"poses":by_variant,"blockers":pass_blocked,
    }
    # FPC controls belong only in their canonical SSOT. This ICD binds their datums and transforms.
    for s in "RL":
        icd["hinge_datum"][s]={k:v for k,v in model["sides"][s].items() if k!="control_points_mm"}
    json_to(target/"P05.04_SHARED_ICD_v1.2_CANDIDATE.json",icd)
    json_to(out/"BEFORE_AFTER_QUANTITATIVE.json",{
        "wp1_baseline_commit":reference["baseline"]["wp1_commit_sha"],"wp1_warnings":18,
        "wp1_flat_pose_degenerate_facets":4,"wp1_fpc":baseline_changes,
        "final_summary":summary,"wp3_key_and_stock_fit":fit,"statuses":pass_blocked,
    })
    return icd


def check_package(bundle):
    with zipfile.ZipFile(bundle) as z:
        names=z.namelist()
        if len(set(n.casefold() for n in names))!=len(names) or z.testzip() is not None:
            raise ValueError("Package CRC or filename collision")
        sums={}
        for line in z.read(MANIFEST).decode().splitlines():
            h,name=line.split("  ",1)
            file=PurePosixPath(name)
            if file.is_absolute() or ".." in file.parts or name in sums:
                raise ValueError(f"Invalid manifest file {name}")
            sums[name]=h
        if set(names)-{MANIFEST}!=set(sums):
            raise ValueError("SHA manifest inventory mismatch")
        for file,h in sums.items():
            if checksum(z.read(file))!=h:
                raise ValueError(f"Package hash mismatch {file}")
        icd=json.loads(z.read("ssot/P05.04_SHARED_ICD_v1.2_CANDIDATE.json"))
        summary=json.loads(z.read("WP2_WP3_EXECUTION_SUMMARY.json"))
        assert len(icd["parts"])==98 and len(icd["poses"])==9
        assert summary["fpc_solid_export_count"]==182
        assert len([n for n in sums if n.startswith("stl/fpc_pose/") and n.endswith(".stl")])==182
        assert len([n for n in sums if n.startswith("stl/parts/") and n.endswith(".stl")])==98
        for part in icd["parts"]:
            assert sums[part["mesh"]]==part["mesh_sha256"]
        for pose in icd["poses"].values():
            assert sums[pose["mesh"]]==pose["sha256"]
            for part in pose["component_preserving_instances"]:
                assert sums[part["mesh"]]==part["mesh_sha256"]
        assert sums[icd["fpc"]["model"]]==icd["fpc"]["model_sha256"]
        return {"name":bundle.name,"sha256":checksum(bundle.read_bytes()),"bytes":bundle.stat().st_size,
                "members":len(names),"checked_members":len(sums),"summary":summary}


def build(bundle,validation,baseline,evidence):
    payloads={}
    for folder in ("cad_scad","ssot","tools","solver_inputs"):
        for file in (ROOT/folder).rglob("*"):
            if file.is_file() and "__pycache__" not in file.parts:
                payloads[file.relative_to(ROOT).as_posix()]=file
    for file in ROOT.iterdir():
        if file.is_file() and file.suffix in (".md",".txt",".patch"):
            payloads[file.name]=file
    for file in validation.rglob("*"):
        if file.is_file() and "__pycache__" not in file.parts:
            target=file.relative_to(validation).as_posix()
            if target in payloads:
                if payloads[target].read_bytes()!=file.read_bytes():
                    raise ValueError(f"Snapshot conflict at {target}")
            else:
                payloads[target]=file
    for file in baseline.rglob("*"):
        if file.is_file() and file.suffix in (".log",".json"):
            payloads["baseline_regression/"+file.relative_to(baseline).as_posix()]=file
    for file in evidence:
        payloads["evidence/"+file.name]=file
    if bundle.exists():
        raise FileExistsError(bundle)
    with tempfile.TemporaryDirectory(dir=bundle.parent,prefix="wp23-package-") as tmp:
        candidate=Path(tmp)/bundle.name
        checks=[]
        with zipfile.ZipFile(candidate,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=8) as z:
            for name,source in sorted(payloads.items()):
                data=source.read_bytes()
                z.writestr(name,data)
                checks.append(f"{checksum(data)}  {name}")
            z.writestr(MANIFEST,"\n".join(checks)+"\n")
        verified=check_package(candidate)
        candidate.rename(bundle)
    return verified


def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="cmd",required=True)
    output=sub.add_parser("publish-data")
    for flag in ("validation","wp1","coord","out"):
        output.add_argument("--"+flag,type=Path,required=True)
    create=sub.add_parser("build")
    create.add_argument("bundle",type=Path)
    create.add_argument("--validation",type=Path,required=True)
    create.add_argument("--baseline",type=Path,required=True)
    create.add_argument("--evidence",type=Path,nargs="*",default=[])
    verify=sub.add_parser("verify")
    verify.add_argument("bundle",type=Path)
    args=p.parse_args()
    if args.cmd=="publish-data":
        print(publish_data(args.validation,args.wp1,args.coord,args.out)["release_status"])
        return
    result=(build(args.bundle,args.validation,args.baseline,args.evidence)
            if args.cmd=="build" else check_package(args.bundle))
    print(json.dumps(result,indent=2))


if __name__=="__main__":
    main()
