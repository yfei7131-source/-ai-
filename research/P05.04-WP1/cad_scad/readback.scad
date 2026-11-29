// Evaluate the actual CAD library parameters for the WP1 machine-readable ICD.
include <params.scad>
use <interfaces.scad>
echo("WP1_PARAMETERS", "pivot_R_mm", PIVOT_R);
echo("WP1_PARAMETERS", "pivot_L_mm", PIVOT_L);
echo("WP1_PARAMETERS", "axis", HINGE_AXIS);
echo("WP1_PARAMETERS", "cant_deg", HINGE_CANT_DEG);
echo("WP1_PARAMETERS", "pin_diameter_mm", hinge_pin_diameter_mm());
echo("WP1_PARAMETERS", "pin_length_mm", hinge_pin_length_mm());
echo("WP1_PARAMETERS", "ear_od_mm", hinge_ear_od_mm());
echo("WP1_PARAMETERS", "bore_diameter_mm", hinge_bore_diameter_mm());
echo("WP1_PARAMETERS", "fixed_ear_axial_starts_mm", hinge_fixed_ear_starts_mm());
echo("WP1_PARAMETERS", "fixed_ear_length_mm", hinge_fixed_ear_length_mm());
echo("WP1_PARAMETERS", "moving_ear_length_mm", hinge_moving_ear_length_mm());
echo("WP1_PARAMETERS", "fixed_bore_cut_start_and_length_mm", hinge_fixed_bore_cut_mm());
echo("WP1_PARAMETERS", "moving_bore_cut_start_and_length_mm", hinge_moving_bore_cut_mm());
echo("WP1_PARAMETERS", "hinge_facets", hinge_facets());
echo("WP1_PARAMETERS", "fpc_segments", fpc_segments());
echo("WP1_PARAMETERS", "fpc_section_diameter_mm", fpc_section_diameter_mm());
echo("WP1_PARAMETERS", "fpc_section_z_base_mm", fpc_section_z_base_mm());
echo("WP1_PARAMETERS", "fpc_section_height_mm", fpc_section_height_mm());
echo("WP1_PARAMETERS", "fpc_section_facets", fpc_section_facets());
echo("WP1_PARAMETERS", "fpc_control_points_R_mm", fpc_controls(PIVOT_R, 1, HINGE_AXIS, -FOLD_ANGLE_R));
echo("WP1_PARAMETERS", "fpc_control_points_L_mm", fpc_controls(PIVOT_L, -1, HINGE_AXIS, FOLD_ANGLE_L));
echo("WP1_PARAMETERS", "8pin_count", pins_8p_count());
echo("WP1_PARAMETERS", "8pin_pitch_mm", pins_8p_pitch_mm());
echo("WP1_PARAMETERS", "8pin_diameter_mm", pins_8p_diameter_mm());
echo("WP1_PARAMETERS", "8pin_length_mm", pins_8p_length_mm());
echo("WP1_PARAMETERS", "8pin_axial_direction", [1, 0, 0]);
echo("WP1_PARAMETERS", "8pin_contact_bases_R_mm", [for (i = [0:pins_8p_count()-1]) pins_8p_base(1, i)]);
echo("WP1_PARAMETERS", "8pin_contact_bases_L_mm", [for (i = [0:pins_8p_count()-1]) pins_8p_base(-1, i)]);
