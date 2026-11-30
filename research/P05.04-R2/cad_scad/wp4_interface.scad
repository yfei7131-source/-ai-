// Mill-Max 855-22-008-30-004101 and coupled mechanical stack | mm | NOT FOR FAB.
// Datasheet drawing 4127768. X follows insertion, Y/Z follow the 2x4 row/column array.
function port_seat() = 83.20;
function port_face() = 86.20;
function port_yz() = [68.2, 0];
function header_yz() = [3.048, 5.461];
function header_insulator_x() = 1.905;
function contact_pitch() = 1.27;
function contact_free_height() = 4.2164;
function contact_full_height() = 3.2004;
function contact_work_height() = 3.7364;
function contact_barrel_d() = 1.0668;
function contact_foot_d() = .6858;
function contact_collar_d() = 1.0922;
function contact_tip_d() = .4826;
function target_pad_d() = 1.0668;
function port_target_x() = port_seat()+contact_work_height();
function det_recess() = .060;
function port_gland_width() = .776;
function port_gland_depth() = .465;
function port_gasket_cs() = .600;
function port_gland_centerline_yz() = [4.26,6.59];
function port_guide_datum() = [66.60,3.55];
function port_fastener_slot() = [84.17,71.73,.58];
function port_target_width() = 5.34;
function port_target_z() = 7.56;
function port_stock_target_axial() = 2.4638;
function cell_envelope() = [30.5,42,5.4];
function cell_datum() = [175.35,-21,-8.90];
function rear_arm_path() = [[87.16,73.78,-.92],[88.55,76.04,-.92],
    [96,77.04,-1.20],[113,76.85,-2.35],[132,74.85,-4.25],
    [149.5,76.0,-5.70],[153.6,74.7,-6.40],[159.7,65.0,-6.40],[164,51.5,-6.40],
    [170.8,38.0,-6.40],[177.0,26.0,-6.40],[180,21.8,-6.40]];
function port_grid() = [for(row=[0:1],column=[0:3])
    [4*row+column+1, port_yz()[0]+(row-.5)*contact_pitch(), (column-1.5)*contact_pitch()]];

