#!/usr/bin/env python3
"""Run the ZYD HALO P05.04 WP1 CAD verification. NOT FOR FAB."""
import argparse
import csv
import hashlib
import itertools
import json
import os
import platform
import re
import shutil
import subprocess
import tempfile
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path, PurePosixPath

import numpy as np
import trimesh

from mesh_check import load_stl
from openscad_run import ASSEMBLY_CONTACT_MESSAGES, build_part, evaluate, write_json
from wp1_contacts import audit_contacts
from wp1_readback import (
    POSE_LIMIT_MM, bounds_error, check_8pin, check_fpc_bounds, check_hinge, echo_values, placement,
)


R3_SHA256 = "e13f9c561d41a15b1e98c227dfa79cb3954a9f87edf6ff767878d47ecdf4695a"
MASTER = "ZYD_HALO_P05.03_R3_Master_Assembly.scad"
ANGLES = (0, 45, 90)
VARIANTS = ("A0", "A1", "A2")
PART_COUNTS = {"A0": 78, "A1": 85, "A2": 85}
RIGID_VOLUME_REL_LIMIT = 0.001
SOURCE = Path(__file__).resolve().parent / "cad_scad"


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def source_parts(cad):
    return sorted(p.stem for p in (cad / "parts").glob("*.scad"))


def ingest_original(zip_path, scratch):
    data = zip_path.read_bytes()
    if sha256(data) != R3_SHA256 or len(data) != 131513:
        raise ValueError("R3 source ZIP differs from the archived 131,513-byte original")
    checks = [f"# Original ZIP SHA256 {R3_SHA256}", f"# ZIP filename {zip_path.name}"]
    with zipfile.ZipFile(zip_path) as archive:
        if archive.testzip() is not None or len(archive.infolist()) != 110:
            raise ValueError("R3 source ZIP failed the historical CRC/110-entry check")
        for entry in archive.infolist():
            if entry.is_dir():
                continue
            member = PurePosixPath(entry.filename)
            if member.is_absolute() or ".." in member.parts:
                raise ValueError(f"Invalid ZIP member: {member}")
            payload = archive.read(entry)
            checks.append(f"{sha256(payload)}  {entry.filename}")
            if member.parts[0] == "cad_scad":
                target = scratch.joinpath(*member.parts)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(payload)
    path = Path("WP1_R3_INGESTION_SHA256.txt")
    path.write_text("\n".join(checks) + "\n", encoding="utf-8")
    return scratch / "cad_scad"


def baseline_membership(original_cad, variant):
    """Read the independent R3 branch membership and parent groups."""
    active = "A0" if variant == "A0" else "A1_A2"
    result = {}
    frame = "fixed"
    call = re.compile(r'^\s*(?:if \(VARIANT == "([^"]+)"\) )?(?:translate\(\[[^\]]*\]\) )?part_(\w+)\(')
    for line in (original_cad / MASTER).read_text(encoding="utf-8").splitlines():
        if "Right Movable Temple" in line:
            frame = "hinge_R"
        elif "Left Movable Temple" in line:
            frame = "hinge_L"
        match = call.match(line)
        if match:
            gate, part = match.groups()
            if gate and gate != active:
                continue
            if part in result:
                raise ValueError(f"Duplicate original part instance: {part}")
            result[part] = f"deforming_{part[-1]}" if part.startswith("FPC_DYN_FLEX_") else frame
    if len(result) != PART_COUNTS[variant]:
        raise ValueError(f"Unexpected R3 instance count for {variant}: {len(result)}")
    return result


def read_parameters(exe, cad):
    params_by_angle = {}
    for angle in ANGLES:
        stem = f"params_{angle:02}"
        echo_file = Path("ssot") / f"{stem}.echo"
        result = evaluate(
            exe, cad / "readback.scad", echo_file, Path("logs/readback") / stem, strict=True,
            defines={"FOLD_ANGLE_R": angle, "FOLD_ANGLE_L": angle},
        )
        params = dict(echo_values(echo_file, "WP1_PARAMETERS"))
        if result["returncode"] or result["diagnostics"] or not params:
            raise RuntimeError(f"Interface readback failed: {result}")
        params_by_angle[angle] = params
    return params_by_angle


