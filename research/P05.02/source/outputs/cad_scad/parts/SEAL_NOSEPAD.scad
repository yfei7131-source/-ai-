// SEAL-NOSEPAD: 左右液态硅胶鼻托垫 | Variant=BOTH | Material=LSR-Silicone | NetVol=75.0mm3 | Mass=0.086g
module part_SEAL_NOSEPAD() {
    color("#64748B") union() {
        translate([-10.50, 3.50, -3.50]) cube([2.50, 2.00, 7.50]);
        translate([-10.50, -5.50, -3.50]) cube([2.50, 2.00, 7.50]);
    }
}

// Standalone render:
// part_SEAL_NOSEPAD();
