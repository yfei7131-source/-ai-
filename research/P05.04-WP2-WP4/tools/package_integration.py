"""Create and verify the full native-engineering package."""
import argparse
import hashlib
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import zipfile

from fpc_material import PROJECT, write_json
from verify_native import BASE_SHA, assert_baseline
from verify_fit import read

NAME = "ZYD_HALO_P05.04_WP2_WP4_Integration_Package.zip"
GEMINI_SHA = "9c5074ea92caeb06b812a961addb6c94e3a46440c1b4eef828e39cc634b4a099"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def verify(path):
    with zipfile.ZipFile(path) as z:
        members = z.namelist()
        manifest = dict((line.split(maxsplit=1)[1].strip(),line.split(maxsplit=1)[0])
                        for line in z.read("SHA256SUMS.txt").decode("utf-8-sig").splitlines())
        assert z.testzip() is None
        assert len(set(members)) == len(members)
        assert set(members)-{"SHA256SUMS.txt"} == manifest.keys()
        assert all(checksum == digest(z.read(name)) for name,checksum in manifest.items())
    return {"name":path.name,"sha256":digest(path.read_bytes()),"bytes":path.stat().st_size,
            "verified_payloads":len(manifest),"zip_crc":"verified"}


def collect(args, tmp):
    tree = tmp/"payload"
    manifest = assert_baseline(args.base)
    wp4 = read(args.gemini_copy_checksum)["original"]
    if wp4["sha256"] != GEMINI_SHA:
        raise ValueError("Unexpected original Gemini SHA-256")
    registry = {}
    for filespec in ("cad_scad","tools","ssot","source_readback"):
        src=PROJECT/filespec
        for f in src.rglob("*"):
            if f.is_file() and "__pycache__" not in f.parts:
                registry[f.relative_to(PROJECT).as_posix()] = f
    for name in ("README.md","BLOCKED.csv","requirements.txt"):
        registry[name] = PROJECT/name
    for name in ("WP1_INHERITED_BLOCKERS.csv","BLOCKED.csv","STOP_CONTACT_AUDIT.json",
                 "FPC_MOTION_AUDIT.json","LID_GLAND_AND_LATCH_WC.json"):
        registry["upstream_evidence/"+name] = args.base/name
    icd = "P05.04_SHARED_ICD_v1.2_CANDIDATE.json"
    registry["upstream_evidence/"+icd] = args.base/"ssot"/icd
    for f in args.validation.rglob("*"):
        if f.is_file():
            registry[f.relative_to(args.validation).as_posix()] = f
    for name,f in registry.items():
        dst=tree/name
        dst.parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(f,dst)

    compare = tmp/"before"/"cad_scad"
    shutil.copytree(args.base/"cad_scad",compare)
    shutil.copytree(PROJECT/"cad_scad",tmp/"after"/"cad_scad")
    diff = subprocess.run(["git","diff","--no-index","--no-color","--","before/cad_scad","after/cad_scad"],
                          cwd=tmp,capture_output=True)
    if diff.returncode != 1 or not diff.stdout:
        raise ValueError(f"Expected nonempty CAD diff: {diff.returncode} {diff.stderr!r}")
    (tree/"WP2_WP3_to_WP2_WP4_CAD.patch").write_bytes(diff.stdout)
    write_json(tree/"INPUT_VERIFICATION.json",
               {"status":"NOT FOR FAB","engineering_baseline_commit":"1f1884726044d0d1ff5012e5d57e06011207c137",
                "wp2_wp3_original_zip_sha256":BASE_SHA,"wp2_wp3_verified_payloads":len(manifest),
                "gemini_original_archive":wp4})
    return tree


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--base",required=True,type=Path)
    p.add_argument("--validation",required=True,type=Path)
    p.add_argument("--gemini-copy-checksum",required=True,type=Path)
    p.add_argument("--out",required=True,type=Path)
    args=p.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    archive=args.out/NAME
    if archive.exists():
        raise FileExistsError(archive)
    with TemporaryDirectory(prefix="zyd-package-") as folder:
        root=collect(args,Path(folder))
        rows=[]
        for f in sorted(root.rglob("*")):
            if f.is_file():
                rows.append(f"{digest(f.read_bytes())}  {f.relative_to(root).as_posix()}")
        (root/"SHA256SUMS.txt").write_text("\n".join(rows)+"\n",encoding="ascii",newline="\n")
        with zipfile.ZipFile(archive,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
            for f in sorted(root.rglob("*")):
                if f.is_file():
                    item=zipfile.ZipInfo(f.relative_to(root).as_posix(),date_time=(2026,11,30,0,0,0))
                    item.compress_type=zipfile.ZIP_DEFLATED
                    z.writestr(item,f.read_bytes(),compresslevel=9)
    result=verify(archive)
    (args.out/"SHA256SUMS.txt").write_text(f"{result['sha256']}  {archive.name}\n",encoding="ascii",newline="\n")
    write_json(args.out/"PACKAGE_INTEGRITY.json",result)
    print(result)


if __name__ == "__main__":
    main()
