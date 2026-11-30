"""Native STL bodies, canonical poses and motion bounds for the WP5 collision engine."""
from dataclasses import dataclass
from functools import lru_cache
import math

import fcl
import manifold3d as m3
import numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation
import trimesh

from compile_wp5 import read
from fpc_material import (ANGLES, AXIAL, FIXED_DEG, OPEN_END_DEG, PIVOTS, PROJECT,
                          RADIUS, SEGMENTS, STEP_DEG, THICKNESS, WIDTH, frame, native_vertices)
from mesh_check import load_stl

ERROR_MM = .002
VOLUME_MM3 = 1e-5
AXIS = frame("R")[:,2]
ORTHOGONAL_AXES = np.sqrt(1-AXIS**2)
IDENTITY = np.eye(3)


def box(vertices):
    return np.stack([vertices.min(axis=0),vertices.max(axis=0)])


def aabb_gap(a,b):
    return float(np.linalg.norm(np.maximum(np.maximum(a[0]-b[1],b[0]-a[1]),0.)))


def crosses(a,b,tol=0.):
    return np.all(np.minimum(a[1],b[1])-np.maximum(a[0],b[0])>tol)


def make_bvh(vertices,faces):
    model=fcl.BVHModel()
    model.beginModel(len(vertices),len(faces))
    model.addSubModel(np.ascontiguousarray(vertices),np.ascontiguousarray(faces))
    model.endModel()
    return model


def make_solid(vertices,faces):
    solid=m3.Manifold(m3.Mesh(np.ascontiguousarray(vertices,dtype="float32"),
                              np.ascontiguousarray(faces,dtype="uint32")))
    if solid.status() != m3.Error.NoError:
        raise ValueError(f"Invalid triangle solid {solid.status()}")
    return solid


@lru_cache(maxsize=4096)
def rigid_pose(side,angle):
    sign=-1 if side=="R" else 1
    p=np.asarray(PIVOTS[side])
    R=Rotation.from_rotvec(sign*math.radians(angle)*AXIS).as_matrix()
    return R,p-R@p


def fpc_velocity(amplitudes):
    """Upper bound on the velocity of every 3D boundary vertex in mm/radian."""
    delta=max(abs(np.diff(amplitudes)))/math.radians(STEP_DEG)
    peak=max(amplitudes)
    r=RADIUS+peak
    phi_max=math.radians(360-FIXED_DEG+OPEN_END_DEG)
    phi_min=phi_max-math.pi/2
    # d_theta of raw tangent C_u; derivative of normalization is <= this / |C_u|.
    tangent_rate=math.pi*delta + math.pi*peak + delta*phi_max + r + r*phi_max
    return math.ceil((delta+r+THICKNESS/2*tangent_rate/(RADIUS*phi_min))*1000)/1000


@dataclass
class Posed:
    vertices: np.ndarray
    faces: np.ndarray
    bounds: np.ndarray
    obj: object
    _solid: object
    shell_bounds: tuple

    @property
    def solid(self):
        if self._solid is None:
            self._solid=make_solid(self.vertices,self.faces)
        return self._solid


class Asset:
    def __init__(self,path):
        self.mesh=load_stl(path)[0]
        self.vertices=self.mesh.vertices
        self.faces=self.mesh.faces
        self.bounds=self.mesh.bounds
        self.bvh=make_bvh(self.vertices,self.faces)
        self.solid=make_solid(self.vertices,self.faces)
        components=trimesh.graph.connected_components(self.mesh.face_adjacency,
                                                      nodes=np.arange(len(self.faces)))
        self.component_corners=tuple(trimesh.bounds.corners(box(self.vertices[np.unique(self.faces[c])]))
                                     for c in components)

    def position(self,R,t):
        v=self.vertices@R.T+t
        shell=tuple(box(c@R.T+t) for c in self.component_corners)
        T=np.column_stack([R,t])
        return Posed(v,self.faces,box(v),fcl.CollisionObject(self.bvh,fcl.Transform(R,t)),
                     self.solid.transform(T),shell)


