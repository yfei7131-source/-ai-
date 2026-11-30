// Positive CNC Z-direction guide. Riser starts aft of the sealing plane.
module r1_zlead(side) {
    color("#64748B") scale([1,side,1]) for(z=[-1,1])
        translate([0,68.2,0]) scale([1,1,z]) union(){
            hull(){
                translate([85.47,-.82,2.55]) cube([.10,1.64,.14]);
                translate([86.16,-.82,2.56]) cube([.08,1.64,.17]);
            }
            hull(){
                translate([86.218,-.82,2.56]) cube([.07,1.64,.17]);
                translate([86.30,-.90,2.72]) cube([.11,1.80,.35]);
            }
        }
}
