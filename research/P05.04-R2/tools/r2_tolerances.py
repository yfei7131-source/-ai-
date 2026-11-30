"""Audit R2 manufactured tolerance cases against accepted native CAD readback.

The WC tables use bounded features. RSS assumes independent, centered feature
deviations solely to display sensitivity and never governs release acceptance.
"""
import argparse
import csv
import itertools
import math
from pathlib import Path

import numpy as np

from compile_wp5 import ROOT, read, sha, write
from mesh_check import load_stl
from wp5_mesh import IDENTITY, MeshLibrary, intersection, rigid_pose, triangle_query

EVIDENCE = ROOT / "ssot" / "R2_TOLERANCE_EVIDENCE_INPUTS.json"
CAD = ROOT / "ssot" / "R2_INTERFACE_INPUTS.json"
MM_EPS = 6e-5
BLOCKED = "BLOCKED_SUPPLIER_OR_PHYSICAL_QUALIFICATION"


def rss(terms):
    return math.sqrt(sum(value * value for value in terms))


def limits(center, terms):
    spread = sum(terms)
    combined = rss(terms)
    return {"nominal": center, "wc": [center - spread, center + spread],
            "rss": [center - combined, center + combined], "independent_half_ranges": terms}


def seal_geometry(section, d, width, g, dc, cnc, swell, req, root_debit=0.):
    # d and width independently vary. The seated gap is unilateral.
    midpoint = [section, d, width, g / 2, swell / 2]
    half = [dc, cnc, cnc, g / 2, swell / 2]

    def metrics(s, h, w, lift, expansion):
        # Volume swell represented by its section factor at fixed seal centerline.
        diameter = s * math.sqrt(1 + expansion)
        depth = h + lift
        return np.array([100 * (1 - depth / diameter),
                         100 * math.pi * diameter**2 / (4 * (w * depth - root_debit)),
                         diameter - depth])

    mid = metrics(*midpoint)
    corners = np.array([metrics(*values) for values in itertools.product(
        *((a - b, a + b) for a, b in zip(midpoint, half))
    )])
    spread = []
    for i, uncertainty in enumerate(half):
        delta = max(1e-7, abs(midpoint[i]) * 1e-6)
        hi, lo = midpoint.copy(), midpoint.copy()
        hi[i] += delta
        lo[i] -= delta
        spread.append(uncertainty * (metrics(*hi) - metrics(*lo)) / (2 * delta))
    combined = np.linalg.norm(spread, axis=0)
    wc_min, wc_max = corners.min(axis=0), corners.max(axis=0)
    margin = min(wc_min[0] - req["squeeze_screen_pct"][0],
                 req["squeeze_screen_pct"][1] - wc_max[0],
                 req["fill_max_pct"] - wc_max[1])
    result = dict(zip(("squeeze_pct", "fill_pct", "absolute_deflection_mm"), (
        {"nominal": float(y), "wc": [float(a), float(b)], "rss": [float(y - r), float(y + r)]}
        for y, a, b, r in zip(mid, wc_min, wc_max, combined)
    )))
    dry_hard_seat = metrics(section, d, width, 0, 0)
    for key, value in zip(result, dry_hard_seat):
        result[key]["dry_hard_seat_design_nominal"] = float(value)
    return result | {"project_geometry_screen_met": bool(margin >= 0), "cnc_half_range_mm": cnc,
                     "ring_half_range_mm": dc, "maximum_seated_gap_mm": g,
                     "max_area_swell_sensitivity_fraction": swell}


def matched_gland_windows(spec, process, evidence):
    """Size selection with explicit ring gage error, axial form envelope and root volume debit."""
    cs, tol = spec["free_cs_mm"], spec["candidate_cs_half_range_mm"]
    mean_depth = spec["gland_depth_mm"]
    process_range = process["generic_cnc_mm"]
    width_min = spec["gland_width_mm"] - process_range
    gage = evidence["matched_ring_gauge_uncertainty_mm"]
    form = evidence["matched_assembled_local_depth_half_band_mm"]
    fillet = evidence["maximum_root_fillet_mm"]
    root_area_debit = 2 * (1 - math.pi / 4) * fillet**2
    swell = 1 + spec["swell_area_screen_fraction"]
    squeeze_low, squeeze_high = [x / 100 for x in spec["squeeze_screen_pct"]]
    fill_limit = spec["fill_max_pct"] / 100

    def selected_ring(depth):
        local_low = depth - form
        worst_depth = depth + form + spec["maximum_seated_gap_mm"]
        effective_area = width_min * local_low - root_area_debit
        lower = max(cs - tol, worst_depth / (1 - squeeze_low)) + gage
        upper = min(cs + tol, local_low / ((1 - squeeze_high) * math.sqrt(swell)),
                    math.sqrt(fill_limit * 4 * effective_area / (math.pi * swell))) - gage
        return {"groove_datum_depth_mm": depth, "accepted_measured_ring_cs_mm": [lower, upper],
                "window_width_mm": upper - lower}

    # The upper bound is concave and the lower bound convex in measured depth.
    # Therefore the minimum window width is reached at an interval endpoint.
    cases = [selected_ring(mean_depth + offset) for offset in (-process_range, 0., process_range)]
    return {"sample_depth_windows": cases, "min_envelope_width_mm": min(c["window_width_mm"] for c in cases),
            "width_min_mm": width_min, "root_fillet_area_debit_mm2": root_area_debit,
            "local_depth_bound_mm_each": form, "ring_section_measurement_uncertainty_mm": gage,
            "scope": "Guarded size selection only. Local form and wet volume must be verified all around the mated gland. Bulk availability, process yield and compound performance are open.",
            "status": BLOCKED}


