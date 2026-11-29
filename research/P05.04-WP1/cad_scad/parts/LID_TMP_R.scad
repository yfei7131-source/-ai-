// LID-TMP-R: 右前镜腿可拆内侧盖板 (铰链避让起始X=5.20mm) | CSG Mass=0.806g
module part_LID_TMP_R() {
    color("#3F4652") union() {
        translate([5.20, 64.40, -4.80]) cube([81.00, 0.85, 9.60]);
    }
}
