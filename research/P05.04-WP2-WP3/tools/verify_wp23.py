#!/usr/bin/env python3
"""Replay the WP2+WP3 native CAD regressions using the recovered engineering inputs."""
import argparse
import ast
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
import itertools
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import zipfile

import numpy as np
from scipy.spatial import cKDTree
import trimesh
from trimesh.collision import CollisionManager

from fpc_model import curve_stats, fpc_mesh, emit_scad, write_json
from compare_axes import hinge_pose

PROJECT=Path(__file__).resolve().parents[1]
MASTER="ZYD_HALO_P05.03_R3_Master_Assembly.scad"
BASELINE="615d6dabe6046790b96201b55403ee8cd26dba5c"
WP1_SHA="e38d5a01f207eef8997dd7c7160b58ffc100b8e022b83eaacb23f9f3db04c9e0"
ICD_SHA="5da466f1f3f5dde524552565ce66f27b165ae8c29987c823e502b26adfbbcd40"
MOTION_STEP_DEG=.25
SEAM_PAIRS=[
    (a+"_"+s,b+"_"+s) for s in "RL"
    for a,b in (("LID_TMP","LEG_BAT_SHL"),("SHL_TMP","LEG_BAT_LID"),("LID_TMP","SNAP_LATCH"))
]
SEAM_PAIRS.extend([
    ("LEG_BAT_SHL_R","A0_TAIL_LID_R"),("LEG_BAT_LID_R","A0_TAIL_SHL_R"),
    ("LEG_BAT_SHL_R","HALO_GUIDE_R"),("LEG_BAT_SHL_L","HALO_GUIDE_L"),
])
CONTACT_DIAGNOSTICS=(
    "WARNING: Object may not be a valid 2-manifold and may need repair!",
    "EXPORT-WARNING: Exported object may not be a valid 2-manifold and may need repair",
)


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def verified_extract(original,target,expected):
    digest=sha(original)
    if digest!=expected:
        raise ValueError(f"Unexpected upstream ZIP hash {original.name}: {digest}")
    with zipfile.ZipFile(original) as z:
        if z.testzip() is not None:
            raise ValueError("Upstream CRC failure")
        names=z.namelist()
        rows=[l.split(maxsplit=1) for l in z.read("SHA256SUMS.txt").decode("utf-8-sig").splitlines()]
        hashes={n.strip():h for h,n in rows}
        if len(names)!=len(set(names)) or set(names)-{"SHA256SUMS.txt"}!=hashes.keys():
            raise ValueError("Upstream ZIP manifest inventory failure")
        for name,d in hashes.items():
            if not (target/name).resolve().is_relative_to(target.resolve()):
                raise ValueError(name)
            if hashlib.sha256(z.read(name)).hexdigest()!=d:
                raise ValueError(f"Upstream payload mismatch {name}")
        z.extractall(target)
    return {"sha256":digest,"verified_payloads":len(hashes)}


def poses(catalog):
    return {v:catalog["poses"][v+"_R00_L00"]["component_preserving_instances"] for v in ("A0","A1","A2")}


def apply_frame(frame,model,angle):
    if frame in ("hinge_L","hinge_R"):
        side=frame[-1]
        return hinge_pose(model["sides"][side]["pivot_mm"],side,angle,False)
    return np.eye(4)


def launch(exe,cad,variant,angle,output,logs,selected=()):
    from openscad_run import evaluate
    args={"VARIANT":variant,"FOLD_ANGLE_R":angle,"FOLD_ANGLE_L":angle,"WP1_AUDIT":True}
    if selected:
        args["WP1_PART_FILTER"]=list(selected)
    return evaluate(exe,cad/MASTER,output,logs,defines=args,strict=True,locate_defects=True)


