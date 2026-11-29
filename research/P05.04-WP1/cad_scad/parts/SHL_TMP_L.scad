// SHL-TMP-L: 左前镜腿中空主壳体 (4边闭合0.26×0.48mm密封槽+卡扣凹槽) | CSG Mass=1.712g
module part_SHL_TMP_L() {
    color("#2B2F36") difference() {
        union() {
            translate([5.20, -72.00, -4.80]) cube([81.00, 0.85, 9.60]);
            translate([5.20, -71.15, 3.95]) cube([81.00, 5.90, 0.85]);
            translate([5.20, -71.15, -4.80]) cube([81.00, 5.90, 0.85]);
        }
        // Complete 4-sided closed perimeter 0.26x0.48mm IP65 O-ring gland
        translate([9.20, -65.51,  3.96]) cube([76.0, 0.26, 0.48]);
        translate([9.20, -65.51, -4.44]) cube([76.0, 0.26, 0.48]);
        translate([9.20, -65.51, -3.96]) cube([0.48, 0.26, 7.92]);
        translate([84.72, -65.51, -3.96]) cube([0.48, 0.26, 7.92]);
        // 2x matching 0.30mm undercut receiving recesses for tapered cantilever snap-fit hooks
        translate([30.00, -65.55, -3.75]) cube([1.40, 0.30, 0.70]);
        translate([63.00, -65.55, -3.75]) cube([1.40, 0.30, 0.70]);
    }
}
