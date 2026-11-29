"""Compare two cant conventions with the verified WP1 native assembly meshes."""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import trimesh
from trimesh.collision import CollisionManager

ROOT = Path(__file__).resolve().parent
PREFIXES = (
    "HNG_FIX", "HNG_MOV", "HNG_PIN", "SHL_TMP", "LID_TMP", "FRM_OPT_POD", "FRM_BROW", "FRM_BRIDGE",
    "LEG_BAT_SHL", "LEG_BAT_LID", "EAR_TIP", "A0_TAIL_SHL", "A0_TAIL_LID",
)


def hinge_pose(pivot, side, angle, mirrored):
    cant = np.deg2rad(6.5 if mirrored and side == "L" else -6.5)
    axis = [0.0, np.sin(cant), np.cos(cant)]
    return trimesh.transformations.rotation_matrix(
        np.deg2rad(angle if side == "L" else -angle), axis, point=pivot
    )


def compare_axes(wp1):
    catalog = json.loads((wp1 / "ssot/P05.04_SHARED_ICD_v1.0.json").read_text(encoding="utf-8"))
    parameters = catalog["nominal_interface_parameters_from_scad"]
    mesh = {pid: trimesh.load_mesh(wp1 / row["mesh"], process=True)
            for pid, row in catalog["parts"].items() if pid.startswith(PREFIXES)}
    rows = []
    for mirror in (False, True):
        for variant in ("A0", "A1"):
            instances = catalog["poses"][f"{variant}_R00_L00"]["component_preserving_instances"]
            for angle in range(0, 91, 5):
                groups = {k: CollisionManager() for k in ("fixed", "hinge_R", "hinge_L")}
                transformed = {}
                instances_at_pose = {}
                for i in instances:
                    name, frame = i["part_id"], i["frame"]
                    if name not in mesh or frame not in groups:
                        continue
                    source = mesh[name]
                    if mirror and name in ("HNG_MOV_L","HNG_PIN_L","HNG_FIX_L"):
                        source = mesh[name[:-1]+"R"].copy()
                        source.apply_transform(np.diag([1,-1,1,1]))
                    m = (np.eye(4) if frame == "fixed" else
                         hinge_pose(parameters[f"pivot_{frame[-1]}_mm"], frame[-1], angle, mirror))
                    groups[frame].add_object(name, source, m)
                    transformed[name] = source
                    instances_at_pose[name] = m
                contacts = {}
                for a,b in (("hinge_R","hinge_L"),("hinge_R","fixed"),("hinge_L","fixed")):
                    _, pairs = groups[a].in_collision_other(groups[b], return_names=True)
                    contacts[a+"/"+b] = sorted(pairs)
                volumes = []
                for names in contacts["hinge_R/hinge_L"]:
                    shapes = [transformed[n].copy().apply_transform(instances_at_pose[n]) for n in names]
                    volumes.append({"parts": names,"overlap_mm3":float(abs(trimesh.boolean.intersection(shapes, engine="manifold").volume))})
                rows.append({"mirrored_left":mirror,"variant":variant,"angle_deg":angle,"contacts":contacts,
                             "cross_temple_brep_intersections":volumes,
                             "cross_temple_overlap_sum_mm3":sum(v["overlap_mm3"] for v in volumes)})
    return rows


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--wp1",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    rows=compare_axes(a.wp1)
    a.output.write_text(json.dumps(rows,indent=2)+"\n",encoding="utf-8")
    for mirror in (False,True):
        print("mirrored",mirror)
        for v in ("A0","A1"):
            selected=[r for r in rows if r["mirrored_left"]==mirror and r["variant"]==v]
            print(v,max(r["cross_temple_overlap_sum_mm3"] for r in selected),
                  [r["angle_deg"] for r in selected if r["cross_temple_overlap_sum_mm3"]>1e-5],
                  "contacts vs fixed", sum(len(r["contacts"]["hinge_R/fixed"])+len(r["contacts"]["hinge_L/fixed"]) for r in selected))

if __name__=="__main__":
    main()
