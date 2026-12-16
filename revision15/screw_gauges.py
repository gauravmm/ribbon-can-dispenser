"""Check the v15 M4 joints in assembly coordinates, in mm.

For the two-part v15 joint only. Run python revision15/screw_gauges.py --export /tmp/m4 to also write the
nominal stepped fit envelopes. The acceptance test uses analytic cylinders,
not the polygonal previews. Inputs must be closed, assembled STL solids.
"""

import argparse
import json
import subprocess
import tempfile
from itertools import pairwise
from pathlib import Path

import numpy as np

if __package__:
    from .check_cleanup import Rays, triangles
else:
    from check_cleanup import Rays, triangles

HERE = Path(__file__).resolve().parent
TOL = 0.03  # radial and axial allowance for STL facets, not print compensation


def assembly():
    """Export assembled bodies afresh. Print STLs have independent transforms."""
    with tempfile.TemporaryDirectory() as work:
        subprocess.run(
            [
                "solidcraft-cli",
                "run",
                HERE.parent / "revision9/assembled.json",
                "--in",
                HERE / "Dispenser.sc",
            ],
            cwd=work,
            check=True,
            stdout=subprocess.DEVNULL,
        )
        return {
            name: triangles(Path(work) / f"{name}.stl")
            for name in ("Front", "Turnaround")
        }


def clip(mesh, distance):
    """Clip triangles to distance > 0, triangulating each resulting quadrilateral."""
    d = distance(mesh)
    inside = d > 0
    pieces = [mesh[inside.all(axis=1)]]
    for count in (1, 2):
        idx = np.flatnonzero(inside.sum(axis=1) == count)
        lone = (inside[idx] == (count == 1)).argmax(axis=1)
        order = (lone[:, None] + np.arange(3)) % 3
        a, b, c = mesh[idx[:, None], order].transpose(1, 0, 2)
        da, db, dc = d[idx[:, None], order].T
        u = a + (b - a) * (da / (da - db))[:, None]
        v = a + (c - a) * (da / (da - dc))[:, None]
        if count == 1:
            pieces.append(np.stack([a, u, v], axis=1))
        else:
            pieces.extend([np.stack([u, b, c], axis=1), np.stack([u, c, v], axis=1)])
    return np.concatenate(pieces)


def radial_bounds(mesh):
    """Minimum and maximum radius of every clipped triangle about local X."""
    p = mesh[:, :, 1:]
    q = np.roll(p, -1, axis=1)
    edge = q - p
    denom = np.sum(edge**2, axis=2)
    t = -np.sum(p * edge, axis=2) / np.where(denom > 0, denom, 1)
    nearest = p + np.clip(t, 0, 1)[:, :, None] * edge
    low = np.linalg.norm(nearest, axis=2).min(axis=1)
    # A triangle spanning the axis can touch it away from all three edges.
    cross = p[:, :, 0] * q[:, :, 1] - p[:, :, 1] * q[:, :, 0]
    low[(cross > 0).all(axis=1) | (cross < 0).all(axis=1)] = 0
    return low, np.linalg.norm(p, axis=2).max(axis=1)


def segments(depth):
    """Planes are (x intercept relative to seat, dx/dz). Hardware specs are
    independent of CAD hole diameters, so changing a cut cannot relax the test.
    """
    if not np.isfinite(depth) or depth < 0:
        raise ValueError("Depth clearance must be finite and nonnegative")
    shoulder = (-16, 0)  # 2 mm ahead of the seam at the screw axis
    seam = (-14, -np.tan(np.pi / 6))
    return [
        ("pilot", 3.3 / 2, (-30 - depth, 0), shoulder),
        ("entry", 4.5 / 2, shoulder, seam),
        ("shaft", 4.5 / 2, seam, (0, 0)),
        ("head", 9 / 2, (0, 0), (3.2, 0)),
    ]


def centers(offset=0):
    p = json.loads((HERE.parent / "sim/ribbon15.json").read_text())["params"]
    for side, sign in (("left", -1), ("right", 1)):
        yield side, np.array([p["SeatX"], sign * (p["BoltY"] + offset), p["BoltZ"]])


