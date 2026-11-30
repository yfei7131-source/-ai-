"""Compile changed WP5 parts and audit original OpenSCAD assembly exports."""
import argparse
import ast
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory

from check_assembly_cavities import examine
from openscad_run import build_part, evaluate
from package_r2 import parse_manifest

ROOT = Path(__file__).resolve().parents[1]
MASTER = "ZYD_HALO_P05.03_R3_Master_Assembly.scad"
MAIN = [(f"{v}_R{a:02d}_L{a:02d}", v,a,a,"DUAL",False,{})
        for v in ("A0","A1","A2") for a in (0,45,90)]


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8",newline="\n")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dependencies(path, root, result=None):
    result = {} if result is None else result
    name = path.resolve().relative_to(root.resolve()).as_posix()
    if name in result:
        return result
    result[name] = sha(path)
    for target in re.findall(r"(?m)^\s*(?:include|use)\s+<([^>]+)>",path.read_text(encoding="utf-8-sig")):
        dependencies(path.parent/target,root,result)
    return result


def baseline_manifest(base):
    inventory = base / "SHA256SUMS.txt"
    allowed = {
        "824d3c1c18a9037593b361759683fa51354bd6ebc360f09ed1be909aee5bd3b2": 978,
        "c563d25bee585aa3285a6f0fe2f94953fe574a28dc30ee8b30480932f297fbff": 1155,
    }
    manifest = parse_manifest(inventory.read_bytes())
    if allowed.get(sha(inventory)) != len(manifest):
        raise ValueError("Unrecognized R1 or R2 source manifest")
    for name,digest in manifest.items():
        if sha(base/name)!=digest:
            raise ValueError("Upstream hash mismatch: "+name)
    return manifest


def accepted(record,path):
    m = record.get("mesh",{})
    good = bool(m and m["watertight"] and m["winding_consistent"] and m["signed_volume_mm3"]>0
                and not any(m[key] for key in (
                    "border_edges","non_manifold_edges","non_manifold_vertices","duplicate_facets",
                    "degenerate_facets","invalid_stored_normals","opposing_stored_normals")))
    if good and not m["valid_part"]:
        try:
            record["cavities"]=examine(path)
        except AssertionError as err:
            record["cavity_error"]=repr(err)
            good=False
    record["accepted"]=good and not record["diagnostics"] and record["returncode"]==0
    return record


def scene_instances(log):
    return [{"id":tag[1],"frame":tag[2],"offset_mm":tag[3]}
            for line in log.splitlines() if line.startswith('ECHO: "WP1_INSTANCE",')
            for tag in [ast.literal_eval("("+line[6:]+")")]]


def named_cases():
    pairs=MAIN.copy()
    for v in ("A0","A1","A2"):
        for right,left in ((0,90),(90,0)):
            pairs.append((f"{v}_R{right:02d}_L{left:02d}",v,right,left,"DUAL",False,{}))
    for mode in ("RIGHT_ONLY","DUAL"):
        pairs.append((f"A1_OPEN_NECK_{mode}","A1",0,0,mode,True,{}))
        pairs.append((f"A1_OPEN_NECK_{mode}_UNLOCKED","A1",0,0,mode,True,{"WP5_LOCK_LIFT_MM":2.35,"WP5_R1_ADJUSTER_DRAW_MM":.70}))
    pairs.append(("A0_OPEN_NECK_DUAL","A0",0,0,"DUAL",True,{}))
    pairs.append(("A0_OPEN_NECK_RIGHT_ONLY","A0",0,0,"RIGHT_ONLY",True,{}))
    pairs.append(("A0_OPEN_RIGHT_ONLY","A0",0,0,"RIGHT_ONLY",False,{}))
    pairs.append(("A1_OPEN_RIGHT_ONLY","A1",0,0,"RIGHT_ONLY",False,{}))
    pairs.append(("A1_OPEN_NECK_DUAL_DRAW","A1",0,0,"DUAL",True,
                  {"WP5_LOCK_LIFT_MM":2.35,"WP5_R1_ADJUSTER_DRAW_MM":.70,"WP5_BAND_DRAW_MM":3.0,"LEG_SLIDE_MM":2.0,"WP5_LEG_DROP_MM":18.0}))
    return pairs


