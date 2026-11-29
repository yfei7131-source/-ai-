
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.interpolate import BSpline
from scipy.spatial.transform import Rotation
import trimesh

N_CONTROL=12
KNOTS=np.r_[[0]*3,np.linspace(0,1,N_CONTROL-2),[1]*3]
SPLINE=BSpline(KNOTS,np.eye(N_CONTROL),3)
STEPS=108

def write_json(path,data):
    path.write_text(json.dumps(data,indent=2,allow_nan=False)+"\n",encoding="utf-8",newline="\n")

def fpc_controls(model,side,angle):
    row=model["sides"][side]
    angles=np.array(model["solved_angles_deg"])
    b=min(np.searchsorted(angles,angle,side="right"),len(angles)-1)
    a=max(0,b-1)
    span=angles[b]-angles[a]
    alpha=(angle-angles[a])/span if span else 0.0
    controls=(1-alpha)*np.asarray(row["control_points_mm"][a])+alpha*np.asarray(row["control_points_mm"][b])
    pivot=np.asarray(row["pivot_mm"])
    axis=np.asarray(model["axis_unit"])
    rotate=Rotation.from_rotvec(np.deg2rad(angle*row["fold_sign"])*axis)
    origin=np.asarray(row["fixed_anchor_mm"])
    end=pivot+rotate.apply(np.asarray(row["moving_anchor_open_mm"])-pivot)
    d0=np.linalg.norm(controls[1]-controls[0])
    d1=np.linalg.norm(controls[-1]-controls[-2])
    controls[0]=origin
    controls[1]=origin+d0*np.asarray(row["fixed_tangent"])
    controls[-2]=end-d1*rotate.apply(row["moving_tangent_open"])
    controls[-1]=end
    return controls, rotate

def vertices_and_faces(model,side,angle,step_count=STEPS):
    controls,rotation=fpc_controls(model,side,angle)
    width_axis=np.asarray(model["sides"][side]["width_axis_open"])
    t=np.linspace(0,1,step_count+1)
    cent=SPLINE(t)@controls
    tv=SPLINE.derivative()(t)@controls
    tv/=np.linalg.norm(tv,axis=1)[:,None]
    width_ref=(1-t[:,None])*width_axis+t[:,None]*rotation.apply(width_axis)
    wraw=width_ref-(width_ref*tv).sum(axis=1)[:,None]*tv
    min_frame_norm=float(np.linalg.norm(wraw,axis=1).min())
    if min_frame_norm<.15:
        raise ValueError(f"{side} {angle} ribbon width frame singular")
    w=wraw/np.linalg.norm(wraw,axis=1)[:,None]
    n=np.cross(tv,w)
    points=(
        cent[:,None,:]+w[:,None,:]*model["width_mm"]/2*np.array([-1,1,1,-1])[None,:,None]
        +n[:,None,:]*model["thickness_mm"]/2*np.array([-1,-1,1,1])[None,:,None]
    ).reshape(-1,3)
    f=[]
    for i in range(step_count):
        for j in range(4):
            a=i*4+j
            b=i*4+(j+1)%4
            c=a+4
            f.extend([[a,b,c],[b,b+4,c]])
    e=4*step_count
    f.extend([[2,1,0],[3,2,0],[e,e+1,e+2],[e,e+2,e+3]])
    return points,np.asarray(f),min_frame_norm

def fpc_mesh(model,side,angle,step_count=STEPS):
    v,f,_=vertices_and_faces(model,side,angle,step_count)
    return trimesh.Trimesh(v,f,process=False)

def curve_stats(model,side,angle):
    controls,_=fpc_controls(model,side,angle)
    s=np.unique(KNOTS)
    q,w=np.polynomial.legendre.leggauss(12)
    t=np.concatenate([(a+b)/2+(b-a)/2*q for a,b in zip(s[:-1],s[1:])])
    weights=np.concatenate([(b-a)/2*w for a,b in zip(s[:-1],s[1:])])
    L=float(np.linalg.norm(SPLINE.derivative()(t)@controls,axis=1)@weights)
    t2=np.unique(np.r_[np.linspace(0,1,1801),s])
    _v=SPLINE.derivative()(t2)@controls
    _a=SPLINE.derivative(2)(t2)@controls
    speed=np.linalg.norm(_v,axis=1)
    inverse_r=np.linalg.norm(np.cross(_v,_a),axis=1)/speed**3
    v,_,q_min=vertices_and_faces(model,side,angle)
    widths=np.linalg.norm(v[1::4]-v[0::4],axis=1)
    thicknesses=np.linalg.norm(v[2::4]-v[1::4],axis=1)
    return {
        "length_mm":L,"minimum_radius_mm":float(1/max(inverse_r)),
        "start_radius_mm":float(1/max(inverse_r[0],1e-16)),
        "end_radius_mm":float(1/max(inverse_r[-1],1e-16)),
        "centerline_min_speed":float(min(speed)),"width_frame_min_norm":q_min,
        "sampled_surface_bounds_mm":[v.min(axis=0).tolist(),v.max(axis=0).tolist()],
        "width_mm_range":[float(min(widths)),float(max(widths))],
        "thickness_mm_range":[float(min(thicknesses)),float(max(thicknesses))],
    }

