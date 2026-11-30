// ZYD HALO Rev 3.0 (Route A) — P05.03-R3 Final Directed Mechanical Closure (OpenSCAD 2021.01)
use <interfaces.scad>

$fn = 32;
VARIANT = "A1_A2"; // "A0", "A1", "A2", or the legacy "A1_A2"
FOLD_ANGLE_R = 0;  // 0.00..90.00 deg (independent right temple fold)
FOLD_ANGLE_L = 0;  // 0.00..90.00 deg (independent left temple fold)
PIVOT_X = 2.20;
LID_RELIEF_X = 3.00;
HINGE_CANT_DEG = -6.50;
// Single canonical coaxial hinge pivot (0.000mm eccentricity vs HNG-PIN/FIX/MOV!)
PIVOT_R = [PIVOT_X,  64.95, -2.00];
PIVOT_L = [PIVOT_X, -64.95, -2.00];
HINGE_AXIS = hinge_axis(HINGE_CANT_DEG);
LID_EXTRACT_MM = 0;
LEG_SLIDE_MM = 0;

// Diagnostics use the same instance selection and geometry as the full master.
WP1_AUDIT = false;
WP1_PART_FILTER = [];

// Shared WP4 candidate configuration (NOT FOR FAB).
PORT_MODE = "DUAL";
BAND_ATTACHED = false;

WP5_LOCK_LIFT_MM = 0;
WP5_BAND_DRAW_MM = 0;
WP5_LEG_DROP_MM = 0;

WP5_R1_ADJUSTER_DRAW_MM = 0;
