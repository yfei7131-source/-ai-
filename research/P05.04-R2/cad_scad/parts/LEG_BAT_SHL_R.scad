// LEG_BAT_SHL_R WP3 local mechanical relief | NOT FOR FAB
use <../wp3_mechanical.scad>
use <../wp4_interface.scad>
module r1_body_LEG_BAT_SHL_R() {
    color("#334155") difference() {
        union() {
            translate([86.20, 71.15, -4.80]) cube([34.00, 0.85, 9.60]);
            translate([86.20, 65.25, 3.95]) cube([34.00, 5.90, 0.85]);
            translate([86.20, 65.25, -4.80]) cube([34.00, 5.90, 0.85]);
        }
        guide_seat_relief(1);
        scale([1,1,1]) rear_tab_clearance();
    }
}
use <../r2_seal.scad>
module part_LEG_BAT_SHL_R() { difference() { r1_body_LEG_BAT_SHL_R(); r2_leg_relief(); } }
