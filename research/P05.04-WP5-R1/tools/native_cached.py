"""Incrementally render assembled exact component meshes with the native Manifold backend."""
import argparse, json, re, shutil, subprocess, struct, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from compile_wp5 import accepted, read, sha, write
from mesh_check import mesh_metrics
from openscad_run import DIAGNOSTIC

def batch(a):
    index=read(a.source/"POSED_COMPONENT_STL_INDEX.json")
    a.output.mkdir(parents=True,exist_ok=True)
    model_dir=a.output/"cache"
    model_dir.mkdir(exist_ok=True)
    records=a.output/"batch_records";records.mkdir(exist_ok=True)
    def one(name):
        spec=index[name]; src=a.source/spec["stl"]
        assert sha(src)==spec["sha256"]
        key=sha(src); record=records/(name+".json")
        target=a.output/"stl/master"/(name+".stl");target.parent.mkdir(parents=True,exist_ok=True)
        if record.is_file() and target.is_file():
            old=read(record)
            if old.get("input_sha256")==key and old.get("mesh",{}).get("sha256")==sha(target) and old["accepted"]:
                return name,old
        data=src.read_bytes(); assert len(data)==84+50*spec["total_triangles"]
        scene=model_dir/name;scene.mkdir(exist_ok=True)
        inputs=[]
        for group in spec["groups"]:
            begin=group["first_triangle_zero_based"]
            count=group["triangles"]
            member=scene/(group["id"]+".stl")
            member.write_bytes(bytes(80)+struct.pack("<I",count)+data[84+50*begin:84+50*(begin+count)])
            inputs.append(f'import("{member.name}");')
        script=scene/"assembly.scad"; script.write_text("union(){\n"+"\n".join(inputs)+"\n}\n",encoding="ascii")
        raw=a.output/"logs/master";raw.mkdir(parents=True,exist_ok=True)
        stdout,stderr=[raw/f"{name}.{s}.log" for s in ("stdout","stderr")]
        command=[str(a.openscad),"--backend",a.backend,"--hardwarnings","--export-format","binstl","-o",str(target),str(script)]
        start=time.monotonic()
        with stdout.open("wb") as out, stderr.open("wb") as err:
            try:
                ret=subprocess.run(command,cwd=scene,stdout=out,stderr=err,timeout=a.seconds).returncode
            except subprocess.TimeoutExpired:
                ret=124
        diag=[line for f in (stdout,stderr) for line in f.read_text(encoding="utf-8",errors="replace").splitlines() if DIAGNOSTIC.search(line)]
        result={"returncode":ret,"input_sha256":key,"command":command,"stl":target.relative_to(a.output).as_posix(),
                "members":len(inputs),"diagnostics":diag,"seconds":time.monotonic()-start}
        if target.is_file():
            try: result["mesh"]=mesh_metrics(target,locate_defects=True)
            except ValueError as error: result["mesh_error"]=str(error)
        accepted(result,target)
        write(record,result)
        print(name,ret,result["accepted"],{k:result.get("mesh",{}).get(k) for k in
             ("degenerate_facets","non_manifold_edges","non_manifold_vertices")},flush=True)
        return name,result
    names=[n for n in index if not a.cases or any(re.fullmatch(k,n) for k in a.cases)]
    with ThreadPoolExecutor(max_workers=a.jobs) as pool:
        write(a.output/"NATIVE_ASSEMBLIES.json",dict(pool.map(one,names)))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("source","output","openscad"):p.add_argument("--"+name,type=Path,required=True)
    p.add_argument("--backend",choices=("CGAL","Manifold"),default="Manifold")
    p.add_argument("--jobs",type=int,default=4)
    p.add_argument("--seconds",type=float,default=150)
    p.add_argument("--cases",nargs="+")
    batch(p.parse_args())
