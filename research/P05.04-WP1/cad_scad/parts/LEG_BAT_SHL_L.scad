// LEG-BAT-SHL-L: 左后腿电池舱中空壳 (34×9.6×7.6mm) | CSG Mass=0.625g
module part_LEG_BAT_SHL_L() {
    color("#334155") union() {
        translate([86.20, -72.00, -4.80]) cube([34.00, 0.85, 9.60]);
        translate([86.20, -71.15, 3.95]) cube([34.00, 5.90, 0.85]);
        translate([86.20, -71.15, -4.80]) cube([34.00, 5.90, 0.85]);
    }
}
