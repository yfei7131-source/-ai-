// LEG-BAT-SHL-L: 左后腿电池舱中空壳 (34×9.6×7.6mm) | Variant=BOTH | Material=PA12-SLS | NetVol=618.46mm3 | Mass=0.625g
module part_LEG_BAT_SHL_L() {
    color("#334155") union() {
        translate([84.00, -72.00, -4.80]) cube([34.00, 0.85, 9.60]);
        translate([84.00, -71.15, 3.95]) cube([34.00, 5.90, 0.85]);
        translate([84.00, -71.15, -4.80]) cube([34.00, 5.90, 0.85]);
    }
}

// Standalone render:
// part_LEG_BAT_SHL_L();
