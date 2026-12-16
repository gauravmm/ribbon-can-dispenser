import argparse
import json
import math
from collections import defaultdict
from itertools import combinations
from pathlib import Path

import numpy as np


def rim_groups(t):
    """Walk smoothly connected shoulder facets and collect their rim edges by wall plane."""
    vectors = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    normal = vectors / np.linalg.norm(vectors, axis=1)[:, None]
    verts, tris = np.unique(t.reshape(-1, 3), axis=0, return_inverse=True)
    tris = tris.reshape(-1, 3)
    neighbors = np.empty((len(t), 3), int)
    edges = np.stack([tris, np.roll(tris, -1, axis=1)], axis=2)
    ids = np.sort(edges, axis=2).reshape(-1, 2)
    order = np.lexsort(ids.T)
    if (
        not len(t)
        or not np.isfinite(normal).all()
        or not np.array_equal(ids[order[::2]], ids[order[1::2]])
        or np.any(np.all(ids[order[1:-1:2]] == ids[order[2::2]], axis=1))
    ):
        raise ValueError("Expected closed manifold STL with nondegenerate triangles")
    neighbors.ravel()[order] = order.reshape(-1, 2)[:, ::-1].ravel() // 3
    y = 1
    side = np.abs(normal[:, y]) > np.cos(np.deg2rad(2))
    step = np.abs(normal[:, y]) < np.sin(np.deg2rad(2))
    tocheck = set(np.flatnonzero(step))

    while tocheck:
        q = [tocheck.pop()]
        rims = []
        for i in q:
            for k, j in enumerate(neighbors[i]):
                if j in tocheck and normal[i] @ normal[j] > 0.98:
                    q.append(j)
                    tocheck.remove(j)
                if side[j]:
                    rims.append((normal[j, y], *verts[edges[i, k]]))
        samples = defaultdict(list)
        for ny, a, b in rims:
            if abs(a[y] - b[y]) > 0.0001:
                continue
            samples[int(np.sign(ny)), round((a[y] + b[y]) / 2, 3)].extend([a, b])
        if len(samples) >= 2:
            yield samples


def overlaps(left, right):
    """Clip rim segments to matching spans. Curved rims can have different tessellations."""
    candidates = np.array(right).reshape(-1, 2, 3)[:, :, [0, 2]]
    tangent = candidates[:, 1] - candidates[:, 0]
    norm = np.linalg.norm(tangent, axis=1)
    for a, b in np.array(left).reshape(-1, 2, 3)[:, :, [0, 2]]:
        length = np.linalg.norm(b - a)
        if length < 1e-5:
            continue
        unit = (b - a) / length
        perp = np.array([-unit[1], unit[0]])
        projected = np.sort((candidates - a) @ unit, axis=1)
        match = (
            (tangent @ unit < 0)
            & (np.abs(tangent @ perp) < norm * np.sin(np.deg2rad(2)))
            & (np.max(np.abs((candidates - a) @ perp), axis=1) < 0.03)
        )
        intervals = []
        for lo, hi in sorted(map(tuple, projected[match])):
            lo = max(0, lo)
            hi = min(length, hi)
            if hi - lo < 1e-5:
                continue
            if intervals and lo <= intervals[-1][1] + 0.001:
                intervals[-1][1] = max(intervals[-1][1], hi)
            else:
                intervals.append([lo, hi])
        for lo, hi in intervals:
            yield (
                a + unit * (0 if lo < 0.001 else lo),
                a + unit * (length if length - hi < 0.001 else hi),
            )


def runs(segments):
    groups = []
    for a, b in segments:
        keys = {tuple(a.round(4)), tuple(b.round(4))}
        points = [a, b]
        for group in groups.copy():
            if group[0] & keys:
                groups.remove(group)
                keys.update(group[0])
                points.extend(group[1])
        groups.append((keys, points))
    for _, points in groups:
        yield np.array(points)


def detect(t, limit=1.0):
    """Match same-facing planes across a square shoulder. Thickness edges face opposite ways."""
    out = []
    for rims in rim_groups(t):
        for (s, y), (r, z) in combinations(sorted(rims), 2):
            if s != r or round(z - y, 3) >= limit:
                continue
            segments = overlaps(rims[s, y], rims[r, z])
            for points in runs(segments):
                length = np.linalg.norm(points[1::2] - points[::2], axis=1).sum()
                out.append(
                    {
                        "depth": round(float(z - y), 3),
                        "y": [float(y), float(z)],
                        "x": [
                            float(v)
                            for v in np.round(
                                [points[:, 0].min(), points[:, 0].max()], 3
                            )
                        ],
                        "z": [
                            float(v)
                            for v in np.round(
                                [points[:, 1].min(), points[:, 1].max()], 3
                            )
                        ],
                        "length": round(float(length), 3),
                    }
                )
    return sorted(out, key=lambda d: (d["y"], d["z"], d["x"]))


def load(path):
    return np.fromfile(path, dtype="3f4,(3,3)f4,u2", offset=84)["f1"].astype(float)


def assembled():
    if __package__:
        from .screw_gauges import assembly
    else:
        from screw_gauges import assembly
    return assembly()


def main():
    parser = argparse.ArgumentParser(
        description="Find square steps between Y-facing walls of closed binary STL parts (mm)."
    )
    parser.add_argument(
        "files",
        type=Path,
        nargs="*",
    )
    parser.add_argument(
        "--limit",
        type=float,
        default=1.0,
        help="Exclusive maximum depth in mm (default 1)",
    )
    parser.add_argument(
        "--fail", action="store_true", help="Return exit status 1 on any match"
    )
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    if not math.isfinite(args.limit) or args.limit <= 0:
        parser.error("Limit must be positive and finite")
    meshes = (
        {str(path): load(path) for path in args.files} if args.files else assembled()
    )
    results = {name: detect(mesh, args.limit) for name, mesh in meshes.items()}
    if args.json:
        print(json.dumps(results, indent=2))
    else:
        for path, rows in results.items():
            print(f"{path} — {len(rows)} square spans below {args.limit:g} mm")
            for row in rows:
                print(
                    "  {depth:.3f} mm  X{x} Y{y} Z{z}  length {length:g} mm".format(
                        **row
                    )
                )
    return int(args.fail and any(results.values()))


if __name__ == "__main__":
    raise SystemExit(main())
