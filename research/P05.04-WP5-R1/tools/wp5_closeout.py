"""Build the measured WP5 dimensional and contact record, and inherit ICD constraints."""
import argparse
import csv
from itertools import combinations
from pathlib import Path

import numpy as np

from compile_wp5 import ROOT, read, sha, write
from neck_trajectory import LIFT, PHASES, Trajectory
from wp5_mesh import IDENTITY, VOLUME_MM3, AXIS, MeshLibrary, intersection, rigid_pose, triangle_query

BASE_COMMIT="b1de2bfa139dc5323bbb269958bb76528cd9e3ed"


def nominal_poses(out):
    records=read(out/"ASSEMBLY_AUDIT.json")
    echo=read(out/"ASSEMBLY_DEFINES_READBACK.json")
    lib=MeshLibrary(out)
    placed=read(out/"POSED_COMPONENT_STL_INDEX.json")
    audit={}
    transforms={}
    for name,rec in records.items():
        defs=rec["configuration"]
        assert rec["instances"]==echo[name]["instances"],name
        assert defs==echo[name]["configuration"],name
        matrices={}
        station=lib.scene(rec["instances"])
        actual={}
        band=defs["BAND_ATTACHED"]
        pos=tuple(defs.get(k,0.) for k in ("WP5_LOCK_LIFT_MM","LEG_SLIDE_MM",
                                        "WP5_LEG_DROP_MM","WP5_BAND_DRAW_MM","WP5_R1_ADJUSTER_DRAW_MM"))
        motion=Trajectory(("fixed_key_pose",band,pos,pos),station,lib)
        for item in rec["instances"]:
            k=item["id"]
            component=station[k]
            angle=defs.get("FOLD_ANGLE_"+(component.side or "R"),0)
            if component.flex:
                matrices[k]={"kind":"fpc_material_boundary","angle_deg":angle}
            else:
                R,t=rigid_pose(component.side,angle) if component.side else (IDENTITY,np.zeros(3))
                full=np.eye(4)
                full[:3,:3]=R
                full[:3,3]=t+R@component.offset
                matrices[k]=full.tolist()
            if pos[1] or pos[3]:
                actual[k]=motion.at(k,0.)
            else:
                actual[k]=component.at(angle)
        positive=[]
        for a,b in combinations(actual,2):
            overlap=intersection(actual[a],actual[b])
            if overlap>VOLUME_MM3:
                positive.append({"a":a,"b":b,"intersection_mm3":overlap})
        m=rec.get("mesh",{})
        accepted=rec["accepted"]
        if accepted:
            digest=sha(out/rec["stl"])
            assert digest==m["sha256"]
        shape_artifact=placed[name]
        assert sha(out/shape_artifact["stl"])==shape_artifact["sha256"]
        audit[name]={"parts":len(rec["instances"]),"native_merge_accepted":accepted,
                     "placed_component_STL_accepted":shape_artifact["passed_each_component_mesh_integrity"],
                     "placed_component_STL":shape_artifact["stl"],
                     "placed_component_stl_sha256":shape_artifact["sha256"],
                     "merge_execution":rec.get("native_merge_execution_status"),
                     "verified_merge_equivalence":rec.get("equivalent_verified_merge"),
                     "native_diagnostics":rec["diagnostics"],"degenerate_facets":m.get("degenerate_facets"),
                     "native_non_manifold_edges":m.get("non_manifold_edges"),
                     "solid_volume_mm3":m.get("signed_volume_mm3"),
                     "solid_sha256":m.get("sha256"),"positive_pair_witnesses":positive}
        transforms[name]={"configuration":defs,"part_transforms":matrices}
    write(out/"KEY_POSE_VERIFICATION.json",audit)
    write(ROOT/"ssot"/"WP5_POSE_MATRICES.json",transforms)
    return audit


