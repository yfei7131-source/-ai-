"""Render WP2–WP4 integration CAD with OpenSCAD and retain diagnostic streams."""
import argparse
import hashlib
import itertools
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory
import zipfile

from check_assembly_cavities import examine
from fpc_material import write_json
from openscad_run import build_part, evaluate

PROJECT = Path(__file__).resolve().parents[1]
MASTER = "ZYD_HALO_P05.03_R3_Master_Assembly.scad"
BASE_SHA = "b840d7c2a28267254e479b15750c48aac0f4b267528a4eacc854144782e58979"
FPC_STEP = 3


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dependency_hashes(path, root, result=None):
    result = {} if result is None else result
    name = path.resolve().relative_to(root.resolve()).as_posix()
    if name not in result:
        result[name] = sha(path)
        for target in re.findall(r"(?m)^\s*(?:include|use)\s+<([^>]+)>", path.read_text(encoding="utf-8-sig")):
            dependency_hashes(path.parent / target, root, result)
    return result


def assert_baseline(base):
    manifest = {}
    for line in (base/"SHA256SUMS.txt").read_text(encoding="utf-8-sig").splitlines():
        checksum, name = line.split(maxsplit=1)
        manifest[name.strip()] = checksum
    for name, digest in manifest.items():
        if sha(base / name) != digest:
            raise ValueError(f"Upstream hash mismatch {name}")
    return manifest


def extract(archive, destination):
    if sha(archive) != BASE_SHA:
        raise ValueError("Unexpected upstream ZIP SHA-256")
    with zipfile.ZipFile(archive) as z:
        if z.testzip() or len(set(z.namelist())) != len(z.namelist()):
            raise ValueError("Upstream ZIP CRC or duplicate-name failure")
        if not all((destination/name).resolve().is_relative_to(destination.resolve()) for name in z.namelist()):
            raise ValueError("Unsafe archive member")
        z.extractall(destination)


def valid_topology(mesh):
    return bool(mesh.get("watertight") and mesh.get("winding_consistent") and
                mesh["signed_volume_mm3"] > 0 and not any(mesh[key] for key in
                    ("border_edges", "non_manifold_edges", "non_manifold_vertices", "duplicate_facets",
                     "degenerate_facets", "invalid_stored_normals", "opposing_stored_normals")))


def assess(rec, stl):
    mesh = rec.get("mesh", {})
    valid = valid_topology(mesh)
    if valid and not mesh["valid_part"]:
        try:
            rec["cavities"] = examine(stl)
        except AssertionError as error:
            rec["cavity_error"] = repr(error)
            valid = False
    rec["accepted"] = rec["returncode"] == 0 and not rec["diagnostics"] and valid
    return rec


def instances(record):
    from ast import literal_eval
    rows = []
    for stream in ("stdout", "stderr"):
        for line in Path(record[stream]).read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith('ECHO: "WP1_INSTANCE", '):
                name, frame, offset = literal_eval("(" + line[6:] + ")")[1:]
                rows.append({"id": name, "frame": frame, "offset_mm": offset})
    return rows


