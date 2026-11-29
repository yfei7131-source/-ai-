// LEG-BAT-SHL-R: 右后腿电池舱中空壳 (34×9.6×7.6mm) | CSG Mass=0.625g
module part_LEG_BAT_SHL_R() {
    color("#334155") union() {
        translate([86.20, 71.15, -4.80]) cube([34.00, 0.85, 9.60]);
        translate([86.20, 65.25, 3.95]) cube([34.00, 5.90, 0.85]);
        translate([86.20, 65.25, -4.80]) cube([34.00, 5.90, 0.85]);
    }
}
