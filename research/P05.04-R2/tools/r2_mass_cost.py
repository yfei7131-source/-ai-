"""Calculate instance weight and volume centroid, and link each A0 case to its QTY=1 BOM."""
import argparse
from collections import defaultdict
import csv
from functools import lru_cache
import hashlib
import json
import math
from pathlib import Path
import re

import numpy as np
from openpyxl import load_workbook

from mesh_check import load_stl

ROOT = Path(__file__).resolve().parents[1]
INPUTS = ROOT / "ssot/R2_MASS_COST_INPUTS.json"
NAMED_VARIANTS = ("A0", "A1", "A2")
OPEN_CASES = ("_R00_L00", "_OPEN_RIGHT_ONLY", "_OPEN_NECK_RIGHT_ONLY", "_OPEN_NECK_DUAL")
MOVEMENT_CASES = ("_R45_L45", "_R90_L90", "_R90_L00", "_R00_L90")
NUMBER = (int, float)


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def table(path, data):
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=data[0].keys())
        writer.writeheader()
        writer.writerows(data)


def matches(pattern, name):
    return pattern is not None and bool(re.fullmatch(pattern, name))


def money(value):
    return round(value, 5)


def accessory(name, cfg):
    return cfg["BAND_ATTACHED"] and name.startswith(("NECK_", "PORT_BAND_", "PORT_TARGET_PADS_", "PORT_BLANK_"))


def verify_native(geometry, part_geometry, model):
    audit = read(geometry / "PART_AUDIT.json")
    if len(audit) != model["required_r1_part_count"]:
        raise ValueError(f"R2 expected {model['required_r1_part_count']} audited part IDs, got {len(audit)}")
    ssot_rows = read(part_geometry)
    by_id = {row["id"]: row for row in ssot_rows}
    if len(ssot_rows) != len(by_id) or set(by_id) != set(audit):
        raise ValueError("Native part audit and SSOT do not identify the same unique geometry")
    for n, a in audit.items():
        if a["mesh_sha256"] != by_id[n]["sha256"]:
            raise ValueError(f"Native part audit and SSOT digest mismatch for {n}")
    return audit, by_id


def mass_rule(name, mesh_vol, src, model):
    matching = [r for r in model["part_rules"] if matches(r["regex"], name)]
    if len(matching) != 1:
        raise ValueError(f"{name} must have exactly one material or inclusion rule, got {len(matching)}")
    row, = matching
    note = row.get("note", "")
    if "material" in row:
        m = model["materials"][row["material"]]
        scale = mesh_vol / 1000.0
        return (m["density"] * scale, m["density_range"][0] * scale, m["density_range"][1] * scale,
                m["group"], "STL_DENSITY_SCREEN", model["sources"][m["source"]],
                " ".join((note, m.get("note", ""))).strip(), row["material"])
    if "cad_mass_hint_factor_range" in row:
        # Source comments are specific per-body estimates, never scales for the complete assembly.
        found = re.search(r"(?m)^//.*?CSG Mass\s*=\s*(\d+(?:\.\d+)?)\s*g", src.read_text(encoding="utf-8-sig"))
        if found:
            value = float(found[1])
            lo, hi = (value * k for k in row["cad_mass_hint_factor_range"])
            series = name.rsplit("_", 1)[0] if name in ("BAT_LEG_L", "BAT_LEG_R", "OPT_JBD_L", "OPT_JBD_R", "SPK_A12_L", "SPK_A12_R") else name
            return value, lo, hi, series, "CAD_COMPONENT_MASS_HINT", f"cad_scad/parts/{src.name}", note, None
    if "fixed_mass_g" in row:
        return (row["fixed_mass_g"], *row["range_g"], row["group"], "OEM_PACK_APPROXIMATE",
                model["sources"][row["source"]], note, None)
    if "included" in row:
        return (0., 0., 0., None, "INCLUDED_ONCE_IN_" + row["included"],
                model["sources"][row["source"]], note, None)
    return None, None, None, None, "BLOCKED_COMPONENT_MASS", None, row.get("unresolved", "Missing accepted source hint"), None


