// SHL_TMP_L WP3 mechanical candidate | NOT FOR FAB
use <../wp3_mechanical.scad>
use <../wp4_interface.scad>
use <../fpc_planar.scad>
module r1_body_SHL_TMP_L() { difference() { wp3_shell(-1); scale([1,-1,1]) rear_latch_rebate(); wp234_moving_rebate(-1); } }
use <../r2_seal.scad>
module part_SHL_TMP_L() { difference() { r1_body_SHL_TMP_L(); r2_front_relief(); } }
