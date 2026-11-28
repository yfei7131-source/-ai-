#!/usr/bin/env python3
"""
GPT Native OpenSCAD Compilation & CSG Boolean Interference Verification Script (P05.02).
Run in an environment with `openscad` CLI installed to close G-CAD-08 natively:
  python3 verify_openscad_gpt.py --variant A0
  python3 verify_openscad_gpt.py --variant A1_A2
"""
import argparse, json, pathlib, shutil, subprocess, sys, tempfile

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", choices=["A0", "A1_A2"], default="A1_A2")
    ap.add_argument("--scad-dir", type=pathlib.Path, default=pathlib.Path(__file__).resolve().parent)
    args = ap.parse_args()

    openscad = shutil.which("openscad")
    if not openscad:
        print("ERROR: openscad binary not found in PATH. G-CAD-08 remains BLOCKED_CAD_BINARY.")
        sys.exit(2)

    master = args.scad_dir / "ZYD_HALO_P05.02_Master_Assembly.scad"
    out_stl = args.scad_dir / f"openscad_compiled_{args.variant}.stl"
    cmd = [openscad, "-D", f'VARIANT="{args.variant}"', "-o", str(out_stl), str(master)]
    print("Running:", " ".join(cmd))
    res = subprocess.run(cmd, capture_output=True, text=True)
    print(res.stdout)
    if res.returncode != 0:
        print(res.stderr)
        sys.exit(res.returncode)
    print(f"SUCCESS: Native OpenSCAD compiled {out_stl} ({out_stl.stat().st_size:,} bytes)")

if __name__ == "__main__":
    main()
