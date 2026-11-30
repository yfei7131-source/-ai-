"""Package the R2 candidate with authenticated R1 inputs and audited native outputs."""
import argparse
import hashlib
import json
import re
from pathlib import Path, PurePosixPath
import shutil
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
BASE_COMMIT = "3d68536f13e426a42287b13b1b207ff4f926f78d"
NAME = "ZYD_HALO_P05.04_R2_Engineering_Closure_Package.zip"
GEMINI_NAME = "ZYD_HALO_P05.04_WP6_WP7_R1_Closure_Package.zip"
GEMINI_SHA = "207b49e2d47ee29f6b220e4cfbae40075915a56906c6f9c4161227ff834af8d2"
BASE_NAME = "ZYD_HALO_P05.04_WP5_R1_Closure_Package.zip"
BASE_SHA = "60598a9ef700fbb6ee409da3932c5e59fca542ba1647b02fb9dda06af7480a72"
BASE_MANIFEST_SHA = "824d3c1c18a9037593b361759683fa51354bd6ebc360f09ed1be909aee5bd3b2"
MANIFEST = "SHA256SUMS.txt"
ZIP_DATE = (2026, 11, 30, 0, 0, 0)
REQUIRED_VALIDATION = {
    "PART_AUDIT.json", "ASSEMBLY_DEFINES_READBACK.json", "NATIVE_ASSEMBLIES.json",
    "FOLD_CCD.json", "FPC_REGRESSION.json", "HISTORICAL_18_PAIR_REPLAY.json",
    "NECK_TRAJECTORY.json", "DRAW_PROBE_AUDIT.json", "PORT_NATIVE_SURFACE_MATCH.json",
}
EXCLUDED_DIRS = {"__pycache__", ".git", "cad_source", "rendered", "nef", ".pytest_cache"}
EXCLUDED_SUFFIXES = {".nef3", ".nef", ".csg", ".pyc"}