def interface_rows(base,out):
    old,new=MeshLibrary(base),MeshLibrary(out)
    prior=read(base/"ENVIRONMENT_AND_POWER.json")["connector_height_mm"]
    keepers=[]
    stops=[]
    for side in "RL":
        get=lambda lib,n: lib.get(n+"_"+side)
        lock=get(new,"HALO_LOCK")
        target=get(new,"PORT_BAND_FLANGE")
        locator=get(new,"HALO_GUIDE")
        support=target.position(IDENTITY,np.zeros(3))
        shaft=locator.position(IDENTITY,np.zeros(3))
        guide_gap,vol,touch,_=triangle_query(support,shaft,float("inf"))
        tooth=[]
        for draw in (0.,.08,.20,.36,.64,1.4):
            tt=target.position(IDENTITY,np.array([draw,0,0]))
            down=lock.position(IDENTITY,np.array([0,0,0]))
            up=lock.position(IDENTITY,np.array([0,0,LIFT]))
            tooth.append({"failed_to_unlock_draw_mm":draw,"lowered_keeper_intersection_mm3":intersection(tt,down),
                          "released_keeper_intersection_mm3":intersection(tt,up)})
        lo,hi=0.,.2
        for _ in range(20):
            mid=(lo+hi)/2
            stationary=lock.position(IDENTITY,np.zeros(3))
            shifted=target.position(IDENTITY,np.array([mid,0,0]))
            if intersection(stationary,shifted)>VOLUME_MM3:
                hi=mid
            else:
                lo=mid
        keepers.append({"side":side,"nominal_pin_to_guide_surface_gap_mm":guide_gap,
                        "draw_at_first_positive_lock_witness_mm":[lo,hi],
                        "prior_port_seal_gap_budget_mm":.010,
                        "seal_compression_percent_if_pin_reaction_uses_full_lash":
                        100*(1-(.465+hi)/.600),
                        "seal_preload_with_mechanical_lash":"BLOCKED: controlled seating geometry is verified. "
                        "The rigid keeper permits axial take-up past the prior gasket-gap budget.",
                        "guide_positive_volume_mm3":vol,"guide_surface_contact":touch,"retention_checks":tooth})
        for lib,label in ((old,"baseline"),(new,"wp5")):
            stop=get(lib,"HNG_STOP").position(IDENTITY,np.zeros(3))
            moving=get(lib,"HNG_MOV")
            for angle in (-.25,0.,.25,89.75,90.,90.25):
                R,t=rigid_pose(side,angle)
                overlap=intersection(stop,moving.position(R,t))
                stops.append({"side":side,"geometry":label,"angle_deg":angle,"intersection_mm3":overlap})
    info={"allowed_interactions":[
          {"type":"POSITIONAL_FIT","parts":"HALO_GUIDE / target flange","criterion":"Axial guide and radial hole fit. "
           "Nominal gap recorded on native surfaces. Manufacturing misalignment remains a qualification item."},
          {"type":"POSITIONAL_FIT","parts":"HNG_PIN / HNG_MOV","criterion":"Native clipped triangles preserve the coaxial corridor over the complete angle."},
          {"type":"SEAL_COMPRESSION","parts":"ORING_8P_RING / PORT_CARRIER and target flange",
           "criterion":"Seal is confined in the native gland by the measured compressed 2D band; width narrows "
                       "through .135 mm release with equal modelled area."},
          {"type":"FACE_CONTACT","parts":"855 working plungers / target pads","criterion":"Native axial plane ordering from the passed draw probes."},
          {"type":"TERMINAL_CONTACT","parts":"HINGE STOP / rotor","criterion":"Open and closed active faces marked. "
           "The unresolved intervals near the faces are separately blocked in the continuous certificate."}],
        "keepers":keepers,"hard_stop_evidence":stops,
        "electromechanical":{"P1_to_P6_and_P8_nominal_contact_draw_mm":.480,"P7_DET_nominal_contact_draw_mm":.420,
          "rated_free_to_full_travel_mm":1.016,"part_supplier_travel_tol_mm":.127,
          "nominal_det_lead_mm":.060,"sequencing_uncertainty_mm":prior["maximum_conditional_det_order_error_mm"],
          "worst_lateral_margin_mm":prior["lateral_margin_with_general_angle_and_diameter_mm"],
          "DET_and_lateral_qualification":"BLOCKED",
          "positive_keeper_retention_is_nominal_geometry_only":True}
    }
    write(out/"DESIGNED_CONTACTS_AND_PIN_TIMING.json",info)


def dimension_catalog(base,out):
    prev=MeshLibrary(base)
    live=MeshLibrary(out)
    records=read(out/"PART_AUDIT.json")
    fields=["part","origin","volume_before_mm3","volume_after_mm3","bounds_min_x","bounds_min_y","bounds_min_z",
            "bounds_max_x","bounds_max_y","bounds_max_z","sha256"]
    with (ROOT/"ssot"/"WP5_PART_GEOMETRY.csv").open("w",encoding="utf-8",newline="") as f:
        w=csv.writer(f,lineterminator="\n")
        w.writerow(fields)
        for name,entry in sorted(records.items()):
            now=live.get(name)
            exists=(base/"stl/parts"/(name+".stl")).is_file()
            old=prev.get(name).mesh.volume if exists else ""
            w.writerow([name,"INHERITED" if entry["inherited"] else "NATIVE_WP5",old,now.mesh.volume,
                        *now.bounds[0],*now.bounds[1],entry["mesh_sha256"]])


