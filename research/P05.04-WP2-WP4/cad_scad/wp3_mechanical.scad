// ZYD HALO P05.04 WP3 candidate mechanical CAD. mm/deg; NOT FOR FAB.
use <interfaces.scad>

// Front/rear joint: remove only the last inner corner of the front components.
function seam_start_x() = 86.02;
function seam_end_x() = 86.20;
function seam_inner_y() = 65.25;
function seam_edge_relief() = 0.12;
module seam_corner(is_cover) {
    y = seam_inner_y();
    // Three vertices on the design, then cutter overrun outside the stock.
    translate([0,0,-5.0]) linear_extrude(10)
        polygon(is_cover
            ? [[seam_start_x(),y],[seam_end_x()+.2,y],[seam_end_x()+.2,y-.25],[seam_end_x(),y-.12]]
            : [[seam_start_x(),y],[seam_end_x()+.2,y],[seam_end_x()+.2,y+.25],[seam_end_x(),y+.12]]);
}

// Lid static seal. Rounded rectangle centerline, seal land and a continuous groove.
function lid_seating_y() = 65.25;
function lid_groove_depth() = .465;
function lid_groove_width() = .790;
function lid_gasket_cs() = .600;
function lid_seal_x_bounds() = [14.55,81.80];
function lid_seal_z_limit() = 3.81;
function lid_seal_radius() = 1.60;
function lid_seal_land_width() = 1.82;
function lid_gasket_width_assembled() =
    lid_groove_depth() + PI*(pow(lid_gasket_cs(),2)-pow(lid_groove_depth(),2))/(4*lid_groove_depth());
function latch_locations() = [27.2, 60.2];
function latch_z_start() = -3.05;

module rounded_xz(offset_mm) {
    xb = lid_seal_x_bounds();
    z = lid_seal_z_limit();
    r = lid_seal_radius();
    translate([xb[0]+r, -z+r]) offset(r+offset_mm, $fn=40)
        square([xb[1]-xb[0]-2*r,2*(z-r)]);
}
module seal_band_2d(width) {
    difference() { rounded_xz(width/2); rounded_xz(-width/2); }
}
module project_xz(y_start, depth) {
    multmatrix([[1,0,0,0],[0,0,1,y_start],[0,1,0,0],[0,0,0,1]])
        linear_extrude(depth) children();
}
module snap_pocket(x) {
    translate([x-.070,64.98,latch_z_start()-.060]) cube([4.14,.335,.77]);
}
module wp3_shell(side) {
    color("#2B2F36") scale([1,side,1]) difference() {
        union() {
            // Existing external envelope and wall thickness. The flange is a local insert land.
            translate([5.20,71.15,-4.80]) cube([81,.85,9.60]);
            translate([5.20,65.25,3.95]) cube([81,5.90,.85]);
            translate([5.20,65.25,-4.80]) cube([81,5.90,.85]);
            project_xz(lid_seating_y(),1.62) seal_band_2d(lid_seal_land_width());
            for(x=latch_locations())
                translate([x+2.85,65.70,-4.10]) cube([1.41,1.16,1.71]);
        }
        project_xz(lid_seating_y()-.04,lid_groove_depth()+.04) seal_band_2d(lid_groove_width());
        for(x=latch_locations())
            translate([x-.07,65.24,latch_z_start()-.060]) cube([4.14,.964,.77]);
        translate([5.10,65.19,3.85]) cube([3.06,4.28,1.02]);
        // Left only: the unchanged same-cant axis sweeps the fixed stop into this top ledge.
        // Native intersection was x=5.20..6.78, y=69.47..70.84; keep the outer wall intact.
        if(side<0) translate([5.10,69.37,3.84]) cube([1.87,1.64,1.04]);
        seam_corner(false);
    }
}
module wp3_lid(side) {
    color("#3F4652") scale([1,side,1]) difference() {
        translate([5.20,64.40,-4.80]) cube([81,.85,9.60]);
        seam_corner(true);
        for(x=latch_locations()) snap_pocket(x);
        // Open-stop swing pocket in the unsealed nose. The sealing land begins aft of x=13.64.
        translate([5.10,64.37,-2.12]) cube([3.05,.93,6.98]);
    }
}
module wp3_latch(side) {
    color("#64748B") scale([1,side,1]) for(x=latch_locations())
        translate([x,0,latch_z_start()]) linear_extrude(.64)
            polygon([[0,65.040],[2.74,65.040],[3.00,65.570],[4.0,65.700],
                     [4.0,66.080],[3.62,66.125],[3.00,65.805],[2.65,65.290],[0,65.290]]);
}
function gasket_path() =
    let(xb=lid_seal_x_bounds(),z=lid_seal_z_limit(),r=lid_seal_radius(),
        c=[[xb[1]-r,z-r],[xb[0]+r,z-r],[xb[0]+r,-z+r],[xb[1]-r,-z+r]])
    [for(j=[0:3],k=[0:10])
        let(a=90*j+9*k)
        [c[j][0]+r*cos(a),c[j][1]+r*sin(a),cos(a),sin(a)]];
