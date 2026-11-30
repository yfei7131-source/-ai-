// ZYD HALO Rev 3.0 Route A | P05.04 WP2+WP3 | NOT FOR FAB
include <params.scad>;
use <interfaces.scad>

use <parts/FRM_BROW_A12.scad>;
use <parts/FRM_BROW_A0.scad>;
use <parts/FRM_BRIDGE.scad>;
use <parts/SEAL_NOSEPAD.scad>;
use <parts/FRM_OPT_POD_R.scad>;
use <parts/FRM_OPT_POD_L.scad>;
use <parts/FRM_BEAM_A12.scad>;
use <parts/FRM_BEAM_A0.scad>;
use <parts/OPT_PC_R.scad>;
use <parts/OPT_PC_L.scad>;
use <parts/OPT_WG_R.scad>;
use <parts/OPT_WG_L.scad>;
use <parts/OPT_JBD_R.scad>;
use <parts/OPT_JBD_L.scad>;
use <parts/OPT_MNT_R.scad>;
use <parts/OPT_MNT_L.scad>;
use <parts/CAM_BROW.scad>;
use <parts/FPC_BROW.scad>;
use <parts/RX_MAG_R.scad>;
use <parts/RX_MAG_L.scad>;
use <parts/HNG_FIX_R.scad>;
use <parts/HNG_FIX_L.scad>;
use <parts/HNG_STOP_R.scad>;
use <parts/HNG_STOP_L.scad>;
use <parts/HNG_MOV_R.scad>;
use <parts/HNG_MOV_L.scad>;
use <parts/HNG_PIN_R.scad>;
use <parts/HNG_PIN_L.scad>;
use <parts/SHL_TMP_R.scad>;
use <parts/LID_TMP_R.scad>;
use <parts/SHL_TMP_L.scad>;
use <parts/LID_TMP_L.scad>;
use <parts/ORING_LID_R.scad>;
use <parts/ORING_LID_L.scad>;
use <parts/BOSS_R.scad>;
use <parts/BOSS_L.scad>;
use <parts/SCR_M12_R.scad>;
use <parts/SCR_M12_L.scad>;
use <parts/SNAP_LATCH_R.scad>;
use <parts/SNAP_LATCH_L.scad>;
use <parts/PCB1_R.scad>;
use <parts/U1_SOC.scad>;
use <parts/U3_NOR.scad>;
use <parts/U5_SDNAND.scad>;
use <parts/U4_IMU.scad>;
use <parts/ANT1_RF.scad>;
use <parts/J1_B2B_R.scad>;
use <parts/U2_PSRAM.scad>;
use <parts/U18_TXU.scad>;
use <parts/U6_WIFI.scad>;
use <parts/MK1_R.scad>;
use <parts/MK3_R.scad>;
use <parts/PCB2_L.scad>;
use <parts/U10_FPGA.scad>;
use <parts/U11_PMIC.scad>;
use <parts/U11_A0_PWR.scad>;
use <parts/SW1_PRIV.scad>;
use <parts/MK2_L.scad>;
use <parts/THM_R.scad>;
use <parts/THM_L.scad>;
use <parts/SPK_A12_R.scad>;
use <parts/SPK_A12_L.scad>;
use <parts/BAT_BUF_A12.scad>;
use <parts/SPK_A0_R.scad>;
use <parts/SPK_A0_L.scad>;
use <parts/CONN_POGO_R.scad>;
use <parts/CONN_8P_R.scad>;
use <parts/CONN_8P_L.scad>;
use <parts/ORING_8P_RING_R.scad>;
use <parts/ORING_8P_RING_L.scad>;
use <parts/HALO_LOCK_R.scad>;
use <parts/HALO_PRELOAD_SCREW_R.scad>;
use <parts/HALO_LOCK_L.scad>;
use <parts/HALO_PRELOAD_SCREW_L.scad>;
use <parts/LEG_BAT_SHL_R.scad>;
use <parts/LEG_BAT_LID_R.scad>;
use <parts/LEG_BAT_SHL_L.scad>;
use <parts/LEG_BAT_LID_L.scad>;
use <parts/BAT_LEG_R.scad>;
use <parts/BAT_LEG_L.scad>;
use <parts/EAR_TIP_L.scad>;
use <parts/EAR_TI_L.scad>;
use <parts/EAR_TIP_R_A12.scad>;
use <parts/EAR_TI_R_A12.scad>;
use <parts/A0_TAIL_SHL_R.scad>;
use <parts/A0_TAIL_LID_R.scad>;
use <parts/ORING_TAIL_R.scad>;
use <parts/A0_BT201.scad>;
use <parts/A0_CARRIER.scad>;
use <parts/A0_TF.scad>;
use <parts/FPC_FIX_ANCHOR_R.scad>;
use <parts/FPC_MOV_ANCHOR_R.scad>;
use <parts/FPC_DYN_FLEX_R.scad>;
use <parts/FPC_FIX_ANCHOR_L.scad>;
use <parts/FPC_MOV_ANCHOR_L.scad>;
use <parts/FPC_DYN_FLEX_L.scad>;
use <parts/CONN_8P_PINS_R.scad>;
use <parts/CONN_8P_PINS_L.scad>;
use <parts/HALO_GUIDE_R.scad>;
use <parts/HALO_GUIDE_L.scad>;
use <parts/HALO_LATCH_GUIDE_R.scad>;
use <parts/HALO_LATCH_GUIDE_L.scad>;


