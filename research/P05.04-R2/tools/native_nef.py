"""Compile exact OpenSCAD/CGAL Nef subassemblies once and resume final native exports."""
import argparse, hashlib, json, re, shutil, subprocess, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from compile_wp5 import ROOT, MASTER, accepted, dependencies, read, sha, write
from fpc_material import PIVOTS, frame
from mesh_check import mesh_metrics
from openscad_run import DIAGNOSTIC

def native(exe,scad,dest,log,defs,secs):
    log.parent.mkdir(parents=True,exist_ok=True)
    dest.parent.mkdir(parents=True,exist_ok=True)
    cmd=[str(exe),"--backend","CGAL","--hardwarnings"]
    if dest.suffix==".stl":cmd+=["--export-format","binstl"]
    for k,value in defs.items():cmd+=["-D",k+"="+json.dumps(value)]
    cmd+=["-o",str(dest),str(scad)]
    files=[log.with_suffix("."+x+".log") for x in ("stdout","stderr")]
    start=time.monotonic()
    with files[0].open("wb") as out,files[1].open("wb") as err:
        try:rc=subprocess.run(cmd,cwd=scad.parent,stdout=out,stderr=err,timeout=secs).returncode
        except subprocess.TimeoutExpired:rc=124
    diag=[line for f in files for line in f.read_text(encoding="utf-8",errors="replace").splitlines() if DIAGNOSTIC.search(line)]
    return {"command":cmd,"returncode":rc,"diagnostics":diag,"elapsed_s":time.monotonic()-start}

