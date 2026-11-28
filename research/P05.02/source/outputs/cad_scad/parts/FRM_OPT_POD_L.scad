// FRM-OPT-POD-L: 左眉端中空光机腔外壳 (含0.18cc腔) | Variant=BOTH | Material=PA12-CF | NetVol=428.31mm3 | Mass=0.505g
module part_FRM_OPT_POD_L() {
    color("#2B2F36") union() {
        translate([-12.00, -72.00, -4.80]) cube([12.00, 0.85, 20.80]);
        translate([-12.00, -71.15, 15.15]) cube([12.00, 5.90, 0.85]);
        translate([-12.00, -71.15, -4.80]) cube([12.00, 5.90, 0.85]);
        translate([-12.00, -71.15, -3.95]) cube([0.85, 5.90, 19.10]);
    }
}

// Standalone render:
// part_FRM_OPT_POD_L();
