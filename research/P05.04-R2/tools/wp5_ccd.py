"""Verify full native-mesh fold domains, retaining the V2 exhaustion and area invariants."""
import argparse
from itertools import combinations
import math
from pathlib import Path
import time
from collections import Counter

from compile_wp5 import read, write
from coaxial_proof import axial_proof, radial_bound
from wp5_mesh import ERROR_MM, VOLUME_MM3, MeshLibrary, aabb_gap, intersection, triangle_query

MIN_STEP_DEG=.012
FPC_TARGET_MM=.300
FPC_HINGE_LOCAL_TARGET_MM=.405


def measure(cell):
    return math.prod(hi-lo for lo,hi in cell)


def adaptive(domain, classify, weights, min_span, max_evals, timeout):
    """Split into disjoint boxes, preserving both witnesses and every unverified box."""
    t0=time.perf_counter()
    pending=[domain]
    certified=[]
    blocked=[]
    witnesses=[]
    evals=0
    min_lower=math.inf
    min_narrow=math.inf
    while pending:
        if evals>=max_evals or time.perf_counter()-t0>=timeout:
            reason="MAX_EVALS_EXCEEDED" if evals>=max_evals else "TIMEOUT_EXCEEDED"
            blocked.extend({"cell":c,"reason":reason} for c in pending)
            break
        cell=pending.pop()
        evals+=1
        try:
            eval_result=classify(cell)
        except (ValueError,ArithmeticError,RuntimeError) as exc:
            blocked.append({"cell":cell,"reason":"NUMERICS","error":str(exc)})
            continue
        state,gap,narrow,details=eval_result
        if narrow is not None:
            min_narrow=min(min_narrow,narrow)
        if state=="CLEAR":
            certified.append(measure(cell))
            min_lower=min(min_lower,gap)
            continue
        if state=="COLLISION":
            witnesses.append({"cell_with_witness":cell,**details})
            # A witness rejects the pair. Its cell and all remaining cells lack clearance proof.
            blocked.append({"cell":cell,"reason":"COLLISION_CELL_EXTENT_UNRESOLVED"})
            blocked.extend({"cell":c,"reason":"REJECTED_PAIR_REMAINDER_UNRESOLVED"} for c in pending)
            break
        sizes=[hi-lo for lo,hi in cell]
        active=[i for i,val in enumerate(sizes) if val>min_span]
        if not active:
            blocked.append({"cell":cell,"reason":"MINIMUM_INTERVAL_REACHED","nearest_lower_mm":gap,**details})
            continue
        i=max(active,key=lambda j:sizes[j]*weights[j])
        mid=sum(cell[i])/2
        pending.extend([cell[:i]+((lo,hi),)+cell[i+1:] for lo,hi in ((cell[i][0],mid),(mid,cell[i][1]))])
    total=measure(domain)
    safe=math.fsum(certified)
    remainder=math.fsum(measure(x["cell"]) for x in blocked)
    conservation=abs(total-safe-remainder)
    if conservation>max(1e-12,1e-12*total):
        raise ValueError(f"V2 partition accounting violated: {total} != {safe}+{remainder}")
    return {"status":"COLLISION_WITNESS" if witnesses else "BLOCKED" if blocked else "CERTIFIED_NOMINAL_CLEAR",
            "tested_cells":evals,"clear_cells":len(certified),"verified_measure":safe,
            "blocked_measure":remainder,"domain_measure":total,"area_conservation_error":conservation,
            "minimum_certified_lower_mm":min_lower if math.isfinite(min_lower) else None,
            "minimum_tested_triangle_distance_mm":min_narrow if math.isfinite(min_narrow) else None,
            "blocked_intervals":blocked,"witnesses":witnesses,"elapsed_s":time.perf_counter()-t0}


def relative_axes(a,b):
    if a.frame==b.frame and not (a.flex or b.flex):
        return ()
    return tuple(s for s in "RL" if s in (a.side,b.side))


