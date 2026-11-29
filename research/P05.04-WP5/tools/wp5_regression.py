"""Replay FPC material coordinates and compare interface motions to native OpenSCAD probes."""
import argparse
from pathlib import Path
from collections import Counter

import numpy as np
from scipy.spatial import cKDTree
import trimesh

from compile_wp5 import read, sha, write
from fpc_material import (ANGLES, PIVOTS, PROJECT, SEGMENTS, STEP_DEG, WIDTH, frame, native_vertices,
                          sample_motion, solve)
from mesh_check import load_stl
from neck_trajectory import deformed_gasket, deformed_pin
from wp5_ccd import adaptive, scenes_from
from wp5_mesh import ERROR_MM, MeshLibrary, triangle_query


def tests():
    def split(_):
        return "SPLIT",0.,None,{}
    outputs={}
    for name,max_evals,timeout in (("MAX_EVALS",3,1.),("TIMEOUT",100,0.)):
        res=adaptive(((0.,90.),(0.,90.)),split,[1.,1.],.05,max_evals,timeout)
        assert res["status"]=="BLOCKED"
        assert res["blocked_measure"]==8100.
        assert res["area_conservation_error"]==0.
        outputs[name]=res
    result=adaptive(((0.,1.),),lambda _:("COLLISION",0.,0.,{"reason":"test geometry"}),
                    [1.],.01,50,1.)
    assert result["status"]=="COLLISION_WITNESS" and result["blocked_measure"]==1.
    outputs["witness_does_not_certify_its_cell"]=result
    return outputs


def fpc_replay(base,out):
    p=read(PROJECT/"ssot/FPC_MATERIAL_COORDINATES.json")
    values=np.array([solve(a) for a in ANGLES])
    max_delta=np.max(abs(values-p["amplitude_mm"]))
    assert max_delta<1e-10
    r=sample_motion(values)
    maximum_world_match=0.
    native=[]
    for file in sorted((out/"stl/fpc_pose").glob("*.stl")):
        assert sha(file)==sha(base/"stl/fpc_pose"/file.name)
        _,side,angle=file.stem.split("_")
        angle=float(angle)
        expected=native_vertices(side,angle,values[int(angle/STEP_DEG)])
        mesh=load_stl(file)[0]
        error=max(cKDTree(mesh.vertices).query(expected)[0].max(),cKDTree(expected).query(mesh.vertices)[0].max())
        assert error<.00006 and mesh.is_watertight
        native.append({"file":file.name,"vertex_mapping_max_mm":float(error),"sha256":sha(file)})
        maximum_world_match=max(maximum_world_match,error)
    assert len(native)==62
    polar_margin=180.
    convexity=float("inf")
    for angle in np.linspace(0.,90.,721):
        rings=((native_vertices("R",angle,np.interp(angle,ANGLES,values))-PIVOTS["R"])@frame("R"))
        rings=rings.reshape((SEGMENTS+1,4,3))[:,[0,3],:2]
        polar=np.unwrap(np.arctan2(rings[:,:,1],rings[:,:,0]),axis=0)
        lo,hi=polar.min(axis=1),polar.max(axis=1)
        # Non-adjacent bands have disjoint angular interiors. Each adjacent pair shares a single edge.
        polar_margin=min(polar_margin,float(np.rad2deg(np.min(lo[2:]-hi[1:-1]))))
        quad=np.stack((rings[:-1,0],rings[1:,0],rings[1:,1],rings[:-1,1]),axis=1)
        edges=np.roll(quad,-1,axis=1)-quad
        following=np.roll(edges,-1,axis=1)
        turn=edges[:,:,0]*following[:,:,1]-edges[:,:,1]*following[:,:,0]
        convexity=min(convexity,float(np.min(turn)))
    assert convexity>0 and polar_margin>0
    scene=scenes_from(out)["A1"]
    min_rows=[]
    counts=Counter()
    for side in "RL":
        flex=scene["FPC_DYN_FLEX_"+side]
        for kind in ("FPC_FIX_ANCHOR","FPC_MOV_ANCHOR","FPC_CASSETTE"):
            other=scene[kind+"_"+side]
            gap=float("inf")
            worst=None
            hits=[]
            for angle in ANGLES:
                d,vol,contact,mode=triangle_query(flex.at(angle),other.at(angle),float("inf"))
                counts[mode]+=1
                if contact:
                    hits.append([float(angle),vol])
                if d<gap:
                    gap=d
                    worst=float(angle)
            min_rows.append({"side":side,"part":other.name,"angle_deg":worst,
                             "min_triangle_gap_mm":gap,"sampled_contacts":hits})
    return {"generated_parameter_max_delta":float(max_delta),
            "material_replay":{k:v for k,v in r.items() if k!="rows"},
            "native_solids":native,"max_native_vertex_error_mm":float(maximum_world_match),
            "min_sampled_nonadjacent_angular_gap_deg":polar_margin,
            "min_projected_turn_cross_mm2":convexity,"self_check_angles":721,
            "self_check_method":"All native-topology segment quads are convex at sampled angles. "
                                "Non-adjacent pairs occupy disjoint polar wedges; adjacent quads lie on opposite "
                                "sides of their shared edge. Thickness is included.",
            "anchor_and_cassette":[r|{"meets_point_sample_0p30_mm":r["min_triangle_gap_mm"]>.30}
                                  for r in min_rows],
            "triangle_queries":dict(counts),
            "baseline_anchor_gap_mm":.02129982229088474,
            "qualification":"BLOCKED: actual laminate properties, adhesive terminations and fatigue."}


def draw_surfaces(out):
    probes=read(out/"DRAW_PROBE_AUDIT.json")
    lib=MeshLibrary(out)
    records=[]
    for key,row in probes.items():
        before=lib.get(row["part"])
        gap=row["gap_mm"]
        new=deformed_pin(before,gap) if row["part"].startswith("CONN") else deformed_gasket(before,gap)
        pred=trimesh.Trimesh(vertices=new,faces=before.faces,process=False)
        actual=load_stl(out/row["stl"])[0]
        a=trimesh.proximity.closest_point(actual,pred.vertices)[1]
        b=trimesh.proximity.closest_point(pred,actual.vertices)[1]
        error=max(a.max(),b.max())
        records.append({"probe":key,"name":row["part"],"unseat_gap_mm":gap,"max_vertex_to_surface_mm":float(error),
                        "mesh_actual_acceptance":row["accepted"],
                        "match_within_mesh_error_budget":bool(error<=.00006 and row["accepted"])})
    return records


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--base",type=Path,required=True)
    p.add_argument("--validation",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--ports-only",action="store_true")
    args=p.parse_args()
    write(args.out/"V2_FAIL_CLOSED_REGRESSION.json",tests())
    if not args.ports_only:
        replay=fpc_replay(args.base,args.validation)
        write(args.out/"FPC_REGRESSION.json",replay)
        print("FPC_NATIVE_SWITCHOVER",len(replay["native_solids"]),replay["anchor_and_cassette"],flush=True)
    if (args.validation/"DRAW_PROBE_AUDIT.json").is_file():
        records=draw_surfaces(args.validation)
        write(args.out/"PORT_NATIVE_SURFACE_MATCH.json",records)
        print("PORT_SURFACE_MATCH",len(records),sum(r["match_within_mesh_error_budget"] for r in records),
              max(r["max_vertex_to_surface_mm"] for r in records),flush=True)


if __name__=="__main__":
    main()