use <parts/FPC_CASSETTE_R.scad>;
use <parts/FPC_CASSETTE_L.scad>;
use <parts/PORT_CARRIER_R.scad>;
use <parts/PORT_CARRIER_L.scad>;
use <parts/PORT_LEG_FLANGE_R.scad>;
use <parts/PORT_LEG_FLANGE_L.scad>;
use <parts/PORT_BAND_FLANGE_R.scad>;
use <parts/PORT_BAND_FLANGE_L.scad>;
use <parts/PORT_LEG_TARGET_R.scad>;
use <parts/PORT_LEG_TARGET_L.scad>;
use <parts/PORT_BAND_TARGET_R.scad>;
use <parts/PORT_BAND_TARGET_L.scad>;
use <parts/PORT_TARGET_PADS_R.scad>;
use <parts/PORT_TARGET_PADS_L.scad>;
use <parts/PORT_BLANK_R.scad>;
use <parts/PORT_BLANK_L.scad>;
use <parts/NECK_ARM_R.scad>;
use <parts/NECK_ARM_L.scad>;
use <parts/NECK_HARNESS_R.scad>;
use <parts/NECK_HARNESS_L.scad>;
use <parts/NECK_CELL_TABS.scad>;
use <parts/NECK_FASTENERS.scad>;
use <parts/NECK_TRAY.scad>;
use <parts/NECK_LID.scad>;
use <parts/NECK_CELL.scad>;
use <parts/NECK_PROTECTION_BOARD.scad>;
use <parts/NECK_BOARD_ENVELOPES.scad>;
use <parts/NECK_CELL_LEADS.scad>;
use <parts/NECK_CELL_SUPPORT.scad>;

module rotate_about_canted_hinge(pivot, angle_deg, cant_deg) {
    axis = hinge_axis(cant_deg);
    translate(pivot)
        rotate(a = angle_deg, v = axis)
            translate(-pivot)
                children();
}

module wp1_instance(id, frame, offset = [0, 0, 0]) {
    if (len(WP1_PART_FILTER) == 0 || len([for (part = WP1_PART_FILTER) if (part == id) part]) > 0) {
        if (WP1_AUDIT)
            echo("WP1_INSTANCE", id, frame, offset);
        translate(offset) children();
    }
}

module zyd_halo_p0503_r3_assembly() {
    a12 = VARIANT == "A1" || VARIANT == "A2" || VARIANT == "A1_A2";
    assert(VARIANT == "A0" || a12, str("Unsupported VARIANT: ", VARIANT));

