// A0_TAIL_LID_R WP3 local mechanical relief | NOT FOR FAB
use <../wp3_mechanical.scad>
module part_A0_TAIL_LID_R() {
    color("#475569") difference() {
        union() {
            translate([120.20, 64.40, -10.40]) cube([30.00, 0.85, 15.20]);
        }
        tail_entry_corner(true);
    }
}