def tasks(a):
    o=a.out
    o.mkdir(parents=True,exist_ok=True)
    cad=o/"cad_source"
    shutil.copytree(ROOT/"cad_scad",cad,dirs_exist_ok=True)
    snapshot={p.relative_to(cad).as_posix():sha(p) for p in sorted(cad.rglob("*.scad"))}
    compiler=sha(a.openscad.with_suffix(".exe")) if a.openscad.with_suffix(".exe").is_file() else sha(a.openscad)
    source_sig=hashlib.sha256(json.dumps([snapshot,compiler],sort_keys=True).encode()).hexdigest()
    echoes=read(a.source/"ASSEMBLY_DEFINES_READBACK.json")
    order=[n for n in echoes if not a.cases or any(re.fullmatch(k,n) for k in a.cases)]
    if a.priority:
        blocked=[n for n,r in read(a.priority/"NATIVE_ASSEMBLIES.json").items() if not r["accepted"]]
        order.sort(key=lambda n:(n not in blocked,n.startswith("A2_"),n))
    queue={}; scenes={}
    for name in order:
        rec=echoes[name]; groups={}
        for inst in rec["instances"]:
            pid,ff=inst["id"],inst["frame"]
            if ff.startswith("deforming"):kind=ff
            elif pid.startswith("NECK_"):kind="neck"
            elif ff.startswith("hinge") and pid.startswith(("PORT_","CONN_8P","ORING_8P","HALO_","LEG_BAT","BAT_LEG","EAR_","A0_TAIL","A0_BT","A0_CAR","A0_TF","ORING_TAIL")):kind=ff+"_aft"
            else:kind=ff
            if a.split_aft and kind.endswith("_aft"):
                if pid.startswith(("PORT_CARRIER","CONN_8P_R","CONN_8P_L","HALO_LATCH_GUIDE")):
                    kind=ff+"_socket"
                elif pid.startswith(("CONN_8P_PINS","ORING_8P_RING","HALO_LOCK","HALO_PRELOAD_SCREW")):
                    kind=ff+"_actuation"
                elif pid.startswith("PORT_"):
                    kind=ff+"_target"
                else:
                    kind=ff+"_leg"
            groups.setdefault(kind,[]).append(inst)
        references=[]
        cfg=rec["configuration"]
        for label,members in groups.items():
            ids=[m["id"] for m in members]
            v="A1" if cfg["VARIANT"]=="A2" else cfg["VARIANT"]
            defs={"VARIANT":v,"FOLD_ANGLE_R":0,"FOLD_ANGLE_L":0}
            if label.startswith("deforming"):
                axis=label[-1];defs["FOLD_ANGLE_"+axis]=cfg["FOLD_ANGLE_"+axis]
            include_state=(label.startswith("hinge") and len(label)>7) or label=="neck"
            if include_state:
                defs|={k:value for k,value in cfg.items() if k not in ("FOLD_ANGLE_R","FOLD_ANGLE_L","VARIANT","WP1_AUDIT")}
                if label.endswith("_socket"):
                    defs={"VARIANT":v,"PORT_MODE":cfg["PORT_MODE"],"FOLD_ANGLE_R":0,"FOLD_ANGLE_L":0}
                elif label.endswith("_leg"):
                    defs={"VARIANT":v,"FOLD_ANGLE_R":0,"FOLD_ANGLE_L":0,
                          "LEG_SLIDE_MM":cfg.get("LEG_SLIDE_MM",0),"WP5_LEG_DROP_MM":cfg.get("WP5_LEG_DROP_MM",0)}
            defs["WP1_PART_FILTER"]=ids
            key=hashlib.sha256(json.dumps([source_sig,defs],sort_keys=True).encode()).hexdigest()[:24]
            queue[key]=(defs,ids)
            angle=cfg.get("FOLD_ANGLE_"+label[6],0) if label.startswith("hinge_") else 0
            side=label[6] if label.startswith("hinge_") else None
            references.append((key,side,angle))
        scenes[name]=references

    prior=read(a.reuse/"NEF_PLAN.json") if a.reuse else None
    # Match all parameters as well as each participating source dependency.
    prev_by_defs={json.dumps(defs,sort_keys=True):key for key,(defs,ids) in prior["subassemblies"].items()} if prior else {}
    def build(job):
        key,(defs,ids)=job
        dest=o/"nef"/(key+".nef3"); record=o/"cache_records"/(key+".json")
        if record.is_file() and dest.is_file():
            old=read(record)
            if old["accepted"] and old["sha256"]==sha(dest):return key,old
        previous=prev_by_defs.get(json.dumps(defs,sort_keys=True))
        if previous and prior["compiler_sha256"]==compiler:
            older=a.reuse/"cad_source"
            prior_record=a.reuse/"cache_records"/(previous+".json")
            old_blob=a.reuse/"nef"/(previous+".nef3")
            files=[Path("parts",f"{n}.scad") for n in ids]
            if (prior_record.exists() and old_blob.exists() and
                all(sha(cad/f)==sha(older/f) for f in (MASTER,"params.scad")) and
                all(dependencies(cad/f,cad)==dependencies(older/f,older) for f in files)):
                old=read(prior_record)
                if old["accepted"] and old["sha256"]==sha(old_blob):
                    dest.parent.mkdir(parents=True,exist_ok=True)
                    shutil.copyfile(old_blob,dest)
                    logs=o/"logs/groups"; logs.mkdir(parents=True,exist_ok=True)
                    for stream in ("stdout","stderr"):
                        shutil.copyfile(a.reuse/"logs/groups"/(previous+"."+stream+".log"),
                                        logs/(key+"."+stream+".log"))
                    old["reused_verified_native_group"]=previous
                    write(record,old)
                    print("CACHE",key,len(ids),flush=True)
                    return key,old
        r=native(a.openscad,cad/MASTER,dest,o/"logs/groups"/key,defs,a.seconds)
        r.update({"accepted":r["returncode"]==0 and not r["diagnostics"] and dest.is_file(),
                  "sha256":sha(dest) if dest.exists() else None,"parts":ids})
        write(record,r)
        print("GROUP",key,len(ids),r["accepted"],round(r["elapsed_s"],1),flush=True)
        return key,r

    def assembled(name,refs):
        key=hashlib.sha256(json.dumps([source_sig,refs]).encode()).hexdigest()[:24]
        dest=o/"rendered"/(key+".stl")
        recpath=o/"render_records"/(key+".json")
        if recpath.is_file() and dest.is_file():
            rec=read(recpath)
            if rec["accepted"] and rec["mesh"]["sha256"]==sha(dest):return key,rec
        file=o/"wrappers"/(key+".scad");file.parent.mkdir(exist_ok=True)
        lines=["union() {"]
        for jid,side,angle in refs:
            inst=f'import("../nef/{jid}.nef3");'
            if side and angle:
                p=PIVOTS[side];ax=frame("R")[:,2].tolist()
                inst=f'translate({list(p)}) rotate(a={angle*(-1 if side=="R" else 1)},v={ax}) translate({[-x for x in p]}) '+inst
            lines.append("  "+inst)
        file.write_text("\n".join(lines+["}"])+"\n",encoding="ascii")
        # Reuse native compositions only when every Nef input and angle are byte-identical.
        if prior and name in prior["poses"]:
            old_refs=prior["poses"][name]
            same=len(old_refs)==len(refs) and all(
                (side,angle)==(old_side,old_angle)
                and (prior_group:=a.reuse/"nef"/(old_id+".nef3")).is_file()
                and built[jid]["sha256"]==sha(prior_group)
                for (jid,side,angle),(old_id,old_side,old_angle) in zip(refs,old_refs)
            )
            if same:
                old_key=hashlib.sha256(json.dumps([prior["source_sha256"],old_refs]).encode()).hexdigest()[:24]
                old_record=a.reuse/"render_records"/(old_key+".json")
                old_mesh=a.reuse/"rendered"/(old_key+".stl")
                deadline=time.monotonic()+a.reuse_wait_s
                while not old_record.is_file() and time.monotonic()<deadline:
                    time.sleep(1)
                if old_record.is_file() and old_mesh.is_file():
                    detail=read(old_record)
                    if detail["accepted"] and detail["mesh"]["sha256"]==sha(old_mesh):
                        dest.parent.mkdir(parents=True,exist_ok=True)
                        shutil.copyfile(old_mesh,dest)
                        logs=o/"logs/final"; logs.mkdir(parents=True,exist_ok=True)
                        for stream in ("stdout","stderr"):
                            shutil.copyfile(a.reuse/"logs/final"/(old_key+"."+stream+".log"),
                                            logs/(key+"."+stream+".log"))
                        detail["reused_verified_native_composition"]=old_key
                        write(recpath,detail)
                        return key,detail
        rec=native(a.openscad,file,dest,o/"logs/final"/key,{},a.seconds)
        if dest.is_file():
            try:rec["mesh"]=mesh_metrics(dest,locate_defects=True)
            except ValueError as e:rec["mesh_error"]=str(e)
        accepted(rec,dest);write(recpath,rec)
        return key,rec

    plan={"source_sha256":source_sig,"compiler_sha256":compiler,"subassemblies":queue,"poses":scenes}
    write(o/"NEF_PLAN.json",plan)
    with ThreadPoolExecutor(max_workers=a.jobs) as pool:
        built=dict(pool.map(build,queue.items()))
        # A2 shares byte-identical exact inputs where its native instance catalogue matches A1.
        unique={tuple(refs):name for name,refs in scenes.items()}
        ranked=sorted(unique.items(),key=lambda row:"_OPEN_NECK_" not in row[1]) if a.reuse_wait_s else unique.items()
        futures={pool.submit(assembled,name,refs):refs for refs,name in ranked
                 if all(built[k]["accepted"] for k,_,_ in refs)}
        ready={}
        for future in as_completed(futures):
            refs=futures[future]
            key,record=future.result()
            for name,items in scenes.items():
                if tuple(items)!=refs:continue
                v=record|{"source_nefs":refs,"native_cache_key":key}
                dst=o/"stl/master"/(name+".stl");dst.parent.mkdir(exist_ok=True,parents=True)
                source=o/"rendered"/(key+".stl")
                if source.exists():
                    shutil.copyfile(source,dst);v["stl"]=dst.relative_to(o).as_posix()
                ready[name]=v
                print("NATIVE",name,record["accepted"],record["returncode"],round(record["elapsed_s"],1),flush=True)
            write(o/"NATIVE_ASSEMBLIES.json",ready)
        for name in scenes:
            if name not in ready:
                ready[name]={"accepted":False,"status":"BLOCKED_NATIVE_GROUP",
                             "failed_groups":[k for k,s,t in scenes[name] if not built[k]["accepted"]]}
        write(o/"NATIVE_ASSEMBLIES.json",ready)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for x in ("source","out","openscad"):p.add_argument("--"+x,type=Path,required=True)
    p.add_argument("--priority",type=Path)
    p.add_argument("--reuse",type=Path)
    p.add_argument("--reuse-wait-s",type=int,default=0,
                   help="Optional bound when the preceding verified native run is still writing its final cache")
    p.add_argument("--split-aft",action="store_true")
    p.add_argument("--jobs",type=int,default=6)
    p.add_argument("--seconds",type=int,default=420)
    p.add_argument("--cases",nargs="+")
    tasks(p.parse_args())
