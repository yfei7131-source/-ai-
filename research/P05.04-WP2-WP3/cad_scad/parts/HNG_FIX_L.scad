// HNG-FIX-L: 左铰链同轴固定双耳+Ø1.05倾斜轴孔 (SUS304) | CSG Mass=0.071g
use <../interfaces.scad>
use <../wp3_mechanical.scad>

module part_HNG_FIX_L(pivot, cant_deg) {
    color("#6B7280") difference() {
        union() {
            translate([0.05, -67.10, -1.10]) cube([2.15, 1.60, 1.00]);
            translate([0.05, -67.10, -3.90]) cube([2.15, 1.60, 1.00]);
            translate(pivot) rotate([-cant_deg, 0, 0]) {
                for (z = hinge_fixed_ear_starts_mm())
                    translate([0, 0, z]) cylinder(d=hinge_ear_od_mm(), h=hinge_fixed_ear_length_mm(), $fn=hinge_facets());
            }
        }
        translate(pivot) rotate([-cant_deg, 0, 0])
            translate([0, 0, hinge_fixed_bore_cut_mm()[0]]) cylinder(d=hinge_bore_diameter_mm(), h=hinge_fixed_bore_cut_mm()[1], $fn=hinge_facets());
        stator_key_mortise(-1,pivot,cant_deg);
    }
}
