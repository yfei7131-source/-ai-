// HNG-MOV-L: 左铰链同轴活动单耳+Ø1.05倾斜轴孔 (SUS304) | CSG Mass=0.122g
use <../interfaces.scad>

module part_HNG_MOV_L(pivot, cant_deg) {
    color("#9CA3AF") difference() {
        union() {
            translate([2.80, -67.10, -2.70]) cube([6.20, 1.60, 1.40]);
            translate(pivot) rotate([-cant_deg, 0, 0])
                translate([0, 0, -hinge_moving_ear_length_mm()/2]) cylinder(d=hinge_ear_od_mm(), h=hinge_moving_ear_length_mm(), $fn=hinge_facets());
        }
        translate(pivot) rotate([-cant_deg, 0, 0])
            translate([0, 0, hinge_moving_bore_cut_mm()[0]]) cylinder(d=hinge_bore_diameter_mm(), h=hinge_moving_bore_cut_mm()[1], $fn=hinge_facets());
    }
}
