// SHL-TMP-L: 左前镜腿中空主壳体 (84×9.6×7.6mm) | Variant=BOTH | Material=PA12-CF | NetVol=1527.96mm3 | Mass=1.803g
module part_SHL_TMP_L() {
    color("#2B2F36") union() {
        translate([0.00, -72.00, -4.80]) cube([84.00, 0.85, 9.60]);
        translate([0.00, -71.15, 3.95]) cube([84.00, 5.90, 0.85]);
        translate([0.00, -71.15, -4.80]) cube([84.00, 5.90, 0.85]);
    }
}

// Standalone render:
// part_SHL_TMP_L();
