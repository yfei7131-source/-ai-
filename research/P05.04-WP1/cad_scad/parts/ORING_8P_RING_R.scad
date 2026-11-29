// ORING-8P-RING-R: 右8-Pin完整周向IP65密封环 (4边闭合) | CSG Mass=0.003g
module part_ORING_8P_RING_R() {
    color("#06B6D4") union() {
        translate([82.75, 65.80, 3.05]) cube([0.35, 4.80, 0.35]);
        translate([82.75, 65.80, -3.40]) cube([0.35, 4.80, 0.35]);
        translate([82.75, 65.80, -3.05]) cube([0.35, 0.35, 6.10]);
        translate([82.75, 70.25, -3.05]) cube([0.35, 0.35, 6.10]);
    }
}