def seal_chains(cad, ev, r1):
    spec, process = cad["seal"], ev["manufacturing"]
    r1_screen = r1["port_gland_max_worst_standard"]
    result = {}
    for name, cnc in (("generic_cnc", process["generic_cnc_mm"]),
                      ("requested_precision_cnc", process["requested_precision_cnc_mm"])):
        for suffix, swell in (("dry", 0), ("swell_sensitivity", spec["swell_area_screen_fraction"])):
            case = seal_geometry(spec["free_cs_mm"], spec["gland_depth_mm"], spec["gland_width_mm"],
                                 spec["maximum_seated_gap_mm"], spec["candidate_cs_half_range_mm"],
                                 cnc, swell, spec)
            fillet = ev["seal"]["maximum_root_fillet_mm"]
            screened_root_area = 2 * (1 - math.pi / 4) * fillet**2
            case["fill_pct_with_root_radius_debit"] = seal_geometry(
                spec["free_cs_mm"], spec["gland_depth_mm"], spec["gland_width_mm"],
                spec["maximum_seated_gap_mm"], spec["candidate_cs_half_range_mm"],
                cnc, swell, spec, screened_root_area)["fill_pct"]
            case["parker_generic_absolute_deflection_screen_met"] = (
                case["absolute_deflection_mm"]["wc"][0] >=
                ev["seal"]["parker_generic_absolute_deflection_guideline_mm"])
            result[f"{name}_{suffix}"] = case
    w, h = spec["centerline_yz_mm"]
    W, H = spec["collar_yz_mm"]
    socket_y, socket_z = cad["contact"]["header_socket_yz_mm"]
    groove = spec["gland_width_mm"]
    cnc = process["requested_precision_cnc_mm"]
    inner_yz = [(w - groove - socket_y) / 2, (h - groove - socket_z) / 2]
    outer_yz = [(W - w - groove) / 2, (H - h - groove) / 2]
    ring_min = spec["free_cs_mm"] - spec["candidate_cs_half_range_mm"]
    ring_max = spec["free_cs_mm"] + spec["candidate_cs_half_range_mm"]
    lower_squeeze, upper_squeeze = (v / 100 for v in spec["squeeze_screen_pct"])
    gap = spec["maximum_seated_gap_mm"]
    depth_at_low_squeeze = ring_min * (1 - lower_squeeze) - gap
    depth_at_high_squeeze = ring_max * math.sqrt(1 + spec["swell_area_screen_fraction"]) * (1 - upper_squeeze)
    allowable_cnc = (depth_at_low_squeeze - depth_at_high_squeeze) / 2
    return {
        "r1_generic_screen": r1_screen, "r2_cases": result,
        "straight_axis_web_mm": {
            "inner_Y": limits(inner_yz[0], [cnc / 2] * 3),
            "inner_Z": limits(inner_yz[1], [cnc / 2] * 3),
            "outer_Y": limits(outer_yz[0], [cnc / 2] * 3),
            "outer_Z": limits(outer_yz[1], [cnc / 2] * 3),
            "offset_and_corner_runout": "Supplier drawing/datums and micro-tooling capability remain open."
        },
        "minimum_metal_wall_public_guideline_mm": process["cnc_screen_minimum_metal_wall_mm"],
        "maximum_symmetric_groove_depth_half_range_for_project_squeeze_swell_screen_mm": allowable_cnc,
        "feasible_nominal_depth_interval_at_requested_precision_mm": [
            depth_at_high_squeeze + cnc, depth_at_low_squeeze - cnc
        ],
        "swell_evidence": spec["qualified_swell_area_allowance"],
        "matched_ring_selection": matched_gland_windows(spec, process, ev["seal"]),
        "scope": "Port 8P face seal. The lid, rear seams and complete environmental qualification are separately inherited gates.",
        "status": BLOCKED
    }


