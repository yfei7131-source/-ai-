"""Target CGAL topology diagnostics at the R3 front-temple/battery-leg seam."""
import csv
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from openscad_run import ASSEMBLY_CONTACT_MESSAGES, evaluate, write_json


def seam_pairs():
    return [
        (f"{front}_{side}", f"{rear}_{side}")
        for side in ("R", "L")
        for front, rear in (("LID_TMP", "LEG_BAT_SHL"), ("SHL_TMP", "LEG_BAT_LID"))
    ]


def contact_plane(a, b, parts):
    a_bounds = np.array(parts[a]["mesh"]["bounds_mm"])
    b_bounds = np.array(parts[b]["mesh"]["bounds_mm"])
    lo = np.maximum(a_bounds[0], b_bounds[0])
    hi = np.minimum(a_bounds[1], b_bounds[1])
    width = hi - lo
    # Check that the closed AABBs meet only along the x/y seam.
    confirmed = max(abs(width[:2])) <= 1e-5 and width[2] > 0
    return {
        "confirmed_x_y_edge": bool(confirmed),
        "neutral_aabb_intersection_min_mm": lo.tolist(),
        "neutral_aabb_intersection_max_mm": hi.tolist(),
        "reason": "Nominal x=86.20 and y=+/-65.25 edge meeting in the hinge local frame",
    }


def audit_contacts(exe, master, out, scratch, assemblies, parts, jobs):
    log_dir = out / "logs" / "contacts"
    pair_table = {pair: contact_plane(*pair, parts) for pair in seam_pairs()}
    cases = []
    for stem, assembly in assemblies.items():
        if not assembly["warnings"]:
            continue
        available = {i["part_id"] for i in assembly["instances"]}
        for a, b in pair_table:
            cases.append((stem, f"{a}__{b}", (a, b)))
        seams_removed = available - {p for pair in pair_table for p in pair if p.startswith("LEG_BAT_")}
        cases.append((stem, "CONTROL_without_four_battery_shells_lids", tuple(sorted(seams_removed))))
        if assembly["angle_deg"] == 0 and assembly.get("mesh", {}).get("degenerate_facets"):
            snaps_removed = available - {"SNAP_LATCH_R", "SNAP_LATCH_L"}
            cases.append((stem, "CONTROL_without_bilateral_snap_latches", tuple(sorted(snaps_removed))))

    def run(case):
        stem, label, selected_parts = case
        assembly = assemblies[stem]
        defines = {
            "VARIANT": assembly["variant"],
            "FOLD_ANGLE_R": assembly["angle_deg"],
            "FOLD_ANGLE_L": assembly["angle_deg"],
            "WP1_PART_FILTER": list(selected_parts),
        }
        record = evaluate(
            exe, master, scratch / stem / (label + ".stl"), log_dir / stem / label,
            defines=defines, locate_defects=True,
        )
        return stem, label, {"selected_parts": list(selected_parts), **record}

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        readback = {stem: {} for stem in assemblies}
        for stem, label, record in pool.map(run, cases):
            readback[stem][label] = record

    rows = []
    for stem, assembly in assemblies.items():
        if not assembly["warnings"]:
            assembly["contact_classification"] = "NO_WARNING"
            continue
        trials = readback[stem]
        control = trials["CONTROL_without_four_battery_shells_lids"]
        quiet_control = control["returncode"] == 0 and not control["diagnostics"]
        bodies = {x["part_id"]: x for x in assembly["instances"]}
        proofs = {}
        for (a, b), interface in pair_table.items():
            replay = trials[f"{a}__{b}"]
            replay_warnings = {
                d["message"].strip() for d in replay["diagnostics"]
                if d["message"].strip() in ASSEMBLY_CONTACT_MESSAGES
            }
            if (
                replay["returncode"] == 0 and replay_warnings and interface["confirmed_x_y_edge"]
                and bodies[a]["accepted"] and bodies[b]["accepted"]
            ):
                proofs[(a, b)] = (interface, replay_warnings, replay)

        warning_count = 0
        attributed = 0
        for diagnostic in assembly["diagnostics"]:
            message = diagnostic["message"].strip()
            if not message.startswith(("WARNING:", "EXPORT-WARNING:")):
                continue
            warning_count += 1
            matches = [((a, b), i, replay) for (a, b), (i, messages, replay) in proofs.items() if message in messages]
            if quiet_control and matches and message in ASSEMBLY_CONTACT_MESSAGES:
                attributed += 1
                for (a, b), interface, replay in matches:
                    rows.append([
                        stem, diagnostic["stream"], diagnostic["line"], message, "C_REPRODUCED",
                        a, b, interface["reason"], replay["stdout"], control["stdout"],
                    ])
            else:
                rows.append([
                    stem, diagnostic["stream"], diagnostic["line"], message, "UNRESOLVED",
                    "", "", "See pair/control runs", "", control["stdout"],
                ])
        assembly["contact_classification"] = (
            "C_REPRODUCED" if attributed == warning_count else "UNRESOLVED"
        )
        snap_control = trials.get("CONTROL_without_bilateral_snap_latches")
        if snap_control is not None:
            assembly["flat_pose_snap_lid_control"] = {
                "triangles_at_full_assembly": assembly["mesh"]["degenerate_facets"],
                "triangles_with_latches_omitted": snap_control.get("mesh", {}).get("degenerate_facets"),
                "stdout": snap_control["stdout"],
            }

    with (out / "WP1_ASSEMBLY_WARNINGS.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow([
            "pose", "stream", "line", "message", "class",
            "part_a", "part_b", "interface_reason", "pair_stdout_log", "control_stdout_log",
        ])
        w.writerows(rows)

    write_json(out / "WP1_CONTACT_REPLAYS.json", {
        "candidate_seams": [{"part_a": a, "part_b": b, **info} for (a, b), info in pair_table.items()],
        "poses": readback,
    })
