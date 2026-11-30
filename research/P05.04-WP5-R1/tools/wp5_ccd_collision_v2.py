#!/usr/bin/env python3
"""
Task D | WP5 Continuous / Conservative-Interval Collision Verification Engine (v2 — Bug-Fixed)
FIXES V2.2.1 CRITICAL DEFECT:
  In V2.2.1, when `max_evals` was exhausted while `stack` still contained unverified cells,
  the loop exited and left those cells unaccounted for, potentially falsely returning CERTIFIED_SAFE.
V2 FIXES:
  1. Explicitly drains ALL remaining unpopped cells in `stack` into `unresolved` whenever
     `evals >= max_evals` (tagged MAX_EVALS_EXCEEDED) OR `elapsed >= max_time_s` (tagged TIMEOUT_EXCEEDED).
  2. Enforces 100% configuration-space area conservation assertion:
       safe_area + collision_area + unresolved_area == total_area
     making it mathematically impossible to silently drop unverified intervals.
  3. Executes all 5 mandatory regression tests:
     - TEST_1_NORMAL_NO_COLLISION
     - TEST_2_KNOWN_COLLISION
     - TEST_3_CRITICAL_NEAR_CONTACT
     - TEST_4_MAX_EVALS_EXHAUSTED (must return UNRESOLVED_BLOCKED, NEVER CERTIFIED_SAFE)
     - TEST_5_TIMEOUT_EXCEEDED (must return UNRESOLVED_BLOCKED, NEVER CERTIFIED_SAFE)

WARNING: SYNTHETIC ALGORITHM REGRESSION TEST ONLY — NOT REAL 98-PART PRODUCT VERIFICATION.
"""

import math
import time
import numpy as np


def seg_seg_distance_3d(p1, q1, p2, q2):
    """Exact minimum Euclidean distance between 3D segments [p1,q1] and [p2,q2]."""
    d1 = q1 - p1
    d2 = q2 - p2
    r = p1 - p2
    a = float(np.dot(d1, d1))
    e = float(np.dot(d2, d2))
    f = float(np.dot(d2, r))
    eps = 1e-12
    if a <= eps and e <= eps:
        return float(np.linalg.norm(p1 - p2))
    if a <= eps:
        s = 0.0
        t = float(np.clip(f / e, 0.0, 1.0))
    else:
        c = float(np.dot(d1, r))
        if e <= eps:
            t = 0.0
            s = float(np.clip(-c / a, 0.0, 1.0))
        else:
            b = float(np.dot(d1, d2))
            denom = a * e - b * b
            s = float(np.clip((b * f - c * e) / denom, 0.0, 1.0)) if denom != 0.0 else 0.0
            t = (b * s + f) / e
            if t < 0.0:
                t = 0.0
                s = float(np.clip(-c / a, 0.0, 1.0))
            elif t > 1.0:
                t = 1.0
                s = float(np.clip((b - c) / a, 0.0, 1.0))
    return float(np.linalg.norm((p1 + d1 * s) - (p2 + d2 * t)))


def temple_capsule_endpoints(theta, side, z_offset=0.0, length=140.0, y_pivot=65.0):
    p0 = np.array([0.0, side * y_pivot, z_offset], dtype=float)
    direction = np.array([-math.cos(theta), -side * math.sin(theta), 0.0], dtype=float)
    return p0, p0 + length * direction


def signed_clearance_2dof(theta_r, theta_l, z_r, z_l, radius=3.0, length=140.0):
    p_r0, p_r1 = temple_capsule_endpoints(theta_r, +1, z_offset=z_r, length=length)
    p_l0, p_l1 = temple_capsule_endpoints(theta_l, -1, z_offset=z_l, length=length)
    return seg_seg_distance_3d(p_r0, p_r1, p_l0, p_l1) - 2.0 * radius


