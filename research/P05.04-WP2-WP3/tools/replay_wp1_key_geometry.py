#!/usr/bin/env python3
"""Replay the scoped WP1 input audit: 18 changed-area parts and nine master poses."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys
import tempfile

from verify_wp23 import WP1_SHA, verified_extract, launch

PARTS=("FPC_DYN_FLEX","HNG_FIX","HNG_MOV","HNG_PIN","HNG_STOP","SHL_TMP",
       "LID_TMP","SNAP_LATCH","CONN_8P_PINS")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--wp1-package",type=Path,required=True)
    p.add_argument("--openscad",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    out=a.out.resolve()
    out.mkdir(exist_ok=False,parents=True)
    cli=a.openscad.resolve()
    with tempfile.TemporaryDirectory(prefix="wp1-key-") as path:
        wp=Path(path)
        verified_extract(a.wp1_package,wp,WP1_SHA)
        sys.path.insert(0,str(wp))
        from openscad_run import build_part,write_json
        cad=wp/"cad_scad"
        def part(pid):
            return pid,build_part(cli,cad,pid,out,wp/"wrappers")
        def master(case):
            v,angle=case
            tag=f"{v}_{angle:02}"
            s=launch(cli,cad,v,angle,out/(tag+".stl"),out/"logs"/tag)
            return tag,s
        with ThreadPoolExecutor(4) as pool:
            parts=dict(pool.map(part,[k+"_"+d for k in PARTS for d in "RL"]))
            states=dict(pool.map(master,[(v,x) for v in ("A0","A1","A2") for x in (0,45,90)]))
        write_json(out/"audit.json",{"parts":parts,"assemblies":states})
        assert all(k["accepted"] for k in parts.values())
        assert sum(v["warnings"] for v in states.values())==18
        assert [v["mesh"]["degenerate_facets"] for v in states.values()]==[4,0,0]*3

if __name__=="__main__":
    main()