def build_masters(exe, cad, expected, jobs):
    def run(case):
        variant, angle = case
        stem = f"{variant}_R{angle:02}_L{angle:02}"
        result = evaluate(
            exe, cad / MASTER, Path("stl/master") / (stem + ".stl"), Path("logs/master") / stem,
            defines={
                "VARIANT": variant, "FOLD_ANGLE_R": angle, "FOLD_ANGLE_L": angle, "WP1_AUDIT": True,
            },
            strict=True, locate_defects=True,
        )
        entries = []
        for log_path in (result["stdout"], result["stderr"]):
            entries.extend(echo_values(Path(log_path), "WP1_INSTANCE"))
        found = {part_id: group for part_id, group, _ in entries}
        remaining = [
            d for d in result["diagnostics"] if d["message"].strip() not in ASSEMBLY_CONTACT_MESSAGES
            and re.fullmatch(r"\s*Simple:\s+no", d["message"]) is None
        ]
        valid_master_eval = (
            result["returncode"] == 0 and "mesh" in result and not remaining
            and found == expected[variant] and len(found) == len(entries)
        )
        print(f"{stem}: {len(entries)} native instance records, {result['warnings']} warnings", flush=True)
        return stem, {
            "variant": variant, "angle_deg": angle, **result,
            "expected_instance_count": len(expected[variant]),
            "observed_instance_count": len(entries),
            "missing_parts": sorted(set(expected[variant]) - found.keys()),
            "unexpected_parts": sorted(set(found) - expected[variant].keys()),
            "master_evaluation_accepted": valid_master_eval,
            "non_contact_diagnostics": remaining,
            "instances": [
                {"part_id": part_id, "frame": frame, "local_offset_mm": offset}
                for part_id, frame, offset in entries
            ],
        }

    with ThreadPoolExecutor(max_workers=min(jobs, 3)) as pool:
        return dict(pool.map(run, itertools.product(VARIANTS, ANGLES)))


def check_instances(exe, cad, masters, parts, parameters, scratch, jobs):
    verts = {
        pid: load_stl(Path(rec["output"]))[0].vertices
        for pid, rec in parts.items() if rec["accepted"]
    }
    tasks = [
        (stem, item, a["variant"], a["angle_deg"])
        for stem, a in masters.items() for item in a["instances"]
    ]

    def verify(task):
        stem, instance, variant, angle = task
        part_id = instance["part_id"]
        frame = instance["frame"]
        pose = placement(frame, instance["local_offset_mm"], parameters[angle], angle, angle)
        # Keep one native sample of each dynamic geometry per angle. Rigid poses use canonical STLs.
        retain = frame.startswith("deforming_") and variant == "A0" and angle != 0
        native_dir = Path("stl/fpc_pose") / f"{angle:02}" if retain else scratch / "instance_mesh" / stem
        result = evaluate(
            exe, cad / MASTER, native_dir / (part_id + ".stl"), Path("logs/instances") / stem / part_id,
            defines={
                "VARIANT": variant, "FOLD_ANGLE_R": angle, "FOLD_ANGLE_L": angle,
                "WP1_AUDIT": True, "WP1_PART_FILTER": [part_id],
            }, strict=True,
        )
        emitted = []
        for log_path in (result["stdout"], result["stderr"]):
            emitted.extend(echo_values(Path(log_path), "WP1_INSTANCE"))
        same_instance = emitted == [(part_id, frame, instance["local_offset_mm"])]
        mesh = result.get("mesh", {})
        ref = parts[part_id]["mesh"]
        check = {"accepted": False}
        if frame.startswith("deforming_") and mesh:
            check = check_fpc_bounds(mesh, parameters[angle], frame[-1])
        elif mesh and part_id in verts:
            error = bounds_error(verts[part_id], pose, mesh["bounds_mm"])
            base_volume = ref["signed_volume_mm3"]
            relative = abs(mesh["signed_volume_mm3"] - base_volume) / base_volume
            check = {
                "max_bounds_error_mm": error, "bounds_limit_mm": POSE_LIMIT_MM,
                "relative_signed_volume_error": relative, "relative_volume_limit": RIGID_VOLUME_REL_LIMIT,
                "shell_count_matches_reference": mesh["shell_count"] == ref["shell_count"],
                "accepted": (
                    error <= POSE_LIMIT_MM and relative <= RIGID_VOLUME_REL_LIMIT
                    and mesh["shell_count"] == ref["shell_count"]
                ),
            }
        instance.update({
            "part_to_global": pose.tolist(),
            "native_run": result,
            "dimension_and_placement_check": check,
            "accepted": (
                same_instance and result["returncode"] == 0 and not result["diagnostics"]
                and mesh.get("valid_part", False) and check["accepted"] and parts[part_id]["accepted"]
            ),
        })
        return stem, part_id, instance["accepted"]

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        for i, (stem, pid, ok) in enumerate(pool.map(verify, tasks), 1):
            if not ok:
                print(f"Instance failed: {stem}/{pid}", flush=True)
            if i % 100 == 0 or i == len(tasks):
                print(f"Native instance exports checked: {i}/{len(tasks)}", flush=True)