def build_parts(exe,cad,old_cad,wp1,catalog,model,out,scratch,jobs):
    from openscad_run import evaluate,build_part
    parts=catalog["parts"]
    review={}
    changed=[]
    for pid,metadata in sorted(parts.items()):
        rel=Path("parts",pid+".scad")
        if sha(cad/rel)!=metadata["source_sha256"]:
            changed.append(pid)
            continue
        if sha(old_cad/rel)!=metadata["source_sha256"]:
            raise ValueError(f"WP1 source hash mismatch {pid}")
        dest=out/"stl/parts"/(pid+".stl")
        dest.parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(wp1/metadata["mesh"],dest)
        review[pid]={"inherited":True,"source_sha256":metadata["source_sha256"],
                     "mesh_sha256":sha(dest),"stl":dest.relative_to(out).as_posix(),
                     "mesh_mm3":metadata["signed_volume_mm3"],"size_mm":metadata["size_mm"]}
    def render(pid):
        if pid.startswith("HNG_STOP_"):
            entry=cad.parent/"wrappers"/(pid+".scad")
            entry.parent.mkdir(exist_ok=True)
            entry.write_text(f"include <../cad_scad/params.scad>\nuse <../cad_scad/parts/{pid}.scad>\n"
                             f"part_{pid}(PIVOT_{pid[-1]},HINGE_CANT_DEG);\n",encoding="utf-8")
            rec=evaluate(exe,entry,out/"stl/parts"/(pid+".stl"),out/"logs/parts"/pid,
                         strict=True,locate_defects=True)
        else:
            rec=build_part(exe,cad,pid,out,cad.parent/"wrappers")
        m=rec.get("mesh",{})
        print("changed_part",pid,rec["returncode"],rec["warnings"],m.get("valid_part"),flush=True)
        if rec["returncode"] or rec["diagnostics"] or not m.get("valid_part"):
            raise ValueError(f"Invalid new part {pid}: {rec}")
        return pid,{"inherited":False,"source_sha256":sha(cad/"parts"/(pid+".scad")),
                    "mesh_sha256":m["sha256"],"stl":(Path("stl/parts")/(pid+".stl")).as_posix(),
                    "mesh_mm3":m["signed_volume_mm3"],"size_mm":m["size_mm"],"native":rec}
    with ThreadPoolExecutor(jobs) as pool:
        review.update(pool.map(render,changed))
    return dict(sorted(review.items()))


def bounded_surface_match(a,b):
    """A vertex bijection with the same faces bounds both complete triangle surfaces."""
    v1,v2=a.vertices,b.vertices
    if len(v1)==len(v2):
        d,m=cKDTree(v2).query(v1)
        if len(set(m))==len(v2):
            def tri(f):
                f=np.sort(f,axis=1)
                return f[np.lexsort(f.T[::-1])]
            if np.array_equal(tri(m[a.faces]),tri(b.faces)):
                return {"distance_mm":float(max(d)),"method":"bijection_barycentric_bound"}
    def samples(x):
        t=x.triangles
        return np.concatenate((x.vertices,t.mean(axis=1), (t[:,0]+t[:,1])/2,
                               (t[:,0]+t[:,2])/2,(t[:,1]+t[:,2])/2))
    da=trimesh.proximity.closest_point(b,samples(a))[1]
    db=trimesh.proximity.closest_point(a,samples(b))[1]
    return {"distance_mm":float(max(da.max(),db.max())),"method":"bidirectional_triangle_surface_samples"}


def nonadjacent_strip_intersections(mesh):
    # Each chunk contains eight complete side-band sections of the canonical mesh.
    side_count=len(mesh.faces)-4
    chunks=[mesh.submesh([np.arange(i,min(i+64,side_count))],append=True,repair=False)
            for i in range(0,side_count,64)]
    indexes=[]
    for i,c in enumerate(chunks):
        cm=CollisionManager()
        cm.add_object(str(i),c)
        indexes.append(cm)
    hits=[]
    for i,c in enumerate(chunks):
        for j in range(i+2,len(chunks)):
            if indexes[j].in_collision_single(c):
                hits.append([i,j])
    return hits