def wp7_data(workbook, model):
    if sha(workbook) != model["wp7_bom_sha256"]:
        raise ValueError("Raw WP7 cash workbook does not match the pinned original")
    with workbook.open("rb") as byte_stream:
        wb = load_workbook(byte_stream, read_only=True, data_only=True)
        try:
            data = list(wb["A0_BOM_QTY1"].values)
        finally:
            wb.close()
    fx, budget, variation, rework = (data[3][i] for i in (1, 3, 7, 9))
    raw = {r[0]: r for r in data if str(r[0]).startswith(("A0-", "HAL-A0-"))}
    if set(raw) != set(model["wp7_linked"]) | set(model["retired_wp7"]):
        raise ValueError("WP7 workbook rows are missing explicit retain/retire policy")
    prices = {}
    for k, r in raw.items():
        (_, _, description, supplier, stock, grade, qty, moq, multiple, _, currency, unit, _,
         nre, freight, tax, _, _, date, source) = r
        prices[k] = dict(description=description, supplier=supplier, grade=grade, source=source,
                         source_date=date, stock=stock, source_qty=qty, moq=moq,
                         package_multiple=multiple, currency=currency, unit=unit, nre=nre, freight=freight, tax=tax)
    return dict(fx=fx, budget=budget, variation=variation, rework=rework, prices=prices)


def selected_costs(pose, names, model, wp7):
    rows = {}
    recipes = [(model["wp7_linked"], "WP7_HISTORICAL"), (model["current_quotes"], "RETAIL_QTY1_LISTED"),
               (model["unpriced"], "BLOCKED_SCOPE_RFQ")]
    plan = wp7["prices"]
    for rules, category in recipes:
        for line, recipe in rules.items():
            charged_names = [n for n in names if matches(recipe["pattern"], n)]
            included_names = [n for n in names if matches(recipe.get("included_pattern"), n)]
            if recipe["pattern"] is not None and not charged_names:
                continue
            from_wp7 = category == "WP7_HISTORICAL"
            is_quote = category == "RETAIL_QTY1_LISTED"
            p = plan[line] if from_wp7 else recipe
            quantity = len(charged_names) if recipe["qty"] == "instance" else p.get("source_qty", 1)
            moq, multiple = p.get("moq"), p.get("package_multiple")
            cash_qty = math.ceil(max(quantity, moq) / multiple) * multiple if moq and multiple else None
            if from_wp7 and quantity != p["source_qty"]:
                raise ValueError(f"Witnessed assembly count differs from retained WP7 BOM {line} ({pose})")
            currency = p.get("currency", "USD" if is_quote else "")
            unit = p.get("unit", p.get("unit_usd"))
            tax = p.get("tax", p.get("tax_scenario"))
            nre, freight = p.get("nre", 0), p.get("freight", 0)
            cash = risk = None
            grade = p.get("grade", category)
            cost_sensitivity = recipe.get("apply_unquoted_risk", not (is_quote or grade == "PUBLIC_QUOTE"))
            if cash_qty is not None and isinstance(unit, NUMBER):
                rate = {"USD": wp7["fx"], "CNY": 1}[currency]
                cash = (cash_qty * unit * rate + nre + freight) * (1 + tax)
                risk = cash * wp7["variation"] if cost_sensitivity else 0.
            linked = charged_names + included_names
            rows[line] = dict(
                pose=pose, bom_id=line, description=p["description"], basis=category, source_grade=grade,
                source_url=p.get("source"), source_date=p.get("source_date", "2026-11-30 review" if is_quote else None),
                supplier=p.get("supplier", "DigiKey" if is_quote else None), required_qty=quantity, pack_multiple=multiple,
                moq=moq, scenario_purchased_qty=cash_qty, currency=currency, unit_native=unit, nre_cny=nre, freight_cny=freight,
                tax_scenario=tax, scenario_cash_cny=None if cash is None else money(cash),
                scenario_additive_unquoted_risk_cny=None if risk is None else money(risk),
                mapped_instances=";".join(linked), qty_counted_instances=";".join(charged_names), bundled_not_charged_again=";".join(included_names),
                note=recipe.get("note", ""), _inc=included_names, _counted=charged_names, _qty_method=recipe["qty"],
            )
    for line, note in model["retired_wp7"].items():
        p = plan[line]
        if line.startswith("HAL-") and not any(n.startswith("NECK_") for n in names):
            continue
        # Reference rows carry no extension. Mixed historic prices are not apportioned or charged twice.
        rows[line] = dict(pose=pose, bom_id=line, description=p["description"], basis="RETIRED_MIXED_SCOPE", source_grade=p["grade"],
                          source_url=p["source"], source_date=p["source_date"], supplier=p["supplier"], required_qty=None,
                          pack_multiple=None, moq=None, scenario_purchased_qty=None, currency=p["currency"], unit_native=p["unit"],
                          nre_cny=None, freight_cny=None, tax_scenario=None, scenario_cash_cny=None,
                          scenario_additive_unquoted_risk_cny=None, mapped_instances="", qty_counted_instances="",
                          bundled_not_charged_again="", note=note, _inc=[], _counted=[], _qty_method=None)
    return rows


