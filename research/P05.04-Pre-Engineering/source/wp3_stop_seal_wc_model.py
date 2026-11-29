#!/usr/bin/env python3
"""
Task B | WP3 Hinge Stop Load/Strength & Seal Worst-Case Tolerance Analytical Model
NOTE: Theoretical analytical calculation ONLY — NOT physical IP65 or drop/abuse test.
"""

import math


def analyze_hinge_stop():
    print("=== 1. Hinge Stop Load & Strength Model (SUS304 ASTM A240) ===")
    sigma_y = 205.0  # MPa minimum 0.2% proof yield strength (ASTM A240 SUS304 annealed)
    tau_y = 0.577 * sigma_y  # von Mises shear yield ~118.3 MPa
    r_stop = 2.5e-3  # m (2.5 mm lever arm from hinge pivot axis to stop contact center)
    A_contact = 1.5 * 2.0  # mm^2 (1.5 mm width x 2.0 mm height contact face)
    A_shear = 1.2 * 2.0    # mm^2 (1.2 mm lug root thickness x 2.0 mm height)

    for name, T_nm, sf_req in [("Operational (T_op)", 0.25, 1.5), ("Abuse / Over-open (T_abuse)", 0.80, 1.1)]:
        F_n = T_nm / r_stop  # N
        sigma_bearing = F_n / A_contact  # N/mm^2 = MPa
        tau_shear = F_n / A_shear        # MPa
        sf_bearing = sigma_y / sigma_bearing
        sf_shear = tau_y / tau_shear
        sf_min = min(sf_bearing, sf_shear)
        status = "PASS_THEORETICAL" if sf_min >= sf_req else "FAIL_REDESIGN_LUG"
        print(f"  {name}: T={T_nm:.2f} N*m -> F={F_n:.1f} N | Bearing={sigma_bearing:.1f} MPa (SF={sf_bearing:.2f}) | Shear={tau_shear:.1f} MPa (SF={sf_shear:.2f}) | Req>={sf_req} -> {status}")


def analyze_seal_wc(label, d_cs, tol_cs, g_depth, tol_depth, g_width, tol_width, lid_tol):
    """
    Worst-case compression & volumetric gland fill per Parker O-Ring Handbook (15-30% squeeze, 70-85% fill).
    """
    # Nominal
    comp_nom = (d_cs - g_depth) / d_cs * 100.0
    area_o_nom = math.pi * (d_cs / 2.0) ** 2
    area_g_nom = g_depth * g_width
    fill_nom = area_o_nom / area_g_nom * 100.0

    # Worst-case MIN compression: max groove depth + lid gap up-tol vs min O-ring CS
    d_min = d_cs - tol_cs
    depth_max = g_depth + tol_depth + lid_tol
    comp_wc_min = (d_min - depth_max) / d_min * 100.0

    # Worst-case MAX fill: max O-ring CS vs min groove area (+3% thermal swell assumption -10..+55C)
    d_max = d_cs + tol_cs
    depth_min = max(g_depth - tol_depth - lid_tol, 0.01)
    width_min = max(g_width - tol_width, 0.01)
    area_o_max = math.pi * (d_max / 2.0) ** 2 * 1.03
    fill_wc_max = area_o_max / (depth_min * width_min) * 100.0

    verdict = "PASS_THEORETICAL_GEOM" if (comp_wc_min >= 10.0 and fill_wc_max <= 92.0) else "FAIL_WC_TOLERANCE"
    print(f"  [{label}]")
    print(f"    Nominal:  Comp={comp_nom:.1f}% (target 15-30%), Fill={fill_nom:.1f}% (target 70-85%)")
    print(f"    WC Min Comp: {comp_wc_min:.1f}% | WC Max Fill (+3% thermal): {fill_wc_max:.1f}% -> {verdict}")


def main():
    analyze_hinge_stop()
    print("\n=== 2. Seal Worst-Case Tolerance Stack (Parker ORD 5700 Criteria) ===")
    # Case A: Historical R3 groove (0.26x0.48mm, CS=0.35mm) under SLS PA12 real tolerance (±0.15..0.30mm)
    analyze_seal_wc("Case A: R3 Groove (0.26x0.48, CS=0.35) on SLS PA12 (±0.15mm)",
                    d_cs=0.35, tol_cs=0.03, g_depth=0.26, tol_depth=0.15, g_width=0.48, tol_width=0.15, lid_tol=0.10)
    # Case B: R3 Groove under Precision Injection Molding / CNC (±0.02mm groove, ±0.02mm lid)
    analyze_seal_wc("Case B: R3 Groove (0.26x0.48, CS=0.35) on Precision Mold/CNC (±0.02mm)",
                    d_cs=0.35, tol_cs=0.02, g_depth=0.26, tol_depth=0.02, g_width=0.48, tol_width=0.02, lid_tol=0.02)
    # Case C: Recommended A0 SLS-Compatible Thick Gasket (CS=0.80mm soft silicone in 0.60x1.05mm groove, ±0.08mm CNC/re-machined)
    analyze_seal_wc("Case C: Thick Silicone Gasket (0.60x1.05, CS=0.80) ±0.05mm",
                    d_cs=0.80, tol_cs=0.05, g_depth=0.60, tol_depth=0.05, g_width=1.05, tol_width=0.05, lid_tol=0.04)
    print("\nNOTE: Physical IP65 (IEC 60529) & Elastomer Compression Set remain BLOCKED_IP65_PHYSICAL_TEST.")


if __name__ == "__main__":
    main()
