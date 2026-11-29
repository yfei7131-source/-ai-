// LID-TMP-L: 左前镜腿可拆内侧盖板 (铰链避让起始X=5.20mm) | CSG Mass=0.806g
module part_LID_TMP_L() {
    color("#3F4652") union() {
        translate([5.20, -65.25, -4.80]) cube([81.00, 0.85, 9.60]);
    }
}
