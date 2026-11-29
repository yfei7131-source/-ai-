// WP2 C2 cubic trajectory, independent anchors and actual rectangular ribbon. NOT FOR FAB.
use <interfaces.scad>
use <fpc_generated.scad>

function wp23_fpc_sum(P,w,i=0) =
    i>=len(w)?[0,0,0]:P[w[i][0]]*w[i][1]+wp23_fpc_sum(P,w,i+1);
function wp23_angle_bracket(a,tab,i=0) =
    i>=len(tab)-2 || a<=tab[i+1]?i:wp23_angle_bracket(a,tab,i+1);
function wp23_interpolated(Ps,a) =
    let(tab=wp23_fpc_degrees(), i=wp23_angle_bracket(a,tab),
        u=(a-tab[i])/(tab[i+1]-tab[i]))
    [for(j=[0:len(Ps[i])-1]) Ps[i][j]*(1-u)+Ps[i+1][j]*u];

function wp23_fpc_t0(s) = s>0?wp23_fpc_fixed_tangent_R():wp23_fpc_fixed_tangent_L();
function wp23_fpc_t1(s) = s>0?wp23_fpc_moving_tangent_open_R():wp23_fpc_moving_tangent_open_L();
function wp23_fpc_pivot(s) = s>0?wp23_fpc_pivot_mm_R():wp23_fpc_pivot_mm_L();
function wp23_fpc_anchor_p(s,moving=false) =
    moving ? (s>0 ? wp23_fpc_moving_anchor_open_mm_R() : wp23_fpc_moving_anchor_open_mm_L())
           : (s>0 ? wp23_fpc_fixed_anchor_mm_R() : wp23_fpc_fixed_anchor_mm_L());

function wp23_fpc_poly(s,ang,pivot,axis) =
    assert(abs(ang)<=90.0001,"FPC solution domain is 0 to 90 degrees")
    assert(norm(pivot-wp23_fpc_pivot(s))<.0001
           && norm(axis-hinge_axis(-6.5))<.0001,"FPC datum revision needs re-solve")
    let(all=wp23_interpolated(s>0?wp23_fpc_control_points_mm_R():wp23_fpc_control_points_mm_L(),abs(ang)),
        n=len(all), p0=wp23_fpc_anchor_p(s), pm=wp23_fpc_anchor_p(s,true),
        pe=pivot+fpc_rotate(pm-pivot,ang,axis),
        p1=p0+wp23_fpc_t0(s)*norm(all[1]-all[0]),
        p2=pe-fpc_rotate(wp23_fpc_t1(s),ang,axis)*norm(all[n-1]-all[n-2]))
    concat([p0,p1],[for(j=[2:n-3]) all[j]],[p2,pe]);

module wp23_ribbon(s,ang,pivot,axis) {
    P=wp23_fpc_poly(s,ang,pivot,axis);
    basis=wp23_fpc_basis();
    derivative=wp23_fpc_derivative();
    M=wp23_fpc_steps();
    width=wp23_fpc_width();
    thickness=wp23_fpc_thickness();
    w0=[0,s,0];
    w1=fpc_rotate(w0,ang,axis);
    pts=[for(i=[0:M],j=[0:3])
         let(v=wp23_fpc_sum(P,derivative[i]), t=v/norm(v),
             ref=w0*(1-i/M)+w1*(i/M), p=ref-t*(ref*t),
             w=p/norm(p), n=cross(t,w),
             p0=wp23_fpc_sum(P,basis[i]),
             a=(j==0||j==3)?-width/2:width/2,
             b=j<2?-thickness/2:thickness/2)
         p0+w*a+n*b];
    sides=[for(i=[0:M-1],j=[0:3])
           let(a=4*i+j,b=4*i+(j+1)%4,c=a+4,d=b+4)
           each [[c,b,a],[c,d,b]]];
    ends=[[0,1,2],[0,2,3],[4*M+2,4*M+1,4*M],[4*M+3,4*M+2,4*M]];
    color("#F59E0B") polyhedron(pts,concat(sides,ends),convexity=12);
}

module wp23_anchor(side,moving=false) {
    p=wp23_fpc_anchor_p(side,moving);
    d=moving?wp23_fpc_t1(side):-wp23_fpc_t0(side);
    w=[0,side,0];
    n=cross(d,w);
    // Free flex datum is the jaw exit plane. Clearance around the 2.00 x 0.12 ribbon.
    module jaw_coordinates() {
        multmatrix([[w.x,n.x,d.x,p.x],[w.y,n.y,d.y,p.y],[w.z,n.z,d.z,p.z],[0,0,0,1]]) children();
    }
    color("#D97706") union() {
        jaw_coordinates() difference() {
            translate([-1.21,-.32,.055]) cube([2.42,.64,1.12]);
            translate([-1.025,-.080,0]) cube([2.05,.16,.72]);
        }
        // Outer-side support rail away from the ribbon swept corridor.
        h=moving?1.70:1.66;
        x=moving?8.72:2.27;
        y=abs(p.y);
        scale([1,side,1]) translate([x-.28,y+.88,h]) cube([.62,71.06-y-.88,.22]);
    }
}
