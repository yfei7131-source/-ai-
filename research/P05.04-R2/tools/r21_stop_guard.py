"""Recheck rigid overtravel at both hinge endpoints against the measured-stop budget."""
import argparse
from collections import Counter
from itertools import combinations
import math
from pathlib import Path

import numpy as np
import manifold3d as m3

from compile_wp5 import ROOT, read, sha, write
from coaxial_proof import axial_proof
from fpc_material import PIVOTS, frame
from render_r2_inputs import configuration
from wp5_ccd import adaptive, controller, relative_axes
from wp5_mesh import MeshLibrary, VOLUME_MM3


def stop_contact(scene, stop, outer_radius):
    records = []
    for side in "RL":
        pivot = np.asarray(PIVOTS[side])
        transform = np.column_stack((frame("R"), pivot))
        shell = (m3.Manifold.cylinder(20, 6.0, circular_segments=160)
                 - m3.Manifold.cylinder(20, outer_radius + 0.005, circular_segments=160))
        shell = shell.translate((0, 0, -10)).transform(transform)
        fixed = scene[f"HNG_STOP_{side}"].at(0).solid
        rotor = scene[f"HNG_MOV_{side}"]
        for end, start, direction in (("open", 0., -1.), ("fold", 90., 1.)):
            reserve = stop[f"{end}_reserve_deg"]
            checks = []
            for offset in (-0.015, 0.015):
                angle = start + direction * (reserve + offset)
                hit = fixed ^ rotor.at(angle).solid
                outer = hit ^ shell
                if not all(q.status() == m3.Error.NoError for q in (outer, hit)):
                    raise ValueError(f"Invalid solid while probing {side}/{end}")
                checks.append({"angle_deg": angle, "total_volume_mm3": hit.volume(),
                               "beyond_outer_radius_volume_mm3": outer.volume()})
            records.append({"side": side, "end": end, "checks": checks,
                            "nominal_contact_sequence": checks[0]["total_volume_mm3"] <= VOLUME_MM3
                            and checks[1]["beyond_outer_radius_volume_mm3"] > VOLUME_MM3})
    return records


def domains_for_pair(axes, low, high):
    # Cover both terminal strips of each active axis. Assign duplicate two-axis
    # cells to the right strip first to keep certificates distinct.
    strips = ((-low, 0.), (90., 90. + high))
    if len(axes) == 1:
        yield from ((strip,) for strip in strips)
    else:
        yield from ((strip, (-low, 90. + high)) for strip in strips)
        yield from (((0., 90.), strip) for strip in strips)


def certify_rigid_scene(scene, low, high, pair_timeout, only=None):
    certificate = {}
    intended = {frozenset((f"HNG_STOP_{s}", f"HNG_MOV_{s}")) for s in "RL"}
    for first, second in combinations(scene.values(), 2):
        names = (first.name, second.name)
        axes = relative_axes(first, second)
        if (not axes or first.flex or second.flex or frozenset(names) in intended
                or (only and not set(names).intersection(only))):
            continue
        rule = axial_proof(first, second, axes, 0.)
        if rule:
            certificate["/".join(names)] = {"axes": axes, "status": "CERTIFIED_NOMINAL_CLEAR",
                                            "rotationally_invariant_analytical_bound": rule}
            continue
        classify = controller(first, second, axes, 0.)
        weights = [sum(part.radius for part in (first, second) if part.side == axis) for axis in axes]
        records = [adaptive(cell, classify, weights, .006, 15000, pair_timeout)
                   for cell in domains_for_pair(axes, low, high)]
        bad = [r for r in records if r["status"] != "CERTIFIED_NOMINAL_CLEAR"]
        worst = ("COLLISION_WITNESS" if any(r["witnesses"] for r in bad)
                 else "BLOCKED" if bad else "CERTIFIED_NOMINAL_CLEAR")
        certificate["/".join(names)] = {"axes": axes, "status": worst, "angular_cell_count": len(records),
                                        "clear_minimum_mm": None if bad else
                                        min(r["minimum_certified_lower_mm"] for r in records),
                                        "unresolved_cells_or_witnesses": bad}
    return certificate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", required=True, type=Path)
    parser.add_argument("--pair-seconds", type=float, default=4.0)
    args = parser.parse_args()
    args.run = args.run.resolve()
    stop = configuration()["stop"]
    ev_path = ROOT / "ssot/R2_TOLERANCE_EVIDENCE_INPUTS.json"
    outer = stop["required_outer_contact_radius_mm"]
    wear = read(ev_path)["stop_screen"]["wear_tangent_allowance_screen_mm"]
    wear_deg = math.degrees(math.asin(wear / outer))
    limits = {}
    for end, window in stop["measured_overtravel_acceptance_deg"].items():
        other = stop["in_use_angle_budget_deg"][end]
        limits[end] = [window[0] - other, window[1] + other + wear_deg]

    lib = MeshLibrary(args.run)
    cases = read(args.run / "ASSEMBLY_DEFINES_READBACK.json")
    outputs = {}
    for variant in ("A0", "A1"):
        dual = lib.scene(cases[f"{variant}_R00_L00"]["instances"])
        right = lib.scene(cases[f"{variant}_OPEN_RIGHT_ONLY"]["instances"])
        assert cases[f"A1_R00_L00"]["instances"] == cases[f"A2_R00_L00"]["instances"]
        new = {n for n, c in right.items() if n not in dual or c.frame != dual[n].frame
               or not np.array_equal(c.offset, dual[n].offset)}
        for name, scene, only in ((f"{variant}_DUAL", dual, None), (f"{variant}_RIGHT_ONLY", right, new)):
            result = certify_rigid_scene(scene, limits["open"][1], limits["fold"][1], args.pair_seconds, only)
            counts = dict(Counter(r["status"] for r in result.values()))
            outputs[name] = {"count_by_status": counts, "scope_only": sorted(only) if only else None,
                             "pairs": result}
            print(name, counts, flush=True)
    contacts = stop_contact(dual, stop, outer)
    report = {
        "scope": "Rigid no-neckband folded travel. Includes both independent axes and nominal guard bands. "
                 "Same-side rotor/stator contact is intentional. Deformed FPC beyond the nominal domain, "
                 "bearing/seat deflection, gage repeatability, wear and physical endurance remain BLOCKED.",
        "conditional_on_assembled_angle_window_and_surviving_outer_contact_band": True,
        "angle_ABS_overtravel_limits_deg": limits, "combined_wear_tangential_screen_mm": wear,
        "outer_contact_radius_mm": outer, "late_angle_wear_screen_deg": wear_deg,
        "inputs_sha256": {ev_path.name: sha(ev_path), "PART_AUDIT.json": sha(args.run / "PART_AUDIT.json"),
                          "ASSEMBLY_DEFINES_READBACK.json": sha(args.run / "ASSEMBLY_DEFINES_READBACK.json"),
                          "R2_INTERFACE_INPUTS.json": sha(ROOT / "ssot/R2_INTERFACE_INPUTS.json")},
        "nominal_face_contacts": contacts, "rigid_terminal_domains": outputs,
    }
    write(args.run / "R2_1_STOP_TERMINAL_CCD.json", report)
    print("outer contact", all(r["nominal_contact_sequence"] for r in contacts), flush=True)


if __name__ == "__main__":
    main()
