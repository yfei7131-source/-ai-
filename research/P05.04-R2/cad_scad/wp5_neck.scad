// Axially exchanged target inserts and positive mechanical keeper release | NOT FOR FAB.
use <wp4_interface.scad>

function wp5_lock_lift() = 2.35;

module wp5_latch_guide(side) {
    color("#566477") scale([1,side,1]) difference() {
        union() {
            translate([84.24,71.79,.64]) cube([1.58,.37,1.09]);
            translate([84.34,72.01,.64]) cube([1.27,.62,3.84]);
        }
        // Through release window and covered travel limits.
        translate([84.48,72.085,.67]) cube([.78,.384,3.64]);
        translate([85.22,72.085,.70]) cube([.73,.384,3.55]);
    }
}
module wp5_keeper(side) {
    color("#ADB5BF") scale([1,side,1]) union() {
        translate([84.53,72.126,.735]) cube([.65,.302,1.13]);
        translate([85.10,72.127,.76]) cube([3.16,.303,.86]);
        translate([85.69,72.39,.86]) cube([.39,.56,.67]);
        translate([0,0,.76]) linear_extrude(.86)
            polygon([[86.67,72.405],[87.50,72.405],[87.28,73.07],[86.78,73.07]]);
    }
}
module wp5_band_flange(side) {
    difference() {
        target_flange(side,true);
        scale([1,side,1]) {
            // The release channel opens up, while the axial stop faces stay at the notch.
            translate([86.305,72.045,.695]) cube([2.065,.515,1.36]);
            translate([86.605,72.435,.695]) cube([1.051,.745,1.36]);
        }
    }
}
module wp5_seal(side,draw=0) {
    depth=port_gland_depth();
    height=min(port_gasket_cs(),depth+max(0,draw));
    width=PI*pow(port_gasket_cs(),2)/(4*height);
    color("#0891B2") scale([1,side,1])
        port_section(port_face()-depth,height) port_band_2d(width);
}
