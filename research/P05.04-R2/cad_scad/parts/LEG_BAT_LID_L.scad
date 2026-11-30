// LEG-BAT-LID-L: 左后腿电池舱盖板 | CSG Mass=0.28g
module r1_body_LEG_BAT_LID_L() {
    color("#475569") union() {
        translate([86.20, -65.25, -4.80]) cube([34.00, 0.85, 9.60]);
    }
}
use <../r2_seal.scad>
module part_LEG_BAT_LID_L() { difference() { r1_body_LEG_BAT_LID_L(); r2_leg_relief(); } }
