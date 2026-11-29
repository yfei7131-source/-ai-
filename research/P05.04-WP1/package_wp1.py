#!/usr/bin/env python3
"""Create and verify the complete P05.04 WP1 engineering ZIP. NOT FOR FAB."""
import argparse
import hashlib
import json
import tempfile
import zipfile
from pathlib import Path, PurePosixPath


SOURCE_ROOT = Path(__file__).resolve().parent
ZIP_NAME = "ZYD_HALO_P05.04_WP1_Engineering_Package.zip"
MANIFEST = "SHA256SUMS.txt"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def verify_package(path):
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        if len(names) != len(set(n.casefold() for n in names)) or archive.testzip():
            raise ValueError("ZIP duplicate names or CRC failure")
        rows = archive.read(MANIFEST).decode("utf-8").splitlines()
        hashes = {}
        for row in rows:
            sha, name = row.split("  ", 1)
            member = PurePosixPath(name)
            if member.is_absolute() or ".." in member.parts or name in hashes:
                raise ValueError(f"Invalid manifest path: {name}")
            hashes[name] = sha
        if set(hashes) != set(names) - {MANIFEST}:
            raise ValueError("ZIP and SHA256 manifest inventories differ")
        for name, sha in hashes.items():
            if digest(archive.read(name)) != sha:
                raise ValueError(f"SHA256 mismatch: {name}")
        summary = json.loads(archive.read("WP1_OPENSCAD_AUDIT.json"))
        catalog = json.loads(archive.read("ssot/P05.04_SHARED_ICD_v1.0.json"))
        ids = catalog["parts"]
        if len(ids) != 98 or len(catalog["poses"]) != 9:
            raise ValueError("Invalid delivered CAD inventory")
        for part, rec in ids.items():
            if hashes[rec["mesh"]] != rec["mesh_sha256"]:
                raise ValueError(f"SSOT STL hash mismatch: {part}")
        for source, sha in catalog["scad_sources"].items():
            if hashes["cad_scad/" + source] != sha:
                raise ValueError(f"SSOT source hash mismatch: {source}")
        for pose, state in catalog["poses"].items():
            if hashes[state["merged_diagnostic_stl"]] != state["merged_stl_sha256"]:
                raise ValueError(f"SSOT master STL hash mismatch: {pose}")
            for row in state["component_preserving_instances"]:
                if hashes[row["mesh"]] != row["mesh_sha256"]:
                    raise ValueError(f"SSOT instance mesh hash mismatch: {pose}/{row['part_id']}")
        return {
            "package": path.name,
            "bytes": path.stat().st_size,
            "sha256": digest(path.read_bytes()),
            "zip_members": len(names),
            "payload_sha256_matches": len(hashes),
            "parts": summary["parts_accepted"],
            "assembly_instances": summary["assembly_instances_accepted"],
            "assembly_states": summary["assembly_states"],
        }


def create_package(validation, run_log, out):
    out.parent.mkdir(parents=True, exist_ok=True)
    payloads = {
        p.relative_to(SOURCE_ROOT).as_posix(): p
        for p in (SOURCE_ROOT / "cad_scad").rglob("*.scad")
    }
    source_files = ("README.md", "WP1_CAD_R3_to_WP1.patch", "WP1_BOOLEAN_REPAIR_LOG.csv", "requirements.txt")
    for p in [*(SOURCE_ROOT / name for name in source_files), *SOURCE_ROOT.glob("*.py")]:
        payloads[p.name] = p
    for p in validation.rglob("*"):
        if p.is_file():
            name = p.relative_to(validation).as_posix()
            if name in payloads or name == MANIFEST:
                raise ValueError(f"Duplicate package path: {name}")
            payloads[name] = p
    payloads["logs/run_console.log"] = run_log
    if out.exists():
        raise FileExistsError(out)

    rows = []
    with tempfile.TemporaryDirectory(dir=out.parent, prefix="wp1-zip-") as stage:
        candidate = Path(stage) / out.name
        with zipfile.ZipFile(candidate, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
            for name, path in sorted(payloads.items()):
                data = path.read_bytes()
                archive.writestr(name, data)
                rows.append(f"{digest(data)}  {name}")
            archive.writestr(MANIFEST, "\n".join(rows) + "\n")
        checked = verify_package(candidate)
        candidate.rename(out)
    return checked


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="command", required=True)
    build = subs.add_parser("create")
    build.add_argument("--validation", type=Path, required=True)
    build.add_argument("--run-log", type=Path, required=True)
    build.add_argument("zip", type=Path)
    check = subs.add_parser("verify")
    check.add_argument("zip", type=Path)
    args = parser.parse_args()
    if args.command == "create":
        result = create_package(args.validation, args.run_log, args.zip)
    else:
        result = verify_package(args.zip)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