    assert(PORT_MODE == "DUAL" || PORT_MODE == "RIGHT_ONLY");
    assert(!BAND_ATTACHED || (FOLD_ANGLE_R == 0 && FOLD_ANGLE_L == 0),
           "The rigid rear arc mates with the temples fully open.");
    assert(WP5_LOCK_LIFT_MM>=0 && WP5_LOCK_LIFT_MM<=2.35);
    assert(WP5_BAND_DRAW_MM>=0 && WP5_LEG_DROP_MM>=0);
    leg_offset = [LEG_SLIDE_MM,0,-WP5_LEG_DROP_MM];
    band_offset = [WP5_BAND_DRAW_MM,0,0];
    face_gap = BAND_ATTACHED ? WP5_BAND_DRAW_MM : LEG_SLIDE_MM;
    wp1_instance("FPC_CASSETTE_R", "fixed") part_FPC_CASSETTE_R();
    wp1_instance("FPC_CASSETTE_L", "fixed") part_FPC_CASSETTE_L();

    // 1. Static Front Frame, Coaxial Canted Hinge Fixed Leaves & Pins, Hard Stops, FPC Fixed Anchors
    if (a12) wp1_instance("FRM_BROW_A12", "fixed") part_FRM_BROW_A12();
    if (VARIANT == "A0") wp1_instance("FRM_BROW_A0", "fixed") part_FRM_BROW_A0();
    wp1_instance("FRM_BRIDGE", "fixed") part_FRM_BRIDGE();
    wp1_instance("SEAL_NOSEPAD", "fixed") part_SEAL_NOSEPAD();
    wp1_instance("FRM_OPT_POD_R", "fixed") part_FRM_OPT_POD_R();
    wp1_instance("FRM_OPT_POD_L", "fixed") part_FRM_OPT_POD_L();
    if (a12) wp1_instance("FRM_BEAM_A12", "fixed") part_FRM_BEAM_A12();
    if (VARIANT == "A0") wp1_instance("FRM_BEAM_A0", "fixed") part_FRM_BEAM_A0();
    if (VARIANT == "A0") wp1_instance("OPT_PC_R", "fixed") part_OPT_PC_R();
    if (VARIANT == "A0") wp1_instance("OPT_PC_L", "fixed") part_OPT_PC_L();
    if (a12) wp1_instance("OPT_WG_R", "fixed") part_OPT_WG_R();
    if (a12) wp1_instance("OPT_WG_L", "fixed") part_OPT_WG_L();
    if (a12) wp1_instance("OPT_JBD_R", "fixed") part_OPT_JBD_R();
    if (a12) wp1_instance("OPT_JBD_L", "fixed") part_OPT_JBD_L();
    if (a12) wp1_instance("OPT_MNT_R", "fixed") part_OPT_MNT_R();
    if (a12) wp1_instance("OPT_MNT_L", "fixed") part_OPT_MNT_L();
    wp1_instance("CAM_BROW", "fixed") part_CAM_BROW();
    wp1_instance("FPC_BROW", "fixed") part_FPC_BROW();
    wp1_instance("RX_MAG_R", "fixed") part_RX_MAG_R();
    wp1_instance("RX_MAG_L", "fixed") part_RX_MAG_L();
    wp1_instance("HNG_FIX_R", "fixed") part_HNG_FIX_R(PIVOT_R, HINGE_CANT_DEG);
    wp1_instance("HNG_FIX_L", "fixed") part_HNG_FIX_L(PIVOT_L, HINGE_CANT_DEG);
    wp1_instance("HNG_STOP_R", "fixed") part_HNG_STOP_R(PIVOT_R, HINGE_CANT_DEG);
    wp1_instance("HNG_STOP_L", "fixed") part_HNG_STOP_L(PIVOT_L, HINGE_CANT_DEG);
    wp1_instance("HNG_PIN_R", "fixed") part_HNG_PIN_R(PIVOT_R, HINGE_CANT_DEG);
    wp1_instance("HNG_PIN_L", "fixed") part_HNG_PIN_L(PIVOT_L, HINGE_CANT_DEG);
    wp1_instance("FPC_FIX_ANCHOR_R", "fixed") part_FPC_FIX_ANCHOR_R();
    wp1_instance("FPC_FIX_ANCHOR_L", "fixed") part_FPC_FIX_ANCHOR_L();

    // 2. Material-coordinate developable FPC bridges (connect Z0_Frame <-> Z1_Hinge)
    wp1_instance("FPC_DYN_FLEX_R", "deforming_R") part_FPC_DYN_FLEX_R(-FOLD_ANGLE_R, PIVOT_R, HINGE_AXIS);
    wp1_instance("FPC_DYN_FLEX_L", "deforming_L") part_FPC_DYN_FLEX_L(FOLD_ANGLE_L, PIVOT_L, HINGE_AXIS);

