// LEG-BAT-LID-R: 右后腿电池舱盖板 | CSG Mass=0.28g
module r1_body_LEG_BAT_LID_R() {
    color("#475569") union() {
        translate([86.20, 64.40, -4.80]) cube([34.00, 0.85, 9.60]);
    }
}
use <../r2_seal.scad>
module part_LEG_BAT_LID_R() { difference() { r1_body_LEG_BAT_LID_R(); r2_leg_relief(); } }