def goal(a,b):
    flex, other = (a, b) if a.flex else (b, a)
    if not flex.flex:
        return 0.
    local_support = ("FPC_FIX_ANCHOR_", "FPC_MOV_ANCHOR_", "FPC_CASSETTE_")
    if other.name.endswith("_" + flex.side) and other.name.startswith(local_support):
        return FPC_HINGE_LOCAL_TARGET_MM
    return FPC_TARGET_MM


def controller(a,b,axes,required):
    # Only radius-near faces can reach the required distance to a fixed partner.
    a_cap=radial_bound(b,a.side)+required if a.side and not (b.side or a.flex) else None
    b_cap=radial_bound(a,b.side)+required if b.side and not (a.side or b.flex) else None
    def evaluate(cell):
        angles={s:(lo+hi)/2 for s,(lo,hi) in zip(axes,cell)}
        limits={s:(hi-lo)/2 for s,(lo,hi) in zip(axes,cell)}
        ma,ea=a.step(limits.get(a.side,0.))
        mb,eb=b.step(limits.get(b.side,0.))
        pa=a.at(angles.get(a.side,0.))
        pb=b.at(angles.get(b.side,0.))
        broadened=aabb_gap(pa.bounds+[-ea,ea],pb.bounds+[-eb,eb])-ERROR_MM
        if broadened>required:
            return "CLEAR",broadened,None,{}
        # Refine the narrow-phase displacement bound. The broad-phase swept boxes above use full radii.
        if a_cap is not None and a.radius>0:
            ma*=min(1.,a_cap/a.radius)
        if b_cap is not None and b.radius>0:
            mb*=min(1.,b_cap/b.radius)
        factor=sum(2*math.sin(math.radians(limits.get(c.side,0.))/2)
                   for c,cap in ((a,a_cap),(b,b_cap)) if cap is not None and cap<c.radius)
        threshold=ma+mb+required+ERROR_MM
        d,volume,near,method=triangle_query(pa,pb,threshold)
        sampled=d if method=="TRIANGLE_DISTANCE" or near else None
        details={"angles_deg":angles,"center_test":method}
        if volume>VOLUME_MM3:
            details["intersection_mm3"]=volume
            h=pa.solid ^ pb.solid
            details["intersection_bounds_mm"]=list(h.bounding_box())
            return "COLLISION",0.,sampled,details
        lower=required+(d-ma-mb-ERROR_MM-required)/(1+factor)
        if not near and lower>required:
            return "CLEAR",lower,sampled,{}
        return "SPLIT",lower,sampled,details
    return evaluate


def affected_routes(axes,intervals):
    routes=set()
    projected=[(dict(zip(axes,row["cell"]))) for row in intervals]
    for c in projected:
        r,l=c.get("R",(0,90)),c.get("L",(0,90))
        if l[0]<=0<=l[1]:
            routes.update(("R_ONLY","R_THEN_L"))
        if r[0]<=0<=r[1]:
            routes.update(("L_ONLY","L_THEN_R"))
        if r[0]<=90<=r[1]:
            routes.add("R_THEN_L")
        if l[0]<=90<=l[1]:
            routes.add("L_THEN_R")
        if max(r[0],l[0])<=min(r[1],l[1]):
            routes.add("SYNCHRONOUS")
        routes.add("MIXED")
    return sorted(routes)


