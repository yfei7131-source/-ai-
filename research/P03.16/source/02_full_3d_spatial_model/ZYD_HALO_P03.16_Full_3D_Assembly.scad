// ZYD HALO Rev 3.0 (Route A) — P03.16 Full-Component Parametric 3D Assembly
// Verified 0 pairwise 3D AABB collisions across 44 solids (PCBs, ICs, Batteries, Acoustics, Connectors, Optics, Brow CIS)
module box(x,y,z,dx,dy,dz,col,a=0.85) { color(col, a) translate([x,y,z]) cube([dx,dy,dz]); }
box(0, 0, 0, 84, 9.6, 7.6, "DimGray", 0.18);
box(0, 120, 0, 84, 9.6, 7.6, "DimGray", 0.18);
box(10.0, 1.1, 2.34, 42.0, 7.4, 0.8, "ForestGreen"); // PCB1_Board: 8L 2+4+2 HDI 42.0x7.4x0.8mm
box(14.0, 1.8, 1.34, 6.0, 6.0, 1.0, "RoyalBlue"); // U1_STM32N657: VFBGA169 6x6x1.0mm
box(21.0, 2.3, 1.54, 6.0, 5.0, 0.8, "RoyalBlue"); // U3_W25Q256JW: WSON-8 6x5x0.8mm
box(28.0, 1.3, 1.46, 8.5, 7.0, 0.88, "RoyalBlue"); // U5_CSNP64G: LGA-8 8.5x7.0x0.88mm
box(10.5, 5.4, 1.43, 3.0, 2.5, 0.91, "RoyalBlue"); // U4_ICM42688P: LGA-14 3.0x2.5x0.91mm
box(40.0, 1.5, 1.44, 2.0, 2.0, 0.9, "Crimson"); // J_RF_MM8030: RF Test Switch
box(48.5, 6.8, 1.94, 1.6, 0.8, 0.4, "Crimson"); // ANT1_2450AD14: Johanson Dual-Band in RF keepout
box(10.5, 1.4, 3.14, 9.6, 1.9, 0.6, "Gold"); // J1_BM28B_40P: Moved to PCB1 BOT (0.60<=0.65mm)
box(21.0, 3.2, 3.14, 4.2, 3.2, 0.5, "MediumSeaGreen"); // U2_APS256_OB9: WLCSP-24 PSRAM
box(26.0, 3.8, 3.14, 2.0, 1.7, 0.55, "MediumSeaGreen"); // U18_TXU0304RUTR: Moved to PCB1 BOT (0.55<=0.65mm)
box(29.5, 3.0, 3.14, 4.43, 3.76, 0.55, "MediumSeaGreen"); // U6_CYW43012: WLBGA-106 Wi-Fi/BT
box(35.5, 3.6, 3.14, 1.6, 0.8, 0.65, "Crimson"); // FL1_2450DP14: Moved to PCB1 BOT (0.65<=0.65mm)
box(10.5, 5.0, 3.14, 2.62, 2.02, 0.55, "MediumSeaGreen"); // U7_MAX20342: Wet Detect / OVP
box(21.0, 6.5, 3.14, 2.7, 2.7, 0.5, "MediumSeaGreen"); // U_DAC_TLV320: DNP Fallback DAC
box(53.0, 2.8, 5.1, 20.0, 4.0, 1.28, "Purple"); // SPK_R_SycamoreW: xMEMS Sycamore-W Right (skin side)
box(11.0, 0.85, 4.1, 3.5, 2.65, 0.98, "Purple"); // MK1_R_T5838: Bottom-Port PDM Mic 1 (Right)
box(45.0, 0.85, 4.1, 3.5, 2.65, 0.98, "Purple"); // MK3_R_T5838: Bottom-Port PDM Mic 3 (Right)
box(54.0, 2.2, 1.1, 18.0, 5.2, 3.4, "SteelBlue"); // BAT_BUF_45mAh: 45mAh 15C Pulse Buffer Cell
box(72.5, 0.85, 2.5, 7.5, 2.0, 2.5, "Gold"); // CONN_1x4_POGO_R: Bottom 1x4 Magnetic Charge Pogo
box(81.0, 1.8, 1.8, 3.0, 6.0, 4.0, "Gold"); // CONN_8PIN_R: Route A 8-Pin Rear Quick-Release
box(88.0, 1.55, 1.4, 32.0, 6.5, 4.8, "SteelBlue"); // BAT_LEG_R_105mAh: Detachable Right Leg 105mAh Cell
box(10.0, 121.1, 2.34, 41.0, 7.4, 0.8, "ForestGreen"); // PCB2_Board: 8L 2+4+2 HDI 41.0x7.4x0.8mm
box(10.5, 121.4, 1.74, 9.6, 1.9, 0.6, "Gold"); // J2_BM28B_40P: B2B-40 Left
box(11.0, 125.0, 1.79, 2.6, 1.8, 0.55, "RoyalBlue"); // U15A_TCA6408A: UQFN-16 8-bit IO Expander
box(21.0, 122.5, 1.54, 4.5, 4.5, 0.8, "RoyalBlue"); // U10_LIF_MD6000: csfBGA81 Dual D-PHY FPGA
box(26.5, 124.2, 1.7, 3.09, 3.09, 0.64, "RoyalBlue"); // U11_MAX77658: WLP-36 SIMO PMIC
box(26.5, 121.5, 1.34, 2.0, 1.6, 1.0, "DarkOrange"); // L1_1u5_0806: 1.5uH 0806 SIMO Inductor
box(30.5, 125.5, 1.34, 1.5, 1.5, 1.0, "DarkOrange"); // U16_TPS62826_3A: 3A VDDCORE Buck (+62% margin)
box(30.5, 121.5, 1.34, 1.5, 1.5, 1.0, "DarkOrange"); // U17_TPS62824_1A: 1A 1V8_DIG Buck
box(33.5, 124.8, 1.44, 3.0, 2.0, 0.9, "DarkOrange"); // U19_TPS63802_BB: 2A 3V3 Buck-Boost
box(37.5, 124.8, 1.59, 2.5, 2.0, 0.75, "DarkOrange"); // U13_TPS2121_MUX: 4.5A Hot-Swap MUX
box(41.0, 125.8, 1.34, 6.8, 1.6, 1.0, "DarkOrange"); // CBLK_2x150uF: 2x150uF 1206 Polymer Caps
box(43.0, 121.2, 0.94, 6.7, 4.1, 1.4, "Tomato"); // SW1_SSSS811101: Privacy Switch (unshielded pocket)
box(21.0, 125.2, 3.14, 2.0, 1.5, 0.4, "MediumSeaGreen"); // U15B_TLA2024: 4ch NTC/Battery ADC
box(26.5, 124.8, 3.14, 2.1, 1.6, 0.6, "MediumSeaGreen"); // U14A_LM66200: Dual Ideal Diode
box(53.0, 122.8, 5.1, 20.0, 4.0, 1.28, "Purple"); // SPK_L_SycamoreW: xMEMS Sycamore-W Left
box(11.0, 120.85, 4.1, 3.5, 2.65, 0.98, "Purple"); // MK2_L_T5838: Bottom-Port PDM Mic 2 (Left)
box(81.0, 121.8, 1.8, 3.0, 6.0, 4.0, "Gold"); // CONN_8PIN_L: Route A 8-Pin Rear Quick-Release
box(88.0, 121.55, 1.4, 32.0, 6.5, 4.8, "SteelBlue"); // BAT_LEG_L_105mAh: Detachable Left Leg 105mAh Cell
box(-12.5, 2.0, 1.0, 12.0, 8.0, 6.0, "DeepSkyBlue"); // OPT_R_JBD_018cc: Right JBD Roadrunner II Cavity
box(-12.5, 119.6, 1.0, 12.0, 8.0, 6.0, "DeepSkyBlue"); // OPT_L_JBD_018cc: Left JBD Roadrunner II Cavity
box(-13.5, 12.0, 3.0, 0.6, 45.0, 32.0, "DeepSkyBlue"); // WG_R_30deg_0p6mm: Right 30deg Resin Waveguide Slot
box(-13.5, 72.6, 3.0, 0.6, 45.0, 32.0, "DeepSkyBlue"); // WG_L_30deg_0p6mm: Left 30deg Resin Waveguide Slot
box(-7.0, 61.5, 1.5, 4.0, 6.5, 6.5, "DarkSlateGray"); // CAM_12MP_BROW: Center Brow 12MP <=4094px CIS
