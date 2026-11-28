// A0-CARRIER: A0尾舱互联载板 (0.8mm) | Variant=A0 | Material=FR4-HDI | NetVol=280.8mm3 | Mass=0.548g
module part_A0_CARRIER() {
    color("#16A34A") union() {
        translate([119.50, 67.85, -9.30]) cube([27.00, 0.80, 13.00]);
    }
}

// Standalone render:
// part_A0_CARRIER();