def write_ssot(parts, masters, parameters):
    """Bind downstream parts/poses to the exact validated meshes and evaluated SCAD."""
    root = Path("ssot")
    nominal = parameters[0]
    part_rows = {}
    for part_id, rec in parts.items():
        m = rec["mesh"]
        part_rows[part_id] = {
            "source": f"cad_scad/parts/{part_id}.scad",
            "source_sha256": sha256((SOURCE / "parts" / f"{part_id}.scad").read_bytes()),
            "mesh": rec["output"],
            "mesh_sha256": m["sha256"],
            "bounds_mm": m["bounds_mm"],
            "size_mm": m["size_mm"],
            "signed_volume_mm3": m["signed_volume_mm3"],
            "triangles": m["triangles"],
            "closed_shell_count": m["shell_count"],
            "native_validation_accepted": rec["accepted"],
        }
    poses = {}
    for stem, result in masters.items():
        entries = []
        for i in result["instances"]:
            pid = i["part_id"]
            a = result["angle_deg"]
            fpc_pose = i["frame"].startswith("deforming_") and a != 0
            path = f"stl/fpc_pose/{a:02}/{pid}.stl" if fpc_pose else part_rows[pid]["mesh"]
            entries.append({
                "part_id": pid,
                "frame": i["frame"],
                "part_to_global": i["part_to_global"],
                "mesh": path,
                "mesh_sha256": sha256(Path(path).read_bytes()),
                "native_at_pose_sha256": i["native_run"].get("mesh", {}).get("sha256"),
                "native_at_pose_accepted": i["accepted"],
            })
        poses[stem] = {
            "variant": result["variant"], "fold_angle_right_deg": result["angle_deg"],
            "fold_angle_left_deg": result["angle_deg"],
            "component_preserving_instances": entries,
            "merged_diagnostic_stl": result["output"],
            "merged_stl_sha256": result.get("mesh", {}).get("sha256"),
            "merged_stl_contact_classification": result["contact_classification"],
        }
    interface_ids = (
        "HNG_FIX", "HNG_MOV", "HNG_PIN", "HNG_STOP", "FPC_FIX_ANCHOR", "FPC_MOV_ANCHOR",
        "SHL_TMP", "LID_TMP", "ORING_LID", "SNAP_LATCH", "CONN_8P", "CONN_8P_PINS",
        "ORING_8P_RING", "HALO_LOCK", "HALO_GUIDE", "LEG_BAT_SHL", "LEG_BAT_LID",
    )
    write_json(root / "P05.04_SHARED_ICD_v1.0.json", {
        "schema": "ZYD-HALO/P05.04-WP1/1.0",
        "status": "CANDIDATE_UNFROZEN_NOT_FOR_FAB",
        "source_archive_sha256": R3_SHA256,
        "scad_sources": {
            f.relative_to(SOURCE).as_posix(): sha256(f.read_bytes()) for f in sorted(SOURCE.rglob("*.scad"))
        },
        "coordinates": {
            "units": {"length": "mm", "angle": "deg", "mesh_volume": "mm^3"},
            "handedness": "right",
            "x_positive": "brow to ear end", "y_positive": "wearer's right", "z_positive": "up",
            "origin": "R3 global origin; Y=0 is bilateral center plane",
            "default_part_frame": "native R3 global coordinates in the open pose",
            "matrix_application": "column vector [x,y,z,1]; global = matrix @ local",
            "right_fold_sign": -1, "left_fold_sign": 1,
            "fpc": "OpenSCAD samples world-space control points, projects them onto XY and extrudes at fixed Z",
            "maintenance_offsets_mm": {"lid_extract": 0, "leg_slide": 0},
        },
        "nominal_interface_parameters_from_scad": nominal,
        "nominal_hinge_radial_clearance_mm": (nominal["bore_diameter_mm"] - nominal["pin_diameter_mm"]) / 2,
        "interface_part_ids": [f"{name}_{side}" for name in interface_ids for side in ("R", "L")],
        "fpc_control_points_by_angle": {
            str(angle): {k: v for k, v in params.items() if k.startswith("fpc_control_points_")}
            for angle, params in parameters.items()
        },
        "historical_open_interfaces": {
            "stop_load_cases_and_keepout": "BLOCKED; use HNG_STOP bounds for existing nominal geometry",
            "fpc_constant_length_rolling_cavity": "BLOCKED; use shell and anchor mesh references",
            "8pin_supplier_spring_geometry": "BLOCKED; CAD contains fixed cylinders",
            "8pin_nominal_pin6": "I2C_SCL / NTC_10K conflict retained as BLOCKED",
            "8pin_flange_and_groove": "BLOCKED; connector envelope and separate ring geometry are available",
            "interface_dependency": "WP4 pin pitch, connector envelope and flange geometry feed WP3 seal groove",
            "neckband_600mAh_full_geometry": "BLOCKED; lock and guide features available",
        },
        "parts": part_rows,
        "poses": poses,
    })
    with (root / "part_dimensions.csv").open("w", encoding="utf-8", newline="") as f:
        table = csv.writer(f)
        table.writerow([
            "part_id", "min_x_mm", "min_y_mm", "min_z_mm", "max_x_mm", "max_y_mm", "max_z_mm",
            "size_x_mm", "size_y_mm", "size_z_mm", "signed_volume_mm3", "shell_count", "stl_sha256",
        ])
        for pid, v in part_rows.items():
            table.writerow([
                pid, *v["bounds_mm"][0], *v["bounds_mm"][1], *v["size_mm"],
                v["signed_volume_mm3"], v["closed_shell_count"], v["mesh_sha256"],
            ])


