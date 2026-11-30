// R2 registered mating face and individually settable stepped target buttons.
use <wp4_interface.scad>
use <wp5_neck.scad>
use <r2_parameters.scad>
use <r2_seal.scad>

function r2_normal_pad_x() = port_seat()+contact_free_height()-r2_working_stroke();
function r2_pad_x(i) = r2_normal_pad_x()+(i==7?r2_det_step():0);
function r2_calibrated_x(i,x) = is_undef(x) ? r2_pad_x(i) : x[i-1];

module r2_pilot() {
    pilot=r2_pilot_yz();
    opening=r2_pilot_hole();
    difference() {
        union() {
            hull() {
                port_section(r2_pilot_entry_x(),.025) yz_round(2.91,5.24,.17);
                port_section(85.62,.025) yz_round(pilot[0],pilot[1],.17);
            }
            port_section(85.63,.596) yz_round(pilot[0],pilot[1],.17);
            hull() {
                port_section(86.205,.025) yz_round(pilot[0],pilot[1],.17);
                port_section(86.407,.035) yz_round(3.90,6.08,.23);
            }
        }
        port_section(r2_pilot_entry_x()-.020,1.17) yz_round(opening[0],opening[1],.12);
    }
}
module r2_flange(side,band) {
    color("#64748B") scale([1,side,1]) union() {
        difference() {
            union() {
                if(band) wp5_band_flange(1); else target_flange(1,false);
                r2_collar(r2_face_x(),.36);
                port_section(87.44,.666) yz_round(3.98,6.18,.24);
                if(band) {
                    translate([86.70,73.70,1.36]) cube([.85,1.75,.49]);
                    translate([86.70,74.07,1.60]) cube([.85,1.52,2.05]);
                }
            }
            port_section(86.18,1.80) yz_round(3.36,5.78,.16);
            port_section(87.97,.17) yz_round(2.83,5.08,.16);
            for(z=[-3.55,3.55])
                x_cylinder(86.50,66.60,z,1.01,1.55);
            if(band)
                translate([87.39,69.51,-1.45]) cube([.60,4.15,.97]);
        }
        r2_pilot();
    }
}
module r2_header_contacts(side,gap=0) {
    color("#D4A043") scale([1,side,1]) for(p=port_grid())
        working_contact(p[1],p[2],min(contact_free_height(),r2_pad_x(p[0])-port_seat()+max(gap,0)));
}
module r2_target(side,band=false) {
    x=r2_target_board_x();
    color("#26605A") scale([1,side,1]) union() {
        port_section(x,.257) yz_round(3.17,5.54,.16);
        if(band) {
            // Keep the accepted cable-side trace wing and tie it to the new carrier.
            translate([port_target_x()+.115,69.35,-1.38]) cube([.44,4.21,.80]);
            translate([87.42,69.36,-1.36]) cube([.36,.27,.72]);
        }
    }
}
module r2_pads(side,xs=undef) {
    color("#CB9F32") scale([1,side,1]) for(p=port_grid()) {
        x=r2_calibrated_x(p[0],xs);
        lim=r2_pad_x_limits();
        assert(x>=lim[0] && x<=lim[1]);
        union() {
            x_cylinder(x,p[1],p[2],r2_pad_d(),r2_pad_h());
            x_cylinder(x+r2_pad_h()-.02,p[1],p[2],r2_pad_stem_d(),r2_target_board_x()-x-r2_pad_h()+.020);
        }
    }
}
module r2_leg_guide(side) {
    color("#94A3B8") for(z=[3.55,-3.55])
        x_cylinder(86.54,side*66.60,z,.80,1.21,24);
}
