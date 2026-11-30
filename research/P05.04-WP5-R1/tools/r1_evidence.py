"""Collect R1 mechanical evidence on the compiled part geometry and update the ICD."""
import argparse,csv,math
from pathlib import Path
import numpy as np
from compile_wp5 import ROOT,read,write,sha
from export_placed_scenes import emit_placed
from neck_trajectory import PHASES
from wp5_mesh import MeshLibrary,IDENTITY,intersection,triangle_query,rigid_pose,VOLUME_MM3

def seal(diam,dt,depth,ht,width,wt,gap=.01):
    d0,d1=diam-dt,diam+dt
    h0,h1=depth-ht,depth+ht+gap
    return {"diameter_mm":[d0,d1],"occupied_depth_mm":[h0,h1],"width_mm":[width-wt,width+wt],
            "squeeze_percent":[100*(1-h1/d0),100*(1-h0/d1)],
            "fill_percent":[25*math.pi*d0*d0/(h1*(width+wt)),25*math.pi*d1*d1/(h0*(width-wt))]}

def evidence(base,run):
    meshes=MeshLibrary(run);old=MeshLibrary(base)
    notes={"preload":[],"stops":[]}
    for side in "RL":
        def pose(n,x=0,z=0): return meshes.get(n+"_"+side).position(IDENTITY,np.array([x,0,z]))
        a=pose("HALO_PRELOAD_SCREW")
        strike=pose("PORT_BAND_FLANGE")
        lo,hi=0.,.12
        for _ in range(22):
            mid=(lo+hi)/2
            if intersection(a,pose("PORT_BAND_FLANGE",mid))>VOLUME_MM3:hi=mid
            else:lo=mid
        notes["preload"].append({"side":side,"locked_positive_volume_mm3":intersection(a,strike),
            "first_positive_bearing_witness_axial_draw_mm":[lo,hi],
            "baseline_first_axial_witness_mm":.0926027, "seat_separation_control":"Adjust captive screw to hard mating face and apply controlled preload",
            "nominal_thread_zone_engagement_mm":.96,"retracted_thread_zone_overlap_mm":.43,
            "retention_force_and_torque":"BLOCKED"})
        for angle in (-1.,-.70,0.,.04395,89.74731,90.,90.70,91.):
            R,t=rigid_pose(side,angle)
            a=pose("HNG_STOP")
            b=meshes.get("HNG_MOV_"+side).position(R,t)
            d,v,near,test=triangle_query(a,b,math.inf)
            notes["stops"].append({"side":side,"angle_deg":angle,"mesh_gap_mm":d,"intersection_mm3":v,
                                  "zone":"commanded_operation" if 0<=angle<=90 else "intentional_overtravel_stop"})
    notes["tolerance_chain"]={
        "process_sources":["https://jlccnc.com/capabilities/cnc-machining-service","https://jlc3dp.com/help/article/pa12-hp-nylon",
                           "https://www.farnell.com/datasheets/4127768.pdf"],
        "standard_CNC_feature_variation_allowance_mm":.050,
        "precision_CNC_screen_mm":.025,"PA12_MJF_under100_mm":.30,"PA12_MJF_wall_min_mm":1.,
        "adjuster_axial_stack_terms_mm":{"strike":.05,"keeper":.05,"seat":.05,"adjuster_end":.05},
        "absolute_axial_take_up_required_mm":.20, "available_advance_and_retraction_mm":[.25,.70],
        "minimum_remaining_release_after_worst_location_mm":.50,
        "accepted_seat_gap_budget_mm":.010,
        "mechanical_adjustment":"Setting range absorbs stack. Contact force, preload repeatability, thread locking and wash resistance remain BLOCKED.",
        "port_gland_max_worst_standard":seal(.600,.030,.465,.050,.776,.050),
        "port_gland_precision_screen":seal(.600,.030,.465,.025,.776,.025),
        "gemini_0p8_alternative_recomputed":seal(.80,.03,.62,.03,1.06,.03),
        "seal_gate":"BLOCKED: seal compression/fill remain mixed or fail in worst cases. No IT5 capability or supplier Cpk assumed.",
        "pilot_manufacturing":"Pilot rail details below MJF process limits. A CNC/formed insert is candidate only. Supplier trials, wear and tolerances BLOCKED.",
        "header":[4.2164,3.7364,3.2004],"nominal_normal_stroke_mm":.48,"nominal_det_stroke_mm":.30,
        "nominal_det_lead_mm":.18,"nominal_det_lead_before_mm":.06,
        "det_differential_wc_independent_pin_plus_target_mm":2*.1524+.05,
        "det_sequence_wc_min_mm":.18-2*.1524-.05,
        "nominal_max_payload_fullstroke_min_mm":.889,
        "normal_stroke_wc_net_height_and_seat_mm":[.48-(.254+.120),.48+(.254+.120)],
        "det_stroke_wc_net_height_seat_and_target_mm":[.30-(.254+.120+.050),.30+(.254+.120+.050)],
        "seated_PAD_diam_mm":1.12,
        "max_contact_crown_r_mm":.120+.0254,
        "lateral_alignment_screen":{"local_pitch_and_DATUM_stack_mm_each":[.15,.15],
          "broad_body_translation_additional_mm":.10,
          "pin_angle_max_deg":2.,
          "radial_margin_without_generic_translation_mm":.56-.1454-math.hypot(.15,.15)-4.2164*math.tan(math.radians(2)),
          "radial_margin_with_generic_translation_mm":.56-.1454-math.hypot(.25,.25)-4.2164*math.tan(math.radians(2))},
        "electrical_gate":"BLOCKED: independent worst-case height and lateral fit require model-specific supplier evidence or gauged characterization.",
        "stop_material":"17-4PH H900 retained. Nominal 0.70 deg reserve. CNC angular and load/corner strength qualification BLOCKED."
    }
    part=read(run/"PART_AUDIT.json")
    items=[]
    for name in sorted(part):
        m=meshes.get(name).mesh
        prior=old.get(name).mesh.volume if (base/"stl/parts"/(name+".stl")).exists() else 0.
        items.append({"id":name,"bounds":m.bounds.tolist(),"delta_mm3":m.volume-prior,"volume_mm3":m.volume,
                      "sha256":part[name]["mesh_sha256"],"inherited":part[name]["inherited"]})
    write(ROOT/"ssot"/"WP5_R1_PART_GEOMETRY.json",items)
    icd=read(base/"ssot/P05.04_SHARED_ICD_v1.4_WP5_CANDIDATE.json")
    icd["schema_version"]="P05.04_SHARED_ICD_v1.5_WP5_R1_CANDIDATE"
    icd["engineering_baseline"]="c2ca67e2a1add8fd45769de9819a4fc9381cb715"
    icd["validation"]="OpenSCAD native meshes, continuous collision certificates and qualification blockers are linked below."
    mechanical=icd["mechanical"]
    mechanical["assembled_pose_catalog"]="../NATIVE_ASSEMBLIES.json"
    mechanical["single_part_dimensions"]="WP5_R1_PART_GEOMETRY.json"
    mechanical["stop_features"]["active_stator_face_angles_r1_deg"]={"open":-15.30,"closed":-124.70}
    mechanical["wp5_stator_relief"]["contact_and_strength_evidence"]="../R1_MECH_TOLERANCE_AND_READBACK.json"
    port=icd["mill_max_855"]
    det=next(pin for pin in port["pin_assignment"] if pin["pin"]==7)
    nominal_face=next(pin["mated_face_x_mm"] for pin in port["pin_assignment"] if pin["pin"]==8)
    det.update({"mated_face_x_mm":nominal_face+.18,"recess_mm":.18})
    port["target_pad_d_mm"]=1.12
    port["nominal_working_strokes_mm"]={"pins_1_to_6_and_8":.48,"pin_7_det":.30}
    port["sequencing"]="Nominal 0.18 mm last-make/first-break lead. Worst-case supplier correlation, timing and lateral alignment BLOCKED."
    icd["neckband"]["attachment"]=("Open temples. Withdraw the two captive adjusters 0.70 mm, lift the keepers 2.35 mm, "
        "move the rear legs 2 mm aft and 18 mm down, and withdraw the band 70 mm. Install the standby targets, "
        "lower the keepers and park the adjusters using the phase catalog. Use the inverse sequence for attachment and set the adjusters at the hard seat.")
    phases=[{"label":l,"band_present":b,"begin":s,"end":e} for l,b,s,e in PHASES]
    phase_datum=["lock +Z","legs +X","leg drop -Z","band +X","adjuster +X"]
    icd["collision_ssot"].update({"native_pose_matrix_catalog":"WP5_R1_POSE_MATRICES.json",
        "part_dimensions_catalog":"WP5_R1_PART_GEOMETRY.json","neckband_phases":phases,
        "neckband_phase_datum":phase_datum,"verification_files":["../FOLD_CCD.json","../NECK_TRAJECTORY.json",
        "../HISTORICAL_18_PAIR_REPLAY.json","../FPC_REGRESSION.json","../NATIVE_ASSEMBLIES.json",
        "../PORT_NATIVE_SURFACE_MATCH.json","../R1_MECH_TOLERANCE_AND_READBACK.json"]})
    icd["wp5_r1"]={"production_status":"NOT FOR FAB","stop_reserve_deg":.70,"stop_material":"17-4PH H900",
        "lock_adjuster_use":"zero axial endplay by adjustment at hard seat; withdraw +.70 mm before keeper lift",
        "det_nominal_recess_mm":.18,"target_pad_d_mm":1.12,
        "phase_datum":phase_datum,"phases":phases,
        "pose_evidence":"../ASSEMBLY_DEFINES_READBACK.json","dimensions":"WP5_R1_PART_GEOMETRY.json"}
    write(ROOT/"ssot"/"P05.04_SHARED_ICD_v1.5_WP5_R1_CANDIDATE.json",icd)
    notes["parts"]={"total":len(items),"inherited":sum(x["inherited"] for x in items),"accepted":sum(x["accepted"] for x in part.values())}
    density_by_prefix={"HNG_STOP":7.78,"HALO_PRELOAD_SCREW":7.85,"HALO_LOCK":7.85,
                       "PORT_BAND_TARGET":1.85,"PORT_LEG_TARGET":1.85,
                       "PORT_TARGET_PADS":8.45,"CONN_8P_PINS":8.45,
                       "PORT_BAND_FLANGE":2.70,"PORT_LEG_FLANGE":2.70}
    deltas={}
    rowmap={i["id"]:i for i in items}
    poses=read(run/"ASSEMBLY_DEFINES_READBACK.json")
    for case in ("A1_R00_L00","A1_OPEN_NECK_DUAL","A1_OPEN_NECK_RIGHT_ONLY"):
        parts=[x["id"] for x in poses[case]["instances"]]
        deltas[case]=sum(rowmap[n]["delta_mm3"]*next((v for k,v in density_by_prefix.items() if n.startswith(k)),0.)/1000
                        for n in parts)
    notes["estimated_mass_delta_g_by_configuration"]=deltas
    notes["density_assumptions_g_cm3"]=density_by_prefix
    notes["material_and_cost"]="Net geometry changes recorded by part. No verified new RFQ or physical sample mass."
    write(run/"R1_MECH_TOLERANCE_AND_READBACK.json",notes)
    print(notes["parts"],notes["preload"],flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--base",type=Path,required=True);p.add_argument("--run",type=Path,required=True)
    a=p.parse_args();evidence(a.base,a.run)
