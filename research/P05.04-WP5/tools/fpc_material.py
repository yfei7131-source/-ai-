"""Generate the material-coordinate SCAD and verification input from a single model."""
import argparse
import json
import math
from pathlib import Path

import numpy as np
from numpy.polynomial.legendre import leggauss
from scipy.optimize import brentq


PROJECT = Path(__file__).resolve().parents[1]
STEP_DEG = .25
SEGMENTS = 144
LENGTH = 15.0
RADIUS = 3.0
WIDTH = 2.0
AXIAL = -5.4
FIXED_DEG = 90.0
OPEN_END_DEG = 15.0
LAYERS = [
    {"material": "PI", "mm": .025, "E_GPa_assumed": 2.5},
    {"material": "bond", "mm": .012, "E_GPa_assumed": 1.0},
    {"material": "RA copper", "mm": .012, "E_GPa_assumed": 110.0},
    {"material": "bond", "mm": .012, "E_GPa_assumed": 1.0},
    {"material": "PI", "mm": .025, "E_GPa_assumed": 2.5},
]
THICKNESS = sum(layer["mm"] for layer in LAYERS)
PIVOTS = {"R": [2.2, 64.95, -2.0], "L": [2.2, -64.95, -2.0]}
CANT = 6.5
QUAD_NODES, QUAD_WEIGHTS = leggauss(64)
QUAD_U = (QUAD_NODES + 1) / 2
QUAD_W = QUAD_WEIGHTS / 2
ANGLES = np.linspace(0, 90, 361)


def span(angle):
    return np.deg2rad(360 - FIXED_DEG + OPEN_END_DEG - angle)


def neutral_arc(angle, amplitude, end=1.0):
    q = QUAD_U * end
    radius = RADIUS + amplitude * np.sin(np.pi * q) ** 2
    radial_rate = amplitude * np.pi * np.sin(2 * np.pi * q)
    return float(end * np.dot(QUAD_W, np.hypot(radial_rate, radius * span(angle))))


def solve(angle):
    return brentq(lambda value: neutral_arc(angle, value) - LENGTH, 0, 6, xtol=1e-13)


def frame(side):
    a = np.deg2rad(CANT)
    sign = 1 if side == "R" else -1
    return np.array([[1, 0, 0], [0, sign*np.cos(a), -np.sin(a)],
                     [0, sign*np.sin(a), np.cos(a)]])


def planar(angle, amplitude, u):
    phi = np.deg2rad(FIXED_DEG) + span(angle) * u
    e = np.column_stack([np.cos(phi), np.sin(phi)])
    q = np.column_stack([-np.sin(phi), np.cos(phi)])
    r = RADIUS + amplitude * np.sin(np.pi * u) ** 2
    rd = amplitude * np.pi * np.sin(2 * np.pi * u)
    rdd = 2 * amplitude * np.pi**2 * np.cos(2 * np.pi * u)
    d = span(angle)
    derivative = rd[:, None]*e + (d*r)[:, None]*q
    speed = np.linalg.norm(derivative, axis=1)
    normal = np.column_stack([derivative[:, 1], -derivative[:, 0]]) / speed[:, None]
    curvature = d * (2*rd**2 + d*d*r*r - r*rdd) / speed**3
    return r[:, None]*e, normal, curvature


def native_vertices(side, angle, amplitude):
    center, normal, _ = planar(angle, amplitude, np.linspace(0, 1, SEGMENTS+1))
    points = np.empty((SEGMENTS+1, 4, 3))
    for j, (n, w) in enumerate(((1, -1), (1, 1), (-1, 1), (-1, -1))):
        points[:, j, :2] = center + n * THICKNESS/2 * normal
        points[:, j, 2] = AXIAL + w * WIDTH/2
    return points.reshape(-1, 3) @ frame(side).T + PIVOTS[side]


