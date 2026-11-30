"""Check the matrix/FPC transformation against native OpenSCAD at mixed folds."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from scipy.spatial import cKDTree
import trimesh

from compile_wp5 import MASTER, ROOT, read, write
from mesh_check import load_stl
from openscad_run import evaluate
from wp5_mesh import MeshLibrary

TESTS=(
    ("A0",90,0,"LEG_BAT_SHL_R"),
    ("A0",0,90,"EAR_TIP_L"),
    ("A1",37.125,72.375,"PCB1_R"),
    ("A1",62,11,"HNG_MOV_L"),
    ("A1",37.125,72.375,"FPC_DYN_FLEX_R"),
    ("A1",37.125,72.375,"FPC_DYN_FLEX_L"),
    ("A2",18,90,"OPT_JBD_L"),
)


def verify(args,cad):
    pose=read(args.validation/"ASSEMBLY_DEFINES_READBACK.json")
    lib=MeshLibrary(args.validation)
    scenes={variant:lib.scene(pose[variant+"_R00_L00"]["instances"]) for variant in ("A0","A1","A2")}

    def trial(case):
        variant,r,l,part=case
        tag=f"{variant}_R{r:g}_L{l:g}_{part}".replace(".","p")
        path=args.validation/"stl/pose_probe"/(tag+".stl")
        result=evaluate(args.openscad,cad/MASTER,path,args.validation/"logs/pose_probe"/tag,strict=True,
                        defines={"VARIANT":variant,"FOLD_ANGLE_R":r,"FOLD_ANGLE_L":l,"WP1_PART_FILTER":[part]})
        cad_mesh=load_stl(path)[0]
        component=scenes[variant][part]
        expected=component.at(l if component.side=="L" else r)
        ref=trimesh.Trimesh(vertices=expected.vertices,faces=expected.faces,process=False)
        fwd=trimesh.proximity.closest_point(ref,cad_mesh.vertices)[1].max()
        rev=trimesh.proximity.closest_point(cad_mesh,ref.vertices)[1].max()
        error=max(fwd,rev)
        return {"part":part,"fold_angles_deg":[r,l],"variant":variant,"native_log_and_mesh":result,
                "two_way_vertex_surface_mm":float(error),"matches_pose_mm":bool(error<.00006)}
    with ThreadPoolExecutor(max_workers=3) as pool:
        rows=list(pool.map(trial,TESTS))
    write(args.validation/"MIXED_POSE_PROBE.json",rows)
    print("MIXED_POSE_PROBE",len(rows),max(r["two_way_vertex_surface_mm"] for r in rows),flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--validation",type=Path,required=True)
    p.add_argument("--openscad",type=Path,required=True)
    p.add_argument("--scratch",type=Path)
    args=p.parse_args()
    with TemporaryDirectory(prefix="wp5-matrix-",dir=args.scratch) as folder:
        cad=Path(folder)/"cad_scad"
        shutil.copytree(ROOT/"cad_scad",cad)
        verify(args,cad)
