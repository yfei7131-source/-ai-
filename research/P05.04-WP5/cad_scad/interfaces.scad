// ZYD HALO Rev 3.0 Route A | P05.04 WP1 | NOT FOR FAB
// Nominal dimensions inherited from P05.03-R3. Units: mm and degrees.
function hinge_axis(cant) = [0, sin(cant), cos(cant)];
function hinge_pin_diameter_mm() = 1.00;
function hinge_pin_length_mm() = 3.80;
function hinge_ear_od_mm() = 2.20;
function hinge_bore_diameter_mm() = 1.05;
function hinge_fixed_ear_starts_mm() = [0.90, -1.90];
function hinge_fixed_ear_length_mm() = 1.00;
function hinge_moving_ear_length_mm() = 1.40;
function hinge_fixed_bore_cut_mm() = [-2.10, 4.20];
function hinge_moving_bore_cut_mm() = [-0.90, 1.80];
function hinge_facets() = 32;

// Geometry of the inherited, non-constant-length FPC representation.
function fpc_rotate(v, a, u) = v*cos(a) + cross(u, v)*sin(a) + u*(u*v)*(1 - cos(a));
function fpc_fixed_point(pivot, side) = [pivot.x, side*68.60, 0.80];
function fpc_moving_point_open(pivot, side) = [pivot.x + 6.80, side*69.60, 0.80];
function fpc_controls(pivot, side, axis, angle) =
    let(u = axis / norm(axis),
        p0 = fpc_fixed_point(pivot, side),
        p3 = pivot + fpc_rotate(fpc_moving_point_open(pivot, side) - pivot, angle, u),
        t0 = [1, 0, 0], t3 = fpc_rotate(t0, angle, u))
    [p0, p0 + 2.65*t0, p3 - 2.65*t3, p3];
function fpc_bezier(p, t) =
    pow(1-t,3)*p[0] + 3*pow(1-t,2)*t*p[1] + 3*(1-t)*pow(t,2)*p[2] + pow(t,3)*p[3];
function fpc_segments() = 12;
function fpc_section_diameter_mm() = 0.20;
function fpc_section_z_base_mm() = -0.20;
function fpc_section_height_mm() = 2.00;
function fpc_section_facets() = 12;

// The 8-Pin CAD contains fixed cylindrical contacts and a concept envelope.
function pins_8p_count() = 8;
function pins_8p_pitch_mm() = 0.70;
function pins_8p_base(side, i) = [86.25, side*68.02, -2.45 + i*pins_8p_pitch_mm()];
function pins_8p_diameter_mm() = 0.45;
function pins_8p_length_mm() = 1.20;
function pins_8p_facets() = 16;
