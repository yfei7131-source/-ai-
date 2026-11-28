// BAT-LEG-L: 左后腿105mAh 2C/3C窄条电芯 | Variant=BOTH | Material=FR4-HDI | NetVol=998.4mm3 | Mass=3.4g
module part_BAT_LEG_L() {
    color("#0284C7") union() {
        translate([85.50, -70.60, -3.25]) cube([32.00, 4.80, 6.50]);
    }
}

// Standalone render:
// part_BAT_LEG_L();
