// R2 band target flex wing. Keep the full button trim space clear.
use <../r2_port.scad>
module part_PORT_BAND_TARGET_L() {
    difference() {
        r2_target(-1,true);
        scale([1,-1,1]) translate([86.49,69.34,-1.39]) cube([1.23,.136,.85]);
    }
}
