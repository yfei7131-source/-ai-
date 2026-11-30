"""Partition the complete open-temple neckband exchange, using posed solid STL meshes."""
import argparse
from collections import Counter
from functools import lru_cache
from itertools import combinations
import math
from pathlib import Path

import fcl
import numpy as np

from compile_wp5 import read, write
from coaxial_proof import clip
from mesh_check import load_stl
from render_r2_inputs import configuration
from wp5_ccd import adaptive
from wp5_mesh import (ERROR_MM, VOLUME_MM3, IDENTITY, MeshLibrary, Posed, aabb_gap, box,
                      intersection, make_bvh, triangle_query)

LIFT=2.35
LEG_LOWER=18.
BAND_WITHDRAW=70.
INPUTS=configuration()
CONTACT=INPUTS["contact"]
LEG_WITHDRAW=CONTACT["leg_service_draw_mm"]
SEAL=INPUTS["seal"]
TRAVEL=CONTACT["working_stroke_mm"]
DET=CONTACT["det_offset_mm"]
PAD_X=CONTACT["base_x_mm"]+CONTACT["free_height_mm"]-TRAVEL
GLAND_DEPTH=SEAL["gland_depth_mm"]
GASKET_CS=SEAL["free_cs_mm"]
GLAND_RADIUS=SEAL["centerline_radius_mm"]
GLAND_HALF=np.asarray(SEAL["centerline_yz_mm"])/2
SCREW_RETRACT=INPUTS["latch"]["screw_retract_mm"]
# Coordinates: keeper Z, leg X, leg Z drop, band X and captive adjuster X.
LOCKED=(0.,0.,0.,0.,0.)
RETRACTED=(0.,0.,0.,0.,SCREW_RETRACT)
OPEN=(LIFT,0.,0.,0.,SCREW_RETRACT)
LEG_AXIAL=(LIFT,LEG_WITHDRAW,0.,0.,SCREW_RETRACT)
PARKED=(LIFT,LEG_WITHDRAW,LEG_LOWER,0.,SCREW_RETRACT)
BAND_OFF=(LIFT,LEG_WITHDRAW,LEG_LOWER,BAND_WITHDRAW,SCREW_RETRACT)
PHASES=(
    ("00_unload_adjusters",True,LOCKED,RETRACTED),
    ("01_unlock",True,RETRACTED,OPEN),
    ("02_move_legs_axially",True,OPEN,LEG_AXIAL),
    ("03_lower_legs",True,LEG_AXIAL,PARKED),
    ("04_withdraw_band",True,PARKED,BAND_OFF),
    ("05_raise_legs_with_standby_targets",False,PARKED,LEG_AXIAL),
    ("06_seat_standby_targets",False,LEG_AXIAL,OPEN),
    ("07_relatch",False,OPEN,RETRACTED),
    ("08_park_adjusters",False,RETRACTED,LOCKED),
)
def group(name,band):
    if name.startswith("HALO_PRELOAD_SCREW_"):
        return "adjuster"
    if name.startswith("HALO_LOCK_"):
        return "keeper"
    if name.startswith(("NECK_","PORT_BAND_")):
        return "band"
    if name.startswith(("PORT_TARGET_PADS_","PORT_BLANK_")):
        return "band" if band else "leg"
    if name.startswith(("LEG_BAT_","BAT_LEG_","EAR_","A0_TAIL_","A0_BT201","A0_CARRIER","A0_TF",
                        "ORING_TAIL_","HALO_GUIDE_","PORT_LEG_")):
        return "leg"
    return "body"


def offset(kind,data):
    lock,leg,drop,band,adjuster=data
    return {"adjuster":(adjuster,0,lock),"keeper":(0,0,lock),"leg":(leg,0,-drop),"band":(band,0,0),"body":(0,0,0)}[kind]


def shape_rate(name):
    if name.startswith("CONN_8P_PINS_"):
        return 1.
    if name.startswith("ORING_8P_RING_"):
        area=math.pi*GASKET_CS**2/4
        return math.hypot(1.,area/(2*GLAND_DEPTH**2))
    return 0.


def shape_span(name):
    if name.startswith("CONN_8P_PINS_"):
        return TRAVEL
    if name.startswith("ORING_8P_RING_"):
        return GASKET_CS-GLAND_DEPTH
    return 0.