module x_cylinder(x,y,z,d,h,n=48) {
    translate([x,y,z]) rotate([0,90,0]) cylinder(d=d,h=h,$fn=n);
}
module port_section(x,h) {
    multmatrix([[0,0,1,x],[1,0,0,port_yz()[0]],[0,1,0,0],[0,0,0,1]])
        linear_extrude(h) children();
}
module yz_round(w,h,r) {
    offset(r,$fn=48) square([w-2*r,h-2*r],center=true);
}
module port_band_2d(w) {
    yz=port_gland_centerline_yz();
    difference() {
        yz_round(yz[0]+w,yz[1]+w,.84+w/2);
        yz_round(yz[0]-w,yz[1]-w,.84-w/2);
    }
}
module rear_latch_rebate() {
    translate(port_fastener_slot()) cube([1.73,.31,1.22]);
}
module rear_tab_clearance() {
    translate([86.19,70.98,-1.87]) cube([1.49,1.11,1.94]);
}
module wp234_header(side) {
    color("#493D38") scale([1,side,1]) difference() {
        port_section(port_seat(),header_insulator_x())
            square(header_yz(),center=true);
        for(p=port_grid())
            x_cylinder(port_seat()-.02,p[1],p[2],contact_collar_d()+.028,
                       header_insulator_x()+.04);
    }
}
module working_contact(y,z,height) {
    x=port_seat();
    t=x+height;
    // A small flat crown is used to model the loaded contact patch, with a rounded lead-in.
    union() {
        x_cylinder(x,y,z,contact_foot_d(),.585);
        x_cylinder(x+.5588,y,z,contact_collar_d(),.174);
        x_cylinder(x+.7112,y,z,contact_barrel_d(),1.8788);
        x_cylinder(x+2.49,y,z,contact_tip_d(),t-(x+2.49)-.094);
        translate([t-.151,y,z]) rotate([0,90,0])
            cylinder(d1=contact_tip_d(),d2=.24,h=.151,$fn=48);
    }
}
module wp234_header_contacts(side,state="WORK",unseat_mm=0) {
    assert(state=="FREE" || state=="WORK" || state=="FULL");
    color("#D4A043") scale([1,side,1]) for(p=port_grid()) {
        nominal=state=="FREE"?contact_free_height():state=="WORK"?contact_work_height():contact_full_height();
        extra=state=="WORK" && p[0]==7?det_recess():0;
        working_contact(p[1],p[2],min(contact_free_height(),nominal+extra+max(unseat_mm,0)));
    }
}
module wp234_port_carrier(side) {
    color("#465266") scale([1,side,1]) difference() {
        union() {
            port_section(82.87,port_face()-82.87) yz_round(5.54,7.70,1.08);
            port_section(82.87,.34) yz_round(5.60,7.74,1.1);
        }
        port_section(83.20,3.02) yz_round(3.30,5.70,.10);
        for(p=port_grid()) x_cylinder(82.84,p[1],p[2],contact_foot_d()+.08,.40);
        port_section(port_face()-port_gland_depth(),port_gland_depth()+.025) port_band_2d(port_gland_width());

    }
}
module wp234_port_seal(side,assembled=true) {
    h=assembled?port_gland_depth():port_gasket_cs();
    // Area-equivalent rectangular sweep for gasket fit. The tolerance model uses the free circular section.
    w=PI*pow(port_gasket_cs(),2)/(4*h);
    color("#0891B2") scale([1,side,1])
        port_section(port_face()-port_gland_depth(),h) port_band_2d(w);
}
module wp234_port_latch(side) {
    color("#A3ABB6") scale([1,side,1]) union() {
        translate([84.23,71.79,.64]) cube([1.60,.55,1.10]);
        translate([85.70,72.10,.76]) cube([2.56,.40,.86]);
        translate([0,0,.76]) linear_extrude(.86)
            polygon([[86.67,72.48],[87.50,72.48],[87.28,73.07],[86.78,73.07]]);
    }
}
module target_flange(side,band) {
    scale([1,side,1]) difference() {
        union() {
            port_section(port_face(),.55) yz_round(port_target_width(),port_target_z(),.95);
            port_section(port_face()+.53,port_target_x()+.627-(port_face()+.53))
                yz_round(3.90,6.08,.23);
            port_section(port_target_x()+.601,.099) yz_round(3.90,6.08,.23);
            if(band) {
                translate([86.36,70.17,-1.74]) cube([1.17,3.70,1.58]);
                translate([86.41,72.17,-1.74]) cube([1.12,1.70,3.48]);
                translate([86.41,73.30,.14]) cube([2.07,.70,1.62]);
                translate([87.53,72.12,.28]) cube([.95,1.80,1.48]);
            }
        }
        port_section(port_face()-.015,port_target_x()+.627-(port_face()-.015))
            yz_round(3.34,5.75,.13);
        port_section(port_target_x()+.627,.12) yz_round(3.00,5.32,.17);
        for(z=[-port_guide_datum()[1],port_guide_datum()[1]])
            x_cylinder(86.225,port_guide_datum()[0],z,.99,1.45);
        if(band) {
            translate([86.31,72.05,.70]) cube([2.06,.50,1.00]);
            translate([86.61,72.44,.70]) cube([1.04,.73,1.00]);
            translate([port_target_x()+.065,69.61,-1.43]) cube([.58,4.05,.89]);
            sweep_line([[87.55,73.47,-.95],[88.12,75.63,-.94]],.49,22);
        }
    }
}
module wp234_target_board(side,band=false) {
    x=port_target_x()+.115;
    color("#26605A") scale([1,side,1]) difference() {
        union() {
            port_section(x, .492) yz_round(3.18,5.56,.16);
            if(band) translate([x,69.35,-1.38]) cube([.44,4.21,.80]);
        }

    }
}
module wp234_target_pads(side) {
    color("#CB9F32") scale([1,side,1])
        for(p=port_grid()) {
            offset=p[0]==7?det_recess():0;
            x_cylinder(port_target_x()+offset,p[1],p[2],target_pad_d(),max(.115-offset,.028));
        }
}
module wp234_dark_target(side,band=false) {
    color("#53606A") scale([1,side,1])
        port_section(port_face()+.622,port_target_x()+.607-(port_face()+.622)) yz_round(3.18,5.53,.16);
}
module wp234_stock_target() {
    // Standard flat-pad comparison, from mating-family drawing; not used for assembly.
    scale([1,1,1]) difference() {
        port_section(port_target_x()+.13,port_stock_target_axial()-.13)
            square(header_yz(),center=true);
        for(p=port_grid())
            x_cylinder(port_target_x()+.12,p[1],p[2],.70,port_stock_target_axial());
    }
    for(p=port_grid()) x_cylinder(port_target_x(),p[1],p[2],target_pad_d(),.13);
}