function gasket_section(assembled) =
    let(height=assembled?lid_groove_depth():lid_gasket_cs(),
        rad=height/2,
        flat=assembled?(lid_gasket_width_assembled()-height)/2:0)
    assembled
        ? concat([for(i=[0:10]) [flat+rad*cos(-90+i*18),rad*sin(-90+i*18)]],
                 [for(i=[0:10]) [-flat+rad*cos(90+i*18),rad*sin(90+i*18)]])
        : [for(i=[0:23]) [rad*cos(i*15),rad*sin(i*15)]];
module wp3_lid_gasket(side,assembled=true) {
    path=gasket_path();
    sec=gasket_section(assembled);
    n=len(path);
    m=len(sec);
    y_c=lid_seating_y()+lid_groove_depth()/2;
    // The sealed state uses a constant section-area stadium. No material law is implied.
    points=[for(q=path,s=sec) [q[0]+q[2]*s[0],y_c+s[1],q[1]+q[3]*s[0]]];
    faces=[for(i=[0:n-1],j=[0:m-1])
        let(a=i*m+j,b=i*m+(j+1)%m,c=((i+1)%n)*m+j,d=((i+1)%n)*m+(j+1)%m)
        each [[c,b,a],[c,d,b]]];
    color("#06B6D4") scale([1,side,1]) polyhedron(points,faces,convexity=12);
}

// Canted-axis stop system. Nominal lockout faces are radial planes at -16 and -124 deg.
function stop_nose_span() = [3.25,5.85];
function stop_rotor_angles() = [-34,-16];
function stop_open_angles() = [-16,24];
function stop_closed_angles() = [-150,-124];
function stop_rotor_z() = [4.78,6.48];
function stop_fixed_z() = [4.73,6.53];
function stop_carrier_z() = [6.63,8.93];
function stop_rotor_root_size() = [3.20,2.45];
function stop_fixed_root_size() = [3.26,2.45];
function stop_rotor_root_start() = .12;
function stop_fixed_root_start() = 1.20;

