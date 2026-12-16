"""Find narrow air gaps in a closed, oriented binary STL, in any orientation.

Example: python revision16/close_faces.py --limit 1 --min-area 1 revision15/print/*.stl
Each mesh component is inspected independently. Output bounds, nominal width
and projected area are in mm and mm². This checks parallel planar patches,
not every possible wedge or curved slit. Occlusion is sampled once per
intersecting triangle pair, so a partially obstructed area is approximate.
"""

import argparse
import json
from pathlib import Path

import numpy as np


def triangles(path):
    return np.fromfile(path, dtype="3f4,(3,3)f4,u2", offset=84)["f1"].astype(float)


def patches(t, minimum):
    """Split connected components into adjacent, nearly coplanar triangles."""
    ids = np.unique(t.reshape(-1, 3), axis=0, return_inverse=True)[1].reshape(-1, 3)
    edges = np.stack((ids, np.roll(ids, -1, axis=1)), axis=2).reshape(-1, 2)
    keys = np.sort(edges, axis=1)
    order = np.lexsort(keys.T)
    if (
        not len(t)
        or not np.array_equal(edges[order[::2]], edges[order[1::2], ::-1])
        or np.any(np.all(keys[order[1:-1:2]] == keys[order[2::2]], axis=1))
    ):
        raise ValueError("Expected closed, consistently wound manifold mesh")
    neighbors = np.empty_like(order)
    neighbors[order] = order.reshape(-1, 2)[:, ::-1].ravel() // 3
    neighbors = neighbors.reshape(-1, 3)
    vectors = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    areas = np.linalg.norm(vectors, axis=1)
    if np.any(areas == 0):
        raise ValueError("Degenerate triangle")
    normals = vectors / areas[:, None]
    # Allow for float32 STL quantization along narrow triangles.
    smooth = (normals[:, None, :] * normals[neighbors]).sum(axis=2) > np.cos(
        np.deg2rad(0.1)
    )
    unseen = set(range(len(t)))
    while unseen:
        component = []
        todo = {unseen.pop()}
        while todo:
            seed = todo.pop()
            patch = [seed]
            for i in patch:
                for k, j in enumerate(neighbors[i]):
                    if smooth[i, k]:
                        if j in unseen or j in todo:
                            patch.append(j)
                            unseen.discard(j)
                            todo.discard(j)
                    elif j in unseen:
                        todo.add(j)
                        unseen.remove(j)
            area = areas[patch].sum() / 2
            if area < minimum:
                continue
            normal = vectors[patch].sum(axis=0)
            normal /= np.linalg.norm(normal)
            face = t[patch]
            if np.ptp(face @ normal) > 0.005:
                continue
            component.append((normal, face))
        yield component


def clip(subject, clipper):
    """Clip projected triangles against three inward half-planes."""
    result = list(subject)
    for a, b in zip(clipper, clipper[[1, 2, 0]], strict=True):
        if len(result) < 3:
            return []
        n = np.array([a[1] - b[1], b[0] - a[0]])
        vertices = result
        result = []
        prev = vertices[-1]
        u = (prev - a) @ n
        for p in vertices:
            v = (p - a) @ n
            if (u < 0) != (v < 0):
                result.append(prev + (p - prev) * (u / (u - v)))
            if v >= 0:
                result.append(p)
            prev, u = p, v
    return result


def overlap(t, n, front, back, width):
    """Intersect opposing faces in the front face plane, sampling for occlusion."""
    origin = front[0, 0]
    u = np.cross(n, np.eye(3)[np.argmin(abs(n))])
    u /= np.linalg.norm(u)
    basis = np.array([u, np.cross(n, u)]).T
    a = (front - origin) @ basis
    b = (back - origin) @ basis
    lo = b.min(axis=1)
    hi = b.max(axis=1)
    # Test possible intervening material, including other shells.
    distance = (t - origin) @ n
    blockers = t[
        (distance.max(axis=1) > 0.005) & (distance.min(axis=1) < width - 0.005)
    ]
    bt = (blockers - origin) @ basis
    lower = bt.min(axis=1)
    upper = bt.max(axis=1)
    total = 0.0
    points = []
    for triangle in a:
        candidates = np.flatnonzero(
            np.all((lo < triangle.max(axis=0)) & (hi > triangle.min(axis=0)), axis=1)
        )
        for index in candidates:
            poly = clip(b[index], triangle)
            if len(poly) < 3:
                continue
            xy = np.array(poly)
            x, y = xy.T
            area = abs(x @ np.roll(y, 1) - y @ np.roll(x, 1)) / 2
            if area < 1e-9:
                continue
            center = xy.mean(axis=0)
            possible = np.flatnonzero(
                np.all((lower <= center) & (upper >= center), axis=1)
            )
            for k in possible:
                origin2, p, q = bt[k]
                mat = np.stack([p - origin2, q - origin2], axis=1)
                if abs(np.linalg.det(mat)) < 1e-10:
                    continue
                r, s = np.linalg.solve(mat, center - origin2)
                point = np.array([1 - r - s, r, s])
                depth = (point @ blockers[k] - origin) @ n
                if min(point) >= -1e-7 and 0.0001 < depth < width - 0.0001:
                    break
            else:
                total += area
                points.extend(xy @ basis.T + origin)
    if not points:
        return 0, None
    both = np.vstack([points, points + n * width])
    return total, np.array([both.min(axis=0), both.max(axis=0)])


def detect(mesh, limit=1.0, min_area=1.0):
    if not all(np.isfinite(v) and v > 0 for v in (limit, min_area)):
        raise ValueError("Positive finite width and area required")
    matches = []
    for faces in patches(mesh, min_area):
        if not faces:
            continue
        normals = np.array([n for n, _ in faces])
        centers = np.array([face.mean(axis=(0, 1)) for _, face in faces])
        for i, (normal, first) in enumerate(faces):
            gaps = (centers - centers[i]) @ normal
            # A positive gap along the outward normal rejects thin solid walls.
            candidates = (
                (normals @ normal < -np.cos(np.deg2rad(0.1)))
                & (gaps > 0.0001)
                & (np.round(gaps, 4) < limit)
            )
            for j in np.flatnonzero(candidates):
                if j <= i:
                    continue
                second = faces[j][1]
                if np.ptp(second @ normal) > 0.005:
                    continue
                area, bounds = overlap(mesh, normal, first, second, gaps[j])
                if area >= min_area:
                    matches.append(
                        {
                            "width": round(float(gaps[j]), 4),
                            "area": round(float(area), 3),
                            "bounds": bounds.round(4).tolist(),
                        }
                    )
    return sorted(matches, key=lambda m: (m["width"], m["bounds"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+", type=Path)
    parser.add_argument(
        "--limit", type=float, default=1.0, help="Exclusive maximum gap width (mm)"
    )
    parser.add_argument(
        "--min-area",
        type=float,
        default=1.0,
        help="Minimum overlapping face area (mm²)",
    )
    parser.add_argument(
        "--fail", action="store_true", help="Exit with status 1 if gaps exist"
    )
    args = parser.parse_args()
    results = {
        str(path): detect(triangles(path), args.limit, args.min_area)
        for path in args.files
    }
    print(json.dumps(results, indent=2))
    raise SystemExit(int(args.fail and any(results.values())))