class Component:
    def __init__(self,name,frame_name,offset,asset,amplitudes):
        self.name=name
        self.frame=frame_name
        self.side=frame_name[-1] if frame_name in ("hinge_R","hinge_L","deforming_R","deforming_L") else None
        self.flex=frame_name.startswith("deforming_")
        self.asset=asset
        self.offset=np.asarray(offset,dtype=float)
        self.amplitudes=amplitudes
        self._cache=lru_cache(maxsize=96)(self._position)
        if not self.side:
            self.radius=0.
            self.sweep=asset.bounds+self.offset
        elif self.flex:
            assert not self.offset.any()
            self.radius=fpc_velocity(amplitudes)
            control=native_vertices(self.side,0.,amplitudes[0])
            distances,idx=cKDTree(control).query(asset.vertices)
            if len(set(idx))!=len(control) or max(distances)>.00006:
                raise ValueError(f"FPC native topology/vertex mismatch {name}")
            self.flex_faces=idx[asset.faces]
            span=(RADIUS+max(amplitudes)+THICKNESS/2)*ORTHOGONAL_AXES
            span+=abs(AXIS)*WIDTH/2
            center=np.asarray(PIVOTS[self.side])+AXIAL*AXIS
            self.sweep=np.stack([center-span,center+span])
        else:
            p=np.asarray(PIVOTS[self.side])
            rel=asset.vertices+self.offset-p
            ax=(rel@AXIS)[:,None]*AXIS
            C=rel-ax
            S=(-1 if self.side=="R" else 1)*np.cross(AXIS,rel)
            K=p+ax
            A=np.hypot(C,S)
            emax=(C>=0)&(S>=0)
            emin=(C<=0)&(S<=0)
            lo=K+np.where(emin,-A,np.minimum(C,S))
            hi=K+np.where(emax,A,np.maximum(C,S))
            self.sweep=np.stack([lo.min(axis=0),hi.max(axis=0)])
            self.radius=float(np.linalg.norm(C,axis=1).max())

    def _position(self,angle):
        if self.flex:
            amp=float(np.interp(angle,ANGLES,self.amplitudes))
            v=native_vertices(self.side,angle,amp)
            bounds=box(v)
            return Posed(v,self.flex_faces,bounds,fcl.CollisionObject(make_bvh(v,self.flex_faces)),
                         None,(bounds,))
        if self.side:
            R,t=rigid_pose(self.side,angle)
            return self.asset.position(R,t+R@self.offset)
        return self.asset.position(IDENTITY,self.offset)

    def at(self,angle):
        return self._cache(float(angle) if self.side else 0.)

    def step(self,halfspan_deg):
        d=math.radians(halfspan_deg)
        bound=self.radius*(d if self.flex else 2*math.sin(d/2))
        return bound,ORTHOGONAL_AXES*bound


class MeshLibrary:
    def __init__(self,folder):
        self.folder=folder
        self.get=lru_cache(maxsize=None)(self._asset)
        self.amplitudes=read(PROJECT/"ssot/FPC_MATERIAL_COORDINATES.json")["amplitude_mm"]

    def _asset(self,name):
        return Asset(self.folder/"stl/parts"/(name+".stl"))

    def scene(self,instances):
        scene={r["id"]:Component(r["id"],r["frame"],r["offset_mm"],self.get(r["id"]),self.amplitudes)
               for r in instances}
        assert len(scene)==len(instances)
        return scene


def intersection(a,b):
    if not crosses(a.bounds,b.bounds):
        return 0.
    hit=a.solid ^ b.solid
    if hit.status()!=m3.Error.NoError:
        raise ValueError(f"Intersection status {hit.status()}")
    return max(0.,float(hit.volume()))


def possible_containment(a,b):
    # If disjoint surfaces enclose one shell of the other solid, its bounding box is enclosed.
    return any(np.all(s[0] >= b.bounds[0]-ERROR_MM) and np.all(s[1] <= b.bounds[1]+ERROR_MM)
               for s in a.shell_bounds)


def triangle_query(a,b,request_clearance=0.):
    """Return exact-triangle-library distance and solid witness when necessary."""
    broad=aabb_gap(a.bounds,b.bounds)
    if broad>request_clearance:
        return broad,0.,False,"STL_AABB_LOWER"
    result=fcl.CollisionResult()
    n=fcl.collide(a.obj,b.obj,fcl.CollisionRequest(num_max_contacts=1,enable_contact=False),result)
    if n or possible_containment(a,b) or possible_containment(b,a):
        v=intersection(a,b)
        if v>VOLUME_MM3:
            return 0.,v,True,"SOLID_WITNESS"
    if n:
        return 0.,0.,True,"SURFACE_CONTACT"
    distance=fcl.distance(a.obj,b.obj,fcl.DistanceRequest(enable_nearest_points=False),fcl.DistanceResult())
    if not math.isfinite(distance) or distance<0.:
        return 0.,0.,True,"DISTANCE_UNRELIABLE"
    return distance,0.,False,"TRIANGLE_DISTANCE"
