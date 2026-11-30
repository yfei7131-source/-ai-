"""Package authentic WP5 SCAD, STL and collision evidence with a verified SHA-256 inventory."""
import argparse
import hashlib
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import zipfile

from compile_wp5 import ROOT, baseline_manifest, read, write

NAME="ZYD_HALO_P05.04_WP5_R1_Closure_Package.zip"
GEMINI_SHA="e17eb34ab4154703875379df4ffb6f5874251f269e3f61996097a3453b22fac7"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def verify(path):
    with zipfile.ZipFile(path) as z:
        members=[m.filename for m in z.infolist() if not m.is_dir()]
        assert z.testzip() is None
        assert len(members)==len(set(members))
        manifest=dict((row.split(maxsplit=1)[1].lstrip("*").strip(),row.split(maxsplit=1)[0])
                      for row in z.read("SHA256SUMS.txt").decode("utf-8-sig").splitlines() if row.strip())
        assert set(members)-{"SHA256SUMS.txt"}==manifest.keys()
        assert all(digest(z.read(name))==sha for name,sha in manifest.items())
    return {"name":path.name,"bytes":path.stat().st_size,"sha256":digest(path.read_bytes()),
            "verified_payloads":len(manifest),"zip_crc":"verified"}


def snapshot(args,tmp):
    base,out=args.base,args.validation
    verify_input=read(args.receipt)
    if verify_input["ZYD_HALO_P05.04_WP6_WP7_Joint_Package.zip"]["sha256"]!=GEMINI_SHA:
        raise ValueError("Gemini input hash mismatch")
    baseline_manifest(base)
    t=tmp/"payload"
    registry={}
    for folder in ("cad_scad","ssot","tools"):
        for f in (ROOT/folder).rglob("*"):
            if f.is_file() and "__pycache__" not in f.parts:
                registry[f.relative_to(ROOT).as_posix()]=f
    for name in ("README.md","BLOCKED.csv","requirements.txt"):
        registry[name]=ROOT/name
    for name in ("BLOCKED.csv","FOLD_CCD.json","NATIVE_MERGE_ORCHESTRATION_TIMEOUT.json",
                 "ssot/P05.04_SHARED_ICD_v1.4_WP5_CANDIDATE.json","upstream_evidence/WP1_INHERITED_BLOCKERS.csv"):
        registry["upstream_evidence/"+Path(name).name]=base/name
    for name in ("FEATURE_TOLERANCE_CHAIN.csv","MANUFACTURABILITY_CONSTRAINTS.json","A0_COST_DELTA.csv","WP6_WP7_SUPPLIER_EVIDENCE.md"):
        registry["upstream_evidence/WP6_WP7/"+name]=args.gemini/name
    for f in out.rglob("*"):
        if f.is_file():
            registry[f.relative_to(out).as_posix()]=f
    for name,f in registry.items():
        dst=t/name
        dst.parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(f,dst)
    write(t/"INPUT_VERIFICATION.json",verify_input)
    for name,source in (("before",base/"cad_scad"),("after",ROOT/"cad_scad")):
        shutil.copytree(source,tmp/name/"cad_scad")
    diff=subprocess.run(["git","diff","--no-index","--no-color","--","before/cad_scad","after/cad_scad"],
                        cwd=tmp,capture_output=True)
    assert diff.returncode==1 and diff.stdout
    (t/"WP5_to_WP5_R1_CAD.patch").write_bytes(diff.stdout)
    return t


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--base",required=True,type=Path)
    p.add_argument("--validation",required=True,type=Path)
    p.add_argument("--receipt",required=True,type=Path)
    p.add_argument("--gemini",required=True,type=Path)
    p.add_argument("--out",required=True,type=Path)
    args=p.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    archive=args.out/NAME
    if archive.exists():
        raise FileExistsError(archive)
    with TemporaryDirectory(prefix="wp5-package-") as folder:
        tree=snapshot(args,Path(folder))
        entries=[f"{digest(f.read_bytes())}  {f.relative_to(tree).as_posix()}"
                 for f in sorted(tree.rglob("*")) if f.is_file()]
        (tree/"SHA256SUMS.txt").write_text("\n".join(entries)+"\n",encoding="utf-8",newline="\n")
        with zipfile.ZipFile(archive,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
            for f in sorted(tree.rglob("*")):
                if f.is_file():
                    item=zipfile.ZipInfo(f.relative_to(tree).as_posix(),date_time=(2026,11,30,0,0,0))
                    item.compress_type=zipfile.ZIP_DEFLATED
                    z.writestr(item,f.read_bytes(),compresslevel=9)
    proof=verify(archive)
    (args.out/"SHA256SUMS.txt").write_text(f"{proof['sha256']}  {archive.name}\n",encoding="ascii",newline="\n")
    write(args.out/"PACKAGE_INTEGRITY.json",proof)
    print(proof,flush=True)


if __name__=="__main__":
    main()