def scan_variant(scene, max_evals, pair_timeout, time_budget, variant, shortlist=None):
    t0=time.perf_counter()
    const=[]
    dynamic=[]
    analytical=[]
    swept_records=[]
    constant_count=0
    min_swept=math.inf
    for a,b in combinations(scene.values(),2):
        if shortlist and not any(k in a.name or k in b.name for k in shortlist):
            continue
        names=[a.name,b.name]
        dims=relative_axes(a,b)
        if not dims:
            constant_count+=1
            pa,pb=a.at(0.),b.at(0.)
            v=intersection(pa,pb)
            if v>VOLUME_MM3:
                const.append({"parts":names,"intersection_mm3":v,
                              "intersection_bounds_mm":list((pa.solid^pb.solid).bounding_box())})
            continue
        required=goal(a,b)
        lower=aabb_gap(a.sweep,b.sweep)-ERROR_MM
        if lower>required:
            swept_records.append([names,dims,lower])
            min_swept=min(min_swept,lower)
            continue
        proof=axial_proof(a,b,dims,required)
        if proof:
            analytical.append({"parts":names,"axes":dims,"interval_deg":[0,90],**proof})
            continue
        left=max(0.,min(pair_timeout,time_budget-(time.perf_counter()-t0)))
        weights=[sum(x.radius for x in (a,b) if x.side==side) for side in dims]
        result=adaptive(tuple((0.,90.) for _ in dims),controller(a,b,dims,required),
                        weights,MIN_STEP_DEG,max_evals,left)
        row={"parts":names,"axes":dims,"required_clearance_mm":required,**result}
        if row["blocked_intervals"]:
            row["routes_intersecting_unresolved"]=affected_routes(dims,row["blocked_intervals"])
        dynamic.append(row)
        if row["witnesses"]:
            print("WITNESS",variant,names,row["witnesses"][0],flush=True)
    summary={"constant_overlap_witnesses":const,"co_moving_or_fixed_pairs_tested":constant_count,
             "swept_mesh_AABB_certifications":len(swept_records),
             "swept_mesh_AABB_pair_records":swept_records,
             "swept_box_minimum_lower_mm":min_swept if math.isfinite(min_swept) else None,
             "analytical_full_interval_pairs":analytical,
             "evaluated_dynamic_pairs":dynamic,"pair_status_counts":dict(Counter(x["status"] for x in dynamic)),
             "elapsed_s":time.perf_counter()-t0}
    print("VARIANT",variant,"constant overlaps",len(const),"swept",len(swept_records),
          "adaptive",summary["pair_status_counts"],"seconds",round(summary["elapsed_s"],2),flush=True)
    return summary


def history(base,candidate,scenes):
    known={}
    for row in read(base/"HISTORICAL_18_PAIR_REPLAY.json"):
        known[tuple(row["parts"])]=row["checks"]
    if len(known)!=18:
        raise ValueError("Baseline contains unexpected historical overlap pair count")
    old=MeshLibrary(base)
    old_pose=read(base/"ASSEMBLY_DEFINES_READBACK.json")
    old_scenes={v:old.scene(old_pose[v+"_R00_L00"]["instances"]) for v in ("A0","A1","A2")}
    report=[]
    for names,variants in sorted(known.items()):
        va=[]
        for prior in variants:
            variant=prior["variant"]
            reference=prior["revised_mm3"]
            before=intersection(*(old_scenes[variant][t].at(0) for t in names))
            bodies=[scenes[variant][t].at(0) for t in names]
            after=intersection(*bodies)
            d_after=triangle_query(*bodies,float("inf"))[0]
            if abs(before-reference)>1e-4:
                raise ValueError(f"Historical mesh volume not reproduced: {variant} {names}, {before} vs {reference}")
            va.append({"variant":variant,"historical_original_mm3":prior["historical_original_mm3"],"previous_inventory_mm3":reference,"reproduced_mm3":before,
                       "revised_mm3":after,"revised_triangle_gap_mm":d_after,"status":"CLEARED_NOMINAL" if after<=VOLUME_MM3 else "INTERFERENCE"})
        if any("HNG_STOP" in v for v in names):
            cause="stator carrier through protected optical package or mount"
        elif any("ORING" in v for v in names):
            cause="foreign rigid part intrudes into seal. This is outside the legitimate compression interface."
        elif any("BOSS" in v for v in names):
            cause="structural boss exceeds rail relief; no designed interference fit"
        else:
            cause="rigid stock through a transducer or its retaining space"
        report.append({"parts":names,"classification":"UNINTENDED_RIGID_INTERFERENCE",
                       "physics":cause,"checks":va})
    return report


