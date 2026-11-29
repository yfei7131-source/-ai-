// FPC-DYN-FLEX-L: 左动态S形三次贝塞尔弯折桥 (世界坐标随动) | CSG Mass=0.005g
use <../interfaces.scad>

module part_FPC_DYN_FLEX_L(angle_deg, pivot, axis) {
    p = fpc_controls(pivot, -1, axis, angle_deg);
    segments = fpc_segments();
    color("#F59E0B") for (i = [0:segments-1]) {
        pa = fpc_bezier(p, i/segments);
        pb = fpc_bezier(p, (i+1)/segments);
        hull() {
            for (point = [pa, pb])
                translate([point.x, point.y, fpc_section_z_base_mm()])
                    cylinder(d=fpc_section_diameter_mm(), h=fpc_section_height_mm(), $fn=fpc_section_facets());
        }
    }
}