module annular_sector(r0,r1,a0,a1,z0,z1) {
    segments=max(1,ceil((a1-a0)/5));
    p=[for(i=[0:segments]) let(a=a0+(a1-a0)*i/segments) [r1*cos(a),r1*sin(a)]];
    q=[for(i=[segments:-1:0]) let(a=a0+(a1-a0)*i/segments) [r0*cos(a),r0*sin(a)]];
    translate([0,0,z0]) linear_extrude(z1-z0) polygon(concat(p,q));
}
module wp3_stop_rotor() {
    az=stop_rotor_angles();
    zs=stop_rotor_z();
    rs=stop_nose_span();
    // A stock web on the moving ear transmits the radial stop face load into the leaf.
    annular_sector(rs[0]-.12,rs[1],az[0],az[1],zs[0],zs[1]);
    annular_sector(.55,rs[0]+.28,az[0]+.36,az[1]-.40,zs[0],zs[1]);
    annular_sector(1.11,2.85,-31,38,zs[0]-.34,zs[1]);
    // The shoulder has a two-stage underside gusset, below the opposing stop.
    annular_sector(1.49,4.84,-41,31,3.05,4.61);
    annular_sector(2.40,4.80,-33.55,-16.45,4.53,5.06);
    // Upright on the moving side of the bearing. Root overmould recess remains at the original location.
    d=stop_rotor_root_size();
    translate([1.37,-.47,stop_rotor_root_start()]) cube([d.x,d.y,zs[0]-.165-stop_rotor_root_start()]);
}
module wp3_stop(side,pivot,cant) {
    z=stop_fixed_z();
    s=stop_carrier_z();
    r=stop_nose_span();
    color("#4B5563") translate(pivot) rotate([-cant,0,0]) scale([1,side,1]) difference() {
        union() {
            translate([0,0,s[0]]) cylinder(r=2.18,h=s[1]-s[0],$fn=48);
            d=stop_fixed_root_size();
            translate([-3.84,-.97,stop_fixed_root_start()])
                cube([d.x,d.y,s[1]-stop_fixed_root_start()]);
            annular_sector(1.36,5.90,-163,39,s[0]+.06,s[1]);
            translate([-1.58,-.56,6.67]) cube([2.74,1.8,2.20]);
            for(a=[stop_open_angles(),stop_closed_angles()]) {
                annular_sector(r[0],r[1],a[0],a[1],z[0],s[1]-.03);
                // Continues beneath the moving central ear, leaving the active radial faces straight.
                annular_sector(1.48,r[1]-.06,a[0]+.21,a[1]-.21,s[0],s[1]);
            }
            // Fixed-leaf key. Captured beneath the WP1 lower hinge mounting contact.
            translate([-2.21,.18,1.20]) cube([1.62,1.52,1.08]);
        }
        // Key foot clears the bearing ear and its bored radial land.
        translate([0,0,1.05]) cylinder(r=1.33,h=1.28,$fn=48);
        // Local anti-pinch relief behind the closed-stop face (STL witness at 89 degrees).
        translate([-.86,-1.025,4.63]) cube([.36,.30,1.98]);
        translate([0,0,s[0]-.1]) cylinder(d=1.07,h=s[1]-s[0]+.20,$fn=48);
    }
}

// Fixed-leaf mortise for the raised stator foot. Bore land stays in the protected cylinder.
module stator_key_mortise(side,pivot,cant) {
    translate(pivot) rotate([-cant,0,0]) scale([1,side,1]) difference() {
        union() {
            translate([-3.89,-1.02,1.16]) cube([3.36,2.55,1.22]);
            translate([-2.26,.13,1.16]) cube([1.72,1.62,1.22]);
        }
        translate([0,0,1.08]) cylinder(r=1.30,h=1.43,$fn=48);
    }
}

// Guide clearance sits outside the preserved x=83.20..87.45, z=+-3.00 connector envelope.
module guide_seat_relief(side) {
    for(z=[-3.55,3.55])
        translate([86.16,side*66.60,z]) rotate([0,90,0])
            cylinder(d=1.00,h=1.60,$fn=32);
}

// At the A0 rear mechanical joint, the front face meets the rear battery cover.
module tail_entry_corner(is_cover) {
    y=65.25;
    translate([0,0,-11]) linear_extrude(17)
        polygon(is_cover
            ? [[120.00,y+.02],[120.42,y+.02],[120.20,y-.12],[120.00,y-.27]]
            : [[120.00,y-.02],[120.42,y-.02],[120.20,y+.12],[120.00,y+.27]]);
}
