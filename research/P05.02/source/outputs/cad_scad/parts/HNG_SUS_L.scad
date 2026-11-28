// HNG-SUS-L: 左精密折叠铰链 (SUS304, 0°-90°) | Variant=BOTH | Material=SUS304 | NetVol=44.62mm3 | Mass=0.354g
module part_HNG_SUS_L() {
    color("#9CA3AF") union() {
        translate([0.20, -67.70, -3.50]) cube([7.80, 2.20, 2.60]);
    }
}

// Standalone render:
// part_HNG_SUS_L();
