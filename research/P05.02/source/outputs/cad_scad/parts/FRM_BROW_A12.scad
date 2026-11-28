// FRM-BROW-A12: 中空眉框壳体 (PA12-CF, 含相机口与FPC槽) | Variant=A1_A2 | Material=PA12-CF | NetVol=3435.02mm3 | Mass=4.053g
module part_FRM_BROW_A12() {
    color("#2B2F36") union() {
        translate([-12.00, -64.40, 15.15]) cube([12.00, 128.80, 0.85]);
        translate([-12.00, -64.40, 10.50]) cube([12.00, 128.80, 0.85]);
        translate([-12.00, 3.80, 11.35]) cube([0.85, 60.60, 3.80]);
        translate([-12.00, -64.40, 11.35]) cube([0.85, 60.60, 3.80]);
        translate([-0.85, -64.40, 11.35]) cube([0.85, 128.80, 3.80]);
    }
}

// Standalone render:
// part_FRM_BROW_A12();
