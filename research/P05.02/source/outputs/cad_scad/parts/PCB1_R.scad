// PCB1-R: 右腿主控板 PCB1 (42.0×7.4×0.8mm) | Variant=BOTH | Material=FR4-HDI | NetVol=248.64mm3 | Mass=0.485g
module part_PCB1_R() {
    color("#15803D") union() {
        translate([10.00, 68.65, -3.70]) cube([42.00, 0.80, 7.40]);
    }
}

// Standalone render:
// part_PCB1_R();