def json_read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def json_bytes(value):
    return (json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")


def sha(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def safe_name(name):
    p = PurePosixPath(name)
    if (not p.parts or p.as_posix() != name or p.is_absolute()
            or any(part in {"..", "."} for part in p.parts)
            or any(c in name for c in "\\:\n\r\0")):
        raise ValueError(f"Unsafe or non-canonical path: {name!r}")
    return name


def unique_names(names):
    names = list(names)
    for name in names:
        safe_name(name)
    if len({n.casefold() for n in names}) != len(names):
        raise ValueError("Duplicate or case-conflicting member names")
    return set(names)


def parse_manifest(data):
    manifest = {}
    names = []
    for line in data.decode("utf-8-sig").splitlines():
        if not line.strip():
            continue
        fields = line.split(maxsplit=1)
        if len(fields) != 2 or not re.fullmatch("[0-9a-fA-F]{64}", fields[0]):
            raise ValueError(f"Invalid SHA256 line: {line!r}")
        name = fields[1].removeprefix("*")
        manifest[name] = fields[0].lower()
        names.append(name)
    if MANIFEST in unique_names(names) or not manifest:
        raise ValueError("Manifest must cover each payload once and exclude itself")
    return manifest


def verify_zip(path, expected=None, count=None):
    file_sha = sha(path)
    if expected and file_sha != expected:
        raise ValueError(f"ZIP SHA256 mismatch: {path.name}")
    with ZipFile(path) as archive:
        files = unique_names(e.filename for e in archive.infolist() if not e.is_dir())
        manifest = parse_manifest(archive.read(MANIFEST))
        if files != set(manifest) | {MANIFEST} or count is not None and len(manifest) != count:
            raise ValueError(f"ZIP membership mismatch: {path.name}")
        # ZipExtFile validates CRC before successful end-of-file.
        for name, digest in manifest.items():
            with archive.open(name) as src:
                if hashlib.file_digest(src, "sha256").hexdigest() != digest:
                    raise ValueError(f"ZIP member SHA256 mismatch: {name}")
    return {"name": path.name, "bytes": path.stat().st_size, "sha256": file_sha,
            "verified_payloads": len(manifest), "zip_crc": "verified"}


def verify_baseline(base):
    inventory = base / MANIFEST
    if sha(inventory) != BASE_MANIFEST_SHA:
        raise ValueError("R1 extracted manifest differs from the anchored R1 package")
    manifest = parse_manifest(inventory.read_bytes())
    if len(manifest) != 978:
        raise ValueError("R1 package inventory must contain 978 payloads")
    for name, digest in manifest.items():
        if sha(base / name) != digest:
            raise ValueError(f"R1 extracted payload differs from its manifest: {name}")
    return manifest


def prove_outputs(base, validation, manifest, root=ROOT):
    from compile_wp5 import dependencies

    cadastral = root / "cad_scad"
    part_sources = {path.stem: path for path in (cadastral / "parts").glob("*.scad")}
    part_records = json_read(validation / "PART_AUDIT.json")
    baseline = json_read(base / "PART_AUDIT.json")
    if len(baseline) != 132 or not set(baseline) <= set(part_sources) or set(part_sources) != set(part_records):
        raise ValueError("Native part inventory must preserve the 132 R1 parts and audit every current catalog source")
    part_blocked, inherited = [], []
    for name, record in sorted(part_records.items()):
        source_hashes = dependencies(part_sources[name], cadastral)
        if record.get("dependencies") != source_hashes:
            raise ValueError(f"Native part audit does not match current CAD dependencies: {name}")
        expected_path = f"stl/parts/{name}.stl"
        if record.get("stl") != expected_path:
            raise ValueError(f"Unexpected part STL path: {name}")
        path = validation / expected_path
        if not record.get("accepted"):
            part_blocked.append(name)
        if path.is_file():
            if sha(path) != record["mesh_sha256"]:
                raise ValueError(f"Native part mesh differs from audit: {name}")
        elif record.get("accepted"):
            raise ValueError(f"Missing accepted native STL: {name}")
        if record.get("inherited"):
            prior = baseline.get(name, {})
            if (prior.get("dependencies") != record["dependencies"] or not prior.get("accepted")
                    or manifest.get(expected_path) != record["mesh_sha256"] or not path.is_file()):
                raise ValueError(f"Inherited mesh has no matching R1 source/mesh evidence: {name}")
            inherited.append(name)
    definitions = json_read(validation / "ASSEMBLY_DEFINES_READBACK.json")
    previous = json_read(base / "ASSEMBLY_DEFINES_READBACK.json")
    assemblies = json_read(validation / "NATIVE_ASSEMBLIES.json")
    if not set(previous) <= set(definitions) or set(definitions) != set(assemblies):
        raise ValueError("Current native assembly audit must account for every R1 configuration and new definition")
    for case, record in sorted(assemblies.items()):
        if not definitions[case].get("instances"):
            raise ValueError(f"Missing actual assembly instances: {case}")
        if record.get("stl"):
            name = safe_name(record["stl"])
            if not name.startswith("stl/") or sha(validation / name) != record.get("mesh", {}).get("sha256"):
                raise ValueError(f"Native assembly STL differs from audit: {case}")
        elif record.get("accepted"):
            raise ValueError(f"Missing accepted native assembly STL: {case}")
    if len(json_read(validation / "HISTORICAL_18_PAIR_REPLAY.json")) != 18:
        raise ValueError("Historical 18-pair replay does not have 18 records")
    contact_probes = json_read(validation / "DRAW_PROBE_AUDIT.json")
    for name, record in sorted(contact_probes.items()):
        stl = safe_name(record["stl"])
        path = validation / stl
        expected = record.get("mesh", {}).get("sha256")
        if (not stl.startswith("stl/port_draw/")
                or path.is_file() and sha(path) != expected
                or record.get("accepted") and not path.is_file()):
            raise ValueError(f"OpenSCAD draw-probe artifact differs from audit: {name}")
    source_hashes = {p.relative_to(cadastral).as_posix(): sha(p) for p in cadastral.rglob("*.scad")}
    source_sig = hashlib.sha256(json.dumps(source_hashes, sort_keys=True).encode()).hexdigest()
    native_plan = validation / "NEF_PLAN.json"
    if native_plan.is_file():
        plan = json_read(native_plan)
        expected = hashlib.sha256(json.dumps([source_hashes, plan["compiler_sha256"]], sort_keys=True).encode()).hexdigest()
        if expected != plan["source_sha256"]:
            raise ValueError("Exact native build plan does not match the current CAD tree")
    return {
        "baseline_native_parts": 132, "catalog_parts": len(part_sources),
        "accepted_native_parts": len(part_sources) - len(part_blocked), "inherited_native_parts": len(inherited),
        "blocked_part_ids": part_blocked, "native_assembly_records": len(assemblies),
        "blocked_native_assemblies": [n for n, r in sorted(assemblies.items()) if not r.get("accepted")],
        "native_contact_draw_probes": len(contact_probes), "cad_tree_sha256": source_sig,
    }


def iter_files(folder):
    if not folder.is_dir():
        raise FileNotFoundError(folder)
    for path in sorted(folder.rglob("*")):
        rel = path.relative_to(folder)
        if (not path.is_file() or set(rel.parts) & EXCLUDED_DIRS
                or path.suffix.lower() in EXCLUDED_SUFFIXES or path.name == MANIFEST):
            continue
        if path.is_symlink() or not path.resolve().is_relative_to(folder.resolve()):
            raise ValueError(f"Unexpected linked payload: {path}")
        yield safe_name(rel.as_posix()), path


def register(registry, name, value):
    safe_name(name)
    if name in registry:
        raise ValueError(f"Conflicting sources for package member: {name}")
    registry[name] = value


def cad_patch(base, scratch, root=ROOT):
    for name, source in (("before", base / "cad_scad"), ("after", root / "cad_scad")):
        shutil.copytree(source, scratch / name / "cad_scad")
    result = subprocess.run(["git", "-c", "core.autocrlf=false", "diff", "--no-index", "--no-color",
                             "--", "before/cad_scad", "after/cad_scad"],
                            cwd=scratch, capture_output=True, check=False)
    if result.returncode != 1 or not result.stdout:
        raise ValueError("Expected a nonempty CAD source diff from audited R1 to R2")
    return result.stdout


def package(base, validation, receipt, includes, output, root=ROOT):
    checked = json_read(receipt)
    if (checked.get(BASE_NAME, {}).get("sha256") != BASE_SHA or checked[BASE_NAME].get("members") != 978
            or checked.get(GEMINI_NAME, {}).get("sha256") != GEMINI_SHA
            or checked[GEMINI_NAME].get("members") != 8):
        raise ValueError("R2 input receipt differs from the verified archive set")
    gemini = root / "gemini_original" / GEMINI_NAME
    gemini_verified = verify_zip(gemini, expected=GEMINI_SHA, count=8)
    original_sha_list = root / "gemini_original" / MANIFEST
    with original_sha_list.open("rb") as checksum:
        if parse_manifest(checksum.read()) != {GEMINI_NAME: GEMINI_SHA}:
            raise ValueError("Gemini archive checksum sidecar differs from its ZIP")
    baseline = verify_baseline(base)
    missing = REQUIRED_VALIDATION - {path.name for path in validation.iterdir() if path.is_file()}
    if missing:
        raise ValueError(f"Missing validation records: {', '.join(sorted(missing))}")
    registry = {}
    for name in ("README.md", "BLOCKED.csv", "requirements.txt"):
        path = root / name
        if not path.is_file():
            raise FileNotFoundError(path)
        register(registry, name, path)
    for maybe in ("docs", "upstream_evidence"):
        if (root / maybe).is_dir():
            for name, path in iter_files(root / maybe):
                register(registry, f"{maybe}/{name}", path)
    for name in ("cad_scad", "ssot", "tools"):
        for rel, path in iter_files(root / name):
            register(registry, f"{name}/{rel}", path)
    for name in ("BLOCKED.csv", "R1_MECH_TOLERANCE_AND_READBACK.json", "WP5_R1_EXECUTION_SUMMARY.json"):
        register(registry, f"upstream_evidence/R1_{name.removeprefix('R1_')}", base / name)
    register(registry, "input_evidence/GEMINI_R1_SHA256SUMS.txt", original_sha_list)
    register(registry, "input_evidence/R2_INPUT_CHECK.json", receipt)
    register(registry, "input_evidence/R2_INPUT_SCOPE.json", json_bytes({
        "release_status": "NOT FOR FAB / NOT FROZEN", "engineering_baseline": BASE_COMMIT,
        "baseline_zip_sha256": BASE_SHA, "baseline_manifest_sha256": BASE_MANIFEST_SHA,
        "baseline_native_parts": 132, "gemini_original": gemini_verified | {
            "git_path": f"research/P05.04-R2/gemini_original/{GEMINI_NAME}",
            "declared_cad_baseline": "c2ca67e2a1add8fd45769de9819a4fc9381cb715",
            "declared_cad_parts": 130, "old_mass_cog_and_cost_totals": "QUARANTINED_FROM_R2_SSOT",
        },
    }))
    for name, path in iter_files(validation):
        register(registry, name, path)
    for prefix, folder in includes:
        for name, path in iter_files(folder):
            register(registry, f"{prefix}/{name}", path)
    audit = prove_outputs(base, validation, baseline, root)
    register(registry, "PACKAGE_NATIVE_EVIDENCE.json", json_bytes(audit))
    output.mkdir(parents=True, exist_ok=True)
    target = output / NAME
    if target.exists():
        raise FileExistsError(f"Choose an empty output directory for a new candidate build: {target}")
    with TemporaryDirectory(prefix="r2-package-", dir=output) as folder:
        scratch = Path(folder)
        register(registry, "WP5_R1_to_P05.04_R2_CAD.patch", cad_patch(base, scratch, root))
        unique_names([*registry, MANIFEST])
        archive = scratch / NAME
        lines = []
        with ZipFile(archive, "w", compression=ZIP_DEFLATED, compresslevel=9) as zipped:
            for name, value in sorted(registry.items()):
                data = value.read_bytes() if isinstance(value, Path) else value
                info = ZipInfo(name, ZIP_DATE)
                info.compress_type = ZIP_DEFLATED
                zipped.writestr(info, data, compresslevel=9)
                lines.append(f"{hashlib.sha256(data).hexdigest()}  {name}\n")
            info = ZipInfo(MANIFEST, ZIP_DATE)
            info.compress_type = ZIP_DEFLATED
            zipped.writestr(info, "".join(lines).encode("utf-8"), compresslevel=9)
        proof = verify_zip(archive, count=len(registry))
        archive.replace(target)
    (output / MANIFEST).write_text(f"{proof['sha256']}  {NAME}\n", encoding="ascii", newline="\n")
    (output / "PACKAGE_INTEGRITY.json").write_bytes(json_bytes(proof | audit))
    return proof | audit


def include_argument(value):
    prefix, sep, folder = value.partition("=")
    if not sep or not folder or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*", prefix):
        raise argparse.ArgumentTypeError("Use NAME=DIR with a distinct, simple directory namespace")
    return prefix, Path(folder)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("base", "validation", "receipt", "out"):
        parser.add_argument("--" + flag, type=Path, required=True)
    parser.add_argument("--include", type=include_argument, action="append", default=[])
    args = parser.parse_args()
    print(json_bytes(package(args.base, args.validation, args.receipt, args.include, args.out)).decode("utf-8"), end="")


if __name__ == "__main__":
    main()
