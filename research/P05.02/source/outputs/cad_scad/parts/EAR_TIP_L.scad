// EAR-TIP-L: 左耳后极简镜腿尾段 (30×9.6×7.6mm+钛丝) | Variant=BOTH | Material=PA12-SLS | NetVol=830.12mm3 | Mass=0.838g
module part_EAR_TIP_L() {
    color("#334155") union() {
        translate([118.00, -72.00, -4.80]) cube([30.00, 0.85, 9.60]);
        translate([118.00, -71.15, 3.95]) cube([30.00, 5.90, 0.85]);
        translate([118.00, -71.15, -4.80]) cube([30.00, 5.90, 0.85]);
        translate([147.15, -71.15, -3.95]) cube([0.85, 5.90, 7.90]);
        translate([118.00, -65.25, -4.80]) cube([30.00, 0.85, 9.60]);
    }
}

// Standalone render:
// part_EAR_TIP_L();
