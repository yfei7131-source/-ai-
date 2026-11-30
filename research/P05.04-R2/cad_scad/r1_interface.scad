// WP5-R1 selective stop faces and captive axial adjuster | mm | NOT FOR FAB.
use <wp3_mechanical.scad>
use <wp5_clearances.scad>
use <wp5_neck.scad>
use <wp4_interface.scad>

function stop_reserve_deg() = .70;
function r1_recess() = .18;
function r1_pad_d() = 1.12;
function adjuster_range() = .70;
function screw_axis() = [74.88,2.92];
function screw_bearing_x() = 87.55;

module r1_stop(side,pivot,cant) {
    difference() {
        wp5_stator(side,pivot,cant);
        translate(pivot) rotate([-cant,0,0]) scale([1,side,1]) {
            annular_sector(2.9,6.12,-16.04,-16+stop_reserve_deg(),4.70,6.56);
            annular_sector(2.9,6.12,-124-stop_reserve_deg(),-123.96,4.70,6.56);
            translate([-.70,-1.13,1.10]) cube([.15,.56,5.50]);
        }
    }
}
module r1_keeper(side) {
    union() {
        wp5_keeper(side);
        color("#9CA3AF") scale([1,side,1]) difference() {
            union() {
                translate([85.73,72.45,1.21]) cube([.37,.42,1.21]);
                translate([85.81,72.55,1.94]) cube([2.32,.43,.46]);
                translate([87.76,72.72,1.94]) cube([.92,2.62,.46]);
                translate([87.72,74.24,2.22]) cube([.96,1.30,1.38]);
            }
            x_cylinder(87.66,screw_axis()[0],screw_axis()[1],1.12,1.16,32);
        }
    }
}
module r1_adjuster(side) {
    color("#C4CBD1") scale([1,side,1]) union() {
        x_cylinder(screw_bearing_x(),screw_axis()[0],screw_axis()[1],.88,1.80,32);
        x_cylinder(89.18,screw_axis()[0],screw_axis()[1],1.35,.32,32);
    }
}
module r1_pilot() {
    // Two opposed shoe shoulders along the carrier's existing rectangular datum.
    for(y=[-1,1]) {
        translate([86.21,68.2+y*1.59,-2.49]) cube([.17,.27,4.98],center=false);
        translate([85.47,68.2+y*1.41-.075,-1.48]) cube([.90,.15,2.96]);
        hull() {
            translate([86.24,68.2+y*1.41-.075,-1.48]) cube([.08,.15,2.96]);
            translate([86.30,68.2+y*1.67-.12,-1.62]) cube([.08,.24,3.24]);
        }
    }
}
module r1_flange(side,band) {
    union() {
        if(band) wp5_band_flange(side); else target_flange(side,false);
        color("#64748B") scale([1,side,1]) {
            r1_pilot();
            if(band) {
                translate([86.70,73.71,1.37]) cube([.85,1.59,.46]);
                translate([86.70,74.18,1.60]) cube([.85,1.21,1.92]);
            }
        }
    }
}
module r1_contacts(side,gap=0) {
    color("#D4A043") scale([1,side,1]) for(p=port_grid())
        working_contact(p[1],p[2],min(contact_free_height(),
                    contact_work_height()+(p[0]==7?r1_recess():0)+max(gap,0)));
}
module r1_target(side,band) {
    difference() {
        wp234_target_board(side,band);
        p=port_grid()[6];
        x_cylinder(port_target_x()+.10,side*p[1],p[2],1.15,.20);
    }
}
module r1_pads(side) {
    color("#CB9F32") scale([1,side,1]) for(p=port_grid())
        x_cylinder(port_target_x()+(p[0]==7?r1_recess():0),p[1],p[2],r1_pad_d(),p[0]==7?.114:.115);
}
