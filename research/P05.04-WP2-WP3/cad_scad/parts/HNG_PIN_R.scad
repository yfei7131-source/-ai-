// HNG-PIN-R: 右铰链同轴倾斜圆柱轴销 (Ø1.00×3.80mm, -6.5°共轴) | CSG Mass=0.024g
use <../interfaces.scad>

module part_HNG_PIN_R(pivot, cant_deg) {
    color("#D1D5DB") translate(pivot) rotate([-cant_deg, 0, 0])
        translate([0, 0, -hinge_pin_length_mm()/2]) cylinder(d=hinge_pin_diameter_mm(), h=hinge_pin_length_mm(), $fn=hinge_facets());
}
