// FRM-BRIDGE: 鼻梁桥与鼻托支架 | Variant=BOTH | Material=PA12-SLS | NetVol=554.5mm3 | Mass=0.56g
module part_FRM_BRIDGE() {
    color("#363B44") union() {
        translate([-12.00, -8.50, 4.00]) cube([4.00, 17.00, 6.50]);
        translate([-10.50, 5.50, -3.50]) cube([2.50, 3.00, 7.50]);
        translate([-10.50, -8.50, -3.50]) cube([2.50, 3.00, 7.50]);
    }
}

// Standalone render:
// part_FRM_BRIDGE();
