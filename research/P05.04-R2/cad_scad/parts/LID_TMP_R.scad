// LID_TMP_R WP3 mechanical candidate | NOT FOR FAB
use <../wp3_mechanical.scad>
module r1_body_LID_TMP_R() { wp3_lid(1); }
use <../r2_seal.scad>
module part_LID_TMP_R() { difference() { r1_body_LID_TMP_R(); r2_front_relief(); } }
