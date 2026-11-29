// CONN-8P-PINS-L: R3 8-Pin nominal fixed cylindrical contacts. NOT FOR FAB.
use <../interfaces.scad>

module part_CONN_8P_PINS_L() {
    color("#FACC15") for (i = [0:pins_8p_count()-1])
        translate(pins_8p_base(-1, i)) rotate([0, 90, 0])
            cylinder(d=pins_8p_diameter_mm(), h=pins_8p_length_mm(), $fn=pins_8p_facets());
}