def summarize_mass(rows, gaps):
    if not rows:
        return None
    active = [r for r in rows if r["mass_g"] is not None and r["mass_g"] > 0]
    nominal = math.fsum(r["mass_g"] for r in active)
    lower = math.fsum(r["mass_low_g"] for r in active)
    upper = math.fsum(r["mass_high_g"] for r in active)
    centers = [math.fsum(r["mass_g"] * r["cog_" + axis + "_mm"] for r in active) / nominal
               for axis in ("x", "y", "z")] if nominal else None
    # Same stock, process or supplier errors are correlated. Add within each group then RSS between groups.
    plus, minus = defaultdict(float), defaultdict(float)
    for a in active:
        group = a["uncertainty_group"]
        plus[group] += a["mass_high_g"] - a["mass_g"]
        minus[group] += a["mass_g"] - a["mass_low_g"]
    missing = [a["instance_id"] for a in rows if a["mass_g"] is None]
    return dict(scoped_instances=len(rows), counted_mass_instances=len(active), only_counted_subtotal_mass_g=nominal,
                only_counted_subtotal_wc_g=[lower, upper],
                only_counted_subtotal_grouped_rss_g=[nominal - math.hypot(*minus.values()), nominal + math.hypot(*plus.values())],
                only_counted_subtotal_cog_mm=centers, unknown_mass_instances=missing,
                unresolved_physical_mass_inputs=gaps, qualified_total_mass_g=None, qualified_total_cog_mm=None,
                coverage_status="BLOCKED_PHYSICAL_MASS_EVIDENCE")


INSTANCE_FIELDS = {
    "volume": "mesh_volume_mm3", "mass": "mass_g", "lo": "mass_low_g", "hi": "mass_high_g",
    "group": "uncertainty_group", "method": "mass_basis", "src": "mass_source",
    "note": "note", "material": "material",
}


def load_delta_baseline(args, model):
    if not args.delta_base:
        return None, {}, {}, {}
    from compile_wp5 import baseline_manifest

    baseline_manifest(args.delta_base)
    old_model = read(args.delta_base / "ssot/R2_MASS_COST_INPUTS.json")
    for key in ("materials", "part_rules", "sources", "wp7_bom_sha256"):
        if model[key] != old_model[key]:
            raise ValueError(f"R2.1 delta mode requires the inherited mass policy ({key})")
    previous = read(args.delta_base / "mass/R2_MASS_COST_SUMMARY.json")
    if previous["design"] != "R2":
        raise ValueError("R2.1 delta requires the reviewed R2 instance book")
    poses = read(args.delta_base / "ssot/R2_POSE_MATRICES.json")
    parts = {part["id"]: part for part in read(args.delta_base / "ssot/R2_PART_GEOMETRY.json")}
    with (args.delta_base / "mass/R2_INSTANCE_MASS_COST.csv").open(encoding="utf-8-sig", newline="") as prior:
        rows = {row["instance_id"]: row for row in csv.DictReader(prior)}
    if len(rows) != previous["generated_instance_rows"]:
        raise ValueError("R2 instance index does not match the baseline summary")
    return previous, poses, parts, rows


