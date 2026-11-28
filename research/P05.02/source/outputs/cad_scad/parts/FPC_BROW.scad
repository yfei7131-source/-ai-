// FPC-BROW: 眉框互联FPC (A0 2L / A1 4L) | Variant=BOTH | Material=PI-FPC | NetVol=92.16mm3 | Mass=0.166g
module part_FPC_BROW() {
    color("#D97706") union() {
        translate([-4.00, -64.00, 11.45]) cube([0.20, 128.00, 3.60]);
    }
}

// Standalone render:
// part_FPC_BROW();
