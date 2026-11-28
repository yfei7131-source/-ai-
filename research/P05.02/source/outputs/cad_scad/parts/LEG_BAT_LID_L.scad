// LEG-BAT-LID-L: 左后腿电池舱盖板 (34×9.6×0.85mm) | Variant=BOTH | Material=PA12-SLS | NetVol=277.44mm3 | Mass=0.28g
module part_LEG_BAT_LID_L() {
    color("#475569") union() {
        translate([84.00, -65.25, -4.80]) cube([34.00, 0.85, 9.60]);
    }
}

// Standalone render:
// part_LEG_BAT_LID_L();
