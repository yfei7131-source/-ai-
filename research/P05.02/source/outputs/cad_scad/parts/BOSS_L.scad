// BOSS-L: 左镜腿固定柱与M1.2螺钉组 | Variant=BOTH | Material=SUS304 | NetVol=27.61mm3 | Mass=0.219g
module part_BOSS_L() {
    color("#94A3B8") union() {
        translate([8.20, -71.10, 2.20]) cube([1.60, 5.80, 1.70]);
        translate([71.60, -71.10, 2.20]) cube([1.20, 5.80, 1.70]);
    }
}

// Standalone render:
// part_BOSS_L();