def execute(exe, r3_zip, scratch, jobs):
    platform_info = subprocess.run([str(exe), "--version"], capture_output=True, check=True)
    version = (platform_info.stdout + platform_info.stderr).decode(errors="replace").strip()
    if "2021.01" not in version:
        raise ValueError(f"Historical 344-warning replication uses OpenSCAD 2021.01, got {version}")
    Path("logs").mkdir()
    Path("logs/openscad_version.stdout.log").write_bytes(platform_info.stdout)
    Path("logs/openscad_version.stderr.log").write_bytes(platform_info.stderr)
    print(version, flush=True)
    original = ingest_original(r3_zip, scratch / "r3")
    cad = scratch / "wp1" / "cad_scad"
    cad.parent.mkdir()
    # Keep wrappers beside the engineering sources even if output is on another drive.
    shutil.copytree(SOURCE, cad)
    pids = source_parts(original)
    if len(pids) != 98 or source_parts(cad) != pids:
        raise ValueError("R3 source and WP1 library must have the same 98 part IDs")
    required = {v: baseline_membership(original, v) for v in VARIANTS}
    params = read_parameters(exe, cad)

    print("Running the original A0 90-degree baseline and both 98-part builds.", flush=True)
    def run_original_master(strict):
        suffix = "strict" if strict else "normal"
        return suffix, evaluate(
            exe, original / MASTER, scratch / f"original_A0_R90_L90_{suffix}.stl",
            Path("logs/baseline") / f"A0_R90_L90_{suffix}",
            defines={"VARIANT": "A0", "FOLD_ANGLE_R": 90, "FOLD_ANGLE_L": 90}, strict=strict,
        )

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        baselines = [pool.submit(run_original_master, strict) for strict in (False, True)]
        before = dict(zip(pids, pool.map(
            lambda pid: build_part(
                exe, original, pid, Path("."), scratch / "r3/wrappers", legacy=True,
                mesh_dir=scratch / "baseline_parts", log_dir=Path("logs/baseline_parts"),
            ),
            pids,
        )))
        after = dict(zip(pids, pool.map(
            lambda pid: build_part(exe, cad, pid, Path("."), scratch / "wp1/wrappers"),
            pids,
        )))
        baseline_masters = dict(future.result() for future in baselines)
    for part_id, row in after.items():
        if not row["accepted"]:
            continue
        if part_id.startswith(("HNG_PIN_", "HNG_FIX_", "HNG_MOV_")):
            row["feature_readback"] = check_hinge(Path(row["output"]), part_id, params[0])
        elif part_id.startswith("FPC_DYN_FLEX_"):
            row["feature_readback"] = check_fpc_bounds(row["mesh"], params[0], part_id[-1])
        elif part_id.startswith("CONN_8P_PINS_"):
            row["feature_readback"] = check_8pin(Path(row["output"]), params[0], part_id[-1])
        if "feature_readback" in row:
            row["accepted"] = row["feature_readback"]["accepted"]
    write_json(Path("WP1_BASELINE_AUDIT.json"), {"assembly": baseline_masters, "parts": before})
    write_json(Path("WP1_PART_AUDIT.json"), after)
    print(f"Strict parts accepted: {sum(r['accepted'] for r in after.values())}/98", flush=True)
    if any(not r["accepted"] for r in after.values()):
        print([pid for pid in pids if not after[pid]["accepted"]], flush=True)
        return 1

    masters = build_masters(exe, cad, required, jobs)
    write_json(Path("WP1_ASSEMBLY_AUDIT.json"), masters)
    if not all(r["master_evaluation_accepted"] for r in masters.values()):
        return 1
    check_instances(exe, cad, masters, after, params, scratch, jobs)
    write_json(Path("WP1_ASSEMBLY_AUDIT.json"), masters)
    print("Replaying assembly contact warnings and omission controls.", flush=True)
    audit_contacts(exe, cad / MASTER, Path("."), scratch / "contact_mesh", masters, after, min(jobs, 4))
    write_json(Path("WP1_ASSEMBLY_AUDIT.json"), masters)
    write_ssot(after, masters, params)

    summary = {
        "status": "NOT_FOR_FAB",
        "toolchain": {"openscad": version, "python": platform.python_version(),
                      "numpy": np.__version__, "trimesh": trimesh.__version__, "platform": platform.platform()},
        "baseline_warnings": baseline_masters["normal"]["warnings"],
        "baseline_strict_returncode": baseline_masters["strict"]["returncode"],
        "parts_accepted": sum(r["accepted"] for r in after.values()),
        "parts_total": len(after),
        "part_warning_count": sum(r["warnings"] for r in after.values()),
        "assembly_states": len(masters),
        "assembly_instances_accepted": sum(i["accepted"] for a in masters.values() for i in a["instances"]),
        "assembly_instances_total": sum(len(a["instances"]) for a in masters.values()),
        "merged_stl_states_accepted_as_single_mesh": sum(
            not a["diagnostics"] and a["mesh"]["valid_part"] for a in masters.values()
        ),
        "assembly_contact_diagnostic_warning_lines": sum(r["warnings"] for r in masters.values()),
        "assembly_contact_classifications": {k: r["contact_classification"] for k, r in masters.items()},
        "merged_stl_degenerate_facets": {k: r["mesh"]["degenerate_facets"] for k, r in masters.items()},
    }
    write_json(Path("WP1_OPENSCAD_AUDIT.json"), summary)
    print(json.dumps(summary, indent=2), flush=True)
    return int(
        summary["baseline_warnings"] != 344 or summary["baseline_strict_returncode"] == 0
        or summary["assembly_instances_accepted"] != summary["assembly_instances_total"]
        or "UNRESOLVED" in summary["assembly_contact_classifications"].values()
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--openscad", type=Path, required=True, help="Native OpenSCAD 2021.01 CLI path")
    parser.add_argument("--original-r3", type=Path, required=True, help="Original SHA256-verified R3 ZIP")
    parser.add_argument("--out", type=Path, required=True, help="New directory for the auditable run")
    parser.add_argument("--jobs", type=int, default=6)
    args = parser.parse_args()
    exe = args.openscad.resolve(strict=True)
    r3 = args.original_r3.resolve(strict=True)
    if args.jobs < 1:
        parser.error("--jobs must be positive")
    dest = args.out.resolve()
    dest.mkdir(parents=True, exist_ok=False)
    previous_cwd = Path.cwd()
    try:
        os.chdir(dest)
        with tempfile.TemporaryDirectory(prefix="zyd-wp1-") as temp:
            return execute(exe, r3, Path(temp), args.jobs)
    finally:
        os.chdir(previous_cwd)


if __name__ == "__main__":
    raise SystemExit(main())