def seal_icd(base,out):
    prior=read(base/"ssot"/"P05.04_SHARED_ICD_v1.3_CANDIDATE.json")
    prior["inherited_baseline"]={"engine_commit":BASE_COMMIT,"previous_schema":prior["schema_version"]}
    prior["schema_version"]="P05.04_SHARED_ICD_v1.4_WP5_CANDIDATE"
    prior["release_status"]="NOT FOR FAB / CANDIDATE / NOT FROZEN"
    prior["collision_ssot"]={
        "units":"mm, deg", "hinge_axis_world":AXIS.tolist(),
        "right_angle_rotation":"-angle about common axis","left_angle_rotation":"+angle about common axis",
        "configuration_domain_deg":{"right":[0,90],"left":[0,90]},
        "native_pose_matrix_catalog":"WP5_POSE_MATRICES.json",
        "part_dimensions_catalog":"WP5_PART_GEOMETRY.csv",
        "current_fpc_model":"FPC_MATERIAL_COORDINATES.json","fpc_nominal_clearance_goal_mm":.3,
        "neckband_phases": [{"phase":a,"neck_insert_present":b,"start":c,"end":d} for a,b,c,d in PHASES],
        "neckband_phase_datum":["keeper lift +Z","rear leg withdrawal +X","rear leg lower -Z","band withdrawal +X"],
        "verification_files":["../FOLD_CCD.json","../NECK_TRAJECTORY.json","../HISTORICAL_18_PAIR_REPLAY.json",
                              "../KEY_POSE_VERIFICATION.json","../DESIGNED_CONTACTS_AND_PIN_TIMING.json"],
    }
    prior["mechanical"]["wp5_stator_relief"]={
        "optical_clearance_face_x_mm":-.84,
        "signed_inboard_y_limit_mm":65.23,
        "contact_and_strength_evidence":"../DESIGNED_CONTACTS_AND_PIN_TIMING.json",
        "load_qualification":"BLOCKED"
    }
    prior["neckband"]["attachment"]=(
       "Temples fully open. Raise both rigid keepers by 2.35 mm. Move the removable rear leg modules "
       "2 mm aft and lower them 18 mm. Withdraw the band 70 mm to park it clear. Insert the standby target "
       "modules with the reversed linear paths. Refit the band by the inverse path.")
    prior["validation"]="Nominal CAD packages, blockers and motion results are listed in the WP5 release."
    write(ROOT/"ssot"/"P05.04_SHARED_ICD_v1.4_WP5_CANDIDATE.json",prior)


def closeout(args):
    out,base=args.validation,args.base
    static=nominal_poses(out)
    interface_rows(base,out)
    dimension_catalog(base,out)
    seal_icd(base,out)
    parts=read(out/"PART_AUDIT.json")
    history=read(out/"HISTORICAL_18_PAIR_REPLAY.json")
    fpc=read(out/"FPC_REGRESSION.json")
    folds=read(out/"FOLD_CCD.json")
    neck=read(out/"NECK_TRAJECTORY.json")
    # Preserve readiness limits independently of nominal sample outcomes.
    result={"status":"NOT FOR FAB","engineering_base_commit":BASE_COMMIT,
            "parts_count":len(parts),"inherited_meshes":sum(p["inherited"] for p in parts.values()),
            "native_changed_or_added":sum(not p["inherited"] for p in parts.values()),
            "valid_parts":sum(p["accepted"] for p in parts.values()),
            "key_native_stl":sum(p["native_merge_accepted"] for p in static.values()),
            "key_native_stl_total":len(static),
            "key_placed_component_STL":sum(p["placed_component_STL_accepted"] for p in static.values()),
            "key_pose_intersection_witnesses":{k:v["positive_pair_witnesses"] for k,v in static.items()
                                               if v["positive_pair_witnesses"]},
            "historical_pairs":len(history),
            "historical_cleared":sum(all(c["status"]=="CLEARED_NOMINAL" for c in r["checks"]) for r in history),
            "anchor_reference_mm":fpc["baseline_anchor_gap_mm"],
            "min_sampled_anchor_clearance_mm":min(c["min_triangle_gap_mm"] for c in fpc["anchor_and_cassette"]
                                                   if "ANCHOR" in c["part"]),
            "fold_proofs":folds,"neck_phases":neck}
    write(out/"BEFORE_AFTER_QUANTITATIVE.json",result)
    print({k:v for k,v in result.items() if k not in ("fold_proofs","neck_phases")},flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--base",required=True,type=Path)
    p.add_argument("--validation",required=True,type=Path)
    args=p.parse_args()
    closeout(args)