module sweep_line(points,r,fn=22) {
    for(i=[0:len(points)-2]) hull() {
        translate(points[i]) sphere(r=r,$fn=fn);
        translate(points[i+1]) sphere(r=r,$fn=fn);
    }
}
module wp234_band_arm(side) {
    points=rear_arm_path();
    path=soft_path([for(i=[1:len(points)-1]) points[i]],2.45);
    color("#222D3B") scale([1,side,1]) difference() {
        tube_sweep(path,1.75,.94,24);
        sweep_line([[88.23,75.98,-.90],[89.61,76.20,-.96]],1.06,24);
        translate([174,18,-11.0]) cube([12,5.96,9.0]);
    }
}
module wp234_band_harness(side) {
    points=rear_arm_path();
    pigtail=[[87.64,73.58,-.95],[88.02,75.18,-.94],points[1]];
    main=concat([pigtail[2]], [for(i=[2:len(points)-1]) points[i]],
              [[187,22.04,-6.38],[206.60,22.04,-6.32],[209.58,18.2,-6.25],[215.7,10,-6.25]]);
    color("#324B5E") scale([1,side,1]) union() {
        tube_sweep(soft_path(pigtail,.34),.38,0,20);
        tube_sweep(soft_path(main,1.88),.63,0,24);
        translate(pigtail[2]) sphere(r=.44,$fn=24);
    }
}
module wp234_band_cell() {
    // Manufacturer's cycled maximum pouch envelope, with rounded pouch corners.
    color("#477B9C") translate(cell_datum()) linear_extrude(cell_envelope()[2])
        translate([1,1]) offset(1,$fn=32) square([cell_envelope()[0]-2,cell_envelope()[1]-2]);
}
function neck_board_holes() = [[209.25,-11.6],[222.8,-11.6],[209.25,11.6],[222.8,11.6]];
function neck_lid_holes() = [[174.36,-21.08],[174.36,21.08],[224.05,-20.22],[224.05,20.22]];
module xy_round(x0,x1,y,r) {
    translate([(x0+x1)/2,0]) offset(r,$fn=40) square([x1-x0-2*r,2*y-2*r],center=true);
}
module wp234_band_tray() {
    color("#364556") difference() {
        union() {
            translate([0,0,-10.45]) linear_extrude(8.00)
                xy_round(172.2,227.1,24.30,4.5);
        }
        translate([0,0,-9.38]) linear_extrude(7.00) xy_round(173.40,225.86,23.10,3.5);
        for(side=[-1,1])
            scale([1,side,1]) sweep_line([[170.8,38,-6.40],[177.0,26.0,-6.40],[180,21.8,-6.40]],1.91,32);
    }
    color("#364556") for(p=neck_board_holes())
        translate([p[0],p[1],-9.42]) difference() {
            cylinder(d=2.22,h=.89,$fn=32);
            translate([0,0,.12]) cylinder(d=.92,h=.90,$fn=32);
        }
    color("#364556") for(p=neck_lid_holes())
        translate([p[0],p[1],-9.42]) difference() {
            cylinder(d=2.30,h=6.68,$fn=32);
            translate([0,0,3.25]) cylinder(d=1.15,h=3.45,$fn=32);
        }
}
module wp234_band_lid() {
    color("#506176") difference() {
        translate([0,0,-2.41]) linear_extrude(.85) xy_round(172.25,227.05,24.25,4.5);
        for(p=neck_lid_holes()) translate([p[0],p[1],-2.44]) cylinder(d=1.30,h=.95,$fn=32);
    }
}
module wp234_band_protection_board() {
    // Mechanical board and holes only. Component/thermal and electrical proofs are separate gates.
    color("#197052") difference() {
        translate([0,0,-8.49]) linear_extrude(1.00) translate([207.65,-13.0])
            offset(.55,$fn=24) translate([.55,.55]) square([15.95,24.9]);
        for(p=neck_board_holes()) translate([p[0],p[1],-8.54]) cylinder(d=1.16,h=1.1,$fn=32);
    }
}
module wp234_band_board_envelopes() {
    color("#384150") for(body=[
        [212.0,-4.5,3.5,3.1,.88], [217.4,3.8,3.6,2.75,.88],
        [220.8,-6.8,2.15,3.02,1.43], [208.8,4.7,2.55,2.32,1.12]
    ]) translate([body[0],body[1],-7.46]) cube([body[2],body[3],body[4]]);
}
module wp234_band_cell_leads() {
    // Candidate wire service-loop routes, connected electrically in the inherited WP4 definition.
    for(sign=[-1,1]) color(sign>0?"#AB3828":"#252F3D")
        tube_sweep(soft_path([[206.21,sign*3.2,-6.45],[206.91,sign*3.2,-6.45],[207.25,sign*3.2,-5.05],
                              [207.25,sign*3.2,-2.99],[192.5,sign*3.2,-2.99],
                              [192.5,sign*8.55,-2.99],[214.1,sign*8.55,-2.99],
                              [219.4,sign*9.33,-6.25]],.94),.36,0,22,[1,1,1]);
}
module wp234_band_cell_support() {
    color("#798290") for(x=[176.6,190.1,203.9])
        translate([x,-19.7,-9.34]) cube([1.30,39.4,.41]);
}