def contact_chains(cad, ev, r1):
    cfg, vendor = cad["contact"], ev["contact"]
    work, det_step = cfg["working_stroke_mm"], cfg["det_offset_mm"]
    det, free_x = work - det_step, cfg["base_x_mm"] + cfg["free_height_mm"]
    pin = vendor["standard_pin_length_mm"]
    header = vendor["standard_assembly_tolerance_mm"]
    install = list(vendor["mounting_stack_assumption_mm"].values())
    pad = vendor["untrimmed_pad_axial_half_range_mm"]
    fit_x = cfg["target_min_max_x_mm"]
    stop_min = cfg["catalog_stroke_mm"] - vendor["datasheet_stroke_half_range_mm"]
    spec_windows = {"normal": cfg["gauge_normal_stroke_accept_mm"], "det": cfg["gauge_det_stroke_accept_mm"]}
    raw_cases = {}
    for name, stack in (("correlated_nested_screen", [header, *install]), ("additive_unknown_correlation", [header, pin, *install])):
        free = limits(free_x, stack)
        cases = {}
        for kind, values in spec_windows.items():
            phase = work if kind == "normal" else det
            required_exact_center = [v - phase for v in free["wc"]]
            gage_reachable_free = [fit_x[0] + values[0], fit_x[1] + values[1]]
            reject_extremes = [max(gage_reachable_free[0] - free["wc"][0], 0),
                               max(free["wc"][1] - gage_reachable_free[1], 0)]
            cases[kind] = {
                "untrimmed_stroke_mm": limits(phase, stack + [pad]),
                "uncorrected_clearance_to_full_stroke_from_wc_max_mm": stop_min - limits(phase, stack + [pad])["wc"][1],
                "required_button_face_at_exact_center_mm": required_exact_center,
                "free_tip_x_reachable_with_gauge_band_mm": gage_reachable_free,
                "raw_tail_beyond_gaugeable_free_tip_x_mm": reject_extremes,
                "whole_raw_envelope_gaugeable": max(reject_extremes) == 0
            }
        raw_cases[name] = {"raw_free_tip_x_mm": free, "pin_classes": cases}
    # The inherited .05 pad-differential term is reported for comparison; independent pads have a separate .10 WC pair.
    baseline_sequence = limits(det_step, [pin, pin, pad])
    independent_sequence = limits(det_step, [pin, pin, pad, pad])
    additional_diff = vendor["unqualified_free_stack_and_gauge_sensitivity"]["stock_other_differential_error_mm"]
    full_sequence = limits(det_step, [pin, pin, pad, pad, additional_diff])
    stroke_lead_after_gauge = spec_windows["normal"][0] - spec_windows["det"][1]
    raw_d = cfg["nominal_target_d_mm"]
    formed_d_tol = vendor["pad_diameter_generic_half_range_mm"]
    body = vendor["generic_body_translation_assumption_mm_each"]
    local_lat = vendor["lateral_without_body_translation_assumption_mm_each"]
    angle_shift = cfg["free_height_mm"] * math.tan(math.radians(vendor["standard_pin_angle_deg"]))
    full_radius = (vendor["nominal_plunger_diameter_mm"] + vendor["standard_pin_diameter_mm"]) / 2
    clean_capture = (raw_d - formed_d_tol) / 2 - full_radius
    broad_lat = clean_capture - math.hypot(local_lat + body, local_lat + body) - angle_shift
    lat_rss_component = rss([local_lat, body])
    lat_rss_informational = raw_d / 2 - vendor["nominal_plunger_diameter_mm"] / 2 - rss(
        [math.hypot(lat_rss_component, lat_rss_component), angle_shift, formed_d_tol / 2,
         vendor["standard_pin_diameter_mm"] / 2])
    r1_crown = r1["max_contact_crown_r_mm"]
    r1_model_comparison = raw_d / 2 - r1_crown - math.hypot(local_lat + body, local_lat + body) - angle_shift
    gauge_lat_budget = clean_capture - cfg["gauge_max_radial_mm"] - cfg["gauge_transverse_use_allowance_mm"]
    cnc = ev["manufacturing"]["generic_cnc_mm"]
    pilot = [(hole - body) / 2 for hole, body in zip(cfg["header_socket_yz_mm"], cfg["pilot_body_yz_mm"])]
    guard = cfg["relative_make_break_gate_mm"]
    tighten = {
        "accepted_stroke_windows_mm": spec_windows,
        "direct_stroke_measurement_required": True,
        "minimum_lead_before_uncertainty_and_in_service_excursion_mm": stroke_lead_after_gauge,
        "maximum_combined_differential_error_to_keep_lead_gate_mm": stroke_lead_after_gauge - guard,
        "maximum_combined_absolute_error_to_keep_positive_det_compression_mm": spec_windows["det"][0],
        "maximum_combined_positive_error_to_avoid_fullstroke_mm": stop_min - spec_windows["normal"][1],
        "max_total_radial_measurement_uncertainty_after_use_allowance_mm": gauge_lat_budget,
        "conditional_capture_with_exact_gauge_and_bounded_use": bool(gauge_lat_budget >= 0),
        "policy": "Measure and record all eight stroke and lateral positions relative to the locked datums for each serialized head/target pairing. Reject or replace any pair requiring an out-of-range button or failing a guarded contact, force, wipe or sequencing check. Omitted capability, yield and metrology are BLOCKED."
    }
    return {
        "r1_wc_det_min_mm": r1["det_sequence_wc_min_mm"],
        "r1_wc_lateral_min_mm": r1["lateral_alignment_screen"]["radial_margin_with_generic_translation_mm"],
        "under_inherited_differential_pad_model_mm": baseline_sequence,
        "independent_untrimmed_pad_sequence_mm": independent_sequence,
        "independent_sequence_with_additional_axial_sensitivity_mm": full_sequence,
        "complete_lateral_budget": transverse_chain(cad, ev),
        "available_uncorrelated_stroke_cases": raw_cases,
        "catalog_minimum_full_stroke_mm": stop_min,
        "gauge_path": tighten,
        "lateral": {
            "guarded_capture_radius_mm": clean_capture,
            "full_plunger_maximum_radius_mm": full_radius,
            "catalog_max_tilt_tip_shift_mm": angle_shift,
            "catalog_and_generic_feature_wc_radial_margin_mm": broad_lat,
            "rss_informational_radial_margin_mm": lat_rss_informational,
            "r1_crown_and_generic_translation_model_comparison_mm": r1_model_comparison,
            "minimum_interpad_gap_at_fixed_catalog_pitch_mm": cfg["pitch_mm"] - raw_d - formed_d_tol,
            "conductive_neighbor_separation_note": "Size-only result holds at fixed pitch. Button concentricity, insulation and actual electrical clearance are separate evidence gates.",
            "pilot_centered_one_side_fit_mm": {"Y": limits(pilot[0], [cnc / 2, cnc / 2]),
                                               "Z": limits(pilot[1], [cnc / 2, cnc / 2])},
            "pilot_fit_note": "Two size terms only. Center-location, yaw, thermal motion and wear need mating datum qualification."
        },
        "status": BLOCKED
    }