def render(exe, base, out, jobs, stages, temporary, backend):
    out.mkdir(parents=True, exist_ok=True)
    manifest = assert_baseline(base)
    version = subprocess.run([str(exe), "--version"], capture_output=True, check=True)
    (out/"logs").mkdir(exist_ok=True)
    (out/"logs"/"openscad_version.stdout.log").write_bytes(version.stdout)
    (out/"logs"/"openscad_version.stderr.log").write_bytes(version.stderr)
    cad = temporary / "cad_scad"
    wrappers = temporary / "wrappers"
    shutil.copytree(PROJECT/"cad_scad", cad)
    wrappers.mkdir()
    inherited = json.loads((base/"PART_AUDIT.json").read_text(encoding="utf-8"))
    codes = sorted(p.stem for p in (cad/"parts").glob("*.scad"))

    def part(name):
        stl = out/"stl/parts"/(name+".stl")
        path = Path("parts", name+".scad")
        dependencies = dependency_hashes(cad/path, cad)
        unchanged = name in inherited and dependencies == dependency_hashes(base/"cad_scad"/path, base/"cad_scad")
        if unchanged:
            previous = inherited[name]
            old_stl = base / previous["stl"]
            if sha(old_stl) != previous["mesh_sha256"] or sha(old_stl) != manifest[previous["stl"]]:
                raise ValueError(f"STL baseline inconsistency {name}")
            stl.parent.mkdir(exist_ok=True,parents=True)
            shutil.copyfile(old_stl, stl)
            rec = {"inherited": True, "accepted": True, "mesh_sha256": sha(stl),
                   "mesh_mm3": previous["mesh_mm3"], "size_mm": previous["size_mm"]}
        else:
            if name.startswith("HNG_STOP_"):
                entry = wrappers / (name+".scad")
                side = name[-1]
                entry.write_text(f"include <../cad_scad/params.scad>\nuse <../cad_scad/parts/{name}.scad>\n"
                                 f"part_{name}(PIVOT_{side},HINGE_CANT_DEG);\n",encoding="utf-8")
                rec = evaluate(exe, entry, stl, out/"logs/parts"/name, strict=True, locate_defects=True, backend=backend)
            else:
                rec = build_part(exe, cad, name, out, wrappers, backend=backend)
            rec = assess(rec, stl)
            mesh = rec.get("mesh", {})
            rec.update({"inherited": False, "mesh_sha256": mesh.get("sha256"),
                        "mesh_mm3": mesh.get("signed_volume_mm3"), "size_mm": mesh.get("size_mm")})
            print("part", name, rec["accepted"], rec["warnings"], flush=True)
        rec.update({"stl": stl.relative_to(out).as_posix(), "dependencies": dependencies})
        return name, rec

    def motion(case):
        side, angle = case
        name = f"FPC_{side}_{angle:02d}"
        wrapper = wrappers/(name+".scad")
        signed = -angle if side == "R" else angle
        wrapper.write_text(f"include <../cad_scad/params.scad>\n"
                           f"use <../cad_scad/parts/FPC_DYN_FLEX_{side}.scad>\n"
                           f"part_FPC_DYN_FLEX_{side}({signed},PIVOT_{side},HINGE_AXIS);\n",encoding="utf-8")
        stl = out/"stl/fpc_pose"/(name+".stl")
        rec = assess(evaluate(exe, wrapper, stl, out/"logs/fpc_pose"/name, strict=True, locate_defects=True, backend=backend), stl)
        return name, rec

    def contacts(state):
        name = "855_CONTACTS_" + state
        wrapper = wrappers/(name+".scad")
        wrapper.write_text(f'use <../cad_scad/wp4_interface.scad>\nwp234_header_contacts(1, "{state}");\n',
                           encoding="utf-8")
        stl = out/"stl/contact_states"/(name+".stl")
        return name, assess(evaluate(exe, wrapper, stl, out/"logs/contact_states"/name, strict=True,
                                     locate_defects=True, backend=backend), stl)

    def assembly(case):
        variant, angle, port_mode, attached = case
        name = f"{variant}_R{angle:02d}_L{angle:02d}"
        if attached:
            name += f"_NECK_{port_mode}"
        elif port_mode != "DUAL":
            name += "_" + port_mode
        stl = out/"stl/master"/(name+".stl")
        args = {"VARIANT": variant, "FOLD_ANGLE_R": angle, "FOLD_ANGLE_L": angle,
                "WP1_AUDIT": True, "PORT_MODE": port_mode, "BAND_ATTACHED": attached}
        rec = assess(evaluate(exe, cad/MASTER, stl, out/"logs/master"/name, defines=args,
                              strict=True, locate_defects=True, backend=backend), stl)
        rec["instances"] = instances(rec)
        print("assembly", name, rec["accepted"], rec["warnings"],
              rec.get("mesh", {}).get("degenerate_facets"), flush=True)
        return name, rec

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        if "parts" in stages:
            write_json(out/"PART_AUDIT.json", dict(pool.map(part, codes)))
        if "master" in stages or "pilot" in stages:
            cases = [(v, a, "DUAL", False) for v, a in itertools.product(("A0", "A1", "A2"), (0, 45, 90))]
            cases += [("A1", 0, "RIGHT_ONLY", False), ("A1", 0, "DUAL", True), ("A1", 0, "RIGHT_ONLY", True)]
            if "pilot" in stages:
                cases = [("A0", 0, "DUAL", False), ("A1", 90, "DUAL", False), ("A1", 0, "DUAL", True)]
            write_json(out/"ASSEMBLY_AUDIT.json", dict(pool.map(assembly, cases)))
        if "fpc" in stages:
            pairs = itertools.product("RL", range(0,91,FPC_STEP))
            write_json(out/"FPC_NATIVE_AUDIT.json", dict(pool.map(motion, pairs)))
        if "contacts" in stages:
            write_json(out/"CONTACT_STATES_AUDIT.json", dict(pool.map(contacts, ("FREE", "WORK", "FULL"))))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--openscad", type=Path, required=True)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--base", type=Path, help="Verified upstream edit tree")
    group.add_argument("--base-zip", type=Path, help="Original WP2+WP3 archive")
    parser.add_argument("--out", required=True, type=Path, help="Empty destination for the selected renders")
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--stages", nargs="+", default=["parts","master","fpc","contacts"])
    parser.add_argument("--backend", choices=("Manifold","CGAL"))
    parser.add_argument("--scratch", type=Path, help="Existing ASCII path for staging OpenSCAD source")
    args = parser.parse_args()
    with TemporaryDirectory(prefix="zyd234-", dir=args.scratch) as folder:
        scratch = Path(folder)
        base = args.base
        if args.base_zip:
            base = scratch/"baseline"
            extract(args.base_zip, base)
        render(args.openscad, base, args.out.resolve(), args.jobs, args.stages, scratch, args.backend)


if __name__ == "__main__":
    main()
