// ORING-TAIL-R: A0尾舱完整周向IP65密封环 (4边闭合) | CSG Mass=0.002g
module part_ORING_TAIL_R() {
    color("#06B6D4") union() {
        translate([120.70, 65.26, 3.74]) cube([28.50, 0.12, 0.20]);
        translate([120.70, 65.26, -9.54]) cube([28.50, 0.12, 0.20]);
        translate([120.70, 65.26, -9.34]) cube([0.20, 0.12, 13.08]);
        translate([149.00, 65.26, -9.34]) cube([0.20, 0.12, 13.08]);
    }
}