def native_fpc(exe,cad,model,out,jobs):
    from mesh_check import load_stl
    def run(pair):
        side,angle=pair
        pid="FPC_DYN_FLEX_"+side
        label=f"{side}_{angle:02}"
        dst=out/"stl/fpc_pose"/(label+".stl")
        native=launch(exe,cad,"A0",angle,dst,out/"logs/fpc"/label,(pid,))
        m=native.get("mesh",{})
        if native["returncode"] or native["diagnostics"] or not m.get("valid_part"):
            raise ValueError(f"FPC {label} native export failed: {native}")
        expected=fpc_mesh(model,side,angle)
        measured=load_stl(dst)[0]
        result=bounded_surface_match(expected,measured)
        result["native"]=native
        result["nonadjacent_strip_intersections"]=nonadjacent_strip_intersections(expected)
        result["path"]=dst.relative_to(out).as_posix()
        return label,result
    tasks=list(itertools.product("RL",range(91)))
    with ThreadPoolExecutor(jobs) as pool:
        rows={}
        for i,(label,result) in enumerate(pool.map(run,tasks),1):
            rows[label]=result
            if i%30==0 or i==len(tasks):
                print(f"native FPC mesh pairs {i}/{len(tasks)}",flush=True)
    return rows


def load_meshes(out,parts):
    return {p:trimesh.load_mesh(out/r["stl"],process=True) for p,r in parts.items()}


def scan_fpc(model,meshes,frames,out):
    rows=[]
    exclude={f"FPC_{name}_{side}" for name in ("DYN_FLEX","FIX_ANCHOR","MOV_ANCHOR") for side in "RL"}
    for k,a in enumerate(np.linspace(0,90,round(90/MOTION_STEP_DEG)+1)):
        matrices={f:apply_frame(f,model,a) for f in ("fixed","hinge_R","hinge_L")}
        manager=CollisionManager()
        for p,frame in frames.items():
            if p not in exclude:
                manager.add_object(p,meshes[p],matrices[frame])
        ribbons={side:fpc_mesh(model,side,a) for side in "RL"}
        for side,surf in ribbons.items():
            overlaps=manager.in_collision_single(surf,return_names=True)[1]
            dist,part=manager.min_distance_single(surf,return_name=True)
            holders=CollisionManager()
            for name,f in (("FIX_ANCHOR","fixed"),("MOV_ANCHOR","hinge_"+side)):
                p=f"FPC_{name}_{side}"
                holders.add_object(p,meshes[p],matrices[f])
            anchor_hits=holders.in_collision_single(surf,return_names=True)[1]
            profile=curve_stats(model,side,a)
            rings=surf.vertices.reshape(-1,4,3)
            edge_lengths=np.linalg.norm(np.diff(rings,axis=0),axis=2)
            neg=np.linalg.norm(np.diff(rings.mean(axis=1),axis=0),axis=1)
            profile.update({
                "angle_deg":float(a),"side":side,"clearance_mm":float(dist),"nearest":part,
                "collision_ids":sorted(overlaps),"anchor_collision_ids":sorted(anchor_hits),
                "open_cad_edge_lengths_mm":edge_lengths.sum(axis=0).tolist(),
                "max_local_edge_length_relative_change":float(np.max(abs(edge_lengths/neg[:,None]-1))),
            })
            rows.append(profile)
        if k%120==0:
            print(f"physical ribbon vs actual assembly triangle meshes: {a:g} deg",flush=True)
    write_json(out/"FPC_MOTION_AUDIT.json",rows)
    return rows


