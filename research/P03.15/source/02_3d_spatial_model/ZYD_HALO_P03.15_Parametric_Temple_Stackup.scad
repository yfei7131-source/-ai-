// ============================================================================
// ZYD HALO Rev 3.0 (Route A) — P03.15 Editable Parametric 3D Spatial Model
// Resolves P03.14 7.2mm vs 7.4mm axis contradiction with strict XYZ definitions:
//   X = Longitudinal Temple Length  (84.0 mm)
//   Y = Vertical Temple Height      (9.6 mm -> houses 7.4 mm PCB)
//   Z = Horizontal Temple Thickness (7.6 mm -> houses 6.5 mm nom / 6.88 mm worst Z-stackup)
// ============================================================================
temple_X = 84.0;
temple_Y = 9.6;
temple_Z = 7.6;
wall_Y   = 0.85;
clr_Y    = 0.25;
pcb_Y    = temple_Y - 2*wall_Y - 2*clr_Y; // 7.4 mm
pcb1_X   = 42.0;
pcb2_X   = 41.0;
pcb_T    = 0.8;

// Z-Stackup Layers (mm)
z_outer_shell = 0.85;
z_pgs         = 0.04;
z_sf800       = 0.30;
z_emi         = 0.15;
z_top_cav     = 1.00;
z_bot_cav     = 0.65;
z_nasbis      = 0.50;
z_inner_shell = 0.85;

module temple_assembly(pcb_len, is_right=true) {
    // Outer shell (PA12-CF front + PA12-GF RF window on right tail)
    color("DimGray", 0.28) cube([is_right ? 38.0 : temple_X, temple_Y, temple_Z]);
    if (is_right) {
        color("DeepSkyBlue", 0.35) translate([38.0, 0, 0]) cube([14.0, temple_Y, temple_Z]); // PA12-GF RF window
        color("DimGray", 0.28) translate([52.0, 0, 0]) cube([temple_X - 52.0, temple_Y, temple_Z]);
    }
    // Rigid 8L HDI PCB standing vertically along Y inside Z-stackup
    z_pcb_start = z_outer_shell + z_pgs + z_sf800 + z_emi + z_top_cav;
    color("ForestGreen", 0.90)
        translate([10.0, wall_Y + clr_Y, z_pcb_start])
            cube([pcb_len, pcb_Y, pcb_T]);
    // NASBIS Aerogel Insulator on skin side
    color("Gold", 0.65)
        translate([10.0, wall_Y + clr_Y, z_pcb_start + pcb_T + z_bot_cav])
            cube([pcb_len, pcb_Y, z_nasbis]);
}

// Right Temple (PCB1: 42.0 x 7.4 x 0.8 mm)
temple_assembly(pcb1_X, true);
// Left Temple (PCB2: 41.0 x 7.4 x 0.8 mm)
translate([0, 22.0, 0]) temple_assembly(pcb2_X, false);
