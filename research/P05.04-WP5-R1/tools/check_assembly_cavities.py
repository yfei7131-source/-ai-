#!/usr/bin/env python3
"""Verify signed interior shells in native merged master meshes."""
import argparse
import json
from pathlib import Path

import numpy as np
import trimesh
from trimesh.collision import CollisionManager


def examine(stl):
    raw=trimesh.load_mesh(stl,process=False)
    vertices,index=np.unique(raw.vertices,axis=0,return_inverse=True)
    mesh=trimesh.Trimesh(vertices,index[raw.faces],process=False)
    components=trimesh.graph.connected_components(mesh.face_adjacency,nodes=np.arange(len(mesh.faces)))
    shells=[mesh.submesh([c],append=True,repair=False) for c in components]
    assert all(s.is_watertight and s.is_winding_consistent for s in shells)
    positive={i:s for i,s in enumerate(shells) if s.volume>0}
    negative={i:s for i,s in enumerate(shells) if s.volume<0}
    rows=[]
    for i,hole in negative.items():
        possible=[]
        for j,outer in positive.items():
            if not (np.all(outer.bounds[0]<hole.bounds[0]) and np.all(hole.bounds[1]<outer.bounds[1])):
                continue
            if outer.contains(hole.vertices).all():
                cm=CollisionManager()
                cm.add_object("outer",outer)
                if not cm.in_collision_single(hole):
                    possible.append(j)
        assert len(possible)==1, (stl.name,i,possible)
        rows.append({"inner_shell":i,"outer_shell":possible[0],
                     "signed_inner_volume_mm3":float(hole.volume),"void_bounds_mm":hole.bounds.tolist()})
    assert positive and len(positive)+len(negative)==len(shells)
    return {"shells":len(shells),"positive_outer_shells":len(positive),"closed_void_shells":rows}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--validation",type=Path,required=True)
    a=p.parse_args()
    mesh_data={m.stem:examine(m) for m in sorted((a.validation/"stl/master").glob("*.stl"))}
    assert len(mesh_data)==9
    (a.validation/"ASSEMBLY_CAVITIES.json").write_text(json.dumps(mesh_data,indent=2)+"\n",encoding="utf-8")
    print([(k,len(v["closed_void_shells"])) for k,v in mesh_data.items()])

if __name__=="__main__":
    main()
