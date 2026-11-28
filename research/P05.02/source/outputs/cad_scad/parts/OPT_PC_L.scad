// OPT-PC-L: 左平光PC假片 (0.6mm占槽) | Variant=A0 | Material=PC-Optical | NetVol=889.2mm3 | Mass=1.067g
module part_OPT_PC_L() {
    color("#BFDBFE") union() {
        translate([-13.20, -62.00, -18.00]) cube([0.60, 52.00, 28.50]);
    }
}

// Standalone render:
// part_OPT_PC_L();