def run(args,scratch):
    b,cad,out=args.base,scratch/"cad_scad",args.out
    manifest=baseline_manifest(b)
    out.mkdir(parents=True,exist_ok=True)
    shutil.copytree(ROOT/"cad_scad",cad)
    compiler = subprocess.run([str(args.openscad),"--version"],capture_output=True,check=True)
    (out/"logs").mkdir(exist_ok=True)
    for stream in ("stdout","stderr"):
        (out/"logs"/f"version.{stream}.log").write_bytes(getattr(compiler,stream))
    wrappers=scratch/"wrappers"
    wrappers.mkdir()

    def part(name):
        path=cad/"parts"/(name+".scad")
        deps = dependencies(path,cad)
        prev=b/"cad_scad"/"parts"/path.name
        stl=out/"stl/parts"/(name+".stl")
        rel=stl.relative_to(out).as_posix()
        if prev.is_file() and dependencies(prev,b/"cad_scad")==deps:
            stl.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(b/rel,stl)
            if sha(stl)!=manifest[rel]:
                raise ValueError("Inherited STL hash failure: "+name)
            return name,{"stl":rel,"mesh_sha256":manifest[rel],"accepted":True,"inherited":True,"dependencies":deps}
        if name.startswith("HNG_STOP_"):
            w=wrappers/path.name
            w.write_text(f"include <../cad_scad/params.scad>\nuse <../cad_scad/parts/{name}.scad>\n"
                         f"part_{name}(PIVOT_{name[-1]},HINGE_CANT_DEG);\n",encoding="utf-8")
            rec=evaluate(args.openscad,w,stl,out/"logs/parts"/name,strict=True,locate_defects=True,
                         backend=args.backend)
        else:
            rec=build_part(args.openscad,cad,name,out,wrappers,backend=args.backend)
        rec=accepted(rec,stl)
        print("PART",name,rec["accepted"],rec["warnings"],flush=True)
        return name,rec|{"stl":rel,"inherited":False,"dependencies":deps,
                         "mesh_sha256":rec.get("mesh",{}).get("sha256")}

    def assembly(case):
        name,v,r,l,mode,band,mods=case
        defines={"VARIANT":v,"FOLD_ANGLE_R":r,"FOLD_ANGLE_L":l,"PORT_MODE":mode,"BAND_ATTACHED":band,
                 "WP1_AUDIT":True}|mods
        stl=out/"stl/master"/(name+".stl")
        log=out/"logs/master"/name
        rec=accepted(evaluate(args.openscad,cad/MASTER,stl,log,defines=defines,strict=True,
                              locate_defects=True,backend=args.backend,timeout=args.render_seconds),stl)
        msg="\n".join(Path(rec[ch]).read_text(encoding="utf-8",errors="replace") for ch in ("stdout","stderr"))
        rec["instances"]=scene_instances(msg)
        rec["configuration"]=defines
        rec["stl"]=stl.relative_to(out).as_posix()
        print("ASSEMBLY",name,rec["accepted"],rec["warnings"],len(rec["instances"]),flush=True)
        return name,rec

    def pose_echo(case):
        name,v,r,l,mode,band,mods=case
        defs={"VARIANT":v,"FOLD_ANGLE_R":r,"FOLD_ANGLE_L":l,"PORT_MODE":mode,"BAND_ATTACHED":band,
              "WP1_AUDIT":True}|mods
        target=out/"logs/poses"/(name+".echo")
        target.parent.mkdir(exist_ok=True,parents=True)
        cmd=[str(args.openscad),"--hardwarnings"]
        for k,value in defs.items():
            cmd.extend(["-D",f"{k}={json.dumps(value)}"])
        cmd.extend(["-o",str(target.resolve()),str((cad/MASTER).resolve())])
        native=subprocess.run(cmd,check=True,capture_output=True,timeout=90)
        for stream in ("stdout","stderr"):
            target.with_suffix(f".{stream}.log").write_bytes(getattr(native,stream))
        rows=scene_instances(target.read_text(encoding="utf-8"))
        if not rows:
            raise ValueError("No native pose readback: "+name)
        return name,{"configuration":defs,"instances":rows,"command":cmd}

    def draw_probe(job):
        part_name,gap=job
        label=f"{part_name}_{round(gap*1000):04d}"
        wrapper=wrappers/(label+".scad")
        wrapper.write_text(f"use <../cad_scad/parts/{part_name}.scad>\npart_{part_name}({gap:.4f});\n",
                           encoding="utf-8")
        stl=out/"stl/port_draw"/(label+".stl")
        rec=accepted(evaluate(args.openscad,wrapper,stl,out/"logs/port_draw"/label,
                              strict=True,locate_defects=True,backend=args.backend),stl)
        return label,rec|{"stl":stl.relative_to(out).as_posix(),"gap_mm":gap,"part":part_name}

    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        if "instances" in args.stages:
            cases=named_cases()
            aliases=[(name.replace("A1_","A2_",1),"A2",r,l,mode,band,defs)
                     for name,v,r,l,mode,band,defs in cases if v=="A1" and "_OPEN_" in name]
            write(out/"ASSEMBLY_DEFINES_READBACK.json",dict(pool.map(pose_echo,cases+aliases)))
        if "ports" in args.stages:
            jobs=[(f"{part}_{side}",gap) for part in ("ORING_8P_RING","CONN_8P_PINS") for side in "RL"
                  for gap in (.013,.06,.135,.185,.21,.25,.42,.54,2.)]
            write(out/"DRAW_PROBE_AUDIT.json",dict(pool.map(draw_probe,jobs)))
        if "parts" in args.stages:
            ready=dict(pool.map(part,sorted(p.stem for p in (cad/"parts").glob("*.scad"))))
            write(out/"PART_AUDIT.json",ready)
        if "master" in args.stages:
            case_list=[c for c in named_cases() if not args.cases or any(re.search(k,c[0]) for k in args.cases)]
            all_records=out/"ASSEMBLY_AUDIT.json"
            result=read(all_records) if all_records.is_file() else {}
            pending=[pool.submit(assembly,c) for c in case_list if c[0] not in result]
            for fut in as_completed(pending):
                name,record=fut.result()
                result[name]=record
                write(all_records,result)
        if "fpc" in args.stages:
            # The FPC source and laminate are byte-identical; verify each inherited native pose.
            for suffix in ("fpc_pose",):
                folder=out/"stl"/suffix
                folder.mkdir(parents=True,exist_ok=True)
                for item in sorted((b/"stl"/suffix).glob("*.stl")):
                    dest=folder/item.name
                    shutil.copyfile(item,dest)
                    assert sha(dest)==manifest[dest.relative_to(out).as_posix()]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--base",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--openscad",type=Path,required=True)
    p.add_argument("--scratch",type=Path)
    p.add_argument("--backend",choices=("CGAL","Manifold"))
    p.add_argument("--jobs",type=int,default=6)
    p.add_argument("--stages",nargs="+",default=["parts","master","fpc","ports"])
    p.add_argument("--cases",nargs="+")
    p.add_argument("--render-seconds",type=int,default=600)
    a=p.parse_args()
    with TemporaryDirectory(prefix="wp5-",dir=a.scratch) as tmp:
        run(a,Path(tmp))


if __name__=="__main__":
    main()