def sample_motion(values):
    rows = []
    for angle in np.linspace(0, 90, 721):
        amplitude = float(np.interp(angle, ANGLES, values))
        c, _, k = planar(angle, amplitude, np.linspace(0, 1, 4001))
        length = neutral_arc(angle, amplitude)
        ends = planar(angle, amplitude, np.array([0., 1.]))[2]
        envelope = np.max(np.linalg.norm(c, axis=1)) + THICKNESS/2
        rows.append([float(angle), length, float(1/np.max(np.abs(k))),
                     float(ends[0]), float(ends[1]), float(envelope)])
    peak_k = 1/min(row[2] for row in rows)
    return {
        "columns": ["fold_deg", "arc_mm", "min_radius_mm", "fixed_end_curvature_per_mm",
                    "moving_end_curvature_per_mm", "max_solid_radius_mm"],
        "rows": rows,
        "length_mm": LENGTH,
        "max_length_error_mm": max(abs(row[1]-LENGTH) for row in rows),
        "neutral_edge_material_length_delta_mm": 0.,
        "gaussian_curvature_per_mm2": 0.,
        "min_radius_mm": 1/peak_k,
        "max_solid_radius_mm": max(row[-1] for row in rows),
        "peak_copper_bending_strain_percent": 100*.006*peak_k,
        "peak_copper_strain_percent_at_0_003mm_neutral_axis_uncertainty": 100*.009*peak_k,
        "model": "X(s,w,n)=p(s)+w*a+n*b(s); g_ss=(1+n*kappa)^2, g_ww=1, g_sw=0. "
                 "Neutral surface length preserved when parameterized by integrated s. "
                 "Candidate laminate uses a symmetric section, E-weighted neutral plane n=0. "
                 "Bending strain n*kappa is not transverse edge mismatch and is not an allowable.",
    }


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
                    encoding="utf-8", newline="\n")


def emit(project):
    values = [solve(a) for a in ANGLES]
    (project / "ssot").mkdir(exist_ok=True)
    params = {
        "status": "NOT FOR FAB", "units": "mm, degrees",
        "pivot_mm": PIVOTS, "world_axis_right_and_left": frame("R")[:, 2].tolist(),
        "cant_deg": CANT, "fixed_phi_deg": FIXED_DEG, "moving_phi_at_open_deg": OPEN_END_DEG,
        "clamp_datum_axial_mm": AXIAL, "end_radius_mm": RADIUS, "width_mm": WIDTH,
        "thickness_mm": THICKNESS, "neutral_arclength_mm": LENGTH, "layers": LAYERS,
        "amplitude_sample_step_deg": STEP_DEG, "amplitude_mm": values,
        "SCAD_steps": SEGMENTS,
        "s_mapping": "s(u)=integral_0^u hypot(dr/dt,r*span)dt, u solved uniquely from s",
        "anchor_tangent": "circumferential at both endpoints; moving tangent follows leaf",
    }
    write_json(project/"ssot"/"FPC_MATERIAL_COORDINATES.json", params)
    write_json(project/"ssot"/"FPC_MATERIAL_MOTION.json", sample_motion(values))
    p = project/"cad_scad"/"fpc_material_generated.scad"
    constants = {"fpc_steps": SEGMENTS, "fpc_width": WIDTH, "fpc_thickness": THICKNESS,
                 "fpc_k": AXIAL, "fpc_r": RADIUS, "fpc_fixed_phi": FIXED_DEG,
                 "fpc_open_end_phi": OPEN_END_DEG, "fpc_cant": CANT, "fpc_step": STEP_DEG}
    functions = [f"function {name}() = {value:.12g};" for name, value in constants.items()]
    amplitude_lines = [", ".join(f"{a:.12g}" for a in values[i:i+8])
                       for i in range(0, len(values), 8)]
    p.write_text("// Generated by tools/fpc_material.py | NOT FOR FAB\n"
                 + "\n".join(functions)
                 + "\nfunction fpc_amplitudes() = [\n    "
                 + ",\n    ".join(amplitude_lines) + "\n];\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--project", type=Path, default=PROJECT)
    emit(parser.parse_args().project)