def transverse_chain(cad, ev):
    cfg, vendor = cad["contact"], ev["contact"]
    budget = vendor["unqualified_free_stack_and_gauge_sensitivity"]
    socket, pilot = (np.asarray(cfg[key]) for key in ("header_socket_yz_mm", "pilot_body_yz_mm"))
    size_tol = ev["manufacturing"]["requested_precision_cnc_mm"]
    pilot_half_fit = (socket - pilot) / 2
    seated_float = pilot_half_fit + size_tol
    pin_tilt = cfg["free_height_mm"] * math.tan(math.radians(vendor["standard_pin_angle_deg"]))
    pin_r = (vendor["nominal_plunger_diameter_mm"] + vendor["standard_pin_diameter_mm"]) / 2
    formed_tol = vendor["pad_diameter_generic_half_range_mm"]
    target_r = (cfg["nominal_target_d_mm"] - formed_tol) / 2
    gauge_delta = (cfg["gauge_max_radial_mm"] + budget["gauge_radial_uncertainty_mm"]
                   + budget["in_service_temperature_load_wear_radial_mm"])
    adj = budget["gauge_min_neighbor_pitch_mm"]
    d_tol = budget["gauge_diameter_half_range_mm"]
    gauge_r_min = (cfg["nominal_target_d_mm"] - d_tol) / 2
    gauge_r_max = (cfg["nominal_target_d_mm"] + d_tol) / 2
    req = cfg["relative_make_break_gate_mm"]
    rows = []
    pitch = cfg["pitch_mm"]
    for i, (y, z) in enumerate(itertools.product((-.5, .5), (-1.5, -.5, .5, 1.5)), start=1):
        per_axis = {key: value for key, value in budget.items() if key.endswith("_mm_each")}
        per_axis.update(pilot_fit_float_mm=seated_float.tolist(),
                        pitch_interval_error_mm=(np.abs([y, z]) * budget["array_pitch_error_per_pitch_mm"]).tolist())
        radius = math.hypot(y * pitch, z * pitch)
        mate_rotation = 2 * math.sin(math.radians(budget["seated_face_pitch_and_roll_deg"]) / 2)
        axial_lever = cfg["target_min_max_x_mm"][1] - cad["seal"]["axial_seat_x_mm"]
        radial = {"pin_tilt": pin_tilt, "plate_clocking": mate_rotation * radius,
                  "mating_axis_tilt": mate_rotation * axial_lever,
                  "plunger_radial_play": budget["pin_radial_play_mm"],
                  "temperature_load_and_wear": budget["in_service_temperature_load_wear_radial_mm"]}
        each_axis = np.sum(list(per_axis.values()), axis=0)
        combined = math.hypot(*each_axis) + sum(radial.values())
        rows.append({"pin": i, "signed_grid_offset_yz_mm": [y * pitch, z * pitch],
                     "per_axis_bounded_terms_mm": per_axis, "radial_bounded_terms_mm": radial,
                     "stock_max_axis_offsets_mm": each_axis.tolist(), "stock_radial_wc_mm": combined,
                     "stock_target_capture_margin_mm": target_r - pin_r - combined})
    return {
        "basis": "Worst-case bounded inputs. Diameter and angle come from catalog limits, unspecified location/play terms are sensitivity inputs and provide no vendor guarantee. ±Y mirrored without changing the pin index.",
        "grid_rows": rows, "minimum_stock_capture_margin_mm": min(r["stock_target_capture_margin_mm"] for r in rows),
        "pilot_dimensional_min_one_side_mm": (pilot_half_fit - size_tol).tolist(),
        "pilot_seated_max_float_mm": seated_float.tolist(),
        "guarded_full_sweep_measurement_requirement": {
            "required_max_measured_radial_offset_mm": cfg["gauge_max_radial_mm"],
            "measurement_error_mm": budget["gauge_radial_uncertainty_mm"],
            "total_guarded_center_offset_mm": gauge_delta,
            "captured_crown_min_margin_mm": gauge_r_min - pin_r - gauge_delta,
            "nearest_wrong_pad_exclusion_min_margin_mm": adj - gauge_r_max - pin_r - gauge_delta,
            "adjacent_target_metal_edge_min_mm": adj - 2 * gauge_r_max,
            "target_diameter_half_range_mm": d_tol, "minimum_adjacent_pitch_mm": adj,
            "direct_measured_make_and_break_min_mm": budget["gauge_direct_make_break_mm"],
            "direct_make_and_break_guarded_mm": budget["gauge_direct_make_break_mm"] - budget["gauge_make_break_uncertainty_and_use_mm"],
            "required_in_service_make_and_break_mm": req,
            "status": BLOCKED},
    }


def source_mesh(folder, audit, name):
    row = audit[name]
    if not row["accepted"]:
        return None, {"status": "BLOCKED_NATIVE_STL", "source": row["stl"]}
    path = folder / row["stl"]
    mesh, _, digest = load_stl(path)
    if digest != row["mesh_sha256"]:
        raise ValueError(f"{name}: native STL hash mismatch")
    return mesh, {"source": row["stl"], "sha256": digest}


def line_hits(mesh, axis, origin):
    """Intersect one signed axis line with triangle faces without extra dependencies."""
    triangle = mesh.triangles
    axes = [k for k in range(3) if k != axis]
    xy = triangle[:, :, axes]
    a, b = (xy[:, i] - xy[:, 0] for i in (1, 2))
    point = np.array(origin)[axes] - xy[:, 0]
    det = a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]
    keep = np.abs(det) > 1e-12
    a, b, point, det, triangle = (arr[keep] for arr in (a, b, point, det, triangle))
    u = (point[:, 0] * b[:, 1] - point[:, 1] * b[:, 0]) / det
    v = (a[:, 0] * point[:, 1] - a[:, 1] * point[:, 0]) / det
    use = (u >= -1e-8) & (v >= -1e-8) & (u + v <= 1.00000001)
    return sorted(set(np.round(
        triangle[use, 0, axis] * (1 - u[use] - v[use]) +
        triangle[use, 1, axis] * u[use] + triangle[use, 2, axis] * v[use], 6)))


