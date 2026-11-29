// HALO-GUIDE-L: 左600mAh后脑环防呆定位销 (2×Ø0.80 SUS304) | CSG Mass=0.011g
module part_HALO_GUIDE_L() {
    color("#94A3B8") for (zc = [3.55, -3.55])
        translate([86.25, -66.60, zc]) rotate([0, 90, 0])
            cylinder(d=0.80, h=1.35, $fn=16);
}