    // 3. Right Movable Temple (rotates coaxially about PIVOT_R = [2.20, 64.95, -2.00], cant = -6.50 deg)
    rotate_about_canted_hinge(PIVOT_R, -FOLD_ANGLE_R, HINGE_CANT_DEG) {
        wp1_instance("HNG_MOV_R", "hinge_R") part_HNG_MOV_R(PIVOT_R, HINGE_CANT_DEG);
        wp1_instance("SHL_TMP_R", "hinge_R") part_SHL_TMP_R();
        wp1_instance("LID_TMP_R", "hinge_R", [0, -LID_EXTRACT_MM, 0]) part_LID_TMP_R();
        wp1_instance("ORING_LID_R", "hinge_R") part_ORING_LID_R();
        wp1_instance("BOSS_R", "hinge_R") part_BOSS_R();
        wp1_instance("SCR_M12_R", "hinge_R") part_SCR_M12_R();
        wp1_instance("SNAP_LATCH_R", "hinge_R") part_SNAP_LATCH_R();
        wp1_instance("PCB1_R", "hinge_R") part_PCB1_R();
        wp1_instance("U1_SOC", "hinge_R") part_U1_SOC();
        if (a12) wp1_instance("U3_NOR", "hinge_R") part_U3_NOR();
        if (a12) wp1_instance("U5_SDNAND", "hinge_R") part_U5_SDNAND();
        wp1_instance("U4_IMU", "hinge_R") part_U4_IMU();
        wp1_instance("ANT1_RF", "hinge_R") part_ANT1_RF();
        wp1_instance("J1_B2B_R", "hinge_R") part_J1_B2B_R();
        if (a12) wp1_instance("U2_PSRAM", "hinge_R") part_U2_PSRAM();
        if (a12) wp1_instance("U18_TXU", "hinge_R") part_U18_TXU();
        if (a12) wp1_instance("U6_WIFI", "hinge_R") part_U6_WIFI();
        wp1_instance("MK1_R", "hinge_R") part_MK1_R();
        wp1_instance("MK3_R", "hinge_R") part_MK3_R();
        wp1_instance("THM_R", "hinge_R") part_THM_R();
        if (a12) wp1_instance("SPK_A12_R", "hinge_R") part_SPK_A12_R();
        if (a12) wp1_instance("BAT_BUF_A12", "hinge_R") part_BAT_BUF_A12();
        if (VARIANT == "A0") wp1_instance("SPK_A0_R", "hinge_R") part_SPK_A0_R();
        wp1_instance("CONN_POGO_R", "hinge_R") part_CONN_POGO_R();
        wp1_instance("PORT_CARRIER_R", "hinge_R") part_PORT_CARRIER_R();
        wp1_instance("CONN_8P_R", "hinge_R") part_CONN_8P_R();
        wp1_instance("CONN_8P_PINS_R", "hinge_R") part_CONN_8P_PINS_R(face_gap);
        if (BAND_ATTACHED) {
            wp1_instance("PORT_BAND_FLANGE_R", "hinge_R", band_offset) part_PORT_BAND_FLANGE_R();
            wp1_instance("PORT_BAND_TARGET_R", "hinge_R", band_offset) part_PORT_BAND_TARGET_R();
            wp1_instance("NECK_ARM_R", "fixed", band_offset) part_NECK_ARM_R();
            wp1_instance("NECK_HARNESS_R", "fixed", band_offset) part_NECK_HARNESS_R();
        } else {
            wp1_instance("PORT_LEG_FLANGE_R", "hinge_R", leg_offset) part_PORT_LEG_FLANGE_R();
            wp1_instance("PORT_LEG_TARGET_R", "hinge_R", leg_offset) part_PORT_LEG_TARGET_R();
        }
        wp1_instance("PORT_TARGET_PADS_R", "hinge_R", BAND_ATTACHED ? band_offset : leg_offset) part_PORT_TARGET_PADS_R();
        wp1_instance("ORING_8P_RING_R", "hinge_R") part_ORING_8P_RING_R(face_gap);
        wp1_instance("HALO_LATCH_GUIDE_R", "hinge_R") part_HALO_LATCH_GUIDE_R();
        wp1_instance("HALO_LOCK_R", "hinge_R", [0,0,WP5_LOCK_LIFT_MM]) part_HALO_LOCK_R();
        wp1_instance("HALO_PRELOAD_SCREW_R", "hinge_R", [WP5_R1_ADJUSTER_DRAW_MM,0,WP5_LOCK_LIFT_MM]) part_HALO_PRELOAD_SCREW_R();
        wp1_instance("LEG_BAT_SHL_R", "hinge_R", leg_offset) part_LEG_BAT_SHL_R();
        wp1_instance("LEG_BAT_LID_R", "hinge_R", leg_offset) part_LEG_BAT_LID_R();
        wp1_instance("BAT_LEG_R", "hinge_R", leg_offset) part_BAT_LEG_R();
        if (a12) wp1_instance("EAR_TIP_R_A12", "hinge_R", leg_offset) part_EAR_TIP_R_A12();
        if (a12) wp1_instance("EAR_TI_R_A12", "hinge_R", leg_offset) part_EAR_TI_R_A12();
        if (VARIANT == "A0") wp1_instance("A0_TAIL_SHL_R", "hinge_R", leg_offset) part_A0_TAIL_SHL_R();
        if (VARIANT == "A0") wp1_instance("A0_TAIL_LID_R", "hinge_R", leg_offset + [0,-LID_EXTRACT_MM,0]) part_A0_TAIL_LID_R();
        if (VARIANT == "A0") wp1_instance("ORING_TAIL_R", "hinge_R", leg_offset) part_ORING_TAIL_R();
        if (VARIANT == "A0") wp1_instance("A0_BT201", "hinge_R", leg_offset) part_A0_BT201();
        if (VARIANT == "A0") wp1_instance("A0_CARRIER", "hinge_R", leg_offset) part_A0_CARRIER();
        if (VARIANT == "A0") wp1_instance("A0_TF", "hinge_R", leg_offset) part_A0_TF();
        wp1_instance("FPC_MOV_ANCHOR_R", "hinge_R") part_FPC_MOV_ANCHOR_R();
        wp1_instance("HALO_GUIDE_R", "hinge_R", leg_offset) part_HALO_GUIDE_R();
    }

