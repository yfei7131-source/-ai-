// LID-TMP-L: 左前镜腿可拆内侧盖板 (0.85mm) | Variant=BOTH | Material=PA12-GF | NetVol=685.44mm3 | Mass=0.836g
module part_LID_TMP_L() {
    color("#3F4652") union() {
        translate([0.00, -65.25, -4.80]) cube([84.00, 0.85, 9.60]);
    }
}

// Standalone render:
// part_LID_TMP_L();
