// LID_TMP_L WP3 mechanical candidate | NOT FOR FAB
use <../wp3_mechanical.scad>
module r1_body_LID_TMP_L() { wp3_lid(-1); }
use <../r2_seal.scad>
module part_LID_TMP_L() { difference() { r1_body_LID_TMP_L(); r2_front_relief(); } }