def deformed_pin(asset,gap):
    out=asset.vertices.copy()
    # Pin shell reorder is immaterial. Identify its x-tip by the actual two-by-four grid.
    det_pin=(abs(out[:,1])-68.2>0)&(out[:,2]>.30)&(out[:,2]<.98)
    limit=np.where(det_pin,TRAVEL-DET,TRAVEL)
    working=np.where(det_pin,PAD_X+DET,PAD_X)
    # The guide barrel ends at X=85.790. The aft plunger vertices stay on the barrel surface.
    extension=np.minimum(np.maximum(gap,0),limit)
    out[:,0]+=extension*(out[:,0]>working-.188)
    return out


def deformed_gasket(asset,gap):
    v=asset.vertices.copy()
    h=min(GLAND_DEPTH+max(0.,gap),GASKET_CS)
    shift=(math.pi*GASKET_CS**2/4)*(1/h-1/GLAND_DEPTH)/2
    side=1 if np.mean(v[:,1])>0 else -1
    center=np.array([side*68.2,0.])
    yz=v[:,1:]-center
    corner=GLAND_HALF-GLAND_RADIUS
    rr=yz-np.clip(yz,-corner,corner)
    mag=np.linalg.norm(rr,axis=1)
    direction=rr/mag[:,None]
    v[:,1:]+=np.where(mag>GLAND_RADIUS,shift,-shift)[:,None]*direction
    v[:,0]=asset.bounds[0][0]+(v[:,0]-asset.bounds[0][0])*(h/GLAND_DEPTH)
    return v


class Trajectory:
    def __init__(self, phase, names, library):
        self.label,self.band,start,end=phase
        self.start=np.array(start)
        self.change=np.array(end)-self.start
        self.ids=tuple(names)
        self.library=library
        self._pose=lru_cache(maxsize=1800)(self.position)
        self.functions={n:group(n,self.band) for n in self.ids}

    def settings(self,t):
        return self.start+t*self.change

    def position(self,name,t):
        data=self.settings(t)
        kind=self.functions[name]
        tform=np.array(offset(kind,data))
        gap=data[3] if self.band else data[1]
        shape=self.library.get(name)
        if shape_rate(name)==0 or gap==0:
            return shape.position(IDENTITY,tform)
        vertices=deformed_pin(shape,gap) if name.startswith("CONN_8P_PINS_") else deformed_gasket(shape,gap)
        vertices+=tform
        bounds=box(vertices)
        return Posed(vertices,shape.faces,bounds,fcl.CollisionObject(make_bvh(vertices,shape.faces)),
                     None,(bounds,))

    def at(self,name,t):
        g=3 if self.band else 1
        active=self.speed(name)
        return self._pose(name,float(t) if np.any(active) or shape_rate(name)*self.change[g] else 0.)

    def speed(self,name):
        return np.array(offset(self.functions[name],self.change))

    def gap(self,t):
        return float(self.start[3]+t*self.change[3]) if self.band else float(self.start[1]+t*self.change[1])

    def deformation(self,name,lo,hi):
        cap=shape_span(name)
        swing=abs(min(cap,self.gap(hi))-min(cap,self.gap(lo)))
        return shape_rate(name)*swing

    def distance_allowance(self,a,b,lo,hi):
        q=(lo+hi)/2
        deform=sum(max(self.deformation(n,lo,q),self.deformation(n,q,hi)) for n in (a,b))
        return float(deform+np.linalg.norm(self.speed(a)-self.speed(b))*(hi-lo)/2)

    def pair_bound(self,a,b):
        g=3 if self.band else 1
        return float(np.linalg.norm(self.speed(a)-self.speed(b))+(shape_rate(a)+shape_rate(b))*abs(self.change[g]))

    def invariant(self,a,b):
        return self.pair_bound(a,b)==0.


def pilot_in_aperture(body, plane, half, radius):
    caps=[]
    for face in body.faces:
        triangle=body.vertices[face]
        if triangle[:,0].min()>=plane:
            continue
        local=triangle[:,[1,2,0]]
        caps.extend(clip(local,plane,False))
    if not caps:
        return True
    points=np.array(caps)
    points[:,0]=np.abs(points[:,0])-68.2
    quadrant=np.maximum(np.abs(points[:,:2])-np.asarray(half)+radius,0.)
    return bool(np.linalg.norm(quadrant,axis=1).max()<radius-.0006)