function soft_path(points,c) =
    concat([points[0]], [for(i=[1:len(points)-2])
        let(p=points[i], d1=points[i-1]-p, d2=points[i+1]-p,
            a=p+d1*min(c,norm(d1)/3)/norm(d1), b=p+d2*min(c,norm(d2)/3)/norm(d2))
            for(j=[0:6])
                let(u=j/6) (1-u)*(1-u)*a+2*u*(1-u)*p+u*u*b
    ],[points[len(points)-1]]);
module wp234_band_cell_tabs() {
    color("#9A9EA0") for(side=[-1,1])
        translate([205.85,side*3.2-.36,-6.69]) cube([.36,.72,.48]);
}
module wp234_band_fasteners() {
    color("#ADB5BF") {
        for(p=neck_lid_holes()) translate([p[0],p[1],-5.2]) union() {
            cylinder(d=1.06,h=3.66,$fn=26);
            translate([0,0,3.64]) cylinder(d=2.00,h=.44,$fn=26);
        }
        for(p=neck_board_holes()) translate([p[0],p[1],-9.27]) union() {
            cylinder(d=.83,h=1.80,$fn=26);
            translate([0,0,1.78]) cylinder(d=1.65,h=.42,$fn=26);
        }
    }
}
function tube_ring(p,i,r,facets,reference) =
    let(start=max(0,i-1), end=min(len(p)-1,i+1),
        u=i==0?p[1]-p[0]:p[i]-p[start],
        v=i==len(p)-1?u:p[end]-p[i],
        t=u/norm(u)+v/norm(v), direction=t/norm(t),
        raw=cross(direction,reference), n=raw/norm(raw), b=cross(direction,n))
    [for(j=[0:facets-1])
        p[i]+r*(cos(j*360/facets)*n+sin(j*360/facets)*b)];
function ring_wall(n,m,inner=false) = [for(i=[0:n-2],j=[0:m-1])
    let(a=i*m+j,b=i*m+(j+1)%m,c=a+m,d=b+m,k=inner?n*m:0)
    each (inner?[[a+k,b+k,c+k],[b+k,d+k,c+k]]:[[a,c,b],[b,c,d]])];
module tube_sweep(path,ro,ri=0,m=24,ref=[0,0,1]) {
    n=len(path);
    rings=[for(i=[0:n-1]) each tube_ring(path,i,ro,m,ref)];
    if(ri==0)
        polyhedron(concat(rings,[path[0],path[n-1]]),
            concat(ring_wall(n,m),
                [for(j=[0:m-1]) each
                    [[n*m,j,(j+1)%m],
                     [n*m+1,(n-1)*m+(j+1)%m,(n-1)*m+j]]]),convexity=12);
    else
        polyhedron(concat(rings,[for(i=[0:n-1]) each tube_ring(path,i,ri,m,ref)]),
            concat(ring_wall(n,m),ring_wall(n,m,true),
                [for(j=[0:m-1])
                    let(a=j,b=(j+1)%m,k=n*m,z=(n-1)*m)
                    each [[a,b,a+k],[b,b+k,a+k],[a+z,a+z+k,b+z],[b+z,a+z+k,b+z+k]]]),
            convexity=12);
}