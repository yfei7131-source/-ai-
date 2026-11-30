"""Compile real target-button adjustment extremes and verify their independent solids."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

import numpy as np
from compile_wp5 import ROOT, accepted, write
from openscad_run import evaluate
from render_r2_inputs import configuration
from wp5_mesh import Asset, IDENTITY, MeshLibrary, triangle_query, intersection, rigid_pose, VOLUME_MM3

def proof(run, openscad, scratch):
    c = configuration()
    p = c["contact"]
    xlo,xhi = p["target_min_max_x_mm"]
    prior_installed_height_range = .254+.12
    flex = p["base_x_mm"]+p["free_height_mm"]
    # Extreme physical adjustment, plus constructed extreme electrical set-ups.
    ranges = {
        "LOW_ALL": [xlo]*8, "HIGH_ALL": [xhi]*8,
        "LOW_HIGH": [xlo,xhi]*4, "HIGH_LOW": [xhi,xlo]*4,
        "STOCK_R1_MODEL_LOW": [flex-prior_installed_height_range-p["working_stroke_mm"]+(p["det_offset_mm"] if i==6 else 0) for i in range(8)],
        "STOCK_R1_MODEL_HIGH": [flex+prior_installed_height_range-p["working_stroke_mm"]+(p["det_offset_mm"] if i==6 else 0) for i in range(8)],
    }
    ref = MeshLibrary(run)
    dest = run/"stl"/"adjustment_fixture"
    blank = np.zeros(3)
    records = {}
    with TemporaryDirectory(dir=scratch,prefix="r2-adjustment-") as folder:
        tmp = Path(folder)
        shutil.copytree(ROOT/"cad_scad",tmp/"cad_scad")
        def case(item):
            side,label,xs = item
            name = f"{side}_{label}"
            wrapper = tmp/(name+".scad")
            wrapper.write_text(f"use <cad_scad/parts/PORT_TARGET_PADS_{side}.scad>\npart_PORT_TARGET_PADS_{side}({xs});\n",
                               encoding="ascii",newline="\n")
            path = dest/(name+".stl")
            attempt = accepted(evaluate(openscad,wrapper,path,run/"logs"/"adjustment_fixture"/name,
                                        strict=True,locate_defects=True),path)
            record = {"pad_faces_mm":xs, "native":attempt, "stl":path.relative_to(run).as_posix()}
            if not attempt["accepted"]:
                return name, record
            asset = Asset(path)
            pad_set = asset.position(IDENTITY,blank)
            components = asset.mesh.split()
            record["separate_contacts"] = len(components)
            record["pitch_gap_mm"] = p["pitch_mm"]-p["nominal_target_d_mm"]
            record["interfaces"] = {}
            for family in ("PORT_LEG_FLANGE","PORT_BAND_FLANGE","PORT_LEG_TARGET","PORT_BAND_TARGET","HALO_GUIDE"):
                neighbour = ref.get(f"{family}_{side}").position(IDENTITY,blank)
                distance,vol,_,mode = triangle_query(pad_set,neighbour,float("inf"))
                record["interfaces"][family] = {"triangle_gap_mm":distance,"intersection_mm3":vol,"test":mode}
            record["accepted_native_fit"] = len(components)==8 and all(
                r["intersection_mm3"]<=VOLUME_MM3 for r in record["interfaces"].values())
            return name,record
        cases = [(side,label,xs) for side in "RL" for label,xs in ranges.items()]
        with ThreadPoolExecutor(max_workers=4) as pool:
            records = dict(pool.map(case,cases))
    stop = []
    for side in "RL":
        stator = ref.get(f"HNG_STOP_{side}").position(IDENTITY,blank)
        for angle in (-1,0,.04395,45,89.74731,90,91):
            rotor = ref.get(f"HNG_MOV_{side}").position(*rigid_pose(side,angle))
            gap,vol,_,_ = triangle_query(stator,rotor,float("inf"))
            stop.append({"side":side,"angle_deg":angle,"clearance_mm":gap,"intersection_mm3":vol,
                         "zone":"commanded" if 0<=angle<=90 else "designed_stop_overtravel"})
    preload = []
    for side in "RL":
        screw = ref.get(f"HALO_PRELOAD_SCREW_{side}")
        strike = ref.get(f"PORT_BAND_FLANGE_{side}").position(IDENTITY,blank)
        lo,hi = 0.,.12
        for _ in range(23):
            mid = (lo+hi)/2
            if intersection(screw.position(IDENTITY,np.array([-mid,0,0.])),strike)>VOLUME_MM3:hi=mid
            else:lo=mid
        preload.append({"side":side,"first_positive_thrust_intersection_x_mm":[lo,hi],
                        "meaning":"Nominal mesh witness at rigid hard seat; no elastic force is inferred."})
    result = {"artifact_scope":"Native candidates at selected axial button adjustments. "
                               "Full supplier force, cross-unit interchange and fixture process qualification stay BLOCKED.",
              "adjustment_cases":records,"native_fit_count":sum(r.get("accepted_native_fit",False) for r in records.values()),
              "stop_endpoint_and_overtravel":stop,"preload_nominal_witness":preload}
    write(run/"R2_NATIVE_FIXTURE_READBACK.json",result)
    print("NATIVE ADJUSTMENT",len(records),result["native_fit_count"],flush=True)

if __name__=="__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    for key in ("run","openscad","scratch"):ap.add_argument("--"+key,type=Path,required=True)
    args = ap.parse_args()
    proof(args.run,args.openscad,args.scratch)
