// Authoritative diagnostic entry point for the candidate WP2-WP4 interface.
include <params.scad>
use <wp3_mechanical.scad>
use <wp4_interface.scad>
use <fpc_material_generated.scad>

echo("hinge", PIVOT_R, PIVOT_L, HINGE_CANT_DEG, HINGE_AXIS);
echo("cover", lid_seating_y(), lid_groove_width(), lid_groove_depth(), lid_gasket_cs(), latch_locations());
echo("interface", "port_seat", port_seat());
echo("interface", "port_face", port_face());
echo("interface", "port_yz", port_yz());
echo("interface", "header_yz", header_yz());
echo("interface", "header_insulator_x", header_insulator_x());
echo("interface", "contact_pitch", contact_pitch());
echo("interface", "contact_free_height", contact_free_height());
echo("interface", "contact_full_height", contact_full_height());
echo("interface", "contact_work_height", contact_work_height());
echo("interface", "contact_barrel_d", contact_barrel_d());
echo("interface", "contact_foot_d", contact_foot_d());
echo("interface", "contact_collar_d", contact_collar_d());
echo("interface", "contact_tip_d", contact_tip_d());
echo("interface", "port_target_x", port_target_x());
echo("interface", "target_pad_d", target_pad_d());
echo("interface", "det_recess", det_recess());
echo("interface", "port_gland_width", port_gland_width());
echo("interface", "port_gland_depth", port_gland_depth());
echo("interface", "port_gasket_cs", port_gasket_cs());
echo("interface", "port_gland_centerline_yz", port_gland_centerline_yz());
echo("interface", "port_guide_datum", port_guide_datum());
echo("interface", "port_target_width", port_target_width());
echo("interface", "port_target_z", port_target_z());
echo("interface", "port_stock_target_axial", port_stock_target_axial());
echo("interface", "cell_envelope", cell_envelope());
echo("interface", "cell_datum", cell_datum());
echo("interface", "rear_arm_path", rear_arm_path());
echo("interface", "neck_board_holes", neck_board_holes());
echo("interface", "neck_lid_holes", neck_lid_holes());
echo("interface", "port_grid", port_grid());
echo("fpc", fpc_width(), fpc_thickness(), fpc_k(), fpc_r(), fpc_fixed_phi(), fpc_open_end_phi(), fpc_steps());
