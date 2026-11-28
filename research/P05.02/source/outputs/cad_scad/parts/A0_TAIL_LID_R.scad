// A0-TAIL-LID-R: A0右耳后尾舱可拆盖板 (30×15.2×0.85mm) | Variant=A0 | Material=PA12-SLS | NetVol=387.6mm3 | Mass=0.391g
module part_A0_TAIL_LID_R() {
    color("#475569") union() {
        translate([118.00, 64.40, -10.40]) cube([30.00, 0.85, 15.20]);
    }
}

// Standalone render:
// part_A0_TAIL_LID_R();
