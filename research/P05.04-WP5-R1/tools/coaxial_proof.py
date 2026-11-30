"""Clearance proofs for full-turn coaxial pairs using clipped native mesh triangles."""
import math
import numpy as np

from fpc_material import AXIAL, PIVOTS, RADIUS, THICKNESS, WIDTH
from wp5_mesh import AXIS, ERROR_MM, intersection

BASIS=np.array([[1,0,0],[0,AXIS[2],-AXIS[1]],AXIS])


def local(component):
    return (component.asset.vertices + component.offset - np.asarray(PIVOTS[component.name[-1]]))@BASIS.T


def clip(poly, height, positive):
    direction=1. if positive else -1.
    next_poly=[]
    prior=poly[-1]
    before=direction*(prior[2]-height)
    for point in poly:
        value=direction*(point[2]-height)
        if (value>=0)!=(before>=0):
            next_poly.append(prior+before/(before-value)*(point-prior))
        if value>=0:
            next_poly.append(point)
        prior,before=point,value
    return next_poly


def polygon_radii(poly):
    xy=np.asarray(poly)[:,:2]
    maximum=float(np.linalg.norm(xy,axis=1).max())
    before=np.roll(xy,1,axis=0)
    seg=xy-before
    orientation=before[:,0]*xy[:,1]-before[:,1]*xy[:,0]
    if (np.all(orientation>0) or np.all(orientation<0)) and len(xy)>=3:
        return 0.,maximum
    length2=np.einsum("ij,ij->i",seg,seg)
    dot=-np.einsum("ij,ij->i",before,seg)
    t=np.divide(dot,length2,out=np.zeros(len(dot)),where=length2>1e-18).clip(0.0,1.0)
    return float(np.linalg.norm(before+t[:,None]*seg,axis=1).min()),maximum


def radial_sections(component,lo,hi):
    vertices=local(component)
    for face in component.asset.faces:
        tri=vertices[face]
        if tri[:,2].max()<lo or tri[:,2].min()>hi:
            continue
        poly=clip(tri,lo,True)
        if poly:
            poly=clip(poly,hi,False)
        if poly:
            yield polygon_radii(poly)


def pin_and_rotor(pin,rotor):
    pts=local(pin)
    shaft_cap=-2.459
    listed=[]
    axial_pad=.05
    for z0,z1 in ((float(pts[:,2].min()),shaft_cap),(shaft_cap,float(pts[:,2].max()))):
        pin_radius=max((hi for _,hi in radial_sections(pin,z0,z1)),default=0.)
        rotor_sections=list(radial_sections(rotor,z0-axial_pad,z1+axial_pad))
        if rotor_sections:
            space=min(lo for lo,_ in rotor_sections)-pin_radius
            listed.append({"axial_slab_mm":[z0,z1],"pin_outer_r_mm":pin_radius,
                           "moving_surface_min_radial_clearance_mm":space})
        else:
            listed.append({"axial_slab_mm":[z0,z1],"pin_outer_r_mm":pin_radius,
                           "moving_boundary_absent_in_slab":True})
    low=min((r.get("moving_surface_min_radial_clearance_mm",math.inf) for r in listed))
    if low>ERROR_MM and intersection(pin.at(0),rotor.at(0))<1e-5:
        return {"rule":"Coaxial rotation preserves each radial/axial coordinate; every rotating triangle "
                       "in each pin slab was clipped to check radius. An initial native solid overlap "
                       "test fixes occupancy of the connected shaft corridor.","lower_mm":min(low,axial_pad)-ERROR_MM,
                "slabs":listed}
    return None


def cassette_and_member(cassette,other):
    floor=-6.825
    # Triangles above the floor must belong either to the central hub or to the outer rim.
    sections=list(radial_sections(cassette,floor,10.))
    hub_max=max((hi for lo,hi in sections if hi<=1.4),default=0.)
    rim_min=min((lo for lo,hi in sections if hi>1.4),default=math.inf)
    if hub_max<1.0 or rim_min<5.7:
        return None
    if other.flex:
        bot=AXIAL-WIDTH/2
        minimum=RADIUS-THICKNESS/2
        maximum=RADIUS+max(other.amplitudes)+THICKNESS/2
    else:
        pts=local(other)
        # A separating support halfspace ensures the interior cannot contain the axis.
        probe=pts[:,:2].mean(axis=0)
        probe=probe/np.linalg.norm(probe)
        if np.min(pts[:,:2]@probe)<=0:
            return None
        bot=float(pts[:,2].min())
        vals=[polygon_radii(pts[face]) for face in other.asset.faces]
        minimum=min(a for a,_ in vals)
        maximum=max(b for _,b in vals)
    gap=min(bot-floor,minimum-hub_max,rim_min-maximum)-ERROR_MM
    if gap<=0:
        return None
    return {"rule":"Full-angle radial and axial separation from the native cassette floor, hub and rim",
            "lower_mm":gap,"moving_K_min_mm":bot,"moving_r_interval_mm":[minimum,maximum],
            "hub_native_outer_radius_mm":hub_max,"rim_native_inner_radius_mm":rim_min,"floor_split_mm":floor}


def axial_proof(a,b,dims,required):
    for first,second in ((a,b),(b,a)):
        if first.name.startswith("HNG_PIN_") and second.name.startswith("HNG_MOV_"):
            if len(dims)==1 and first.name[-1]==second.name[-1]:
                return pin_and_rotor(first,second)
        if first.name.startswith("FPC_CASSETTE_") and second.name.startswith(("FPC_MOV_ANCHOR_","FPC_DYN_FLEX_")):
            if len(dims)==1 and first.name[-1]==second.name[-1]:
                proof=cassette_and_member(first,second)
                if proof and proof["lower_mm"]>required:
                    return proof
    return None


def radial_bound(component,side):
    v=component.asset.vertices+component.offset-np.asarray(PIVOTS[side])
    parallel=v@AXIS
    return float(np.linalg.norm(v-parallel[:,None]*AXIS,axis=1).max())
