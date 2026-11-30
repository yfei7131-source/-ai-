"""Emit the R2 ICD and compare the authenticated R1 and R2 validation results."""
import argparse
from pathlib import Path

from compile_wp5 import ROOT, read, sha, write
from neck_trajectory import PHASES
from render_r2_inputs import configuration

def emit(base, run):
    r1 = read(base/"R1_MECH_TOLERANCE_AND_READBACK.json")
    r2 = read(run/"R2_FEATURE_TOLERANCE_AND_READBACK.json")
    fixture = read(run/"R2_NATIVE_FIXTURE_READBACK.json")
    regression = read(run/"R2_EXECUTION_SUMMARY.json")
    inputs = configuration()
    port = inputs["contact"]
    icd_source = base/"ssot/P05.04_SHARED_ICD_v1.5_WP5_R1_CANDIDATE.json"
    icd = read(icd_source)
    icd.pop("wp5_r1",None)
    icd.update(schema_version="P05.04_SHARED_ICD_v1.6_R2_CANDIDATE",
               engineering_baseline=inputs["engineering_baseline"], release_status=inputs["release_status"],
               validation="See R2_BEFORE_AFTER.json, native audit, and feature-level WC/RSS evidence.")
    icd["inherited_baseline"] = {"source":icd_source.name,"sha256":sha(icd_source),"native_part_count":132}
    icd["mill_max_855"].update(
        target_pad_d_mm=port["nominal_target_d_mm"],
        nominal_working_strokes_mm={"normal":port["working_stroke_mm"],"DET":port["working_stroke_mm"]-port["det_offset_mm"]},
        mating="Registered tapered pilot with selectable per-contact target-button depths. Calibration process and exchangeability BLOCKED.",
        sequencing="Nominal last-make/first-break. Stock-header and as-worn worst case BLOCKED."
    )
    nominal = port["base_x_mm"]+port["free_height_mm"]-port["working_stroke_mm"]
    for pin in icd["mill_max_855"]["pin_assignment"]:
        pin["recess_mm"] = port["det_offset_mm"] if pin["pin"]==7 else 0.0
        pin["mated_face_x_mm"] = nominal+pin["recess_mm"]
    icd["mechanical"].update(assembled_pose_catalog="../NATIVE_ASSEMBLIES.json",
                            single_part_dimensions="R2_PART_GEOMETRY.json")
    icd["mechanical"]["wp5_stator_relief"]["contact_and_strength_evidence"]="../R2_FEATURE_TOLERANCE_AND_READBACK.json"
    icd["neckband"]["attachment"]="Open temples. Back off the captive adjusters, lift keepers, move the legs aft and down and park the band. See the full validated nine-phase candidate path. Reverse to attach and set preload at the hard seat."
    icd["collision_ssot"].update(
        native_pose_matrix_catalog="R2_POSE_MATRICES.json", part_dimensions_catalog="R2_PART_GEOMETRY.json",
        neckband_phases=[{"label":label,"band_present":attached,"begin":start,"end":end}
                         for label,attached,start,end in PHASES],
        verification_files=["../FOLD_CCD.json","../NECK_TRAJECTORY.json","../NATIVE_ASSEMBLIES.json",
                            "../FPC_REGRESSION.json","../HISTORICAL_18_PAIR_REPLAY.json",
                            "../R2_FEATURE_TOLERANCE_AND_READBACK.json","../R2_NATIVE_FIXTURE_READBACK.json"])
    icd["r2"]={"interface_input":"R2_INTERFACE_INPUTS.json","cad_and_analysis_parameter_sha256":sha(ROOT/"ssot/R2_INTERFACE_INPUTS.json"),
               "material_catalog":"R2_MASS_COST_INPUTS.json","r2_analysis_parameters":"R2_TOLERANCE_EVIDENCE_INPUTS.json",
               "tolerance":"../R2_FEATURE_WC_RSS.csv","instance_mass_cost":"../mass/R2_INSTANCE_MASS_COST.csv",
               "cost_scope_ledger":"../mass/R2_A0_QTY1_COST_LEDGER.csv","gates":"../BLOCKED.csv"}
    write(ROOT/"ssot/P05.04_SHARED_ICD_v1.6_R2_CANDIDATE.json",icd)
    r1w=r1["tolerance_chain"]
    compare={"status":inputs["release_status"],"baseline_commit":inputs["engineering_baseline"],
             "native":{k:v for k,v in regression.items() if k not in ("fold_scope","neck_scope")},
             "nominal_geometry":{
                "gland":{"free_section_depth_width_r1_mm":[.600,.465,.776],
                         "free_section_depth_width_r2_mm":[inputs["seal"][f] for f in ("free_cs_mm","gland_depth_mm","gland_width_mm")]},
                "det_recess_r1_r2_mm":[r1w["nominal_det_lead_mm"],port["det_offset_mm"]],
                "pin_and_det_nominal_working_stroke_r1_r2_mm":[
                    [r1w["nominal_normal_stroke_mm"],r1w["nominal_det_stroke_mm"]],
                    [port["working_stroke_mm"],port["working_stroke_mm"]-port["det_offset_mm"]]],
                "pad_diameter_r1_r2_mm":[r1w["seated_PAD_diam_mm"],port["nominal_target_d_mm"]],
                "FPC_min_gap_r1_r2_mm":[read(base/"WP5_R1_EXECUTION_SUMMARY.json")["fpc_min_mm"],regression["fpc_min_mm"]],
                "fixture_native_fit_pass":fixture["native_fit_count"],
                "fixture_native_fit_total":len(fixture["adjustment_cases"]),
                "preload_seated_adjustment_witness":fixture["preload_nominal_witness"],
                "stop_native":fixture["stop_endpoint_and_overtravel"]},
             "WC":{
                "R1_standard_seal":r1w["port_gland_max_worst_standard"],"R2_seal":r2["seal"]["r2_cases"],
                "DET_R1_uncalibrated_margin_mm":r2["contact"]["r1_wc_det_min_mm"],
                "DET_R2_stock_comparable":r2["contact"]["under_inherited_differential_pad_model_mm"],
                "DET_R2_stock_independent":r2["contact"]["independent_untrimmed_pad_sequence_mm"],
                "lateral_R1_margin_mm":r2["contact"]["r1_wc_lateral_min_mm"],
                "lateral_R2":r2["contact"]["lateral"],"gauged_target_path":r2["contact"]["gauge_path"],
                "latch_R2":r2["latch_native_and_WC"],"stop_R2":r2["stop_native_and_WC"]},
             "source_hashes":{name:sha(run/name) for name in ("PART_AUDIT.json","FOLD_CCD.json","NECK_TRAJECTORY.json",
                       "R2_NATIVE_FIXTURE_READBACK.json","R2_FEATURE_TOLERANCE_AND_READBACK.json","NATIVE_ASSEMBLIES.json")},
             "mass_cost_summary":"mass/R2_MASS_COST_SUMMARY.json"}
    write(run/"R2_BEFORE_AFTER.json",compare)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("base","run"):p.add_argument("--"+key,type=Path,required=True)
    a=p.parse_args()
    emit(a.base,a.run)
