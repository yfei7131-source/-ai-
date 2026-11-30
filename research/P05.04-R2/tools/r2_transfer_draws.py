"""Transfer only unchanged OpenSCAD pin and seal draw probes between R2 runs."""
import argparse
import hashlib
from pathlib import Path
from shutil import copyfile

import numpy as np

from compile_wp5 import read, sha, write
from mesh_check import load_stl


def canonical_oriented_triangle_sha(path):
    mesh, _, _ = load_stl(path)
    vertices = np.asarray(mesh.vertices, dtype="<f8").copy()
    vertices[vertices == 0] = 0  # Normalize signed zeros; preserve every nonzero coordinate bit.
    # load_stl assigns indices by sorted exact vertex coordinates. Cyclically normalize
    # each oriented triangle to its smallest index without reversing winding.
    faces = mesh.faces
    start = faces.argmin(axis=1)
    winding = faces[np.arange(len(faces))[:, None], (start[:, None] + np.arange(3)) % 3]
    ordered = np.asarray(winding[np.lexsort(winding.T)], dtype="<i8")
    counts = np.asarray([len(vertices), len(ordered)], dtype="<i8")
    return hashlib.sha256(counts.tobytes() + vertices.tobytes() + ordered.tobytes()).hexdigest()


def transfer(previous, current):
    old = read(previous / "PART_AUDIT.json")
    new = read(current / "PART_AUDIT.json")
    probes = read(previous / "DRAW_PROBE_AUDIT.json")
    names = {p["part"] for p in probes.values()}
    expected = {f"{kind}_{side}" for kind in ("ORING_8P_RING", "CONN_8P_PINS") for side in "RL"}
    if names != expected:
        raise ValueError("Incomplete pin and seal source set")
    source_proof = {}
    copies = {}
    for part in sorted(names):
        a, b = old[part], new[part]
        if not (a["accepted"] and b["accepted"] and a["dependencies"] == b["dependencies"]):
            raise ValueError(f"{part}: probe CAD dependencies changed")
        old_path, new_path = previous / a["stl"], current / b["stl"]
        if a["mesh_sha256"] != sha(old_path) or b["mesh_sha256"] != sha(new_path):
            raise ValueError(f"{part}: nominal native STL failed manifest verification")
        canonical = canonical_oriented_triangle_sha(old_path)
        if canonical != canonical_oriented_triangle_sha(new_path):
            raise ValueError(f"{part}: nominal native STL vertex topology or face orientation changed")
        source_proof[part] = {"previous_binary_stl_sha256": a["mesh_sha256"],
                              "current_binary_stl_sha256": b["mesh_sha256"],
                              "identical_canonical_oriented_mesh_sha256": canonical,
                              "dependencies": a["dependencies"]}
    for channel in ("stdout", "stderr"):
        version = f"logs/version.{channel}.log"
        if sha(previous / version) != sha(current / version):
            raise ValueError("OpenSCAD toolchain version log changed")
    for key, probe in probes.items():
        if not probe["accepted"] or probe["returncode"] or probe["warnings"] or probe["diagnostics"]:
            raise ValueError(f"{key}: previous native probe not accepted")
        expected_hash = probe["mesh"]["sha256"]
        if sha(previous / probe["stl"]) != expected_hash:
            raise ValueError(f"{key}: previous native probe failed hash check")
        copies[probe["stl"]] = expected_hash
        for channel in ("stdout", "stderr"):
            raw = f"logs/port_draw/{key}.{channel}.log"
            copies[raw] = sha(previous / raw)
    for path, digest in copies.items():
        dest = current / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        copyfile(previous / path, dest)
        if sha(dest) != digest:
            raise ValueError(f"{path}: transfer did not preserve its hash")
    copyfile(previous / "DRAW_PROBE_AUDIT.json", current / "DRAW_PROBE_AUDIT.json")
    write(current / "R2_DRAW_PROBE_REUSE_PROOF.json", {
        "previous_run": previous.name, "current_run": current.name, "transferred_stl_count": len(probes),
        "audit_sha256": sha(current / "DRAW_PROBE_AUDIT.json"), "sources": source_proof, "output_sha256": copies
    })
    print(f"TRANSFERRED {len(probes)} native meshes and their logs from {previous.name} to {current.name}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--previous", required=True, type=Path)
    parser.add_argument("--current", required=True, type=Path)
    args = parser.parse_args()
    transfer(args.previous, args.current)
