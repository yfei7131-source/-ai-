"""Verify and collect final native R2 meshes and the pose-indexed component evidence."""
import argparse,shutil
from itertools import combinations
from pathlib import Path
import numpy as np
from compile_wp5 import ROOT,read,sha,write
from export_placed_scenes import emit_placed
from neck_trajectory import Trajectory
from wp5_mesh import MeshLibrary,IDENTITY,VOLUME_MM3,rigid_pose,intersection

def closeout(base,run,native,retries=()):
    source=read(run/"ASSEMBLY_DEFINES_READBACK.json")
    audit=read(native/"NATIVE_ASSEMBLIES.json") if native is not None else None
    chosen={}
    if retries and audit is None:
        raise ValueError("A main native run is required when using native retries")
    if audit is not None:
        plan=read(native/"NEF_PLAN.json")
        for retry in retries:
            prior=read(retry/"NEF_PLAN.json")
            if any(prior[k]!=plan[k] for k in ("source_sha256","compiler_sha256")):
                raise ValueError("Native retry must use the same exact source and compiler")
            for name, rec in read(retry/"NATIVE_ASSEMBLIES.json").items():
                if name not in plan["poses"] or prior["poses"][name]!=plan["poses"][name]:
                    raise ValueError("Native retry must use the same component inputs and pose: "+name)
                if rec["accepted"] and not audit.get(name,{}).get("accepted") and name not in chosen:
                    rec["recovered_from_timeout_or_invalid_export"]=audit.get(name)
                    chosen[name]=(retry,rec)
    library=MeshLibrary(run)
    body=read(run/"PART_AUDIT.json")
    previous=read(base/"PART_AUDIT.json")
    if len(body)!=132 or set(body)!=set(previous):
        raise ValueError("P05 candidate must preserve the 132-part catalogue")
    for q in body.values():
        assert q["accepted"] and q["mesh_sha256"]==sha(run/q["stl"])
    old_library=MeshLibrary(base)
    inventory=[]
    for name,entry in sorted(body.items()):
        after=library.get(name).mesh
        before=old_library.get(name).mesh
        inventory.append({"id":name,"sha256":entry["mesh_sha256"],
                          "baseline_sha256":previous[name]["mesh_sha256"],"bounds":after.bounds.tolist(),
                          "volume_mm3":float(after.volume),"baseline_volume_mm3":float(before.volume),
                          "delta_mm3":float(after.volume-before.volume),
                          "mesh_centroid_mm":after.center_mass.tolist(),"inherited":entry["inherited"]})
    write(ROOT/"ssot"/"R2_PART_GEOMETRY.json",inventory)
    expected=set(read(base/"NATIVE_ASSEMBLIES.json"))
    if expected-set(source):
        raise ValueError("Candidate lacks an inherited native assembly configuration")
    poses={}
    masters={}
    for name,rec in source.items():
        scene=library.scene(rec["instances"])
        cfg=rec["configuration"]
        data=tuple(cfg.get(x,0.) for x in ("WP5_LOCK_LIFT_MM","LEG_SLIDE_MM","WP5_LEG_DROP_MM","WP5_BAND_DRAW_MM","WP5_R1_ADJUSTER_DRAW_MM"))
        step=Trajectory(("key",cfg["BAND_ATTACHED"],data,data),scene,library)
        matrices={}
        solids={}
        for n,x in scene.items():
            angle=cfg["FOLD_ANGLE_"+x.side] if x.side else 0.
            if x.flex:
                matrices[n]={"deformation_pose_deg":angle}
            else:
                r,t=rigid_pose(x.side,angle) if x.side else (IDENTITY,np.zeros(3))
                matrix=np.eye(4); matrix[:3,:3]=r;matrix[:3,3]=t+r@x.offset
                matrices[n]=matrix.tolist()
            solids[n]=step.at(n,0.) if data[1] or data[3] else x.at(angle)
        pairs=[{"parts":[a,b],"volume_mm3":v} for a,b in combinations(solids,2)
               if (v:=intersection(solids[a],solids[b]))>VOLUME_MM3]
        poses[name]={"configuration":cfg,"matrix":matrices,"native_components":len(scene),"positive_witnesses":pairs}
        if audit is None:
            continue
        origin,info=chosen.get(name,(native,audit.get(name,{"accepted":False,"status":"BLOCKED_EXPORT_PENDING"})))
        if info.get("stl"):
            f=origin/info["stl"]
            to=run/info["stl"];to.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(f,to)
            if "mesh" in info:assert sha(to)==info["mesh"]["sha256"]
        if info["accepted"]:
            mm=info["mesh"]
            sum_volume=sum(q.solid.volume() for q in solids.values())
            bounds=np.stack([np.min([q.bounds[0] for q in solids.values()],axis=0),
                             np.max([q.bounds[1] for q in solids.values()],axis=0)])
            volume_error=abs(mm["signed_volume_mm3"]-sum_volume)
            bounds_error=float(np.max(np.abs(np.array(mm["bounds_mm"])-bounds)))
            info["members_readback"]={"component_sum_mm3":sum_volume,
                                       "native_union_difference_mm3":volume_error,
                                       "native_to_component_envelope_mm":bounds_error}
            if volume_error>.030+sum_volume*1e-5 or bounds_error>.001:
                info["accepted"]=False
                info["status"]="BLOCKED_NATIVE_UNION_MEMBER_RECONCILIATION"
        if not info["accepted"]:
            info["posed_actual_components"]=emit_placed(run,name,rec,library)
        masters[name]=info
    write(ROOT/"ssot"/"R2_POSE_MATRICES.json",poses)
    if audit is None:
        return
    write(run/"NATIVE_ASSEMBLIES.json",masters)
    n_logs=run/"logs"/"native"
    shutil.copytree(native/"logs",n_logs,dirs_exist_ok=True)
    for retry in retries:
        for label in ("logs","render_records","NEF_PLAN.json"):
            src=retry/label
            dst=run/"logs"/"native_retries"/retry.name/label
            if src.is_dir():
                shutil.copytree(src,dst,dirs_exist_ok=True)
            elif src.is_file():
                dst.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(src,dst)
    for name in ("NEF_PLAN.json","cache_records","render_records","wrappers"):
        p=native/name
        if not p.exists():continue
        if p.is_file():shutil.copyfile(p,run/name)
        else:shutil.copytree(p,run/name,dirs_exist_ok=True)
    fv=read(run/"FOLD_CCD.json")
    nv=read(run/"NECK_TRAJECTORY.json")
    hist=read(run/"HISTORICAL_18_PAIR_REPLAY.json")
    fpc=read(run/"FPC_REGRESSION.json")
    probes=read(run/"PORT_NATIVE_SURFACE_MATCH.json")
    result={"status":"NOT FOR FAB / NOT FROZEN","native_part_count":len(body),
            "native_part_changed":sum(not p["inherited"] for p in body.values()),
            "inherited":sum(p["inherited"] for p in body.values()),
            "native_state_total":len(masters),"native_state_accepted":sum(p["accepted"] for p in masters.values()),
            "previous_native_state_count":len(expected),
            "unaccepted_native_states":[n for n,p in masters.items() if not p["accepted"]],
            "positive_pose_witnesses":{k:p["positive_witnesses"] for k,p in poses.items() if p["positive_witnesses"]},
            "historical_replay_valid":sum(all(c["status"]=="CLEARED_NOMINAL" for c in r["checks"]) for r in hist),
            "fpc_min_mm":min(x["min_triangle_gap_mm"] for x in fpc["anchor_and_cassette"]),
            "port_native_probes":len(probes),"port_native_probes_matching":sum(r["match_within_mesh_error_budget"] for r in probes),
            "fold_scope":fv,"neck_scope":nv}
    write(run/"R2_EXECUTION_SUMMARY.json",result)
    print({k:v for k,v in result.items() if k not in ("fold_scope","neck_scope")},flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("base","run"):p.add_argument("--"+name,type=Path,required=True)
    p.add_argument("--native",type=Path)
    p.add_argument("--native-retry",type=Path,action="append",default=[])
    a=p.parse_args();closeout(a.base,a.run,a.native,a.native_retry)