def check(parts, depth=5.0, offset=0):
    """Check the empty core and a 0.2 mm annulus of required stock per segment.

    In a closed mesh, a connected volume with no boundary triangles inside
    has constant occupancy. One point then distinguishes solid from empty.
    """
    bearings = {}
    for side, center in centers(offset):
        meshes = {name: mesh - center for name, mesh in parts.items()}
        rays = {name: Rays(mesh, 0) for name, mesh in meshes.items()}
        seats = [name for name, ray in rays.items() if np.any(abs(ray(3, 0)) < TOL)]
        if len(seats) != 1 or len(parts) != 2:
            raise ValueError(f"{side}: expected a single head seat in a two-part joint")
        bearings[side] = seats[0]
        for kind, radius, start, end in segments(depth):
            mid = (start[0] + end[0]) / 2
            for name, mesh in meshes.items():
                label = f"{side} {name} {kind}"
                slab = clip(
                    mesh,
                    lambda m, start=start: (
                        m[..., 0] - start[0] - start[1] * m[..., 2] - TOL
                    ),
                )
                slab = clip(
                    slab,
                    lambda m, end=end: end[0] + end[1] * m[..., 2] - m[..., 0] - TOL,
                )
                low, high = radial_bounds(slab)
                if (
                    np.any(low < radius - TOL)
                    or np.count_nonzero(rays[name](0, 0) > mid) % 2
                ):
                    raise ValueError(f"{label}: obstruction in gauge volume")
                if (name == seats[0]) != (kind in ("shaft", "head")):
                    continue
                # Through pilots can run into free space beyond the block.
                stock_mid = mid
                if kind == "pilot" and depth > 5:
                    slab = clip(slab, lambda m: m[..., 0] + 35 - TOL)
                    low, high = radial_bounds(slab)
                    stock_mid = (-35 + end[0]) / 2
                stock = rays[name](radius + 0.1, 0)
                if np.any((low < radius + 0.23) & (high > radius + TOL)) or not (
                    np.count_nonzero(stock > stock_mid) % 2
                ):
                    raise ValueError(f"{label}: oversized bore or missing stock")
                if kind == "pilot":
                    # Back the flat shoulder all the way to the entry bore.
                    backing = clip(slab, lambda m, end=end: m[..., 0] - end[0] + 0.3)
                    lo, hi = radial_bounds(backing)
                    if np.any((lo < 2.25 - TOL) & (hi > radius + TOL)):
                        raise ValueError(f"{label}: incomplete pilot shoulder")
                if kind == "shaft":
                    # Require the entire bearing annulus immediately below
                    # the seat. The head check requires empty space above it.
                    backing = clip(slab, lambda m: m[..., 0] + 0.3)
                    lo, hi = radial_bounds(backing)
                    if np.any((lo < 4.5 - TOL) & (hi > radius + TOL)) or not (
                        np.count_nonzero(rays[name](3, 0) > -0.15) % 2
                    ):
                        raise ValueError(f"{label}: unsupported head seat")
    return bearings


def export(folder, depth=5.0, offset=0):
    """Write a single closed, stepped STL per screw, in assembly coordinates."""
    folder.mkdir(parents=True, exist_ok=True)
    angle = np.arange(128) * (2 * np.pi / 128)
    rings = []
    for _, r, start, end in segments(depth):
        y, z = r * np.cos(angle), r * np.sin(angle)
        for x, slope in (start, end):
            ring = np.column_stack((x + slope * z, y, z))
            # Entry and shaft share a rim on the oblique seam.
            if not rings or not np.array_equal(ring, rings[-1]):
                rings.append(ring)
    faces = []
    for a, b in pairwise(rings):
        c, d = np.roll(a, -1, axis=0), np.roll(b, -1, axis=0)
        faces.extend([np.stack([a, c, b], axis=1), np.stack([c, d, b], axis=1)])
    for ring, step in [(rings[0], 1), (rings[-1], -1)]:
        hub = np.broadcast_to(ring.mean(axis=0), ring.shape)
        faces.append(np.stack([hub, ring, np.roll(ring, step, axis=0)], axis=1))
    tris = np.concatenate(faces)
    data = np.zeros(len(tris), dtype="3f4,(3,3)f4,u2")
    normals = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    data["f0"] = normals / np.linalg.norm(normals, axis=1)[:, None]
    for side, center in centers(offset):
        data["f1"] = tris + center
        (folder / f"M4-{side}.stl").write_bytes(
            bytes(80) + len(data).to_bytes(4, "little") + data.tobytes()
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--depth-clearance", type=float, default=5, help="mm beyond 30 mm tip"
    )
    parser.add_argument("--export", type=Path)
    args = parser.parse_args()
    print("Head seats", check(assembly(), args.depth_clearance))
    if args.export:
        export(args.export, args.depth_clearance)