def replay_assemblies(exe,cad,frames,out,scratch,jobs):
    def state(case):
        variant,a=case
        stem=f"{variant}_R{a:02}_L{a:02}"
        record=launch(exe,cad,variant,a,out/"stl/master"/(stem+".stl"),out/"logs/master"/stem)
        observed=[]
        for output in ("stdout","stderr"):
            for l in Path(record[output]).read_text(encoding="utf-8",errors="replace").splitlines():
                if l.startswith('ECHO: "WP1_INSTANCE",'):
                    observed.append(ast.literal_eval(l[6:])[1])
        expected=[i["part_id"] for i in frames[variant]]
        record["membership_matches_wp1"]=sorted(observed)==sorted(expected)
        if not record["membership_matches_wp1"] or record["returncode"]!=0 or "mesh" not in record:
            raise ValueError(f"Native master {stem} failed integrity: {record}")
        record["ordinary_diagnostics"]=[
            d for d in record["diagnostics"] if d["message"].strip() not in CONTACT_DIAGNOSTICS
            and not re.fullmatch(r"\s*Simple:\s*no",d["message"])
        ]
        print(stem,"native warnings",record["warnings"],"degenerate",record["mesh"]["degenerate_facets"],flush=True)
        return stem,record

    def witness(task):
        pair,a=task
        stem=f"{pair[0]}__{pair[1]}_{a:02}"
        return stem,launch(exe,cad,"A0",a,scratch/(stem+".stl"),out/"logs/seam"/stem,pair)

    with ThreadPoolExecutor(min(jobs,4)) as pool:
        states=dict(pool.map(state,itertools.product(("A0","A1","A2"),(0,45,90))))
    with ThreadPoolExecutor(jobs) as pool:
        seams=dict(pool.map(witness,itertools.product(SEAM_PAIRS,(0,45,90))))
    return states,seams


def readback(exe,cad,out):
    from openscad_run import evaluate
    entry=cad.parent/"wp3_dimensions.scad"
    names=("stop_nose_span","stop_rotor_angles","stop_open_angles","stop_closed_angles","stop_rotor_z",
           "stop_fixed_z","stop_carrier_z","stop_rotor_root_size","stop_fixed_root_size",
           "stop_rotor_root_start","stop_fixed_root_start","lid_groove_depth","lid_groove_width",
           "lid_gasket_cs","lid_gasket_width_assembled","lid_seal_x_bounds","lid_seal_z_limit",
           "lid_seal_radius","seam_start_x","seam_end_x","seam_edge_relief")
    entry.write_text("use <cad_scad/wp3_mechanical.scad>\n"+
                     "\n".join(f'echo("WP3", "{name}", {name}());' for name in names)+"\n",encoding="utf-8")
    echo=out/"WP3_ACTUAL_SCAD_PARAMETERS.echo"
    evaluate(exe,entry,echo,out/"logs"/"wp3_readback",strict=True)
    return dict(ast.literal_eval(line[6:])[1:] for line in echo.read_text().splitlines()
                if line.startswith('ECHO: "WP3",'))


def stop_motion(meshes,model):
    values=[]
    for side in "RL":
        fixed=meshes["HNG_STOP_"+side]
        moving=meshes["HNG_MOV_"+side]
        cm=CollisionManager()
        cm.add_object("stator",fixed)
        angles=[-1,-.25,*np.linspace(0,90,361),90.25,91]
        for a in angles:
            rotated=moving.copy().apply_transform(hinge_pose(model["sides"][side]["pivot_mm"],side,a,False))
            distance=float(cm.min_distance_single(rotated))
            volume=0.0
            if distance<1e-4:
                volume=float(abs(trimesh.boolean.intersection([fixed,rotated],engine="manifold").volume))
            values.append({"side":side,"angle_deg":float(a),"gap_mm":distance,"intersection_mm3":volume})
    return values


def wc_seal(p):
    depth,width,pin=p["lid_groove_depth"],p["lid_groove_width"],p["lid_gasket_cs"]
    fit={}
    for scenario,scale,tol in (("precision_candidate",(1,1),.01),("environment_sensitivity",(.985,1.012),.01),
                               ("coarse_process_sensitivity",(1,1),.15)):
        cases=[]
        for cd,cw,dd,dg,material in itertools.product((-tol,tol),(-tol,tol),(-.01,.01),(0,.01),scale):
            h=depth+cd+dg
            d=(pin+dd)*material
            cases.append(((d-h)/d*100,100*math.pi*d*d/(4*h*(width+cw))))
        fit[scenario]={"compression_pct_range":[min(a for a,_ in cases),max(a for a,_ in cases)],
                       "fill_pct_range":[min(b for _,b in cases),max(b for _,b in cases)]}
    return {"cover":fit,"nominal_compressed_profile_span_mm":p["lid_gasket_width_assembled"],
            "critical_assumptions":{
                "seal_cross_section_tol_mm":.01,"clamped_plate_gap_mm":[0,.01],
                "depth_and_width_tol_precision_mm":.01,"cold_aged_to_hot_effective_diameter_multiplier":[.985,1.012],
                "targets":{"compression_pct":[15,30],"fill_pct":[70,85]}},
            "snap_worst_gap_mm":{
                "pocket_x_nominal":.07,"pocket_x_wc":.04,"pocket_z_nominal_min":.06,"pocket_z_wc_min":.03,
                "lid_pocket_floor_nominal":.06,"lid_pocket_floor_wc":.03,
                "shell_pocket_axis_nominal":.079,"shell_pocket_axis_wc":.049,
                "per_surface_assumed_tolerance_mm":.015},
            "8pin_final_groove":"BLOCKED_PENDING_WP4_SKU_AND_INTERFACE"}


