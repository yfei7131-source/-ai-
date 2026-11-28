// A0-TAIL-SHL-R: A0右耳后可拆尾舱中空壳 (30×15.2×7.6mm) | Variant=A0 | Material=PA12-SLS | NetVol=756.2mm3 | Mass=0.764g
module part_A0_TAIL_SHL_R() {
    color("#334155") union() {
        translate([118.00, 71.15, -10.40]) cube([30.00, 0.85, 15.20]);
        translate([118.00, 65.25, 3.95]) cube([30.00, 5.90, 0.85]);
        translate([118.00, 65.25, -10.40]) cube([30.00, 5.90, 0.85]);
        translate([147.15, 65.25, -9.55]) cube([0.85, 5.90, 13.50]);
    }
}

// Standalone render:
// part_A0_TAIL_SHL_R();
