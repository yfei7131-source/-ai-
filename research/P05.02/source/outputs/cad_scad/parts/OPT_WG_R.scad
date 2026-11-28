// OPT-WG-R: 右30°全彩树脂波导 (≤1.9g) | Variant=A1_A2 | Material=PC-Optical | NetVol=889.2mm3 | Mass=1.9g
module part_OPT_WG_R() {
    color("#38BDF8") union() {
        translate([-13.20, 10.00, -18.00]) cube([0.60, 52.00, 28.50]);
    }
}

// Standalone render:
// part_OPT_WG_R();