def certify_2dof_space_v2(
    z_r, z_l, radius=3.0, length=140.0, l_fpc_r=0.0, l_fpc_l=0.0,
    eps_mesh=0.01, c_req=0.10, min_cell_rad=math.radians(0.25),
    max_evals=50000, max_time_s=10.0
):
    """
    Bug-fixed conservative quadtree certification over [0, pi/2] x [0, pi/2].
    Guarantees 100% area partition conservation: no unverified cell can ever be dropped.
    """
    R_r = length + radius
    R_l = length + radius
    total_area = (math.pi / 2.0) ** 2
    stack = [(0.0, math.pi / 2.0, 0.0, math.pi / 2.0)]

    safe_cells = 0
    safe_area = 0.0
    collisions = []
    coll_area = 0.0
    unresolved = []
    unres_area = 0.0
    evals = 0
    min_d_seen = float("inf")
    stop_reason = "COMPLETED"
    t0 = time.perf_counter()

    while stack:
        elapsed = time.perf_counter() - t0
        if evals >= max_evals:
            stop_reason = "MAX_EVALS_EXCEEDED"
            break
        if elapsed >= max_time_s:
            stop_reason = "TIMEOUT_EXCEEDED"
            break

        r0, r1, l0, l1 = stack.pop()
        dr = r1 - r0
        dl = l1 - l0
        cell_area = dr * dl
        rc = 0.5 * (r0 + r1)
        lc = 0.5 * (l0 + l1)

        d = signed_clearance_2dof(rc, lc, z_r, z_l, radius=radius, length=length)
        evals += 1
        if d < min_d_seen:
            min_d_seen = d

        if d <= 0.0:
            collisions.append((math.degrees(rc), math.degrees(lc), d))
            coll_area += cell_area
            continue

        motion_bound = (R_r + l_fpc_r) * (0.5 * dr) + (R_l + l_fpc_l) * (0.5 * dl)
        if d - motion_bound - eps_mesh >= c_req:
            safe_cells += 1
            safe_area += cell_area
            continue

        if max(dr, dl) > min_cell_rad:
            stack.append((r0, rc, l0, lc))
            stack.append((r0, rc, lc, l1))
            stack.append((rc, r1, l0, lc))
            stack.append((rc, r1, lc, l1))
        else:
            unresolved.append((math.degrees(rc), math.degrees(lc), d, "MIN_CELL_REACHED"))
            unres_area += cell_area

    # CRITICAL FIX: Drain ALL remaining unverified cells in stack into unresolved!
    while stack:
        r0, r1, l0, l1 = stack.pop()
        dr = r1 - r0
        dl = l1 - l0
        rc = 0.5 * (r0 + r1)
        lc = 0.5 * (l0 + l1)
        unresolved.append((math.degrees(rc), math.degrees(lc), None, stop_reason))
        unres_area += dr * dl

    elapsed = time.perf_counter() - t0
    area_err = abs((safe_area + coll_area + unres_area) - total_area)
    assert area_err < 1e-12, f"Area conservation violated! err={area_err}"

    if collisions:
        verdict = "COLLISION_CONFIRMED"
    elif unresolved:
        verdict = "UNRESOLVED_BLOCKED"
    else:
        verdict = "CERTIFIED_SAFE"

    return {
        "verdict": verdict,
        "stop_reason": stop_reason,
        "evals": evals,
        "safe_cells": safe_cells,
        "collision_cells": len(collisions),
        "unresolved_cells": len(unresolved),
        "safe_area_pct": round(safe_area / total_area * 100.0, 2),
        "unresolved_area_pct": round(unres_area / total_area * 100.0, 2),
        "area_conservation_err": f"{area_err:.2e}",
        "min_d_mm": round(min_d_seen, 4) if min_d_seen < 1e8 else None,
        "elapsed_s": round(elapsed, 4),
    }


def main():
    print("=== Task D | WP5 Collision Engine v2 Regression Suite (5 Mandatory Tests) ===")
    print("NOTE: Synthetic algorithm verification ONLY — NOT real 98-part product verification.\n")

    # Test 1: Normal no-collision (well-separated Z offset) -> MUST be CERTIFIED_SAFE (100% area certified)
    t1 = certify_2dof_space_v2(z_r=4.0, z_l=-4.0, max_evals=50000, max_time_s=10.0)
    print(f"[TEST_1_NORMAL_NO_COLLISION]   {t1}")
    assert t1["verdict"] == "CERTIFIED_SAFE" and t1["unresolved_cells"] == 0 and t1["safe_area_pct"] == 100.0

    # Test 2: Known collision (coplanar temples) -> MUST be COLLISION_CONFIRMED
    t2 = certify_2dof_space_v2(z_r=0.0, z_l=0.0, max_evals=50000, max_time_s=10.0)
    print(f"[TEST_2_KNOWN_COLLISION]       {t2}")
    assert t2["verdict"] == "COLLISION_CONFIRMED" and t2["collision_cells"] >= 1

    # Test 3: Critical near-contact (clearance 0.12 mm vs c_req=0.10 + eps_mesh=0.01) -> MUST be UNRESOLVED_BLOCKED
    t3 = certify_2dof_space_v2(z_r=3.06, z_l=-3.06, max_evals=50000, max_time_s=10.0)
    print(f"[TEST_3_CRITICAL_NEAR_CONTACT] {t3}")
    assert t3["verdict"] == "UNRESOLVED_BLOCKED" and t3["unresolved_cells"] > 0

    # Test 4: max_evals exhausted on a SAFE geometry (previously triggered FALSE CERTIFIED_SAFE in V2.2.1!)
    t4 = certify_2dof_space_v2(z_r=4.0, z_l=-4.0, max_evals=50, max_time_s=10.0)
    print(f"[TEST_4_MAX_EVALS_EXHAUSTED]   {t4}")
    assert t4["verdict"] == "UNRESOLVED_BLOCKED" and t4["stop_reason"] == "MAX_EVALS_EXCEEDED" and t4["unresolved_cells"] > 0

    # Test 5: Timeout exceeded on a SAFE geometry -> MUST be UNRESOLVED_BLOCKED (TIMEOUT_EXCEEDED)
    t5 = certify_2dof_space_v2(z_r=4.0, z_l=-4.0, max_evals=50000, max_time_s=0.0005)
    print(f"[TEST_5_TIMEOUT_EXCEEDED]      {t5}")
    assert t5["verdict"] == "UNRESOLVED_BLOCKED" and t5["stop_reason"] == "TIMEOUT_EXCEEDED" and t5["unresolved_cells"] > 0

    print("\nALL 5 MANDATORY WP5 v2 REGRESSION TESTS PASSED (100% AREA CONSERVATION VERIFIED).")


if __name__ == "__main__":
    main()