def strike_face(screw,flange):
    # Restrict flange triangles to the transverse AABB of the actual screw.
    # The loaded surface stays behind the screw's minimum X for the complete release.
    bounds=screw.bounds
    maximum=-math.inf
    for face in flange.faces:
        tri=flange.vertices[face]
        if np.any(tri[:,1:].min(axis=0)>bounds[1,1:]) or np.any(tri[:,1:].max(axis=0)<bounds[0,1:]):
            continue
        pts=list(tri)
        for axis in (1,2):
            perm=[i for i in (0,1,2) if i!=axis]+[axis]
            inv=np.argsort(perm)
            pts=clip(np.asarray(pts)[:,perm],bounds[0,axis],True)
            if pts:pts=clip(pts,bounds[1,axis],False)
            if not pts:break
            pts=np.asarray(pts)[:,inv]
        if len(pts):
            maximum=max(maximum,float(np.max(np.asarray(pts)[:,0])))
    return maximum<=bounds[0,0]+.000015

def engineered_contact(phase,a,b):
    """Certify only the named face contacts with a CAD half-space condition over the draw."""
    a,b=sorted((a,b))
    if a[-1]!=b[-1] or a[-1] not in "RL":
        return None
    if a.startswith("HALO_PRELOAD_SCREW_") and b.startswith("PORT_BAND_FLANGE_"):
        if phase.label=="00_unload_adjusters" and strike_face(phase.at(a,0),phase.at(b,0)):
            return "Clipped native strike faces stay behind the screw bearing plane during positive X retraction."
    if {a.rsplit("_",1)[0],b.rsplit("_",1)[0]} in ({"PORT_BAND_FLANGE","PORT_CARRIER"},{"PORT_LEG_FLANGE","PORT_CARRIER"}):
        flange_name,carrier_name=(a,b) if b.startswith("PORT_CARRIER_") else (b,a)
        station=int(phase.gap(0)>phase.gap(1))
        carrier=phase.at(carrier_name,station)
        flange=phase.at(flange_name,station)
        if phase.gap(station)==0 and pilot_in_aperture(flange,carrier.bounds[1,0],tuple(np.asarray(CONTACT["header_socket_yz_mm"])/2),.10):
            return "The actual protruding pilot triangles fit inside the convex CNC carrier mouth. The stop faces separate monotonically along X from their shared seating plane."
    if a.startswith("ORING_8P_RING_") and b.startswith("PORT_CARRIER_"):
        # The native work seal has the maximum YZ band. Extend it axially over the complete stroke.
        seal=phase.library.get(a)
        v=seal.vertices.copy()
        v[:,0]=seal.bounds[0][0]+(v[:,0]-seal.bounds[0][0])*GASKET_CS/GLAND_DEPTH
        superset=Posed(v,seal.faces,box(v),None,None,(box(v),))
        if intersection(superset,phase.at(b,0))<=VOLUME_MM3:
            return "The native maximum-width seal swept axially to free height stays in the gland. " \
                   "Width narrows during relief. The actual groove floor is an intentional supporting contact."
    if a.startswith("CONN_8P_PINS_") and b.startswith("PORT_TARGET_PADS_"):
        # Tip face on its own pad never passes the fixed X plane + its axial draw.
        a0=phase.at(a,0)
        b0=phase.at(b,0)
        pad_side=np.abs(b0.vertices[:,1])-68.2>0
        tip_side=np.abs(a0.vertices[:,1])-68.2>0
        for i,y,z in ((i,inner,(j-1.5)*1.27) for inner in (False,True) for j,i in enumerate(range(4))):
            v0=b0.vertices[(pad_side==y)&(abs(b0.vertices[:,2]-z)<.625),0]
            v1=a0.vertices[(tip_side==y)&(abs(a0.vertices[:,2]-z)<.55),0]
            if len(v0)==0 or len(v1)==0 or max(v1)>min(v0)+.00003:
                return None
        return "Measured per-pin X-face order. Telescoping tip min(free, seated+draw) cannot penetrate target."
    if a.startswith("ORING_8P_RING_") and b.startswith(("PORT_BAND_FLANGE_","PORT_LEG_FLANGE_")):
        station=int(phase.gap(0)>phase.gap(1))
        r=phase.at(a,station)
        f=phase.at(b,station)
        half_width=math.pi*GASKET_CS**2/(8*GLAND_DEPTH)
        if phase.gap(station)==0 and pilot_in_aperture(f,r.bounds[1,0],
                tuple(GLAND_HALF-half_width),GLAND_RADIUS-half_width):
            return "The native pilot stays inside the smallest seal opening. The seal front advances no farther than the mating land."
    return None