def inherited_mass(row):
    keys = list(INSTANCE_FIELDS.values())
    volume, mass, low, high = (float(row[k]) if row[k] else None for k in keys[:4])
    group, method, source, note, material = (row[k] or None for k in keys[4:])
    ctr = [float(row[f"cog_{axis}_mm"]) for axis in "xyz"] if row["cog_x_mm"] else None
    return volume, ctr, row["mesh_sha256"], mass, low, high, group, method, source, note or "", material


def r21_deltas(cases, previous):
    deltas = {}
    for name, case in cases.items():
        old = previous["cases"][name]
        delta = {}
        for section in ("body", "neckband_addon", "combined"):
            if not case[section]:
                continue
            before, after = (version[section] for version in (old, case))
            weight = "only_counted_subtotal_mass_g"
            position = "only_counted_subtotal_cog_mm"
            delta[section] = {"R2_counted_g": before[weight], "R2_1_counted_g": after[weight],
                              "delta_g": after[weight] - before[weight],
                              "delta_cog_mm": (np.asarray(after[position]) - before[position]).tolist()}
        if case["qty1_cash"]:
            key = "priced_scope_scenario_with_risk_and_rework_cny"
            before, after = (version["qty1_cash"][key] for version in (old, case))
            delta["qty1_cash"] = {"R2_priced_scope_cny": before, "R2_1_priced_scope_cny": after,
                                 "delta_priced_scope_cny": money(after - before), "actual_eco_delta_cny": None}
        deltas[name] = delta
    return deltas