def near(values, expect):
    if not values:
        raise ValueError(f"Missing expected native STL section at {expect:.5f}")
    return min(values, key=lambda value: abs(value - expect))


def readback_seal(folder, audit, cad):
    cfg = cad["seal"]
    measured = {}
    face, depth, width = cfg["axial_seat_x_mm"], cfg["gland_depth_mm"], cfg["gland_width_mm"]
    floor = face - depth
    for side, sign in (("R", 1), ("L", -1)):
        carrier, trace = source_mesh(folder, audit, f"PORT_CARRIER_{side}")
        ring, seal_trace = source_mesh(folder, audit, f"ORING_8P_RING_{side}")
        data = {"carrier": trace, "ring": seal_trace}
        measured[side] = data
        if carrier is None or ring is None:
            continue
        center = 68.2 + cfg["centerline_yz_mm"][0] / 2
        axes = {"width_Y": (1, sign * center, [face - depth / 2, 0, 0.013]),
                "width_Z": (2, cfg["centerline_yz_mm"][1] / 2, [face - depth / 2, sign * 68.213, 0])}
        for kind, (i, mid, setup) in axes.items():
            ys = line_hits(carrier, i, setup)
            lo, hi = near(ys, mid - width / 2), near(ys, mid + width / 2)
            data[kind + "_mm"] = hi - lo
            data[kind + "_crossings_mm"] = ys
        xs = line_hits(carrier, 0, [0, sign * center, 0.013])
        land_y = ((center + width / 2) + (68.2 + cfg["collar_yz_mm"][0] / 2)) / 2
        land_hits = line_hits(carrier, 0, [0, sign * land_y, 0.013])
        land_face = near(land_hits, face)
        data.update({"depth_mm": land_face - near(xs, floor), "depth_crossings_mm": xs,
                     "hard_seat_x_mm": land_face, "hard_seat_crossings_mm": land_hits,
                     "seated_gasket_thickness_mm": float(np.ptp(ring.vertices[:, 0]))})
        tol_error = max(abs(data[key] - target) for key, target in (
            ("width_Y_mm", width), ("width_Z_mm", width), ("depth_mm", depth),
            ("hard_seat_x_mm", face),
            ("seated_gasket_thickness_mm", depth)))
        data["max_native_nominal_delta_mm"] = float(tol_error)
        data["status"] = "NATIVE_NOMINAL_CONSISTENT" if tol_error <= MM_EPS else "BLOCKED_NATIVE_MODEL_MISMATCH"
    return measured


def readback_contact(folder, audit, cad):
    results = {}
    cfg = cad["contact"]
    pitch = cfg["pitch_mm"]
    normal_plane = cfg["base_x_mm"] + cfg["free_height_mm"] - cfg["working_stroke_mm"]
    probes = read(folder / "DRAW_PROBE_AUDIT.json") if (folder / "DRAW_PROBE_AUDIT.json").is_file() else {}
    for side, sign in (("R", 1), ("L", -1)):
        pins, pins_trace = source_mesh(folder, audit, f"CONN_8P_PINS_{side}")
        pads, pads_trace = source_mesh(folder, audit, f"PORT_TARGET_PADS_{side}")
        results[side] = {"pins": pins_trace, "pads": pads_trace}
        if pins is None or pads is None:
            continue
        free_mesh = None
        available = [p for p in probes.values() if p["part"] == f"CONN_8P_PINS_{side}" and p["accepted"]]
        if available:
            free_probe = max(available, key=lambda p: p["gap_mm"])
            path = folder / free_probe["stl"]
            if free_probe["gap_mm"] >= cfg["catalog_stroke_mm"]:
                native_free, _, digest = load_stl(path)
                if digest != free_probe["mesh"]["sha256"]:
                    raise ValueError(f"{side}: free-draw pin STL hash mismatch")
                free_mesh = native_free
                results[side]["fully_unseated_probe"] = {"path": free_probe["stl"], "sha256": digest}
        case = []
        for row, col in itertools.product(range(2), range(4)):
            pin_id = row * 4 + col + 1
            yz = [sign * (68.2 + (row - .5) * pitch), (col - 1.5) * pitch]
            tip = pins.vertices[np.linalg.norm(pins.vertices[:, 1:] - yz, axis=1) < pitch / 2]
            pad = pads.vertices[np.linalg.norm(pads.vertices[:, 1:] - yz, axis=1) < pitch / 2]
            tip_x, pad_x = float(tip[:, 0].max()), float(pad[:, 0].min())
            nominal_plane = normal_plane + (cfg["det_offset_mm"] if pin_id == 7 else 0)
            pad_radius = np.linalg.norm(pad[abs(pad[:, 0] - pad_x) < MM_EPS, 1:] - yz, axis=1)
            case.append({"pin": pin_id, "tip_x_mm": tip_x, "button_x_mm": pad_x,
                         "button_d_mm": float(2 * pad_radius.max()),
                         "model_work_mm": cfg["base_x_mm"] + cfg["free_height_mm"] - tip_x,
                         "max_x_error_mm": max(abs(tip_x - nominal_plane), abs(pad_x - nominal_plane))})
            if free_mesh is not None:
                free_tip_x = float(free_mesh.vertices[np.linalg.norm(free_mesh.vertices[:, 1:] - yz, axis=1) < pitch / 2, 0].max())
                case[-1]["native_unseated_tip_x_mm"] = free_tip_x
                case[-1]["native_unseated_to_seated_travel_mm"] = free_tip_x - tip_x
                case[-1]["max_x_error_mm"] = max(case[-1]["max_x_error_mm"],
                                                   abs(free_tip_x - cfg["base_x_mm"] - cfg["free_height_mm"]))
        error = max(r["max_x_error_mm"] for r in case)
        error = max(error, max(abs(r["button_d_mm"] - cfg["nominal_target_d_mm"]) for r in case))
        results[side].update({"parts": case, "max_native_nominal_delta_mm": float(error),
                              "status": "NATIVE_NOMINAL_CONSISTENT" if error <= MM_EPS else "BLOCKED_NATIVE_MODEL_MISMATCH"})
    return results