def derive_model(right,left,coord):
    tables={"R":right,"L":left}
    angles=sorted(map(int,right["moves"]))
    assert angles==sorted(map(int,left["moves"])) and angles[0]==0 and angles[-1]==90
    axis=np.array([0,np.sin(np.deg2rad(-6.5)),np.cos(np.deg2rad(-6.5))])
    handed={"R":1,"L":-1}
    output={"status":"CANDIDATE_NOT_FOR_FAB","baseline":"615d6dabe6046790b96201b55403ee8cd26dba5c",
            "solver":"cubic_clamped_bspline","knots":KNOTS.tolist(),"neutral_length_mm":15.0,
            "width_mm":2.0,"thickness_mm":.12,"mesh_segments":STEPS,"axis_unit":axis.tolist(),
            "solved_angles_deg":angles,"sides":{}}
    for side,s in handed.items():
        table=tables[side]
        pivot=np.array(coord["hinge_datum"][f"pivot_{side}_mm"])
        def point(a):
            p=np.array(a)*[1,s,1]
            p[1]+=pivot[1]
            return p.round(10).tolist()
        def vec(a):
            return (np.array(a)*[1,s,1]).round(12).tolist()
        output["sides"][side]={"pivot_mm":pivot.tolist(),"fold_sign":-s,
            "fixed_anchor_mm":point([2.2,3.65,.8]),"moving_anchor_open_mm":point([9,4.65,.8]),
            "fixed_tangent":vec(table["tangent"][0]),"moving_tangent_open":vec(table["tangent"][1]),
            "width_axis_open":[0,s,0],
            "control_points_mm":[[point(p) for p in table["moves"][str(angle)]] for angle in angles]}
    return output

def emit_scad(model_data,cad):
    m=json.loads(model_data.read_bytes())
    def scadarr(a):
        return json.dumps(a,separators=(",",":"),allow_nan=False)
    t=np.linspace(0,1,STEPS+1)
    def local_weights(mat):
        s=[]
        for row in mat:
            nz=np.flatnonzero(np.abs(row)>2e-15)
            s.append([[int(i),round(float(row[i]),14)] for i in nz])
        return s
    lines=[
        "// Generated from FPC_PATH_SSOT.json. NOT FOR FAB.",
        "// SHA256 "+hashlib.sha256(model_data.read_bytes()).hexdigest(),
        "function wp23_fpc_degrees() = "+scadarr(m["solved_angles_deg"])+";",
        "function wp23_fpc_width() = "+str(m["width_mm"])+";",
        "function wp23_fpc_thickness() = "+str(m["thickness_mm"])+";",
        "function wp23_fpc_steps() = "+str(STEPS)+";",
        "function wp23_fpc_basis() = "+scadarr(local_weights(SPLINE(t)))+";",
        "function wp23_fpc_derivative() = "+scadarr(local_weights(SPLINE.derivative()(t)))+";",
    ]
    for side in "RL":
        row=m["sides"][side]
        lines.extend(
            "function wp23_fpc_"+key+"_"+side+"() = "+scadarr(values)+";"
            for key,values in row.items() if key not in {"fold_sign"}
        )
    (cad/"fpc_generated.scad").write_text("\n".join(lines)+"\n",encoding="utf-8",newline="\n")

def main():
    p=argparse.ArgumentParser(description="Compile the canonical FPC solution to the CAD basis table.")
    p.add_argument("--ssot",type=Path,required=True)
    p.add_argument("--cad",type=Path,required=True)
    p.add_argument("--right",type=Path)
    p.add_argument("--left",type=Path)
    p.add_argument("--coord",type=Path)
    a=p.parse_args()
    if a.right or a.left or a.coord:
        if not (a.right and a.left and a.coord):
            p.error("provide --right --left --coord together")
        read=lambda u:json.loads(u.read_text(encoding="utf-8"))
        write_json(a.ssot,derive_model(read(a.right),read(a.left),read(a.coord)))
    emit_scad(a.ssot,a.cad)

if __name__=="__main__":
    main()