def stop_strength(p):
    r0,r1=p["stop_nose_span"]
    axial_min,axial_max=p["stop_rotor_z"]
    requirement=1100.0
    rows=[]
    for torque in (250,800):
        force=torque/(r0-.04)
        face=(r1-r0-.08)*(axial_max-axial_min-.04)
        for key,root,angle in (
                ("moving_column",p["stop_rotor_root_size"],-34),
                ("fixed_column",p["stop_fixed_root_size"],-124)):
            x,y=np.array(root)-.05
            # Root in-plane shear and cantilever bending on both section axes.
            dx,dy=abs(math.sin(math.radians(angle))),abs(math.cos(math.radians(angle)))
            arm=axial_max-p["stop_rotor_root_start" if key.startswith("moving") else "stop_fixed_root_start"]
            sigma=force*arm*(dy/(x*y*y/6)+dx/(y*x*x/6))
            shear=force/(x*y)
            stress=1.45*math.hypot(sigma,math.sqrt(3)*shear)
            rows.append({"case":key,"torque_N_mm":torque,"force_N":force,"stress_screen_MPa":stress,
                         "SF_if_material_requirement_met":requirement/stress,"max_nominal_bearing_MPa":force/face})
        span=4.70
        radial_arm=r1-span
        throat_width=2*span*math.sin(math.radians(17.1/2))-.05
        section_depth=axial_max-4.53-.05
        root_z=section_depth*throat_width**2/6
        stress=1.45*math.hypot(force*radial_arm/root_z,math.sqrt(3)*force/(section_depth*throat_width))
        rows.append({"case":"moving_gusset_outer_neck","torque_N_mm":torque,"force_N":force,
                     "stress_screen_MPa":stress,"SF_if_material_requirement_met":requirement/stress})
    return {"cases":rows,"required_proof_stress_MPa":requirement,"stress_concentration_assumption":1.45,
            "material_candidate":"17-4PH H900 or verified equivalent",
            "material_qualification":"BLOCKED_COUPONS_FEA_TORQUE_RETENTION_AND_FASTENER_LOAD_PATH",
            "source":"https://www.atimaterials.com/Products/Documents/datasheets/stainless-specialty-steel/precipitationhardening/ati_17-4_tds_en_v2.pdf"}


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--wp1-package",type=Path,required=True)
    cli.add_argument("--icd-package",type=Path,required=True)
    cli.add_argument("--openscad",type=Path,required=True)
    cli.add_argument("--out",type=Path,required=True)
    cli.add_argument("--jobs",type=int,default=8)
    args=cli.parse_args()
    out=args.out.resolve()
    out.mkdir(exist_ok=False,parents=True)
    exe=args.openscad.resolve(strict=True)
    with TemporaryDirectory(prefix="wp23-") as td:
        scratch=Path(td)
        wp1,coord=scratch/"wp1",scratch/"coord"
        provenance={"wp1":verified_extract(args.wp1_package,wp1,WP1_SHA),
                    "coordination":verified_extract(args.icd_package,coord,ICD_SHA)}
        sys.path.insert(0,str(wp1))
        cat=json.loads((wp1/"ssot/P05.04_SHARED_ICD_v1.0.json").read_bytes())
        p0=PROJECT/"ssot/FPC_PATH_SSOT.json"
        model=json.loads(p0.read_bytes())
        cad=scratch/"candidate/cad_scad"
        shutil.copytree(PROJECT/"cad_scad",cad)
        emit_scad(p0,cad)
        if sha(cad/"fpc_generated.scad")!=sha(PROJECT/"cad_scad/fpc_generated.scad"):
            raise ValueError("Generated SCAD differs from repository geometry source")
        only_electronic=("CONN_8P","ORING_8P","LEG_BAT_LID","BAT_LEG","HALO_LOCK","HALO_GUIDE")
        for p in cad.glob("parts/*.scad"):
            if p.stem.startswith(only_electronic):
                assert sha(p)==cat["parts"][p.stem]["source_sha256"],p
        provenance["renderer"]=subprocess.check_output([str(exe),"--version"],stderr=subprocess.STDOUT).decode().strip()
        write_json(out/"INPUT_VERIFICATION.json",provenance)
        print("Verified engineering inputs",provenance,flush=True)
        parts=build_parts(exe,cad,wp1/"cad_scad",wp1,cat,model,out,scratch,args.jobs)
        write_json(out/"PART_AUDIT.json",parts)
        meshes=load_meshes(out,parts)
        instances=poses(cat)
        common={i["part_id"]:i["frame"] for rr in instances.values() for i in rr}
        parameters=readback(exe,cad,out)
        fit=wc_seal(parameters)
        stops=stop_motion(meshes,model)
        write_json(out/"STOP_CONTACT_AUDIT.json",stops)
        write_json(out/"STOP_STRENGTH_SCREEN.json",stop_strength(parameters))
        write_json(out/"LID_GLAND_AND_LATCH_WC.json",fit)
        print("Finished actual stop contact and dimensional calculations",flush=True)
        motion=scan_fpc(model,meshes,common,out)
        native=native_fpc(exe,cad,model,out,args.jobs)
        write_json(out/"FPC_NATIVE_SURFACE_AUDIT.json",native)
        states,seams=replay_assemblies(exe,cad,instances,out,scratch,args.jobs)
        write_json(out/"ASSEMBLY_AUDIT.json",states)
        write_json(out/"SEAM_AND_LATCH_REPLAY.json",seams)
        positives=[r for r in stops if 0.0<r["angle_deg"]<90.0 and r["intersection_mm3"]>1e-4]
        summary={
            "status":"NOT_FOR_FAB_CANDIDATE","parts":len(parts),
            "actually_revised_native_parts":sum(not v["inherited"] for v in parts.values()),
            "inherited_wp1_stl":sum(v["inherited"] for v in parts.values()),
            "fpc_geometry_pose_count":len(motion),"fpc_solid_export_count":len(native),
            "max_abs_fpc_length_error_mm":max(abs(r["length_mm"]-model["neutral_length_mm"]) for r in motion),
            "min_fpc_radius_mm":min(r["minimum_radius_mm"] for r in motion),
            "minimum_fpc_vs_hardware_clearance_mm":min(r["clearance_mm"] for r in motion),
            "fpc_sampled_collision_count":sum(bool(r["collision_ids"] or r["anchor_collision_ids"]) for r in motion),
            "max_fpc_native_surface_deviation_mm":max(r["distance_mm"] for r in native.values()),
            "fpc_meshes_with_nonadjacent_self_contact":sum(bool(n["nonadjacent_strip_intersections"]) for n in native.values()),
            "max_local_fpc_edge_length_relative_change":max(r["max_local_edge_length_relative_change"] for r in motion),
            "stop_interior_positive_volume_events":len(positives),
            "max_stop_interior_intersection_mm3":max((r["intersection_mm3"] for r in positives),default=0),
            "scad_geometry_parameters":parameters,
            "seam_latch_pair_replay_warnings":sum(r["warnings"] for r in seams.values()),
            "assembly_warnings":sum(r["warnings"] for r in states.values()),
            "assembly_degenerate_facets":{k:v["mesh"]["degenerate_facets"] for k,v in states.items()},
        }
        write_json(out/"WP2_WP3_EXECUTION_SUMMARY.json",summary)
        print(json.dumps(summary,indent=2),flush=True)

if __name__=="__main__":
    main()
