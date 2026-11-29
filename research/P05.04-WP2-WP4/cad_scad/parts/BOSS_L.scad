// BOSS-L: 左镜腿固定柱组 | CSG Mass=0.179g
module part_BOSS_L() {
    color("#94A3B8") union() {
        translate([10.40, -71.05, 2.10]) cube([1.40, 5.60, 1.55]);
        translate([73.80, -71.05, 2.10]) cube([1.20, 5.60, 1.55]);
    }
}
