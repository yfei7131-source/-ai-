#!/usr/bin/env python3
"""Check the revised stop, cover and connector interfaces against exported solids."""
import argparse
import itertools
import json
from pathlib import Path

import numpy as np
import trimesh
from trimesh.collision import CollisionManager

from compare_axes import hinge_pose


def overlap(mesh1,mesh2):
    return float(abs(trimesh.boolean.intersection([mesh1,mesh2],engine="manifold").volume))


def mesh_path(folder,part):
    return folder/"stl/parts"/(part+".stl")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--validation",type=Path,required=True)
    p.add_argument("--ssot",type=Path,required=True)
    a=p.parse_args()
    out=a.validation
    m=json.loads(a.ssot.read_bytes())
    records={"status":"NOT_FOR_FAB","cover_component_intersections":[],"stop_vs_other_stock":[],
             "fixed_key_load_path":[],"reserved_8pin_housing_intersection":[]}
    for side in "RL":
        targets=("HNG_STOP","HNG_FIX","HNG_MOV","HNG_PIN","LID_TMP","SHL_TMP",
                 "SNAP_LATCH","ORING_LID","FRM_OPT_POD","LEG_BAT_SHL","CONN_8P")
        geom={pid:trimesh.load_mesh(mesh_path(out,pid+"_"+side)) for pid in targets}
        for i,j in (("SHL_TMP","LID_TMP"),("LID_TMP","SNAP_LATCH"),("SHL_TMP","SNAP_LATCH"),
                    ("LID_TMP","ORING_LID"),("SHL_TMP","ORING_LID")):
            records["cover_component_intersections"].append({"side":side,"parts":[i+"_"+side,j+"_"+side],
                                                             "intersection_mm3":overlap(geom[i],geom[j])})
        # The pin/groove assembly envelope is kept clear of the guide bore relief.
        records["reserved_8pin_housing_intersection"].append({"side":side,
          "parts":["LEG_BAT_SHL_"+side,"CONN_8P_"+side],
          "intersection_mm3":overlap(geom["LEG_BAT_SHL"],geom["CONN_8P"])})
        records["fixed_key_load_path"].append({"side":side,
          "parts":["HNG_STOP_"+side,"HNG_FIX_"+side],
          "nominal_embedment_in_wp1_fixed_leaf_mm3":overlap(geom["HNG_STOP"],geom["HNG_FIX"]),
          "release_status":"BLOCKED_HP_KEY_MORTISE_AND_FIXATION_VALIDATION"})
        cm=CollisionManager()
        cm.add_object("stop",geom["HNG_STOP"])
        for angle in range(91):
            t=hinge_pose(m["sides"][side]["pivot_mm"],side,angle,False)
            for part in ("LID_TMP","SHL_TMP"):
                placed=geom[part].copy().apply_transform(t)
                if cm.in_collision_single(placed):
                    v=overlap(geom["HNG_STOP"],placed)
                    if v>1e-5:
                        records["stop_vs_other_stock"].append({"side":side,"angle_deg":angle,
                            "parts":["HNG_STOP_"+side,part+"_"+side],"intersection_mm3":v})
    (out/"WP3_TARGETED_INTERFACE_FIT.json").write_text(json.dumps(records,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({k:len(v) for k,v in records.items() if isinstance(v,list)},indent=2))
    if records["stop_vs_other_stock"]:
        print("Worst stop/stock overlap",max(records["stop_vs_other_stock"],key=lambda r:r["intersection_mm3"]))

if __name__=="__main__":
    main()
