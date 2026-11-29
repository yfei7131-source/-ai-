"""Read the evaluated CAD parameters and verify actual exported feature geometry."""
import ast
import math

import numpy as np

from mesh_check import load_stl


POSE_LIMIT_MM = 0.001
FEATURE_LIMIT_MM = 0.01
MATRIX_TOL = 1e-10


def echo_values(path, keyword):
    prefix = f'ECHO: "{keyword}",'
    return [
        ast.literal_eval(line[6:])[1:]
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines()
        if line.startswith(prefix)
    ]


def canted_axis(cant_deg):
    rad = math.radians(cant_deg)
    return np.array([0, math.sin(rad), math.cos(rad)])


def placement(frame, offset, params, angle_right, angle_left):
    pose = np.eye(4)
    shift = np.asarray(offset)
    if frame in ("fixed", "deforming_R", "deforming_L"):
        pose[:3, 3] = shift
        return pose
    if frame not in ("hinge_R", "hinge_L"):
        raise ValueError(f"Unknown CAD frame {frame}")
    side = frame[-1]
    pivot = np.asarray(params[f"pivot_{side}_mm"])
    axis = canted_axis(params["cant_deg"])
    if not np.allclose(params["axis"], axis, rtol=0, atol=5e-7):
        raise ValueError("SCAD hinge axis differs from cant-derived axis")
    angle = math.radians(-angle_right if side == "R" else angle_left)
    x, y, z = axis
    cross = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    rotation = np.eye(3) * math.cos(angle) + math.sin(angle) * cross + (1 - math.cos(angle)) * np.outer(axis, axis)
    if not np.allclose(rotation @ rotation.T, np.eye(3), atol=MATRIX_TOL, rtol=0):
        raise ValueError("Non-orthonormal hinge rotation")
    if not math.isclose(np.linalg.det(rotation), 1, abs_tol=MATRIX_TOL):
        raise ValueError("Improper hinge rotation")
    pose[:3, :3] = rotation
    pose[:3, 3] = pivot + rotation @ (shift - pivot)
    if not np.isfinite(pose).all():
        raise ValueError("Non-finite pose")
    return pose


def bounds_error(mm_vertices, pose, observed):
    pos = mm_vertices @ pose[:3, :3].T + pose[:3, 3]
    expected = np.stack((pos.min(axis=0), pos.max(axis=0)))
    return float(np.max(np.abs(expected - observed)))


def check_fpc_bounds(metrics, params, side):
    points = np.array(params[f"fpc_control_points_{side}_mm"])
    t = np.linspace(0, 1, params["fpc_segments"] + 1)
    u = 1 - t
    weights = np.column_stack((u**3, 3 * u**2 * t, 3 * u * t**2, t**3))
    centers_xy = (weights @ points)[:, :2]
    radius = params["fpc_section_diameter_mm"] / 2
    base = params["fpc_section_z_base_mm"]
    bounds = np.array([
        [*(centers_xy.min(axis=0) - radius), base],
        [*(centers_xy.max(axis=0) + radius), base + params["fpc_section_height_mm"]],
    ])
    deviation = np.max(np.abs(np.asarray(metrics["bounds_mm"]) - bounds))
    return {
        "expected_bounds_mm": bounds.tolist(),
        "observed_bounds_mm": metrics["bounds_mm"],
        "max_deviation_mm": float(deviation),
        "limit_mm": FEATURE_LIMIT_MM,
        "accepted": bool(deviation <= FEATURE_LIMIT_MM),
    }


def circle_on_axial_plane(xy, axial, expected_plane, expected_diameter):
    radius = expected_diameter / 2
    relative_radius = np.linalg.norm(xy, axis=1)
    selected = (abs(axial - expected_plane) <= FEATURE_LIMIT_MM) & (abs(relative_radius - radius) <= FEATURE_LIMIT_MM)
    sample = xy[selected]
    if len(sample) < 8:
        return {"points": len(sample), "accepted": False, "expected_plane_mm": expected_plane}
    lhs = np.column_stack((2 * sample, np.ones(len(sample))))
    cx, cy, k = np.linalg.lstsq(lhs, np.einsum("ij,ij->i", sample, sample), rcond=None)[0]
    center = np.array([cx, cy])
    fitted = math.sqrt(max(0, k + np.dot(center, center)))
    center_error = float(np.linalg.norm(center))
    diameter_error = abs(2 * fitted - expected_diameter)
    axial_error = float(abs(axial[selected] - expected_plane).max())
    angles = np.sort(np.arctan2(*(sample - center).T[::-1]))
    max_radial_error = float(np.max(abs(np.linalg.norm(sample - center, axis=1) - fitted)))
    # Require samples around more than a semicircle for a meaningful center fit.
    angular_gap = float(np.diff(np.r_[angles, angles[0] + 2 * math.pi]).max())
    return {
        "points": len(sample),
        "expected_plane_mm": expected_plane,
        "expected_diameter_mm": expected_diameter,
        "fitted_diameter_mm": 2 * fitted,
        "diameter_error_mm": diameter_error,
        "center_error_mm": center_error,
        "axial_error_mm": axial_error,
        "max_radial_residual_mm": max_radial_error,
        "max_angular_gap_deg": math.degrees(angular_gap),
        "accepted": angular_gap < math.pi and max(
            diameter_error, center_error, axial_error, max_radial_error,
        ) <= FEATURE_LIMIT_MM,
    }


def check_hinge(path, part_id, params):
    mesh, _, _ = load_stl(path)
    side = part_id[-1]
    vertices = mesh.vertices - params[f"pivot_{side}_mm"]
    axis = canted_axis(params["cant_deg"])
    basis_x = np.array([1, 0, 0])
    xy = vertices @ np.array([basis_x, np.cross(axis, basis_x)]).T
    axial = vertices @ axis
    if part_id.startswith("HNG_PIN"):
        half_length = params["pin_length_mm"] / 2
        features = [(z, params["pin_diameter_mm"]) for z in (-half_length, half_length)]
    else:
        if part_id.startswith("HNG_FIX"):
            starts = params["fixed_ear_axial_starts_mm"]
            length = params["fixed_ear_length_mm"]
        else:
            length = params["moving_ear_length_mm"]
            starts = [-length / 2]
        # Compare the bore and outside of each co-axial ear end to the nominal CAD.
        features = [
            (plane, params[diameter])
            for start in starts
            for plane in (start, start + length)
            for diameter in ("bore_diameter_mm", "ear_od_mm")
        ]
    rings = [circle_on_axial_plane(xy, axial, plane, diameter) for plane, diameter in features]
    return {
        "radial_axial_ring_readback": rings,
        "limit_mm": FEATURE_LIMIT_MM,
        "accepted": all(ring["accepted"] for ring in rings),
    }


def check_8pin(path, params, side):
    mesh, _, _ = load_stl(path)
    bases = np.asarray(params[f"8pin_contact_bases_{side}_mm"])
    diameter = params["8pin_diameter_mm"]
    length = params["8pin_length_mm"]
    checks = []
    for base in bases:
        local = mesh.vertices - base
        checks.extend(
            circle_on_axial_plane(local[:, 1:], local[:, 0], plane, diameter)
            for plane in (0, length)
        )
    return {"limit_mm": FEATURE_LIMIT_MM, "rings": checks, "accepted": all(ring["accepted"] for ring in checks)}
