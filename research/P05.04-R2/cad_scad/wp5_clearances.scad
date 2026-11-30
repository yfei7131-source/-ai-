// WP5 localized mechanical changes. mm | NOT FOR FAB.
use <wp3_mechanical.scad>
use <fpc_planar.scad>
use <fpc_material_generated.scad>

function wp5_anchor_half_opening() = .495;
function wp5_bridge_top() = -1.336;
function wp5_mic_y() = 67.04;
function wp5_thermal_liner_y() = 67.35;
function wp5_a0_speaker_y() = 67.07;
function wp5_optical_relief_x() = -.84;

module wp5_bosses(side) {
    color("#94A3B8") scale([1,side,1]) union() {
        translate([10.40,65.45,2.10]) cube([1.40,5.60,1.55]);
        difference() {
            translate([73.80,65.45,2.10]) cube([1.20,5.60,1.55]);
            // Keep the uninterrupted gasket land and the existing inboard screw datum.
            translate([73.77,65.38,2.790]) cube([1.26,1.64,1.02]);
        }
    }
}
module wp5_stator(side,pivot,cant) {
    difference() {
        wp3_stop(side,pivot,cant);
        // A flat relief on the rear plate clears the original JBD package and mount.
        // The keyed foot and both contact faces remain in the original datums.
        translate([-4.25,side<0?-73:65.23,-4.3])
            cube([4.25+wp5_optical_relief_x(),7.77,13]);
    }
}
module wp5_mic(side,x) {
    color("#9333EA") scale([1,side,1])
        translate([x,wp5_mic_y(),-3.50]) cube([3.50,.98,2.65]);
}
module wp5_thermal_liner(side) {
    color("#0EA5E9") scale([1,side,1]) difference() {
        translate([14.20,wp5_thermal_liner_y(),-3.40]) cube([38,.50,6.80]);
        // Local passages for the translated PDM mic bodies, keeping the thermal liner continuous.
        for(x=side>0?[13.70,47.20]:[13.70])
            hull() for(xx=[x-.065,x+3.565],zz=[-3.53,-.785])
                translate([xx,67.21,zz]) rotate([-90,0,0]) cylinder(r=.105,h=.83,$fn=24);
    }
}
module wp5_a0_speaker(side) {
    color("#7C3AED") scale([1,side,1])
        translate([55.70,wp5_a0_speaker_y(),-3.00]) cube([15,2.80,6.00]);
}
module wp5_anchor_jaws() {
    opening=wp5_anchor_half_opening();
    top=wp5_bridge_top();
    // Free entrance for the flex. The adhesive landing sits beyond the flex endpoint.
    for(n=[-opening-.179,opening]) {
        translate([n,-.12,-1.37]) cube([.179,.80,2.52]);
    }
    // Bridge behind the dynamic entrance; the dynamic strip seats beyond the jaws.
    translate([-opening-.179,.44,-1.387])
        cube([2*(opening+.179),.24,top+1.387]);
}
module wp5_fixed_anchor(side) {
    color("#CA8A04") fpc_hinge_frame(side)
        rotate([0,0,fpc_fixed_phi()]) translate([fpc_r(),0,fpc_k()])
        mirror([0,1,0]) union() {
            wp5_anchor_jaws();
            translate([-.18,.25,-1.425]) cube([.36,.37,.088]);
            for(y=[.16,.46]) translate([-.13,y,-1.572]) cube([.26,.11,.164]);
            translate([-.42,.445,-1.38]) cube([.84,.215,.31]);
        }
}
module wp5_moving_anchor(side) {
    color("#CA8A04") fpc_hinge_frame(side)
        rotate([0,0,fpc_open_end_phi()]) translate([fpc_r(),0,fpc_k()])
        union() {
            wp5_anchor_jaws();
            translate([-.49,.51,-1.38]) cube([.98,.20,2.65]);
            hull() {
                translate([.01,.49,1.07]) cube([.38,.22,.28]);
                translate([.64,.36,2.34]) cube([.42,.35,.24]);
            }
            translate([.64,.36,2.42]) cube([.62,.35,.20]);
        }
}
