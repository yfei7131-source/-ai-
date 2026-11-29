"""Read native binary STL without repairing, merging nearby points, or dropping faces."""
import hashlib
import struct
from collections import defaultdict

import numpy as np
import trimesh


AREA_FLOOR_MM2 = 1e-12
STL_FACET = np.dtype([
    ("normal", "<f4", (3,)),
    ("corners", "<f4", (3, 3)),
    ("attribute", "<u2"),
])


def load_stl(path):
    data = path.read_bytes()
    if len(data) < 84:
        raise ValueError(f"{path}: missing binary STL header")
    count = struct.unpack_from("<I", data, 80)[0]
    if count == 0 or len(data) != 84 + 50 * count:
        raise ValueError(f"{path}: invalid binary STL facet count {count}")
    facets = np.frombuffer(data, dtype=STL_FACET, offset=84)
    if not np.isfinite(facets["corners"]).all():
        raise ValueError(f"{path}: non-finite vertex coordinates")
    # Binary STL repeats vertices. Index only bit-equivalent numeric coordinates.
    vertices, faces = np.unique(facets["corners"].reshape(-1, 3), axis=0, return_inverse=True)
    mesh = trimesh.Trimesh(vertices=vertices, faces=faces.reshape(count, 3), process=False)
    return mesh, facets["normal"].astype(float), hashlib.sha256(data).hexdigest()


def disconnected_vertex_links(faces):
    """Count vertices whose incident face fan is disconnected (a pinched solid)."""
    links = defaultdict(lambda: defaultdict(list))
    for a, b, c in faces.tolist():
        for v, x, y in ((a, b, c), (b, c, a), (c, a, b)):
            links[v][x].append(y)
            links[v][y].append(x)

    bad_vertices = []
    for v, fan in links.items():
        if any(len(neighbors) != 2 for neighbors in fan.values()):
            bad_vertices.append(v)
            continue
        start = next(iter(fan))
        visited = {start}
        pending = [start]
        while pending:
            for adjacent in fan[pending.pop()]:
                if adjacent not in visited:
                    visited.add(adjacent)
                    pending.append(adjacent)
        if len(visited) != len(fan):
            bad_vertices.append(v)
    return bad_vertices


def shell_labels(faces):
    """Label edge-connected face components, including defective components."""
    parents = list(range(len(faces)))

    def find(index):
        while parents[index] != index:
            parents[index] = parents[parents[index]]
            index = parents[index]
        return index

    sorted_edges = np.sort(faces[:, [[0, 1], [1, 2], [2, 0]]].reshape(-1, 2), axis=1)
    order = np.lexsort((sorted_edges[:, 1], sorted_edges[:, 0]))
    repeated = np.flatnonzero(np.all(np.diff(sorted_edges[order], axis=0) == 0, axis=1))
    for a, b in zip(order[repeated] // 3, order[repeated + 1] // 3):
        parents[find(a)] = find(b)
    return np.unique([find(i) for i in range(len(faces))], return_inverse=True)[1]


def mesh_metrics(path, *, locate_defects=False):
    mesh, stored_normals, digest = load_stl(path)
    faces = mesh.faces
    raw_triangles = mesh.triangles
    cross = np.cross(raw_triangles[:, 1] - raw_triangles[:, 0],
                     raw_triangles[:, 2] - raw_triangles[:, 0])
    area = np.linalg.norm(cross, axis=1) / 2
    degenerate = area <= AREA_FLOOR_MM2
    invalid_normals = ~np.isfinite(stored_normals).all(axis=1) | (np.linalg.norm(stored_normals, axis=1) == 0)
    reversed_normals = (np.einsum("ij,ij->i", stored_normals, cross) <= 0) & ~degenerate
    edges, incidence = np.unique(mesh.edges_sorted, axis=0, return_counts=True)
    vertex_ids = disconnected_vertex_links(faces)
    labels = shell_labels(faces)
    # Signed volumes are meaningful with consistent winding, including cavity orientation.
    centered = raw_triangles - mesh.bounds.mean(axis=0)
    face_volume = np.einsum("ij,ij->i", centered[:, 0], np.cross(centered[:, 1], centered[:, 2])) / 6
    shell_volume = np.bincount(labels, weights=face_volume)
    result = {
        "sha256": digest,
        "bytes": path.stat().st_size,
        "triangles": len(faces),
        "vertices": len(mesh.vertices),
        "bounds_mm": mesh.bounds.tolist(),
        "size_mm": mesh.extents.tolist(),
        "signed_volume_mm3": float(shell_volume.sum()),
        "shell_count": len(shell_volume),
        "shell_signed_volumes_mm3": shell_volume.tolist(),
        "watertight": bool(mesh.is_watertight),
        "winding_consistent": bool(mesh.is_winding_consistent),
        "border_edges": int(np.count_nonzero(incidence == 1)),
        "non_manifold_edges": int(np.count_nonzero(incidence > 2)),
        "non_manifold_vertices": len(vertex_ids),
        "duplicate_facets": len(faces) - len(np.unique(np.sort(faces, axis=1), axis=0)),
        "degenerate_facets": int(degenerate.sum()),
        "invalid_stored_normals": int(invalid_normals.sum()),
        "opposing_stored_normals": int(reversed_normals.sum()),
        "min_triangle_area_mm2": float(area.min()),
    }
    result["valid_part"] = bool(
        result["watertight"]
        and result["winding_consistent"]
        and not any(result[field] for field in (
            "non_manifold_vertices", "duplicate_facets", "degenerate_facets",
            "invalid_stored_normals", "opposing_stored_normals",
        ))
        and np.all(shell_volume > 0)
        and np.all(mesh.extents > 0)
    )
    if locate_defects:
        result["defects"] = {
            "bad_edges_mm": mesh.vertices[edges[incidence != 2]].tolist(),
            "bad_vertices_mm": mesh.vertices[vertex_ids].tolist(),
            "degenerate_triangles_mm": raw_triangles[degenerate].tolist(),
        }
    return result