    // 4. Left Movable Temple (rotates coaxially about PIVOT_L = [2.20, -64.95, -2.00], cant = -6.50 deg)
    rotate_about_canted_hinge(PIVOT_L, +FOLD_ANGLE_L, HINGE_CANT_DEG) {
        wp1_instance("HNG_MOV_L", "hinge_L") part_HNG_MOV_L(PIVOT_L, HINGE_CANT_DEG);
        wp1_instance("SHL_TMP_L", "hinge_L") part_SHL_TMP_L();
        wp1_instance("LID_TMP_L", "hinge_L", [0,  LID_EXTRACT_MM, 0]) part_LID_TMP_L();
        wp1_instance("ORING_LID_L", "hinge_L") part_ORING_LID_L();
        wp1_instance("BOSS_L", "hinge_L") part_BOSS_L();
        wp1_instance("SCR_M12_L", "hinge_L") part_SCR_M12_L();
        wp1_instance("SNAP_LATCH_L", "hinge_L") part_SNAP_LATCH_L();
        wp1_instance("PCB2_L", "hinge_L") part_PCB2_L();
        if (a12) wp1_instance("U10_FPGA", "hinge_L") part_U10_FPGA();
        if (a12) wp1_instance("U11_PMIC", "hinge_L") part_U11_PMIC();
        if (VARIANT == "A0") wp1_instance("U11_A0_PWR", "hinge_L") part_U11_A0_PWR();
        wp1_instance("SW1_PRIV", "hinge_L") part_SW1_PRIV();
        wp1_instance("MK2_L", "hinge_L") part_MK2_L();
        wp1_instance("THM_L", "hinge_L") part_THM_L();
        if (a12) wp1_instance("SPK_A12_L", "hinge_L") part_SPK_A12_L();
        if (VARIANT == "A0") wp1_instance("SPK_A0_L", "hinge_L") part_SPK_A0_L();
        wp1_instance("PORT_CARRIER_L", "hinge_L") part_PORT_CARRIER_L();
        if (PORT_MODE == "DUAL") wp1_instance("CONN_8P_L", "hinge_L") part_CONN_8P_L();
        if (PORT_MODE == "DUAL") wp1_instance("CONN_8P_PINS_L", "hinge_L") part_CONN_8P_PINS_L(face_gap);
        if (BAND_ATTACHED) {
            wp1_instance("PORT_BAND_FLANGE_L", "hinge_L", band_offset) part_PORT_BAND_FLANGE_L();
            if (PORT_MODE == "DUAL") wp1_instance("PORT_BAND_TARGET_L", "hinge_L", band_offset) part_PORT_BAND_TARGET_L();
            wp1_instance("NECK_ARM_L", "fixed", band_offset) part_NECK_ARM_L();
            if (PORT_MODE == "DUAL") wp1_instance("NECK_HARNESS_L", "fixed", band_offset) part_NECK_HARNESS_L();
        } else {
            wp1_instance("PORT_LEG_FLANGE_L", "hinge_L", leg_offset) part_PORT_LEG_FLANGE_L();
            if (PORT_MODE == "DUAL") wp1_instance("PORT_LEG_TARGET_L", "hinge_L", leg_offset) part_PORT_LEG_TARGET_L();
        }
        if (PORT_MODE == "DUAL") {
            wp1_instance("PORT_TARGET_PADS_L", "hinge_L", BAND_ATTACHED ? band_offset : leg_offset) part_PORT_TARGET_PADS_L();
        } else wp1_instance("PORT_BLANK_L", "hinge_L", BAND_ATTACHED ? band_offset : leg_offset) part_PORT_BLANK_L();
        wp1_instance("ORING_8P_RING_L", "hinge_L") part_ORING_8P_RING_L(face_gap);
        wp1_instance("HALO_LATCH_GUIDE_L", "hinge_L") part_HALO_LATCH_GUIDE_L();
        wp1_instance("HALO_LOCK_L", "hinge_L", [0,0,WP5_LOCK_LIFT_MM]) part_HALO_LOCK_L();
        wp1_instance("HALO_PRELOAD_SCREW_L", "hinge_L", [WP5_R1_ADJUSTER_DRAW_MM,0,WP5_LOCK_LIFT_MM]) part_HALO_PRELOAD_SCREW_L();
        wp1_instance("LEG_BAT_SHL_L", "hinge_L", leg_offset) part_LEG_BAT_SHL_L();
        wp1_instance("LEG_BAT_LID_L", "hinge_L", leg_offset) part_LEG_BAT_LID_L();
        wp1_instance("BAT_LEG_L", "hinge_L", leg_offset) part_BAT_LEG_L();
        wp1_instance("EAR_TIP_L", "hinge_L", leg_offset) part_EAR_TIP_L();
        wp1_instance("EAR_TI_L", "hinge_L", leg_offset) part_EAR_TI_L();
        wp1_instance("FPC_MOV_ANCHOR_L", "hinge_L") part_FPC_MOV_ANCHOR_L();
        wp1_instance("HALO_GUIDE_L", "hinge_L", leg_offset) part_HALO_GUIDE_L();
    }

    if (BAND_ATTACHED) {
        wp1_instance("NECK_CELL_TABS", "fixed", band_offset) part_NECK_CELL_TABS();
        wp1_instance("NECK_FASTENERS", "fixed", band_offset) part_NECK_FASTENERS();
        wp1_instance("NECK_TRAY", "fixed", band_offset) part_NECK_TRAY();
        wp1_instance("NECK_LID", "fixed", band_offset) part_NECK_LID();
        wp1_instance("NECK_CELL", "fixed", band_offset) part_NECK_CELL();
        wp1_instance("NECK_PROTECTION_BOARD", "fixed", band_offset) part_NECK_PROTECTION_BOARD();
        wp1_instance("NECK_BOARD_ENVELOPES", "fixed", band_offset) part_NECK_BOARD_ENVELOPES();
        wp1_instance("NECK_CELL_LEADS", "fixed", band_offset) part_NECK_CELL_LEADS();
        wp1_instance("NECK_CELL_SUPPORT", "fixed", band_offset) part_NECK_CELL_SUPPORT();
    }
}

zyd_halo_p0503_r3_assembly();