def pin_extended_proof(phase,a,b):
    for pin,part in ((a,b),(b,a)):
        if not pin.startswith("CONN_8P_PINS_") or shape_rate(part) or np.any(phase.speed(pin)-phase.speed(part)):
            continue
        file=phase.library.folder/"stl/port_draw"/(pin+"_2000.stl")
        if file.is_file():
            ext=load_stl(file)[0]
            v,tri=ext.vertices,ext.faces
        else:
            asset=phase.library.get(pin)
            v,tri=deformed_pin(asset,2.),asset.faces
        arr=Posed(v,tri,box(v),fcl.CollisionObject(make_bvh(v,tri)),None,(box(v),))
        d,volume,near,_=triangle_query(arr,phase.at(part,0),float("inf"))
        if not near and volume==0. and d>ERROR_MM:
            return {"parts":[a,b],"kind":"VALIDATED_NESTED_PIN_STROKE","status":"CERTIFIED_NOMINAL_CLEAR",
                    "source_full_extension":file.name if file.is_file() else "native work-to-free mesh parameterization",
                    "minimum_certified_lower_mm":d-ERROR_MM,
                    "proof":"At fixed pitch and axis, the active cylindrical shank and monotonic tapered crown of "
                            "every intermediate stroke are contained in the actual full extension."}
    return None


def phase_pair(phase,a,b,max_evals,sec):
    p0,p1=phase.at(a,0.),phase.at(b,0.)
    if phase.invariant(a,b):
        vol=intersection(p0,p1)
        return {"parts":[a,b],"kind":"INVARIANT","overlap_mm3":vol,"status":"COLLISION_WITNESS" if vol>VOLUME_MM3 else "CHECKED"}
    exact_contact=engineered_contact(phase,a,b)
    if exact_contact:
        positions=(0,.25,.5,.75,1)
        examples=[intersection(phase.at(a,t),phase.at(b,t)) for t in positions]
        if max(examples)<=VOLUME_MM3:
            return {"parts":[a,b],"kind":"INTENTIONAL_FACE_CONTACT",
                    "mesh_witnesses_mm3":examples,"face_proof":exact_contact,"status":"CERTIFIED_NOMINAL_CLEAR"}
    extension=pin_extended_proof(phase,a,b)
    if extension:
        return extension
    speed=phase.pair_bound(a,b)
    def evaluate(cell):
        lo,hi=cell[0]
        q=(lo+hi)/2
        ma,mb=phase.at(a,q),phase.at(b,q)
        envelope=phase.distance_allowance(a,b,lo,hi)
        req=envelope+ERROR_MM
        clearance,vol,near,mode=triangle_query(ma,mb,req)
        if vol>VOLUME_MM3:
            return "COLLISION",0.,0.,{"progress":q,"intersection_mm3":vol,
                                     "intersection_bounds_mm":list((ma.solid^mb.solid).bounding_box())}
        lower=clearance-req
        if not near and lower>0:
            return "CLEAR",lower,clearance if mode=="TRIANGLE_DISTANCE" else None,{}
        # Rigid translating faces at a precise docking plane have no positive-volume incidence.
        oa,ob=phase.at(a,lo),phase.at(b,lo)
        za,zb=phase.at(a,hi),phase.at(b,hi)
        if not (shape_rate(a) or shape_rate(b)):
            if np.any(np.minimum(ob.bounds[0]-oa.bounds[1],zb.bounds[0]-za.bounds[1])>=0.) or \
               np.any(np.minimum(oa.bounds[0]-ob.bounds[1],za.bounds[0]-zb.bounds[1])>=0.):
                return "CLEAR",0.,None,{"boundary":"Linear rigid STL supporting planes"}
        return "SPLIT",lower,clearance if mode=="TRIANGLE_DISTANCE" else None,{"progress":q,"query":mode}
    return {"parts":[a,b],"kind":"ADAPTIVE",**adaptive(((0.,1.),),evaluate,[speed],.0005,max_evals,sec)}


