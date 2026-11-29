// FPC-FIX-ANCHOR-R: 右动态FPC固定端锚点 (锁死眉框Z0) | CSG Mass=0.002g
module part_FPC_FIX_ANCHOR_R() {
    color("#D97706") union() {
        translate([0.10, 68.50, -0.20]) cube([2.10, 0.20, 2.00]);
    }
}
