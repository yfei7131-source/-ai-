// FRM-OPT-POD-R: 右眉端中空光机腔外壳 (0.18cc) | CSG Mass=0.505g
module part_FRM_OPT_POD_R() {
    color("#2B2F36") union() {
        translate([-12.00, 71.15, -4.80]) cube([12.00, 0.85, 20.80]);
        translate([-12.00, 65.25, 15.15]) cube([12.00, 5.90, 0.85]);
        translate([-12.00, 65.25, -4.80]) cube([12.00, 5.90, 0.85]);
        translate([-12.00, 65.25, -3.95]) cube([0.85, 5.90, 19.10]);
    }
}
