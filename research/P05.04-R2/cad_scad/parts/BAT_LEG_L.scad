// BAT-LEG-L: 左后腿105mAh 2C/3C窄条电芯 | CSG Mass=3.4g
use <../r2_parameters.scad>
module part_BAT_LEG_L() {
    color("#0284C7") union() {
        translate([87.70+r2_battery_leg_shift(), -70.60, -3.25]) cube([32.00, 4.80, 6.50]);
    }
}
