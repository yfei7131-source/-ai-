"""Interference, motion, seating and environmental tolerance checks on native STL."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from itertools import combinations
import json
import math
from pathlib import Path

import manifold3d as m3
import numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation
import trimesh
from trimesh.collision import CollisionManager

from fpc_material import (ANGLES, PROJECT, PIVOTS, SEGMENTS, THICKNESS, frame, native_vertices,
                          write_json)
from mesh_check import load_stl

LIMIT = 1e-5
IDENTITY = np.eye(4)
MASTER_POSES = ("A0", "A1", "A2")


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


@lru_cache(maxsize=None)
def load(path):
    return load_stl(path)[0]


def shape(mesh):
    solid = m3.Manifold(m3.Mesh(np.ascontiguousarray(mesh.vertices, dtype=np.float32),
                                np.ascontiguousarray(mesh.faces, dtype=np.uint32)))
    if solid.status() != m3.Error.NoError:
        raise ValueError(f"input manifold status {solid.status()}")
    return solid


@lru_cache(maxsize=None)
def station(directory, name, frame_name, angle, offset=(0, 0, 0)):
    mesh = load(directory/"stl/parts"/(name+".stl"))
    tf = pose(frame_name, angle, offset)
    vertices = trimesh.transform_points(mesh.vertices, tf)
    bounds = np.array([np.min(vertices, axis=0), np.max(vertices, axis=0)])
    return shape(mesh).transform(tf[:3]), bounds


def pose(frame_name, angle, offset=(0, 0, 0)):
    tf = IDENTITY.copy()
    shift = np.array(offset)
    if frame_name.startswith("hinge_"):
        side = frame_name[-1]
        sign = 1 if side == "L" else -1
        a = frame(side)[:, 2]
        pivot = np.array(PIVOTS[side])
        rotor = Rotation.from_rotvec(np.deg2rad(sign*angle)*a).as_matrix()
        tf[:3,:3] = rotor
        shift = pivot - rotor@pivot + rotor@shift
    tf[:3,3] = shift
    return tf


def clash(first, second):
    a, aabb_a = first
    b, aabb_b = second
    if np.any(np.minimum(aabb_a[1], aabb_b[1])-np.maximum(aabb_a[0], aabb_b[0]) <= LIMIT):
        return 0.
    intersection = a ^ b
    if intersection.status() != m3.Error.NoError:
        raise ValueError(str(intersection.status()))
    return max(0., intersection.volume())


def dynamic_geometry(directory, side, angle):
    mesh = load(directory/"stl/fpc_pose"/f"FPC_{side}_{angle:02d}.stl") if (
        directory/"stl/fpc_pose"/f"FPC_{side}_{angle:02d}.stl").is_file() else None
    if mesh is None and (directory/"stl/fpc_pose"/f"{side}_{angle:02d}.stl").is_file():
        mesh = load(directory/"stl/fpc_pose"/f"{side}_{angle:02d}.stl")
    if mesh is None:
        raise ValueError(f"missing native motion mesh at {side} {angle}")
    return shape(mesh), mesh.bounds


def poses_for_record(directory, case, rec):
    angle = int(case.split("_")[1][1:])
    items = {}
    for item in rec["instances"]:
        name = item["id"]
        if item["frame"].startswith("deforming_"):
            items[name] = dynamic_geometry(directory, name[-1], angle)
        else:
            items[name] = station(directory, name, item["frame"], angle, tuple(item["offset_mm"]))
    return items


def all_intersections(base, out):
    audit = read(out/"ASSEMBLY_AUDIT.json")
    old = read(base/"ASSEMBLY_AUDIT.json")
    from verify_native import instances
    for case, row in old.items():
        stem = base/"logs/master"/case
        row["instances"] = instances({stream:str(stem.with_suffix(f".{stream}.log"))
                                      for stream in ("stdout","stderr")})
    result = {}
    for case, row in audit.items():
        if not row["instances"]:
            continue
        items = poses_for_record(out, case, row)
        old_case = "_".join(case.split("_")[:3])
        rec = old.get(old_case)
        old_items = poses_for_record(base, old_case, rec) if rec and "instances" in rec else {}
        changed = []
        known = []
        for a, b in combinations(sorted(items), 2):
            volume = clash(items[a], items[b])
            if volume < LIMIT:
                continue
            reference = clash(old_items[a],old_items[b]) if a in old_items and b in old_items else 0.
            row = {"a": a, "b": b, "intersection_mm3": volume, "baseline_mm3": reference}
            if volume > reference + max(LIMIT, reference*.001):
                changed.append(row)
            else:
                known.append(row)
        result[case] = {"assessed_pairs": math.comb(len(items),2),
                        "positive_new_or_increased": sorted(changed,key=lambda r:-r["intersection_mm3"]),
                        "positive_inherited_or_reduced": sorted(known,key=lambda r:-r["intersection_mm3"])}
        print(case, "new", len(changed), "inherited", len(known), flush=True)
    return result


def pilot_intersections(base, out, poses):
    audit = read(out/"PART_AUDIT.json")
    known = sorted(audit)
    configs = {}
    removals = ("PORT_BAND", "PORT_BLANK", "WP4_STOCK_TARGET", "NECK_")
    for angle in poses:
        parts = {}
        for name in known:
            if name.startswith(removals):
                continue
            if angle not in (0, 45, 90) and name.startswith("FPC_"):
                continue
            hinge = name.startswith(("FPC_MOV", "HNG_MOV", "SHL_TMP", "LID_TMP", "ORING_LID", "SNAP_LATCH",
                                     "PORT_", "CONN_8P", "ORING_8P", "HALO_", "LEG_BAT", "BAT_LEG"))
            if not any(k in name for k in ("FPC", "HNG", "CONN_8P", "PORT_", "ORING_8P", "HALO_", "LEG_BAT",
                                            "BAT_LEG", "FRM_", "SHL_TMP", "LID_TMP", "ORING_LID", "SNAP_LATCH")):
                continue
            if name.startswith("FPC_DYN") and angle:
                parts[name] = dynamic_geometry(out, name[-1], angle)
            else:
                parts[name] = station(out, name, ("hinge_"+name[-1]) if hinge else "fixed", angle)
        if angle == 0:
            for name in known:
                if name.startswith(("NECK_","PORT_BAND")):
                    parts[name] = station(out, name, "fixed", 0)
            for name in list(parts):
                if name.startswith(("PORT_LEG_FLANGE","PORT_LEG_TARGET")):
                    parts.pop(name)
        config = []
        for a,b in combinations(sorted(parts),2):
            if not any(x.startswith(("FPC","CONN_8P","PORT_", "ORING_8P","HALO_LOCK","NECK_")) for x in (a,b)):
                continue
            v = clash(parts[a], parts[b])
            if v > LIMIT:
                config.append([a,b,v])
        configs[str(angle)] = sorted(config,key=lambda row:-row[-1])
    return configs


def joint_check(out, sides):
    rows = []
    motion_parameters = read(PROJECT/"ssot/FPC_MATERIAL_COORDINATES.json")
    amplitudes = motion_parameters["amplitude_mm"]
    phases = read(out/"FPC_NATIVE_AUDIT.json")
    for name, record in phases.items():
        side, a = name.split("_")[1:]
        angle = int(a)
        solid = load(out/"stl/fpc_pose"/(name+".stl"))
        expected = native_vertices(side, angle, amplitudes[int(angle/.25)])
        nn_actual = cKDTree(solid.vertices).query(expected)[0]
        nn_design = cKDTree(expected).query(solid.vertices)[0]
        native_delta = max(nn_actual.max(), nn_design.max())
        if native_delta > .00006:
            raise ValueError(f"Native FPC frame mismatch {name} {native_delta}")
        local = (expected - PIVOTS[side]) @ frame(side)
        rings = local.reshape((SEGMENTS+1,4,3))
        edge_lens = np.linalg.norm(np.diff((rings[:,0]+rings[:,3])/2,axis=0),axis=1)
        opposite_lens = np.linalg.norm(np.diff((rings[:,1]+rings[:,2])/2,axis=0),axis=1)
        alpha = np.unwrap(np.arctan2(rings[:,:,1],rings[:,:,0]),axis=0)
        if not np.all(np.diff(alpha,axis=0)>0):
            raise ValueError(f"Reversed polar segments {name}")
        expected_end = np.array([3*math.cos(math.radians(15-angle)),3*math.sin(math.radians(15-angle)),-5.4])
        first = rings[0].mean(axis=0)
        last = rings[-1].mean(axis=0)
        rows.append({"pose": name, "native_accepted": record["accepted"],
                     "native_vertex_max_delta_mm": float(native_delta),
                     "neutral_edge_polyline_delta_mm": float(np.max(np.abs(edge_lens-opposite_lens))),
                     "neutral_polyline_length_mm": float(edge_lens.sum()),
                     "fixed_end_error_mm": float(np.linalg.norm(first-[0,3,-5.4])),
                     "moving_end_error_mm": float(np.linalg.norm(last-expected_end)),
                     "min_offset_edge_angular_step_deg": float(np.rad2deg(np.min(np.diff(alpha,axis=0))))})
    return {"native_states": rows, "neutral_directors": "Both width edges parallel to the unchanged common hinge axis.",
            "self_intersection_screen": "The normal surface strip advances monotonically in polar angle. "
            "Inner/outer offsets have Jacobian 1+n*k>0 and preserve the two radial end planes. "
            "The maximum sweep is 285 degrees. The sampled native design vertices are checked separately."}


def fpc_clearance(base, out):
    audit = read(out/"ASSEMBLY_AUDIT.json")
    instances = {}
    for case, record in audit.items():
        if "_NECK_" in case:
            continue
        for row in record["instances"]:
            if not row["id"].startswith("FPC_DYN"):
                instances[row["id"]] = row["frame"]
    home = {side:[] for side in "RL"}
    amplitudes = read(PROJECT/"ssot/FPC_MATERIAL_COORDINATES.json")["amplitude_mm"]
    for side in "RL":
        pivot = np.array(PIVOTS[side])
        for name, item_frame in instances.items():
            mesh = load(out/"stl/parts"/(name+".stl"))
            sample = [trimesh.transform_points(mesh.vertices,pose(item_frame,a)) for a in (0,45,90)]
            lo = np.min([s.min(axis=0) for s in sample],axis=0)
            hi = np.max([s.max(axis=0) for s in sample],axis=0)
            distance = np.linalg.norm(np.maximum(np.maximum(lo-pivot,pivot-hi),0))
            if distance > 14:
                continue
            cm = CollisionManager()
            cm.add_object(name, mesh)
            home[side].append((name, item_frame, cm, trimesh.bounds.corners(mesh.bounds)))
    # FCL query uses the exact SCAD-generated boundary vertex sequence between native milestones.
    faces = np.array([tri for i in range(SEGMENTS) for j in range(4)
                      for a,b,c,d in [(i*4+j,i*4+(j+1)%4,(i+1)*4+j,(i+1)*4+(j+1)%4)]
                      for tri in [(a,c,b),(b,c,d)]]
                     + [(0,1,2),(0,2,3),(4*SEGMENTS,4*SEGMENTS+2,4*SEGMENTS+1),
                        (4*SEGMENTS,4*SEGMENTS+3,4*SEGMENTS+2)])
    rows = {}
    for side in "RL":
        min_by_part = {}
        contacts = {}
        for angle,amp in zip(ANGLES,amplitudes):
            mesh = trimesh.Trimesh(native_vertices(side,angle,amp),faces,process=False)
            ribbon = CollisionManager()
            ribbon.add_object("fpc",mesh)
            fpc_bounds = mesh.bounds
            for name, item_frame, cm, corners in home[side]:
                transform = pose(item_frame,angle)
                posed = corners@transform[:3,:3].T+transform[:3,3]
                separation = np.maximum(np.maximum(fpc_bounds[0]-posed.max(axis=0),
                                                    posed.min(axis=0)-fpc_bounds[1]),0.)
                lower_bound = np.linalg.norm(separation)
                if lower_bound > 0 and name in min_by_part and lower_bound >= min_by_part[name][1]:
                    continue
                cm.set_transform(name, transform)
                hit = lower_bound == 0 and cm.in_collision_other(ribbon)
                clearance = 0. if hit else cm.min_distance_other(ribbon)
                if hit:
                    contacts.setdefault(name,[]).append(float(angle))
                if name not in min_by_part or clearance < min_by_part[name][1]:
                    min_by_part[name] = [float(angle),float(clearance)]
        rows[side] = {"evaluated_part_count":len(home[side]),"contact_screen":contacts,
                      "minima":sorted(([name,*row] for name,row in min_by_part.items()),key=lambda x:x[-1])}
        print("FPC clearance",side,rows[side]["minima"][:8],flush=True)
    return rows


def gland(width, slack, shrink, swell, tolerance=.006):
    d_lo = (.600-.010)*shrink
    d_hi = (.600+.010)*swell
    h_lo = .465-tolerance
    h_hi = .465+tolerance+slack
    return {"cs_mm":[d_lo,d_hi], "axial_mm":[h_lo,h_hi],
            "width_mm":[width-tolerance,width+tolerance],
            "compression_percent":[100*(1-h_hi/d_lo),100*(1-h_lo/d_hi)],
            "fill_percent":[100*math.pi*d_lo**2/4/(h_hi*(width+tolerance)),
                            100*math.pi*d_hi**2/4/(h_lo*(width-tolerance))]}


def range_checks(base, out):
    old = read(base/"LID_GLAND_AND_LATCH_WC.json")
    data = read(PROJECT/"ssot"/"WP4_INTERFACE_PARAMETERS.json")
    w = data["functions_mm"]["port_gland_width"]
    free = data["functions_mm"]["contact_free_height"]
    work = data["functions_mm"]["contact_work_height"]
    pr = data["functions_mm"]["det_recess"]
    travel = free - data["functions_mm"]["contact_full_height"]
    general_assembly_height = .254
    board_seat_project = .120
    broad = general_assembly_height + board_seat_project
    do_not_double_count = broad + .1524 + .127
    stroke = free-work
    stock = station(out, "WP4_STOCK_TARGET", "fixed", 0)
    cell = station(out, "BAT_LEG_R", "fixed", 0)
    cover_width = float(data["cover_groove_width"])
    return {"status":"NOT FOR FAB",
            "cover_legacy":old,"cover_nominal_screen":gland(cover_width, .006, 1.,1., .004),
            "cover_environment_screen":gland(cover_width, .006, .985,1.012, .004),
            "port_environment_screen":gland(w,.010,.985,1.012),
            "port_squeeze_fill_targets_percent": [[15.,30.],[70.,85.]],
            "port_descriptive_limits": "Cover 0.790 ±0.004 and 0..0.006 clamp gap; port 0.776 ±0.006 and 0..0.010 clamp gap. "
                                       "Measured assembly stack, seal media and IP65 evidence are pending.",
            "connector_height_mm":{"free":free,"fully_compressed":free-travel,"working":work,"nominal_stroke":stroke,
                    "minimum_full_travel_from_drawing":travel-.127,
                    "datasheet_general_assembly_band_plus_mechanical":broad,
                    "preliminary_normal_compression":[stroke-broad,stroke+broad],
                    "preliminary_det_compression":[stroke-pr-broad-.020,stroke-pr+broad+.020],
                    "additional_independent_pin_and_coplanarity_envelope_if_required":do_not_double_count,
                    "conservative_normal_compression":[stroke-do_not_double_count,stroke+do_not_double_count],
                    "supplier_height_and_det_sequence":"BLOCKED. The exact relation between generic assembly, "
                     "pin length and coplanarity tolerances requires part-specific measurement or drawing from Mill-Max.",
                    "maximum_conditional_det_order_error_mm":.020+2*.1524,
                    "nominal_recess_for_det_order_mm":pr,
                    "lateral_error_project_per_axis":.12,
                    "lateral_margin_with_general_angle_and_diameter_mm":
                        (data["functions_mm"]["target_pad_d"]-data["functions_mm"]["contact_tip_d"])/2
                        -math.hypot(.12,.12)-work*math.tan(math.radians(2))-.0254,
                    "nominal_crown_projection_edge_margin_mm":
                     (data["functions_mm"]["target_pad_d"]-data["functions_mm"]["contact_tip_d"])/2-math.hypot(.12,.12),
                    "pin_angle_general_deg":2, "pin_diameter_general_mm":.0508,
                    "direct_nominal_stock_target_vs_bat_leg_mm3":clash(stock,cell)},
            "cell_load":{"min_capacity_mAh":600,"max_charge_A":.3,"max_continuous_discharge_A":.6,
                         "system_peak_W":2.65,"supply_A_3p2V_ideal":2.65/3.2,
                         "nominal_A1_A2_peak_supply_A_3p7V_ideal":2.65/3.7,
                         "A0_reference_current_A_820mW_3p4V_ideal":.820/3.4,
                         "historic_peak_duration":"A1/A2 historical extreme pulse <0.5 ms; not a steady thermal budget.",
                         "load_source_files":[
                             "research/P04.02/source/outputs/P04.02_Five_Supply_Current_Thermal.csv",
                             "research/P04.03/source/outputs/P04.03_Runtime_9Scenarios_210mAh.csv"],
                         "supply_A_3p0V_ideal":2.65/3.0,"supply_A_3p2V_90pc":2.65/(3.2*.9),
                         "max_input_W_3p2V":.6*3.2,"charge_voltage_V":4.2,
                         "acceptance":"BLOCKED: the inherited peak exceeds the candidate continuous rating. No exact protected-pack pulse/buffer allocation proof. "
                                      "Inherited buffer allocation, charge limits and transient data remain unqualified."}}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--base", required=True, type=Path)
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--pilot", action="store_true")
    p.add_argument("--skip-motion", action="store_true")
    args = p.parse_args()
    if args.pilot:
        result = pilot_intersections(args.base, args.out, (0,))
        write_json(args.out/"PILOT_INTERFERENCE.json", result)
        print(result)
        return
    def run(name, fn,*values):
        write_json(args.out/(name+".json"),fn(*values))
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(run,"INTERFERENCE",all_intersections,args.base,args.out),
                   pool.submit(run,"ENVIRONMENT_AND_POWER",range_checks,args.base,args.out)]
        if not args.skip_motion:
            futures += [pool.submit(run,"FPC_NATIVE_SURFACE",joint_check,args.out,"RL"),
                        pool.submit(run,"FPC_CLEARANCE",fpc_clearance,args.base,args.out)]
        for future in futures:
            future.result()


if __name__ == "__main__":
    main()
