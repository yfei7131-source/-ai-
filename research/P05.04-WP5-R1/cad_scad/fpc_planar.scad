// Developable material-coordinate FPC and hinge cassette | NOT FOR FAB.
use <fpc_material_generated.scad>

function fpc_pivot(side) = [2.20, side*64.95, -2.00];
function fpc_amplitude(angle) =
    let(i=angle/fpc_step(), lo=floor(i), hi=ceil(i), a=fpc_amplitudes())
    a[lo]+(i-lo)*(a[hi]-a[lo]);
function fpc_ring_point(i,j,angle,amp) =
    let(u=i/fpc_steps(), span=360-fpc_fixed_phi()+fpc_open_end_phi()-angle,
        phi=fpc_fixed_phi()+u*span, r=fpc_r()+amp*pow(sin(180*u),2),
        dr=amp*PI*sin(360*u), dp=r*span*PI/180,
        tx=dr*cos(phi)-dp*sin(phi), ty=dr*sin(phi)+dp*cos(phi),
        n=j<2?fpc_thickness()/2:-fpc_thickness()/2,
        w=(j==1 || j==2)?fpc_width()/2:-fpc_width()/2)
    [r*cos(phi)+n*ty/norm([tx,ty]),r*sin(phi)-n*tx/norm([tx,ty]),fpc_k()+w];

module fpc_hinge_frame(side,pivot=undef) {
    translate(is_undef(pivot)?fpc_pivot(side):pivot)
        rotate([fpc_cant(),0,0]) scale([1,side,1]) children();
}
module wp234_fpc(side,angle,pivot) {
    assert(angle>=0 && angle<=90);
    steps=fpc_steps();
    amp=fpc_amplitude(angle);
    faces=concat(
        [for(i=[0:steps-1],j=[0:3])
            let(a=4*i+j,b=4*i+(j+1)%4,c=a+4,d=b+4)
            each [[a,b,c],[b,d,c]]],
        [[0,2,1],[0,3,2],[4*steps,4*steps+1,4*steps+2],[4*steps,4*steps+2,4*steps+3]]);
    color("#C48124") fpc_hinge_frame(side,pivot)
        polyhedron([for(i=[0:steps],j=[0:3]) fpc_ring_point(i,j,angle,amp)],faces,convexity=14);
}
module wp234_cassette(side) {
    color("#334155") fpc_hinge_frame(side) difference() {
        union() {
            translate([0,0,-7.12]) cylinder(r=6.21,h=.29,$fn=120);
            translate([0,0,-7.00]) difference() {
                cylinder(r=6.21,h=2.56,$fn=120);
                translate([0,0,-.01]) cylinder(r=5.80,h=2.58,$fn=120);
            }
            translate([0,0,-7.0]) cylinder(r=1.32,h=4.87,$fn=80);
        }
                translate([0,0,-7.13]) cylinder(r=.607,h=5.07,$fn=72);
        translate([0,0,-7.14]) cylinder(r=.835,h=4.69,$fn=72);
        rotate([0,0,fpc_fixed_phi()]) translate([fpc_r(),0,fpc_k()])
            mirror([0,1,0]) for(y=[.16,.46])
                translate([-.15,y-.021,-1.592]) cube([.30,.152,.198]);
    }
}
module ribbon_clamp_jaws() {
    for(n=[-.265,.067])
        translate([n,-.12,-1.15]) cube([.198,.80,2.30]);
    translate([-.265,-.12,-1.32]) cube([.530,.80,.23]);
}
module wp234_fixed_anchor(side) {
    color("#CA8A04") fpc_hinge_frame(side)
        rotate([0,0,fpc_fixed_phi()]) translate([fpc_r(),0,fpc_k()])
            mirror([0,1,0]) union() {
                ribbon_clamp_jaws();
                translate([-.18,.10,-1.425]) cube([.36,.52,.245]);
                // Two integral locating keys lead into the cassette floor.
                for(y=[.16,.46]) translate([-.13,y,-1.572]) cube([.26,.11,.164]);
            }
}
module wp234_moving_anchor(side) {
    color("#CA8A04") fpc_hinge_frame(side)
        rotate([0,0,fpc_open_end_phi()]) translate([fpc_r(),0,fpc_k()])
            union() {
                ribbon_clamp_jaws();
                translate([-.265,.51,-1.12]) cube([.53,.20,2.38]);
                hull() {
                    translate([.01,.49,1.07]) cube([.38,.22,.28]);
                    translate([.64,.36,2.34]) cube([.42,.35,.24]);
                }
                translate([.64,.36,2.42]) cube([.62,.35,.20]);
            }
}

module wp234_moving_rebate(side) {
    fpc_hinge_frame(side) rotate([0,0,fpc_open_end_phi()]) translate([fpc_r(),0,fpc_k()])
        translate([.45,.29,2.17]) cube([.90,.48,.56]);
}
module wp234_pin(pivot,cant_deg) {
    color("#D1D5DB") translate(pivot) rotate([-cant_deg,0,0]) union() {
        translate([0,0,-2.512]) cylinder(d=1.00,h=4.412,$fn=48);
        translate([0,0,-2.608]) cylinder(d=1.52,h=.147,$fn=48);
    }
}