def force_screen(cad, ev, contact):
    vendor = ev["contact"]
    load = ev["preload_screen"]
    mid = cad["contact"]["catalog_midstroke_mm"]
    f0 = vendor["standard_64_initial_gf_nominal"]
    fm = vendor["standard_64_midstroke_gf_nominal"]
    dt = vendor["standard_64_midstroke_gf_half_range"]
    windows = contact["gauge_path"]["accepted_stroke_windows_mm"]

    def force(s, mid_force):
        return (f0 + (mid_force - f0) * s / mid) * .00980665

    values = {k: [force(w[0], fm - dt), force(w[1], fm + dt)] for k, w in windows.items()}
    pin_array = [7 * values["normal"][i] + values["det"][i] for i in range(2)]
    d, k = load["reference_major_diameter_mm_assumption"], load["friction_factor_K_assumption"]
    result = []
    for torque in load["torque_samples_N_mm"]:
        force_interval = [torque / (k[1] * d), torque / (k[0] * d)]
        result.append({"hypothetical_torque_N_mm": torque, "F_equation_nominal_screen_N": force_interval,
                       "reserve_at_minimum_force_over_8_pin_screen_N": force_interval[0] - pin_array[1]})
    return {"discrete_pin_spring_64_reference_N": values, "array_N_per_active_port": pin_array,
            "preload_sensitivity": result,
            "scope": "Interpolate discrete-pin initial/mid-stroke data for load planning only. An installed connector may differ. No O-ring force, friction coefficient, strip/pullout strength, permissible connector load, preload retention or insertion-force test is assumed qualified.",
            "status": BLOCKED}


def readback_latch(folder, audit, cad, ev):
    data = {}
    spec = cad["latch"]
    cnc = ev["manufacturing"]["generic_cnc_mm"]
    terms = [cnc] * 4
    setting, retract = spec["screw_setting_range_forward_mm"], spec["screw_retract_mm"]
    for side, sign in (("R", 1), ("L", -1)):
        screw, srec = source_mesh(folder, audit, f"HALO_PRELOAD_SCREW_{side}")
        keeper, krec = source_mesh(folder, audit, f"HALO_LOCK_{side}")
        data[side] = {"screw": srec, "keeper": krec}
        if screw is None or keeper is None:
            continue
        y, z = spec["screw_axis_yz_mm"]
        axis = [sign * y, z]
        s = screw.vertices
        k = keeper.vertices[keeper.vertices[:, 0] >= 87.72]
        sr = np.linalg.norm(s[:, 1:] - axis, axis=1)
        kr = np.linalg.norm(k[:, 1:] - axis, axis=1)
        foot_r = spec["screw_foot_d_mm"] / 2
        foot = s[(s[:, 0] < spec["screw_strike_x_mm"] + .43) & (abs(sr - foot_r) < .01)]
        cap = s[(s[:, 0] > spec["screw_strike_x_mm"] + 1) & (sr > foot_r + .035)]
        front, back = float(s[:, 0].min()), float(k[:, 0].max())
        # Consecutive ring radii in the keeper establish bore-size transition. Branch fillets
        # fall away from this longitudinal axis and are outside the two fitted ring candidates.
        concentric = [float(radius) for radius in np.unique(np.round(kr, 3)) if .50 <= radius <= .77]
        if len(foot) < 3 or len(cap) < 3 or len(concentric) < 2:
            raise ValueError(f"{side}: could not read near-axis keeper bore and screw geometry")
        small_r, large_r = concentric[0], concentric[-1]
        large = k[abs(kr - large_r) < .002, 0]
        small = k[abs(kr - small_r) < .002, 0]
        transition = float(large.max())
        cap_start = float(cap[:, 0].min())
        face_back = float(foot[:, 0].max())
        available = cap_start - back
        tail_margin = transition - face_back - retract
        bore_length = min(back, float(small.max())) - max(transition, float(small.min()))
        shank = s[(sr > .38) & (sr < .50), 0]
        min_eng = min(max(0., min(back, shank.max() + offset) - max(transition, shank.min() + offset))
                      for offset in (-setting, retract))
        library = MeshLibrary(folder)
        a = library.get("HALO_PRELOAD_SCREW_" + side).position(IDENTITY, np.zeros(3))
        strike = library.get("PORT_BAND_FLANGE_" + side)
        volumes = []
        for dx in (0., .001, .01):
            x = strike.position(IDENTITY, np.array([dx, 0., 0.]))
            volumes.append({"band_advance_mm": dx, "solid_overlap_mm3": intersection(a, x)})
        data[side].update({
            "foot_front_x_mm": front, "foot_aft_x_mm": face_back, "underhead_x_mm": cap_start,
            "keeper_aft_x_mm": back, "native_bore_transition_x_mm": transition,
            "loose_thread_bore_radius_mm": small_r, "counterbore_radius_mm": large_r,
            "geometric_bore_zone_length_mm": bore_length,
            "stroke_end_minimum_nominal_shank_overlap_mm": min_eng,
            "thread_engagement_margin_to_target_mm": limits(min_eng - spec["min_thread_engagement_target_mm"], [cnc, cnc]),
            "axial_setting_room_mm": limits(available, [cnc, cnc]),
            "required_take_up_mm": limits(0., terms),
            "head_clearance_at_full_advance_mm": limits(available - setting, [cnc, cnc]),
            "counterbore_axial_room_at_full_retract_mm": limits(tail_margin, [cnc, cnc]),
            "counterbore_one_side_size_fit_mm": limits(large_r - foot_r, [cnc / 2, cnc / 2]),
            "wc_capture_room_meets_nominal_setting_command": available - setting - 2 * cnc >= 0,
            "r1_reference_foot_area_mm2": math.pi * .88**2 / 4,
            "r2_pad_bearing_area_from_stl_polygon_mm2": 16 * foot_r**2 * math.sin(math.pi / 16),
            "true_seated_strike_overlap_witness": volumes,
            "status": BLOCKED
        })
    return data


