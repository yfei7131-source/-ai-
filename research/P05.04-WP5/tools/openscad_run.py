"""Record the actual invocation, stdout, stderr, and binary STL checks."""
import json
import os
import re
import subprocess
from pathlib import Path

from mesh_check import mesh_metrics


DIAGNOSTIC = re.compile(r"\b(?:WARNING|ERROR):|unknown variable|\bundef(?:ined)?\b|Simple:\s+no", re.I)
ASSEMBLY_CONTACT_MESSAGES = {
    "WARNING: Object may not be a valid 2-manifold and may need repair!",
    "EXPORT-WARNING: Exported object may not be a valid 2-manifold and may need repair",
}


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")


def evaluate(exe, source, output, logs, *, defines=None, strict=False, locate_defects=False, backend=None, timeout=600):
    output.parent.mkdir(parents=True, exist_ok=True)
    logs.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        raise FileExistsError(output)
    args = [str(exe)]
    if backend:
        args.extend(("--backend", backend))
    if strict:
        args.append("--hardwarnings")
    for key, value in (defines or {}).items():
        args.extend(("-D", f"{key}={json.dumps(value, ensure_ascii=True)}"))
    if output.suffix == ".stl":
        args.extend(("--export-format", "binstl"))
    args.extend(("-o", str(output.resolve()), str(source.resolve())))
    try:
        result = subprocess.run(args, capture_output=True, timeout=timeout)
        exhausted = None
    except subprocess.TimeoutExpired as error:
        result = subprocess.CompletedProcess(args, 124, error.stdout or b"", error.stderr or b"")
        exhausted = {"status": "BLOCKED_TIMEOUT", "limit_s": timeout}
    stdout = logs.with_suffix(".stdout.log")
    stderr = logs.with_suffix(".stderr.log")
    stdout.write_bytes(result.stdout)
    stderr.write_bytes(result.stderr)

    # openscad.com on Windows sends OpenSCAD's console diagnostics to stdout.
    streams = {"stdout": result.stdout, "stderr": result.stderr}
    diagnostics = [
        {"stream": name, "line": number, "message": line}
        for name, content in streams.items()
        for number, line in enumerate(content.decode("utf-8", errors="replace").splitlines(), 1)
        if DIAGNOSTIC.search(line)
    ]
    record = {
        "command": args,
        "timeout": exhausted,
        "returncode": result.returncode,
        "warnings": sum(d["message"].startswith(("WARNING:", "EXPORT-WARNING:")) for d in diagnostics),
        "diagnostics": diagnostics,
        "stdout": stdout.as_posix(),
        "stderr": stderr.as_posix(),
        "output": output.as_posix(),
        "output_bytes": output.stat().st_size if output.exists() else 0,
    }
    if output.suffix == ".stl" and output.is_file():
        try:
            record["mesh"] = mesh_metrics(output, locate_defects=locate_defects)
        except ValueError as exc:
            record["mesh_error"] = str(exc)
    return record


def part_args(part_id, angle=0):
    side = part_id[-1]
    if part_id.startswith(("HNG_FIX_", "HNG_MOV_", "HNG_PIN_")):
        return f"PIVOT_{side}, HINGE_CANT_DEG"
    if part_id.startswith("FPC_DYN_FLEX_"):
        signed_angle = angle if side == "L" else -angle
        return f"{signed_angle}, PIVOT_{side}, HINGE_AXIS"
    return ""


def build_part(exe, cad, part_id, out, wrappers, *, legacy=False, mesh_dir=None, log_dir=None, backend=None):
    wrappers.mkdir(parents=True, exist_ok=True)
    entry = wrappers / (part_id + ".scad")
    args = "0" if legacy and part_id.startswith("FPC_DYN_FLEX_") else "" if legacy else part_args(part_id)
    # Relative includes work with non-ASCII checkout paths on OpenSCAD 2021.01.
    param_rel = Path(os.path.relpath(cad / "params.scad", wrappers)).as_posix()
    part_rel = Path(os.path.relpath(cad / "parts" / (part_id + ".scad"), wrappers)).as_posix()
    entry.write_text(
        f"include <{param_rel}>\n"
        f"use <{part_rel}>\n"
        f"part_{part_id}({args});\n",
        encoding="utf-8",
    )
    mesh_dir = mesh_dir if mesh_dir is not None else out / "stl/parts"
    log_dir = log_dir if log_dir is not None else out / "logs/parts"
    record = evaluate(
        exe, entry, mesh_dir / (part_id + ".stl"), log_dir / part_id,
        strict=not legacy, locate_defects=True, backend=backend,
    )
    record["part_id"] = part_id
    record["accepted"] = (
        record["returncode"] == 0
        and not record["diagnostics"]
        and record.get("mesh", {}).get("valid_part", False)
    )
    return record
