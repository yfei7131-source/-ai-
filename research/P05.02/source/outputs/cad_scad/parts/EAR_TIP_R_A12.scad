// EAR-TIP-R-A12: 右耳后极简镜腿尾段 (A1/A2, 30×9.6×7.6mm) | Variant=A1_A2 | Material=PA12-SLS | NetVol=830.12mm3 | Mass=0.838g
module part_EAR_TIP_R_A12() {
    color("#334155") union() {
        translate([118.00, 71.15, -4.80]) cube([30.00, 0.85, 9.60]);
        translate([118.00, 65.25, 3.95]) cube([30.00, 5.90, 0.85]);
        translate([118.00, 65.25, -4.80]) cube([30.00, 5.90, 0.85]);
        translate([147.15, 65.25, -3.95]) cube([0.85, 5.90, 7.90]);
        translate([118.00, 64.40, -4.80]) cube([30.00, 0.85, 9.60]);
    }
}

// Standalone render:
// part_EAR_TIP_R_A12();
