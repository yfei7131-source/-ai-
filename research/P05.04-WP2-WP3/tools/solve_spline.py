import argparse
import json
import os
from pathlib import Path
import sys
import numpy as np
from scipy.interpolate import BSpline
from scipy.optimize import minimize
from scipy.spatial.transform import Rotation

N=12
K=3
TV=np.r_[[0]*K, np.linspace(0,1,N-K+1), [1]*K]
B=BSpline(TV,np.eye(N),K)
SAMPLES=np.unique(np.r_[np.linspace(0,1,217),TV])
C=B(SAMPLES)
CP=B.derivative(1)(SAMPLES)
CPP=B.derivative(2)(SAMPLES)
Q,W=np.polynomial.legendre.leggauss(8)
p=np.unique(TV)
ts=np.concatenate([(lo+hi)/2+(hi-lo)/2*Q for lo,hi in zip(p[:-1],p[1:])])
weights=np.concatenate([(hi-lo)/2*W for lo,hi in zip(p[:-1],p[1:])])
A=B.derivative(1)(ts)
RAD=1.54
START=np.array([2.2,3.65,.8])
END=np.array([9.,4.65,.8])
ORIGIN=np.array([2.2,0,-2.])
LENGTH=15.0

def xyz(angle,cant_side):
    cant=np.deg2rad(-6.5*cant_side)
    q=Rotation.from_rotvec(np.deg2rad(-angle)*np.array([0,np.sin(cant),np.cos(cant)]))
    return ORIGIN+q.apply(END-ORIGIN),q

def solve(angle, side, tip, prev, enforce_pocket=True):
    end,q=xyz(angle,side)
    t0,t1=tip
    t1=q.apply(t1)
    def polygon(x):
        return np.vstack((START,START+t0*x[0],x[2:].reshape(N-4,3),end-t1*x[1],end))
    def length(x):
        return np.linalg.norm(A@polygon(x),axis=1)@weights
    def values(x):
        P=polygon(x)
        v=CP@P
        a=CPP@P
        speed=np.linalg.norm(v,axis=1)
        curv=np.linalg.norm(np.cross(v,a),axis=1)/np.maximum(speed,1e-8)**3
        return P,C@P,curv,speed
    def constr(x):
        p,path,k,speed=values(x)
        return np.r_[100*(1/RAD-k), speed-1, path[:,0]-.2,14.-path[:,0],
                     path[:,2]+3.50, 3.40-path[:,2],
                     5.65-path[:,1], path[:,1]-(-10.5 if angle else 2.4)]
    def cost(x):
        p,path,k,speed=values(x)
        change=np.mean((p-prev)**2)
        return change+.04*np.mean(k*k)+.006*np.mean((path[:,1]-4.)**2)
    start=np.r_[max(.25,np.linalg.norm(prev[1]-START)),max(.25,np.linalg.norm(end-prev[-2])),prev[2:-2].ravel()]
    if not enforce_pocket:
        def constr(x):
            _,path,k,speed=values(x)
            return np.r_[100*(1/RAD-k), speed-1]
    res=minimize(cost,start,method="SLSQP", bounds=[(.18,2.5)]*2+[(None,None)]*(3*(N-4)),
        constraints=[{"type":"eq","fun":lambda x: length(x)-LENGTH},{"type":"ineq","fun":constr}],
        options={"ftol":2e-8,"maxiter":150})
    P,path,curv,speed=values(res.x)
    err=abs(length(res.x)-LENGTH)
    defect=float(np.min(constr(res.x)))
    return P,err,defect,res.nit,float(1/curv.max())

def run(tangent_deg, side, pocket):
    r=np.deg2rad(tangent_deg)
    t0=np.array([np.cos(r),0,-np.sin(r)])
    t1=np.array([np.cos(r),0,np.sin(r)])
    tip=np.array((t0,t1))
    u=np.linspace(0,1,N)[:,None]
    seed=(1-u)*START+u*END
    seed[:,0]-=1.8*np.sin(2*np.pi*u[:,0])
    seed[:,2]-=4.7*np.sin(np.pi*u[:,0])
    prev=seed
    moves={}
    for a in range(0,91,5):
        if a:
            old_end,_=xyz(a-5,side)
            end,_=xyz(a,side)
            prev=prev+u*(end-old_end)
        controls,err,defect,nit,rad=solve(a,side,tip,prev,pocket)
        print(tangent_deg,side,pocket,a,"length err",round(err,6),"constraint",round(defect,6),"min R",round(rad,4),"nit",nit,
             "z",np.round((C@controls)[:,2].min(),4),flush=True)
        if err>1e-4 or defect<-.0001:
            break
        moves[a]=controls.tolist()
        prev=controls
    f=Path(f"spline_{tangent_deg}_{side}_{pocket}.json")
    f.write_text(json.dumps({"tangent":tip.tolist(),"moves":moves,"side":side,"pocket":pocket},indent=2))

if __name__=="__main__":
    run(float(sys.argv[1]),int(sys.argv[2]),len(sys.argv)<=3)