def broad_phase(phase,a,b):
    ma,mb=phase.at(a,0),phase.at(b,0)
    va,vb=phase.speed(a),phase.speed(b)
    # Compare in A's frame. Only deformation needs a symmetric inflation term.
    a_pad=phase.deformation(a,0,1)
    b_pad=phase.deformation(b,0,1)
    a_bound=ma.bounds+np.array([[-a_pad],[a_pad]])
    relative=vb-va
    b_bound=mb.bounds+np.stack([np.minimum(relative,0)-b_pad,np.maximum(relative,0)+b_pad])
    return aabb_gap(a_bound,b_bound)-ERROR_MM


def run(directory,variant,mode,max_evals,sec):
    audits=read(directory/"ASSEMBLY_DEFINES_READBACK.json")
    name=f"{variant}_OPEN_NECK_{mode}"
    if name not in audits:
        return None
    attached=audits[name]["instances"]
    free_key=f"{variant}_R00_L00" if mode=="DUAL" else f"{variant}_OPEN_RIGHT_ONLY"
    free=audits[free_key]["instances"]
    lib=MeshLibrary(directory)
    values=[]
    for spec in PHASES:
        phase=Trajectory(spec,[i["id"] for i in (attached if spec[1] else free)],lib)
        states=[]
        certified_broad=0
        for a,b in combinations(phase.ids,2):
            if broad_phase(phase,a,b)>0:
                certified_broad+=1
                continue
            row=phase_pair(phase,a,b,max_evals,sec)
            if row["kind"]!="INVARIANT" or row["overlap_mm3"]>VOLUME_MM3:
                states.append(row)
        counts=dict(Counter(r["status"] for r in states))
        print("NECK",variant,mode,phase.label,counts,flush=True)
        for row in states:
            if row["status"]=="COLLISION_WITNESS":
                print("CONTACT",phase.label,row["parts"],row.get("witnesses",row.get("overlap_mm3")),flush=True)
        values.append({"phase":phase.label,"band_present":spec[1],"begin":spec[2],"end":spec[3],
                       "clear_swept_AABB_pairs":certified_broad,"status_counts":counts,"tested_pairs":states})
    return values


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--validation",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--variants",nargs="+",default=["A0","A1"])
    p.add_argument("--max-evals",type=int,default=2800)
    p.add_argument("--pair-seconds",type=float,default=3.)
    args=p.parse_args()
    summary={}
    for variant in args.variants:
        for mode in ("RIGHT_ONLY","DUAL"):
            rows=run(args.validation,variant,mode,args.max_evals,args.pair_seconds)
            if rows is not None:
                summary[f"{variant}_{mode}"]=rows
                write(args.out/f"NECK_{variant}_{mode}.json",rows)
    audits=read(args.validation/"ASSEMBLY_DEFINES_READBACK.json")
    a2=[]
    for mode in ("RIGHT_ONLY","DUAL"):
        for k in (f"OPEN_NECK_{mode}", "OPEN_RIGHT_ONLY" if mode=="RIGHT_ONLY" else "R00_L00"):
            first,second=audits.get("A1_"+k),audits.get("A2_"+k)
            if first and second:
                assert first["instances"]==second["instances"]
                a2.append(k)
    report={"candidate_not_for_fab":True,"A2_native_pose_equivalence_to_A1":a2,"coordinate_tuple":["lock lift +Z mm","leg draw +X mm",
              "leg drop -Z mm","neckband draw +X mm","adjuster draw +X mm"],"detach_phases":[row[0] for row in PHASES],
            "attach_uses_reverse_phases":True,"contact_nominal_mm":{"P1-P6,P8":TRAVEL,"P7_DET":TRAVEL-DET},
            "nominal_lead_of_power_contacts_mm":DET,
            "contact_timing_qualification":"BLOCKED for unselected stock headers. The R2 button geometry allows per-pin gauged compensation.",
            "scope":list(summary),
            "configuration_summary":{k:[{"phase":r["phase"],"status_counts":r["status_counts"]} for r in v]
                                     for k,v in summary.items()}}
    write(args.out/"NECK_TRAJECTORY.json",report)


if __name__=="__main__":
    main()