def scenes_from(folder):
    record=read(folder/"ASSEMBLY_DEFINES_READBACK.json")
    m=MeshLibrary(folder)
    return {v:m.scene(record[v+"_R00_L00"]["instances"]) for v in ("A0","A1","A2")}


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--base",required=True,type=Path)
    ap.add_argument("--validation",required=True,type=Path)
    ap.add_argument("--out",required=True,type=Path)
    ap.add_argument("--max-evals",default=18000,type=int)
    ap.add_argument("--pair-seconds",default=5.,type=float)
    ap.add_argument("--variant-seconds",default=210.,type=float)
    ap.add_argument("--only",nargs="+")
    ap.add_argument("--history-only",action="store_true")
    a=ap.parse_args()
    scenes=scenes_from(a.validation)
    history_result=history(a.base,a.validation,scenes)
    write(a.out/"HISTORICAL_18_PAIR_REPLAY.json",history_result)
    print("HISTORICAL_REPLAY",len(history_result),
          sum(all(c["status"]=="CLEARED_NOMINAL" for c in r["checks"]) for r in history_result),flush=True)
    if a.history_only:
        return
    variant_results={}
    signature={}
    for variant,scene in scenes.items():
        key=tuple((n,c.frame,tuple(c.offset)) for n,c in scene.items())
        if key in signature:
            variant_results[variant]={"geometry_and_poses_identical_to":signature[key]}
            continue
        signature[key]=variant
        variant_results[variant]=scan_variant(scene,a.max_evals,a.pair_seconds,a.variant_seconds,variant,a.only)
        write(a.out/f"{variant}_CERTIFICATES.json",variant_results[variant])
    right_variants={}
    if not a.only:
        library=MeshLibrary(a.validation)
        echoes=read(a.validation/"ASSEMBLY_DEFINES_READBACK.json")
        for variant in ("A0","A1"):
            default=scenes[variant]
            actual=library.scene(echoes[f"{variant}_OPEN_RIGHT_ONLY"]["instances"])
            introduced=set(actual)-set(default)
            for name in set(actual)&set(default):
                if actual[name].frame!=default[name].frame or list(actual[name].offset)!=list(default[name].offset):
                    introduced.add(name)
            if not introduced:
                raise ValueError("Right-only geometry delta missing")
            delta=scan_variant(actual,a.max_evals,a.pair_seconds,a.variant_seconds,
                               variant+"_RIGHT_ONLY",sorted(introduced))
            write(a.out/f"{variant}_RIGHT_ONLY_DELTA_CERTIFICATES.json",delta)
            right_variants[variant]={
                "new_or_reposed":sorted(introduced),"removed":sorted(set(default)-set(actual)),
                "unchanged_pair_proof":variant,"delta_pair_status":delta["pair_status_counts"],
                "delta_broad_phase_count":delta["swept_mesh_AABB_certifications"],
                "delta_invariant_witnesses":delta["constant_overlap_witnesses"]}
        right_variants["A2"]={"geometry_and_poses_identical_to":"A1_RIGHT_ONLY"}
    write(a.out/"FOLD_CCD.json",{"scope_only":a.only,"unit":"degrees, mm","candidate_not_for_fab":True,
          "required_FPC_clearance_mm":FPC_TARGET_MM,
          "required_FPC_local_hinge_gap_for_WC_screen_mm":FPC_HINGE_LOCAL_TARGET_MM,
          "numeric_margin_mm":ERROR_MM,
          "per_pair_intervals_are_not_global_area_percentages":True,
          "right_only_configurations":right_variants,
          "variants":{k:({kk:vv for kk,vv in r.items() if kk not in ("evaluated_dynamic_pairs","swept_mesh_AABB_pair_records")}
                         if "evaluated_dynamic_pairs" in r else r) for k,r in variant_results.items()}})


if __name__=="__main__":
    main()
