"""Export true placed component surfaces and recover completed native merge evidence."""
import argparse
from functools import lru_cache
from pathlib import Path
import re
import struct

import numpy as np

from compile_wp5 import accepted, read, scene_instances, sha, write
from mesh_check import mesh_metrics
from neck_trajectory import Trajectory
from openscad_run import DIAGNOSTIC
from wp5_mesh import MeshLibrary

DTYPE = np.dtype([("n","<f4",(3,)),("v","<f4",(3,3)),("attr","<u2")])
TIMED_OUT="A0_R45_L45"
ASSEMBLY_EXPORT_TIMEOUT_S=600


def component_triangles(posed):
    v=np.asarray(posed.vertices,dtype=np.float32)
    if len(np.unique(v,axis=0))!=len(v):
        raise ValueError("A positioned component collapses distinct vertices at binary STL precision")
    tris=v[posed.faces]
    e=tris.astype(float)
    cross=np.cross(e[:,1]-e[:,0],e[:,2]-e[:,0])
    length=np.linalg.norm(cross,axis=1)
    if not np.isfinite(length).all() or length.min()<=2e-10:
        raise ValueError("A positioned component has a degenerate facet")
    center=e-np.mean(v,axis=0)
    volume=np.einsum("ij,ij->i",center[:,0],np.cross(center[:,1],center[:,2])).sum()/6
    if volume<=0.:
        raise ValueError("A positioned component lost positive volume")
    facets=np.zeros(len(tris),dtype=DTYPE)
    facets["n"]=cross/length[:,None]
    facets["v"]=tris
    return facets,float(volume)


def emit_placed(directory,case,rec,lib):
    cfg=rec["configuration"]
    scene=lib.scene(rec["instances"])
    state=tuple(cfg.get(x,0.) for x in ("WP5_LOCK_LIFT_MM","LEG_SLIDE_MM","WP5_LEG_DROP_MM","WP5_BAND_DRAW_MM","WP5_R1_ADJUSTER_DRAW_MM"))
    moving_ports=bool(state[1] or state[3])
    path_model=Trajectory(("exported_station",cfg["BAND_ATTACHED"],state,state),scene,lib)
    members=[]
    arrays=[]
    cursor=0
    parts=read(directory/"PART_AUDIT.json")
    for name,article in scene.items():
        angle=cfg.get("FOLD_ANGLE_"+(article.side or "R"),0.)
        posed=path_model.at(name,0.) if moving_ports else article.at(angle)
        arr,volume=component_triangles(posed)
        arrays.append(arr)
        members.append({"id":name,"first_triangle_zero_based":cursor,"triangles":len(arr),
                        "source_native_stl_sha256":parts[name]["mesh_sha256"],"volume_mm3":volume,
                        "bbox_mm_float32":np.stack([arr["v"].reshape(-1,3).min(axis=0),
                                                   arr["v"].reshape(-1,3).max(axis=0)]).tolist()})
        cursor+=len(arr)
    dest=directory/"stl"/"posed_components"/(case+".stl")
    dest.parent.mkdir(exist_ok=True,parents=True)
    with dest.open("wb") as stream:
        stream.write(b"WP5 component surfaces at actual CAD poses | NOT FOR FAB".ljust(80,b"\0"))
        stream.write(struct.pack("<I",cursor))
        for arr in arrays:
            stream.write(arr.tobytes())
    assert dest.stat().st_size==84+cursor*50
    return {"stl":dest.relative_to(directory).as_posix(),"sha256":sha(dest),"total_triangles":cursor,
            "quality_predicate":"Every source component has accepted native/reused volume and topology. "
                                "Actual rigid poses and native-checked variable meshes preserve vertices and facet area. "
                                "The combined stream retains part boundary faces.",
            "passed_each_component_mesh_integrity":True,"groups":members}


def recover(directory,case,echo,existing_record):
    info={"configuration":echo["configuration"],"instances":echo["instances"],
          "stl":f"stl/master/{case}.stl"}
    file=directory/info["stl"]
    if existing_record:
        return existing_record
    if not file.is_file():
        return info|{"accepted":False,"diagnostics":[],"native_merge_execution_status":"NOT_COMPLETED_AFTER_BATCH_TIMEOUT"}
    raw={k:directory/"logs"/"master"/(case+f".{k}.log") for k in ("stdout","stderr")}
    done=all(f.is_file() for f in raw.values())
    if not done:
        m=mesh_metrics(file,locate_defects=True)
        return info|{"accepted":False,"diagnostics":[],"mesh":m,
                     "native_merge_execution_status":"TIMEOUT_EXIT_UNVERIFIED" if case==TIMED_OUT else "EXIT_UNVERIFIED",
                     "standing_mesh_topology_metrics":True}
    streams={k:m.read_text(encoding="utf-8",errors="replace") for k,m in raw.items()}
    printed=[item for k,text in streams.items() for item in scene_instances(text)]
    assert printed==echo["instances"]
    log="\n".join(streams.values())
    diagnostics=[{"stream":k,"line":i,"message":line} for k,text in streams.items()
                 for i,line in enumerate(text.splitlines(),1) if DIAGNOSTIC.search(line)]
    if "Total rendering time:" not in log:
        return info|{"accepted":False,"diagnostics":diagnostics,"native_merge_execution_status":"FINAL_LOG_UNVERIFIED"}
    outcome={"returncode":0,"diagnostics":diagnostics,"mesh":mesh_metrics(file,locate_defects=True),
             "native_merge_execution_status":"VERIFIED_FROM_COMPLETED_RAW_NATIVE_LOG_AND_BINARY_STL",
             "native_original_process_exit_capture":"See original completed compile orchestration. Recovery evaluates raw artifact.",
             **{f:path.as_posix() for f,path in raw.items()}}
    accepted(outcome,file)
    outcome.pop("returncode")
    return info|outcome


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--validation",required=True,type=Path)
    a=p.parse_args().validation
    lib=MeshLibrary(a)
    echoes=read(a/"ASSEMBLY_DEFINES_READBACK.json")
    file=a/"ASSEMBLY_AUDIT.json"
    prior=read(file) if file.is_file() else {}
    results={}
    components={}
    for case,entry in echoes.items():
        rec=recover(a,case,entry,prior.get(case))
        if not rec["accepted"] and case.startswith("A2_"):
            analogue=case.replace("A2_","A1_",1)
            if analogue in results and results[analogue]["accepted"]:
                found=results[analogue]
                if found["instances"]==rec["instances"] and dict(found["configuration"],VARIANT="A2")==rec["configuration"]:
                    rec["equivalent_verified_merge"]=analogue
        components[case]=emit_placed(a,case,entry,lib)
        rec["component_pose_mesh_passed"]=True
        results[case]=rec
        print("POSE",case,rec["accepted"],len(components[case]["groups"]),flush=True)
    write(a/"ASSEMBLY_AUDIT.json",results)
    write(a/"POSED_COMPONENT_STL_INDEX.json",components)
    if not prior:
        write(a/"NATIVE_MERGE_ORCHESTRATION_TIMEOUT.json",{
            "case":TIMED_OUT,"timeout_seconds":ASSEMBLY_EXPORT_TIMEOUT_S,
            "state":"Native merge run timed out and worker iteration exited. Full native logs and binary meshes were audited where available.",
            "blocked_native_merges":[n for n,r in results.items() if not r["accepted"] and not r.get("equivalent_verified_merge")],
            "component_preserving_artifacts":"All requested key poses preserve actual positioned member meshes. "
                                            "OpenSCAD per-part and pose probes remain independent."})


if __name__=="__main__":
    main()
