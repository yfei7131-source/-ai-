
import json
import sys
from pathlib import Path
import numpy as np
from scipy.optimize import minimize
from solve_spline import A,B,C,CP,CPP,END,LENGTH,N,ORIGIN,RAD,START,weights,xyz

S=np.linspace(0,1,len(C))
# Stock cells in the R-mirrored working frame, from WP1 geometry. Updated by WP3 relief/gland run.
FIXED=(
 ([.05,-1.31,-4.02],[3.31,2.16,.02]), # driven by measured HNG_FIX extents
 ([1.69,-.72,-3.95],[2.71,.72,-.05]),
 ([-.8,6.2,-4.8],[0.,7.05,16.]),
)
MOVING=(
 ([1.095,-1.18,-2.83],[3.31,1.18,-1.17]),
 ([2.80,.54,-2.71],[9.,2.15,-1.29]),
 ([5.20,.3,-4.8],[14.,6.2,-3.95]),
 ([5.20,.3,3.95],[14.,6.2,4.8]),
 ([5.20,6.2,-4.8],[14.,7.05,4.8]),
 ([5.20,-.55,-4.8],[14.,.3,4.8]),
 ([10.4,.5,2.1],[11.8,6.1,3.65]),
 ([12.2,3.7,-3.7],[15.,4.5,3.7]),
)

def signed_box(points, lower, upper):
    q=np.maximum(lower-points,points-upper)
    return np.linalg.norm(np.maximum(q,0),axis=-1)+np.minimum(q.max(axis=-1),0)

def solve(angle,side,tip,seed, margin=.33):
    end,q=xyz(angle,side)
    t0,t1=tip
    t1=q.apply(t1)
    inv=q.inv()
    width_ref=(1-S[:,None])*np.array([0,1,0])+S[:,None]*q.apply([0,1,0])
    def polygon(x):
        return np.vstack((START,START+t0*x[0],x[2:].reshape(N-4,3),end-t1*x[1],end))
    def length(x):
        return np.linalg.norm(A@polygon(x),axis=1)@weights
    def values(x):
        P=polygon(x)
        v=CP@P
        a=CPP@P
        speed=np.linalg.norm(v,axis=1)
        tv=v/np.maximum(speed,1e-8)[:,None]
        curv=np.linalg.norm(np.cross(v,a),axis=1)/np.maximum(speed,1e-8)**3
        path=C@P
        ww=width_ref-(width_ref*tv).sum(axis=1)[:,None]*tv
        wd=np.linalg.norm(ww,axis=1)
        w=ww/np.maximum(wd,1e-8)[:,None]
        return P,path,curv,speed,w
    def constr(x):
        P,path,k,speed,w=values(x)
        corners = (path[:,None,:]+w[:,None,:]*np.array([-1,-.5,0,.5,1])[None,:,None])[::2]
        op=ORIGIN+inv.apply((corners-ORIGIN).reshape(-1,3)).reshape(corners.shape)
        dists=[]
        for boxes,samples in ((FIXED,corners),(MOVING,op)):
            # Add the 0.06 mm half thickness to the narrow-phase planning margin.
            for lo,hi in boxes:
                distances=signed_box(samples,np.array(lo),np.array(hi))
                dists.extend(np.min(distances,axis=1) - (margin+.06))
        return np.r_[40*(1/RAD-k), speed-1, path[:,0]-.05,14.-path[:,0], 4.45-path[:,2], path[:,2]+4.25, dists]
    def cost(x):
        p,path,k,speed,w=values(x)
        return np.mean((p-seed)**2)+.020*np.mean(k*k)+.007*np.mean((path[:,1]-4.)**2)
    start=np.r_[np.clip(np.linalg.norm(seed[1]-START),.18,2.5),np.clip(np.linalg.norm(end-seed[-2]),.18,2.5),seed[2:-2].ravel()]
    res=minimize(cost,start,method="SLSQP",bounds=[(.18,2.5)]*2+[(None,None)]*(3*(N-4)),
                 constraints=[{"type":"eq","fun":lambda x: length(x)-LENGTH},{"type":"ineq","fun":constr}],
                 options={"ftol":2e-7,"maxiter":180})
    P,path,curv,speed,w=values(res.x)
    m=constr(res.x)
    return P,abs(length(res.x)-LENGTH),float(np.min(m)),res.nit,float(1/curv.max()),int(np.argmin(m))

def run(side,alpha,step,margin,beta):
    angle=np.deg2rad(alpha)
    bend=np.deg2rad(beta)
    tip=np.array([[np.cos(angle),0,-np.sin(angle)],[np.cos(bend),0,np.sin(bend)]])
    plain=json.loads(Path(f"spline_{alpha:.1f}_{side}_True.json").read_text())
    moves=plain["moves"]
    prev=np.asarray(moves["0"])
    u=np.linspace(0,1,N)[:,None]
    solved={}
    for a in range(0,91,step):
        if a:
            old_end,_=xyz(a-step,side)
            end,_=xyz(a,side)
            prev=prev+u*(end-old_end)
        P,err,defect,nit,rad,where=solve(a,side,tip,prev,margin)
        print(side,a,"len error",round(err,7),"constraint residual",round(defect,5),"iterations",nit,"Rmin",round(rad,5),"index",where,flush=True)
        if err>1e-4 or defect<-.0003:
            if str(a) in moves:
                init=np.array(moves[str(a)])
                P,err,defect,nit,rad,where=solve(a,side,tip,init,margin)
                print("alternate",a,err,defect,nit,rad,where,flush=True)
            if err>1e-4 or defect<-.0003:
                break
        solved[a]=P.tolist()
        prev=P
    Path(f"solve_dense_{side}_{alpha:g}_{beta:g}_{step}_{margin:g}.json").write_text(
        json.dumps({"tangent":tip.tolist(),"moves":solved,"side":side,"margin_mm":margin},indent=2))

if __name__=="__main__":
    run(int(sys.argv[1]),float(sys.argv[2]),int(sys.argv[3]),float(sys.argv[4]),float(sys.argv[5]))
