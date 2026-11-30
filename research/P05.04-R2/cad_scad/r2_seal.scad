// Rear port axial face seal with reinforced collar | NOT FOR FAB / NOT FROZEN.
use <wp4_interface.scad>
use <r2_parameters.scad>

module r2_gland_band(w) {
    section = r2_gland_yz();
    radius = r2_gland_radius();
    difference() {
        yz_round(section[0]+w,section[1]+w,radius+w/2);
        yz_round(section[0]-w,section[1]-w,radius-w/2);
    }
}
module r2_collar(x,h) {
    section = r2_collar_yz();
    port_section(x,h) yz_round(section[0],section[1],1.10);
}
module r2_carrier(side) {
    color("#465266") scale([1,side,1]) difference() {
        union() {
            port_section(82.87,r2_face_x()-82.87) yz_round(5.54,7.70,1.08);
            port_section(82.87,.34) yz_round(5.60,7.74,1.10);
            r2_collar(85.30,r2_face_x()-85.30);
        }
        section = r2_header_mouth();
        port_section(port_seat(),3.025) yz_round(section[0],section[1],.10);
        for(p=port_grid()) x_cylinder(82.84,p[1],p[2],contact_foot_d()+.08,.40);
        port_section(r2_face_x()-r2_gland_depth(),r2_gland_depth()+.025)
            r2_gland_band(r2_gland_width());
    }
}
module r2_seal(side,draw=0) {
    depth = r2_gland_depth();
    height = min(r2_ring_cs(),depth+max(0,draw));
    width = PI*pow(r2_ring_cs(),2)/(4*height);
    color("#0891B2") scale([1,side,1])
        port_section(r2_face_x()-depth,height) r2_gland_band(width);
}
// The separate hard collar takes over the last 0.9 mm of the front shell.
// Full short shoulders avoid leaving thin unsupported lips at the corner of the stock.
module r2_front_relief() {
    translate([85.285,-78,-5.2]) cube([.95,156,10.4]);
}
module r2_leg_relief() {
    translate([86.175,-78,-5.2]) cube([.445,156,10.4]);
}
