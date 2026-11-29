// SNAP-LATCH-L: 左盖板锥形悬臂弹性卡扣组 (2处, 应变1.18%≤2.5%) | CSG Mass=0.004g
module part_SNAP_LATCH_L() {
    color("#64748B") for (xp = [27.20, 60.20])
        translate([xp, -65.25, -3.70]) linear_extrude(height=0.60)
            polygon(points=[[0,0],[4.0,0],[4.0,-0.45],[3.4,-0.70],[2.9,-0.45],[0,-0.70]]);
}
