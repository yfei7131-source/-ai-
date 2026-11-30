// Panel-machined H900 stop web and larger captive thrust pad.
use <wp3_mechanical.scad>
use <wp5_neck.scad>
use <wp5_clearances.scad>
use <wp4_interface.scad>
use <r2_parameters.scad>

module r2_stop(side,pivot,cant) {
    difference() {
        union() {
            wp5_stator(side,pivot,cant);
            translate(pivot) rotate([-cant,0,0]) scale([1,side,1]) {
                rr=r2_stop_web_r();
                zz=r2_stop_web_z();
                for(sector=[r2_stop_web_open(),r2_stop_web_closed()])
                    annular_sector(rr[0],rr[1],sector[0],sector[1],zz[0],zz[1]);
            }
        }
        translate(pivot) rotate([-cant,0,0]) scale([1,side,1]) {
            annular_sector(2.9,6.12,-16.04,-16+r2_stop_open_reserve(),4.70,6.56);
            annular_sector(2.9,6.12,-124-r2_stop_fold_reserve(),-123.96,4.70,6.56);
            translate([-.70,-1.13,1.10]) cube([.15,.56,5.50]);
        }
        translate([-4.25,side<0?-73:65.23,-4.3])
            cube([4.25+wp5_optical_relief_x(),7.77,13]);
    }
}
module r2_keeper(side) {
    y=r2_screw_axis()[0];
    z=r2_screw_axis()[1];
    color("#9CA3AF") scale([1,side,1]) union() {
        wp5_keeper(1);
        difference() {
            union() {
                translate([85.73,72.45,1.21]) cube([.37,.42,1.21]);
                translate([85.81,72.55,1.94]) cube([2.32,.43,.46]);
                translate([87.76,72.72,1.94]) cube([1.03,2.30,.54]);
                x_cylinder(87.74,y,z,1.94,r2_keeper_end_x()-87.74,32);
            }
            x_cylinder(87.71,y,z,1.42,r2_counterbore_end_x()-87.71,32);
            x_cylinder(r2_counterbore_end_x()-.03,y,z,1.13,r2_keeper_end_x()-r2_counterbore_end_x()+.08,32);
        }
    }
}
module r2_adjuster(side) {
    x=r2_screw_front();
    y=r2_screw_axis()[0];
    z=r2_screw_axis()[1];
    color("#C4CBD1") scale([1,side,1]) difference() {
        union() {
            x_cylinder(x,y,z,r2_screw_foot_d(),.18,32);
            x_cylinder(x+.15,y,z,.88,r2_screw_head_x()+.045-x-.15,32);
            x_cylinder(r2_screw_head_x(),y,z,1.47,.27,32);
        }
        x_cylinder(r2_screw_head_x()+.11,y,z,.67,.18,6);
    }
}
