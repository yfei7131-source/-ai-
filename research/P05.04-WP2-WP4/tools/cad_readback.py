"""Read interface parameters back from the OpenSCAD source used to generate the parts."""
import argparse
import ast
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from fpc_material import PROJECT, write_json


def readback(exe, scratch):
    with TemporaryDirectory(prefix="zyd-interface-",dir=scratch) as work:
        root = Path(work)
        shutil.copytree(PROJECT/"cad_scad", root/"cad_scad")
        entry = root/"cad_scad/readback.scad"
        log = root/"INTERFACE.echo"
        proof = subprocess.run([str(exe),"--hardwarnings","-o",str(log),str(entry)],check=True,capture_output=True)
        data = [ast.literal_eval("("+line.removeprefix("ECHO: ")+")")
                for line in log.read_text(encoding="utf-8").splitlines() if line.startswith("ECHO: ")]
        args = {name:value for mode,name,value in (line for line in data if line[0]=="interface")}
        hinge = next(r for r in data if r[0]=="hinge")
        cover = next(r for r in data if r[0]=="cover")
        fpc = next(r for r in data if r[0]=="fpc")
        return {
            "status":"CANDIDATE_NOT_FROZEN_NOT_FOR_FAB",
            "unit":"mm unless stated",
            "functions_mm":args, "pivot_R_mm":hinge[1], "pivot_L_mm":hinge[2],
            "hinge_cant_deg":hinge[3], "hinge_axis":hinge[4],
            "cover_seat_y_mm":cover[1],"cover_groove_width":cover[2], "cover_groove_depth":cover[3],
            "cover_gasket_cs":cover[4],"cover_latch_x_mm":cover[5],
            "fpc_CAD_width_thickness_axis_height_end_radius_start_end_and_segments":fpc[1:],
        }, log.read_bytes(), proof.stdout, proof.stderr


def update_icd(base, gemini, keys):
    p = "P05.04_SHARED_ICD_v1.2_CANDIDATE.json"
    old = json.loads((base/"ssot"/p).read_text(encoding="utf-8"))
    wp4 = json.loads((gemini/"P05.04_WP4_INTERFACE_ICD_CANDIDATE.json").read_text(encoding="utf-8"))
    dimensions = keys["functions_mm"]
    pinned = []
    for pos, signal in zip(dimensions["port_grid"],wp4["mounting_coordinates_wp1_right_temple_mm"]["pins"],strict=True):
        i,y,z = pos
        assert i == signal["pin"]
        recess = dimensions["det_recess"] if i==7 else 0.
        pinned.append({"pin":i, "signal":signal["signal"], "R_yz_mm":[y,z], "L_yz_mm":[-y,z],
                       "mated_face_x_mm":dimensions["port_target_x"]+recess,
                       "recess_mm":recess,"rating_design_input":signal["rating"]})
    # Inherit constraints and external coordinate semantics without altering upstream files.
    return {
        "schema_version":"P05.04_SHARED_ICD_v1.3_CANDIDATE",
        "release_status":"NOT FOR FAB / CANDIDATE / NOT FROZEN",
        "baseline_commit":"1f1884726044d0d1ff5012e5d57e06011207c137",
        "inherited_icd":"../upstream_evidence/" + p, "hard_constraints":old["hard_constraints"],
        "coordination_package_sha256":old["coordination_package_sha256"],
        "coordinate_system":old["coordinate_system"],
        "input_original_wp4_sha256":"9c5074ea92caeb06b812a961addb6c94e3a46440c1b4eef828e39cc634b4a099",
        "hinge":{"common_axis":keys["hinge_axis"], "cant_deg":keys["hinge_cant_deg"],
                 "pivot_mm":{"R":keys["pivot_R_mm"],"L":keys["pivot_L_mm"]},
                 "fold_transform":{"R":"-fold about common axis","L":"+fold about common axis"}},
        "mechanical":{
            "hinge_choice":old["hinge_choice"],
            "stop_features":{k:v for k,v in old["stop_cover_and_mechanical_features"].items()
                              if k.startswith("stop_")},
            "stop_load_proof":"BLOCKED",
            "cover_groove_mm":[keys["cover_groove_depth"],keys["cover_groove_width"]],
            "assembled_pose_catalog":"../ASSEMBLY_AUDIT.json",
            "single_part_dimensions":"PART_GEOMETRY.csv",
        },
        "fpc":{"source":"tools/fpc_material.py", "parameters":"FPC_MATERIAL_COORDINATES.json",
                "material_evidence":"BLOCKED", "fatigue_evidence":"BLOCKED"},
        "mill_max_855":{
            "mpn":"855-22-008-30-004101", "mating_datum":"+X from PCB land, ±Y applies same orientation assignment",
            "orientation":"Pin 1 inward/y row, -Z end. Same pin numbers and functions are mirrored by side.",
            "dimensions_source":"WP4_INTERFACE_PARAMETERS.json", "pin_assignment":pinned,
            "default_cad_mode":"DUAL", "comparison_mode":"RIGHT_ONLY (mechanical left plate retained)",
            "exact_vendor_specification":"https://www.farnell.com/datasheets/4127768.pdf",
            "pin_detail":"https://www.mouser.com/datasheet/2/273/Mill_Max_0950_0_15_20_64_14_11_0_DSL-3371731.pdf",
            "mating":"Custom thin hard-gold target carrier candidate; 857-family size is a comparison only.",
            "sequencing":"BLOCKED per-pin axial correlation and DET last-make/first-break",
        },
        "neckband":{
            "configuration":"600 mAh open-pose accessory with detachable outboard inserts, arm housings, keys and service harness.",
            "attachment":"Temple leg shell and both native 105 mAh cell meshes remain populated. "
                         "Remove leg, exchange matched target insert, then seat leg; unclip outboard locks for removal. "
                         "Electrical switchover and live insertion are BLOCKED.",
            "candidate_cell":wp4["neckband_600mah_power_bms"]["cell_candidate"],
            "power": "Existing VBAT/GND, I2C, DET and independent 5 V pass path retained as interface commitments.",
            "battery_load_gate":"BLOCKED; 600 mA candidate ceiling below system load.",
        },
        "validation":"See ENVIRONMENT_AND_POWER.json, INTERFERENCE.json, FPC_CLEARANCE.json and BLOCKED.csv.",
    }


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--openscad",required=True,type=Path)
    p.add_argument("--scratch",type=Path)
    p.add_argument("--base",required=True,type=Path)
    p.add_argument("--gemini",required=True,type=Path)
    a=p.parse_args()
    data,echo,stdout,stderr = readback(a.openscad,a.scratch)
    ssot=PROJECT/"ssot"
    write_json(ssot/"WP4_INTERFACE_PARAMETERS.json",data)
    write_json(ssot/"P05.04_SHARED_ICD_v1.3_CANDIDATE.json",update_icd(a.base,a.gemini,data))
    logs=PROJECT/"source_readback"
    logs.mkdir(exist_ok=True)
    (logs/"INTERFACE.echo").write_bytes(echo)
    (logs/"INTERFACE.stdout.log").write_bytes(stdout)
    (logs/"INTERFACE.stderr.log").write_bytes(stderr)


if __name__=="__main__":
    main()