def run(args):
    model = read(args.inputs)
    wp7 = wp7_data(args.wp7_bom, model)
    audit, parts = verify_native(args.geometry, args.parts_ssot, model)
    previous, old_poses, old_parts, old_instances = load_delta_baseline(args, model)
    if previous and args.reference:
        raise ValueError("Choose a single baseline")
    poses = read(args.poses)
    native = read(args.geometry / "ASSEMBLY_DEFINES_READBACK.json")
    # FPC STL is regenerated only if changed by R2. Trust it here only against R1's manifest.
    manifest_path = args.fpc_manifest
    fpc_hash = {n.strip(): h for h, n in (r.split(maxsplit=1) for r in manifest_path.read_text(
        encoding="utf-8-sig").splitlines() if r.strip()) if n.strip().startswith("stl/fpc_pose/")}

    @lru_cache(maxsize=None)
    def geometry(path, expected):
        mesh, _, digest = load_stl(path)
        center = mesh.center_mass
        if digest != expected or not mesh.is_volume or not np.isfinite(center).all():
            raise ValueError(f"Unverified closed native STL {path}")
        return float(mesh.volume), center, digest

    # Check count, hashes and volume certificate for the entire 132-part input including reference templates.
    for n, a in audit.items():
        if a.get("accepted"):
            path = args.geometry / a["stl"]
            prior = old_parts.get(n, {})
            if prior.get("sha256") == a["mesh_sha256"]:
                if sha(path) != a["mesh_sha256"]:
                    raise ValueError(f"Inherited native mesh hash mismatch: {n}")
                volume = prior["volume_mm3"]
            else:
                volume, _, _ = geometry(path, a["mesh_sha256"])
            if not math.isclose(volume, parts[n]["volume_mm3"], abs_tol=2e-6):
                raise ValueError(f"{n} mesh integrated volume and SSOT disagree")
    cases, instances, bills = {}, [], []
    reused, updated = 0, []
    for name, pose in poses.items():
        variant = pose["configuration"]["VARIANT"]
        if variant not in NAMED_VARIANTS or not name.endswith(OPEN_CASES + MOVEMENT_CASES):
            continue
        cfg = pose["configuration"]
        echo = native[name]
        ids = [i["id"] for i in echo["instances"]]
        if cfg != echo["configuration"] or len(ids) != len(set(ids)) or set(ids) != set(pose["matrix"]):
            raise ValueError(f"{name} pose does not reconcile to distinct native instances")
        prices = selected_costs(name, ids, model, wp7) if variant == "A0" and name.endswith(OPEN_CASES) else {}
        # An instance may link to several distinct manufacturing/service orders. Extension remains on the ledger once.
        rows = []
        for n in ids:
            p = pose["matrix"][n]
            a = audit[n]
            stl = a["stl"]
            expected = a["mesh_sha256"]
            if isinstance(p, dict):
                angle = p["deformation_pose_deg"]
                if not float(angle).is_integer() or int(angle) % 3 != 0 or not n.startswith("FPC_DYN_FLEX_"):
                    raise ValueError(f"{name} {n} needs a matching reviewed deformation export")
                stl = f"stl/fpc_pose/FPC_{n[-1]}_{int(angle):02}.stl"
                expected = fpc_hash[stl]
            prior = old_instances.get(name + "/" + n, {})
            source_file = Path("parts") / (n + ".scad")
            can_reuse = (
                a["accepted"] and prior.get("mesh_sha256") == expected
                and prior["source_stl"] == stl and old_poses[name]["matrix"][n] == p
                and (prior["mass_basis"] != "CAD_COMPONENT_MASS_HINT"
                     or sha(args.cad / source_file) == sha(args.delta_base / "cad_scad" / source_file))
            )
            if can_reuse:
                reused += 1
                volume, ctr, digest, mass, lo, hi, group, method, src, note, material = inherited_mass(prior)
            elif not a["accepted"]:
                volume, ctr, digest = None, None, None
                mass, lo, hi, group, method, src, note, material = (
                    None, None, None, None, "BLOCKED_INVALID_NATIVE_STL", None, "Native mesh not accepted", None)
            else:
                volume, local, digest = geometry(args.geometry / stl, expected)
                ctr = local
                if not isinstance(p, dict):
                    t = np.asarray(p, dtype=float)
                    rot = t[:3, :3]
                    if (t.shape != (4, 4) or not np.allclose(t[3], [0, 0, 0, 1])
                            or not np.allclose(rot @ rot.T, np.eye(3)) or np.linalg.det(rot) <= 0):
                        raise ValueError(f"{name} {n} pose transform is not a rigid placement")
                    ctr = rot @ local + t[:3, 3]
                # Elastomer native drawing represents its working envelope. Stock material approximated by the seated mesh.
                # FPC mass is taken from its canonical pose so shape discretization cannot change mass with fold angle.
                mass_vol = parts[n]["volume_mm3"] if isinstance(p, dict) else volume
                mass, lo, hi, group, method, src, note, material = mass_rule(
                    n, mass_vol, args.cad / "parts" / (n + ".scad"), model)
            if previous and not can_reuse:
                updated.append({"instance_id": name + "/" + n, "baseline_mesh_sha256": prior.get("mesh_sha256"),
                                "mesh_sha256": digest, "delta_mass_g": mass - float(prior["mass_g"])
                                if mass is not None and prior.get("mass_g") else None})
            linked = [k for k, b in prices.items() if n in b["_counted"] or n in b["_inc"]]
            sku_ids = [k for k in linked if prices[k]["_qty_method"] == "instance" and n in prices[k]["_counted"]]
            # Per-SKU cash excluding lot overheads and surplus packaging. Full extension lives in the ledger only.
            sku_pieces = [prices[k]["unit_native"] * (wp7["fx"] if prices[k]["currency"] == "USD" else 1)
                          for k in sku_ids if prices[k]["unit_native"] is not None]
            rows.append(dict(
                pose=name, part_id=n, instance_id=name + "/" + n, section="NECKBAND" if accessory(n, cfg) else "BODY",
                source_stl=stl, mesh_sha256=digest, mesh_volume_mm3=volume, material=material,
                cog_x_mm=None if ctr is None else ctr[0], cog_y_mm=None if ctr is None else ctr[1],
                cog_z_mm=None if ctr is None else ctr[2], mass_g=mass, mass_low_g=lo, mass_high_g=hi,
                uncertainty_group=group, mass_basis=method, mass_source=src, note=note,
                purchase_group_ids=";".join(linked), per_instance_sku_cash_cny=money(math.fsum(sku_pieces)) if sku_pieces else None,
                in_bundles_without_extra_charge=";".join(k for k in linked if n in prices[k]["_inc"]),
            ))
        instances.extend(rows)
        cost = None
        if prices:
            bills.extend({k: v for k, v in b.items() if not k.startswith("_")} for b in prices.values())
            known = [b for b in prices.values() if b["scenario_cash_cny"] is not None]
            unknown = [k for k, b in prices.items() if b["scenario_cash_cny"] is None and b["basis"] != "RETIRED_MIXED_SCOPE"]
            extension = money(math.fsum(b["scenario_cash_cny"] for b in known))
            risk = money(math.fsum(b["scenario_additive_unquoted_risk_cny"] for b in known))
            scenario = money(extension + risk + wp7["rework"])
            cost = dict(priced_scope_scenario_cny=extension, priced_scope_risk_cny=risk,
                        independent_rework_scenario_cny=wp7["rework"],
                        priced_scope_scenario_with_risk_and_rework_cny=scenario,
                        remaining_budget_before_unpriced_scope_cny=money(wp7["budget"]-scenario),
                        add_on_scope_no_price_ids=unknown, unallocated_cad_instance_ids=[r["instance_id"] for r in rows if not r["purchase_group_ids"]],
                        unresolved_quote_inputs=model["non_cad_gaps"]["cost"], qualified_total_cash_cny=None,
                        budget_limit_cny=wp7["budget"], budget_status="BLOCKED_QTY1_CASH_SCOPE_OR_QUOTES")
        body = [r for r in rows if r["section"] == "BODY"]
        band = [r for r in rows if r["section"] == "NECKBAND"]
        cases[name] = dict(variant=variant, port_mode=cfg["PORT_MODE"], neckband=cfg["BAND_ATTACHED"],
                           body=summarize_mass(body, model["non_cad_gaps"]["body"]),
                           neckband_addon=summarize_mass(band, model["non_cad_gaps"]["accessory"]),
                           combined=summarize_mass(rows, model["non_cad_gaps"]["body"] + (model["non_cad_gaps"]["accessory"] if band else [])),
                           qty1_cash=cost)
    missing_open = {"A0" + suffix for suffix in OPEN_CASES} - cases.keys()
    if missing_open:
        raise ValueError(f"Missing required A0/neckband configurations: {sorted(missing_open)}")
    args.out.mkdir(parents=True, exist_ok=True)
    table(args.out / "R2_INSTANCE_MASS_COST.csv", instances)
    table(args.out / "R2_A0_QTY1_COST_LEDGER.csv", bills)
    result = dict(design=args.label, status="NOT FOR FAB / NOT FROZEN", baseline=model["engineering_baseline"],
                  validated_part_catalog_count=len(audit), generated_instance_rows=len(instances),
                  data_sha256=dict(part_audit=sha(args.geometry / "PART_AUDIT.json"), part_ssot=sha(args.parts_ssot),
                                   input_model=sha(args.inputs), native_echo=sha(args.geometry / "ASSEMBLY_DEFINES_READBACK.json"),
                                   native_pose_matrices=sha(args.poses), wp7_bom=sha(args.wp7_bom),
                                   fpc_source_manifest=sha(manifest_path)),
                  body_mass_limit_g=model["weight_limit_body_g"], fx_cny_per_usd=wp7["fx"],
                  treatment=dict(mass="Signed STL volume and center_mass. Each physical instance counted once.",
                                 unweighed="Allowed CAD material and supplier approximations are subtotals. Unknown residuals excluded from subtotal, so no mass/CoG release.",
                                 scope="A0 optical reserve represented by installed clear dummies only. Neckband assembly distinct from body.",
                                 rss="Screen only. Sum variations within a shared stock/process/part-type group, then RSS across groups.",
                                 budget="Historical WP7 scoped line amounts plus exact newer public prices, with unpriced scopes explicit. No overlap risk or shipping surcharge charged twice. No purchasing authority."),
                  cases=cases)
    if previous:
        result["baseline"] = "2be1098d5180746a4fd106977599b63aa90d71e0"
        result["R2_to_R2_1"] = r21_deltas(cases, previous)
        result["incremental_readback"] = {
            "inherited_instance_rows": reused, "recomputed_instance_rows": len(updated),
            "baseline_summary_sha256": sha(args.delta_base / "mass/R2_MASS_COST_SUMMARY.json"),
            "baseline_instance_book_sha256": sha(args.delta_base / "mass/R2_INSTANCE_MASS_COST.csv"),
            "updated": updated,
        }
        result["cash_scope_note"] = (
            "The published TPS22965DSGR alternative is retained as a sourcing reference. A0-14 already contains "
            "a different inherited hot-plug topology, and the quantity, placement and actual ECO spend remain open. "
            "No procurement totals or supplier savings are assumed for R2.1 geometry."
        )
    if args.reference:
        ref = read(args.reference)
        if ref["design"] != "R1" or ref["baseline"] != result["baseline"] or ref["data_sha256"]["input_model"] != sha(args.inputs):
            raise ValueError("Mass delta needs the pinned R1 geometry evaluated with this same material and cost model")
        deltas = {}
        for name, case in cases.items():
            old = ref["cases"].get(name)
            if not old:
                continue
            entry = {}
            for key in ("body", "neckband_addon", "combined"):
                if case[key] and old[key]:
                    before, after = old[key], case[key]
                    a, b = before["only_counted_subtotal_mass_g"], after["only_counted_subtotal_mass_g"]
                    entry[key] = dict(r1_subtotal_mass_g=a, r2_subtotal_mass_g=b, delta_subtotal_mass_g=b-a,
                                      r1_subtotal_cog_mm=before["only_counted_subtotal_cog_mm"],
                                      r2_subtotal_cog_mm=after["only_counted_subtotal_cog_mm"])
            if case["qty1_cash"] and old["qty1_cash"]:
                metric = "priced_scope_scenario_with_risk_and_rework_cny"
                a, b = old["qty1_cash"][metric], case["qty1_cash"][metric]
                entry["qty1_cash"] = dict(r1_priced_scope_scenario_cny=a, r2_priced_scope_scenario_cny=b,
                                          delta_priced_scope_scenario_cny=money(b-a), actual_eco_delta_cny=None)
            deltas[name] = entry
        result["r1_reference_summary_sha256"] = sha(args.reference)
        result["r1_to_r2_same_method"] = deltas
    dump(args.out / "R2_MASS_COST_SUMMARY.json", result)
    for name, case in cases.items():
        if name not in {"A0"+suffix for suffix in OPEN_CASES}:
            continue
        body = case["body"]
        band = case["neckband_addon"]
        cost = case["qty1_cash"]
        print(name, f"body model subtotal {body['only_counted_subtotal_mass_g']:.6f}g", f"mass missing {len(body['unknown_mass_instances'])}",
              f"band subtotal {band['only_counted_subtotal_mass_g']:.6f}g" if band else "no band",
              f"priced-scope risk+rework {cost['priced_scope_scenario_with_risk_and_rework_cny']:.5f} CNY",
              f"cost missing {len(cost['add_on_scope_no_price_ids'])}", cost["budget_status"], flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for part in ("geometry", "poses", "parts-ssot", "wp7-bom", "fpc-manifest", "out"):
        cli.add_argument("--" + part, type=Path, required=True)
    cli.add_argument("--inputs", type=Path, default=INPUTS)
    cli.add_argument("--cad", type=Path, default=ROOT / "cad_scad")
    cli.add_argument("--reference", type=Path)
    cli.add_argument("--label", choices=("R1", "R2", "R2.1"), default="R2")
    cli.add_argument("--delta-base", type=Path)
    args = cli.parse_args()
    if (args.label == "R2.1") != bool(args.delta_base):
        cli.error("R2.1 requires --delta-base with the verified R2 extraction.")
    run(args)