def stop_screen(folder, audit, cad, ev, r1):
    lib = MeshLibrary(folder)
    out = {}
    proc = ev["manufacturing"]["generic_cnc_mm"]
    spec = ev["stop_screen"]
    tangent = [proc, proc, spec["engineering_tangential_axis_location_screen_mm"]]
    for side in "RL":
        move, move_rec = source_mesh(folder, audit, "HNG_MOV_" + side)
        fixed, fixed_rec = source_mesh(folder, audit, "HNG_STOP_" + side)
        case = {"rotor": move_rec, "stator": fixed_rec}
        out[side] = case
        if move is None or fixed is None:
            continue
        old = next(x for x in r1["stops"] if x["side"] == side and x["angle_deg"] == 0.)
        a = lib.get("HNG_STOP_" + side).position(IDENTITY, np.zeros(3))
        rotor = lib.get("HNG_MOV_" + side)
        endpoints = {}
        for tag, end, sign in (("open", 0., -1), ("fold", 90., 1)):
            reserve = cad["stop"][tag + "_reserve_deg"]
            b = rotor.position(*rigid_pose(side, end))
            d, v, _, mode = triangle_query(a, b, float("inf"))
            # Near seating, derivative of overlapped volume under an angular increment
            # estimates the loaded-face first moment (r dA) by virtual work. It does
            # not represent local peak stress, rotor/keeper bending, or wear.
            sweep = []
            for delta in (reserve, reserve + .04, reserve + .08):
                angle = end + sign * delta
                hit = rotor.position(*rigid_pose(side, angle))
                sweep.append([delta, intersection(a, hit)])
            moment = (sweep[-1][1] - sweep[-2][1]) / math.radians(sweep[-1][0] - sweep[-2][0])
            endpoints[tag] = {"command_endpoint": {"angle_deg": end, "stl_gap_mm": d, "overlap_mm3": v,
                                                    "method": mode},
                              "conservative_translation_margin_mm": limits(d - spec["wear_tangent_allowance_screen_mm"], tangent),
                              "tangent_error_and_wear_note": "Two independent face profile offsets, axis-location sensitivity and deterministic wear screening debit. General CNC dimensions do not qualify the hinge datums.",
                              "swept_contact_probe_deg_mm3": sweep,
                              "nominal_overlap_derivative_mm3_per_radian": moment,
                              "mean_pressure_proxy_MPa": [{"trial_torque_N_mm": t, "value": t / moment if moment > 0 else None}
                                                           for t in spec["torque_samples_N_mm"]]}
        case.update({"mesh_stator_volume_mm3": fixed.volume, "r1_open_stl_gap_mm": old["mesh_gap_mm"],
                     "endpoints": endpoints, "material": cad["stop"]["material"],
                     "typical_h900_yield_context_MPa": spec["h900_0p2_yield_typical_MPa"],
                     "status": BLOCKED})
    return out


def fpc_screen(run, ev):
    fpc = read(run / "FPC_REGRESSION.json")
    nominal = min(row["min_triangle_gap_mm"] for row in fpc["anchor_and_cassette"])
    terms = [ev["manufacturing"]["pa12_mjf_general_half_range_mm"], *ev["fpc_screen"].values()]
    ccd = read(run / "A1_CERTIFICATES.json")
    threshold = read(run / "FOLD_CCD.json")["required_FPC_local_hinge_gap_for_WC_screen_mm"]
    local = {tuple(sorted((row["part"], "FPC_DYN_FLEX_" + row["side"]))) for row in fpc["anchor_and_cassette"]}
    rows = {}
    for audit in ccd["evaluated_dynamic_pairs"] + ccd["analytical_full_interval_pairs"]:
        pair = tuple(sorted(audit["parts"]))
        if pair in local:
            rows[pair] = audit.get("minimum_certified_lower_mm") if audit.get("status") == "CERTIFIED_NOMINAL_CLEAR" else audit.get("lower_mm")
    for parts, _, lower in ccd["swept_mesh_AABB_pair_records"]:
        pair = tuple(sorted(parts))
        if pair in local:
            rows[pair] = lower
    verified = local == rows.keys() and all(gap is not None and gap >= threshold for gap in rows.values())
    lower = min(rows.values()) if verified else None
    return {"gap_mm": limits(nominal, terms), "status": BLOCKED,
            "nominal_local_continuous_lower_bound_mm": lower,
            "continuous_wc_screened_lower_bound_mm": lower - sum(terms) if lower is not None else None,
            "independent_bounds_mm": terms,
            "continuous_pairwise_certs_mm": [{"pair": pair, "lower_bound_mm": value} for pair, value in sorted(rows.items())],
            "scope": "Local anchor/cassette straight approach and full commanded fold WC screen under the inherited 0.40 mm deduction. Physical laminate, datums, service deformation and fatigue remain open."}


def emit_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        w = csv.writer(stream)
        w.writerow(("feature", "condition", "units", "nominal", "wc_min", "wc_max", "rss_min", "rss_max", "status"))
        for name, basis, unit, item, status in rows:
            w.writerow((name, basis, unit, item["nominal"], *item["wc"], *item["rss"], status))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--base", required=True, type=Path)
    p.add_argument("--run", required=True, type=Path)
    p.add_argument("--out", type=Path)
    p.add_argument("--evidence-input", default=EVIDENCE, type=Path)
    args = p.parse_args()
    dest = args.out or args.run
    dest.mkdir(parents=True, exist_ok=True)
    ev = read(args.evidence_input)
    cad = read(CAD)
    r1 = read(args.base / "R1_MECH_TOLERANCE_AND_READBACK.json")
    audit = read(args.run / "PART_AUDIT.json")
    tol = r1["tolerance_chain"]
    seals = seal_chains(cad, ev, tol)
    contacts = contact_chains(cad, ev, tol)
    latch = readback_latch(args.run, audit, cad, ev)
    stops = stop_screen(args.run, audit, cad, ev, r1)
    fpc = fpc_screen(args.run, ev)
    report = {"status": "NOT FOR FAB / NOT FROZEN", "input_sha256": {
        CAD.name: sha(CAD), args.evidence_input.name: sha(args.evidence_input),
        "R1_MECH_TOLERANCE_AND_READBACK.json": sha(args.base / "R1_MECH_TOLERANCE_AND_READBACK.json"),
        "PART_AUDIT.json": sha(args.run / "PART_AUDIT.json"),
        "FPC_REGRESSION.json": sha(args.run / "FPC_REGRESSION.json"),
        "FOLD_CCD.json": sha(args.run / "FOLD_CCD.json"),
        "A1_CERTIFICATES.json": sha(args.run / "A1_CERTIFICATES.json")},
        "qualification_scope": "Calculated screens and nominal native readback. Physical/specimen data and RFQ are separate gates.",
        "rss_scope": "Independent bounded half-range sensitivity around each interval midpoint; no distribution or process yield is assumed.",
        "seal": seals, "contact": contacts, "latch_native_and_WC": latch, "stop_native_and_WC": stops,
        "fpc_screen": fpc, "force_screen": force_screen(cad, ev, contacts),
        "seal_native": readback_seal(args.run, audit, cad),
        "contact_native": readback_contact(args.run, audit, cad)}
    write(dest / "R2_FEATURE_TOLERANCE_AND_READBACK.json", report)
    rows = []
    for label, case in seals["r2_cases"].items():
        for k in ("squeeze_pct", "fill_pct", "absolute_deflection_mm"):
            rows.append((k, label, "percent" if k.endswith("_pct") else "mm", case[k], BLOCKED))
    for label, case in seals["straight_axis_web_mm"].items():
        if isinstance(case, dict):
            rows.append((label, "seal_web_precision_request", "mm", case, BLOCKED))
    for name in ("under_inherited_differential_pad_model_mm", "independent_untrimmed_pad_sequence_mm",
                 "independent_sequence_with_additional_axial_sensitivity_mm"):
        rows.append(("DET_separation", name, "mm", contacts[name], BLOCKED))
    for label, case in contacts["available_uncorrelated_stroke_cases"].items():
        for kind, item in case["pin_classes"].items():
            rows.append((f"{kind}_stroke", label, "mm", item["untrimmed_stroke_mm"], BLOCKED))
    for kind, item in contacts["lateral"]["pilot_centered_one_side_fit_mm"].items():
        rows.append((f"pilot_{kind}_fit", "generic_CNC_size_only", "mm", item, BLOCKED))
    for side, case in latch.items():
        for k in ("required_take_up_mm", "axial_setting_room_mm", "head_clearance_at_full_advance_mm",
                  "counterbore_axial_room_at_full_retract_mm", "counterbore_one_side_size_fit_mm",
                  "thread_engagement_margin_to_target_mm"):
            if k in case:
                rows.append((f"{side}_{k}", "generic_CNC_and_native", "mm", case[k], BLOCKED))
    for side, case in stops.items():
        for end, point in case.get("endpoints", {}).items():
            rows.append((f"{side}_{end}_tangential_margin", "generic_CNC_and_wear", "mm",
                         point["conservative_translation_margin_mm"], BLOCKED))
    rows.append(("FPC_anchor_net_clearance", "generic_PA12_MJF", "mm", fpc["gap_mm"], BLOCKED))
    rows.extend((f"P{row['pin']}_stock_target_capture", "complete_transverse_wc", "mm",
                 {"nominal": None, "wc": [row["stock_target_capture_margin_mm"], None], "rss": [None, None]}, BLOCKED)
                for row in contacts["complete_lateral_budget"]["grid_rows"])
    emit_csv(dest / "R2_FEATURE_WC_RSS.csv", rows)
    for k, case in seals["r2_cases"].items():
        print(f"SEAL {k}: squeeze={case['squeeze_pct']['wc']} fill={case['fill_pct']['wc']} project screen={case['project_geometry_screen_met']}")
    print(f"SEAL NATIVE { {k: v.get('status') for k, v in report['seal_native'].items()} }")
    print(f"PIN NATIVE { {k: v.get('status') for k, v in report['contact_native'].items()} }")
    print(f"DET R1 WC {tol['det_sequence_wc_min_mm']:.6f} | R2 inherited model WC {contacts['under_inherited_differential_pad_model_mm']['wc'][0]:.6f} | all pad-independent WC {contacts['independent_untrimmed_pad_sequence_mm']['wc'][0]:.6f} | gauge nominal guarded lead {contacts['gauge_path']['minimum_lead_before_uncertainty_and_in_service_excursion_mm']:.6f}")
    print(f"FPC nominal/WC {fpc['gap_mm']['nominal']:.6f}/{fpc['gap_mm']['wc'][0]:.6f}; {BLOCKED}")


if __name__ == "__main__":
    main()
