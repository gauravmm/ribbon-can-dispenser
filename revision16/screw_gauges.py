"""Check the assembled v16 M2 stop joints and M4 frame joints in millimetres.

Run python revision16/screw_gauges.py --export /tmp/gauges to also save
the four nominal fit envelopes as inspection STLs in assembly coordinates.
"""

import argparse
import json
import os
import subprocess
import sys
import tempfile
from itertools import pairwise
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
if str(HERE.parent) not in sys.path:
    sys.path.insert(0, str(HERE.parent))

from revision15 import screw_gauges as m4

# Dimensions of the required fit are independent of the cuts being checked.
# Local coordinates are (outward distance along the screw axis, radial u, v).
SEAT = 74.2
TIP = SEAT - 12
DEPTH_CLEARANCE = 2.2
SEGMENTS = (
    ("pilot", 1.6 / 2, TIP - DEPTH_CLEARANCE, 72.0),
    ("shaft", 2.2 / 2, 72.0, SEAT),
    ("head", 4.5 / 2, SEAT, 76.0),
)
ORIGIN = np.array([1.0, 0.0, 10.0])
SIDES = {"left": -1, "right": 1}


def assembly(design=HERE / "Dispenser.sc"):
    """Fresh exports avoid silently inspecting stale or print-oriented meshes."""
    with tempfile.TemporaryDirectory() as work:
        subprocess.run(
            [
                "solidcraft-cli",
                "run",
                HERE / "assembled.json",
                "--in",
                Path(design).resolve(),
            ],
            cwd=work,
            check=True,
            stdout=subprocess.DEVNULL,
        )
        return {
            name: m4.triangles(Path(work) / f"{name}.stl")
            for name in ("Front", "Turnaround", "StopLeft", "StopRight")
        }


def frame(sign):
    return np.array([[0, sign, 0], [-sign, 0, 0], [0, 0, 1]])


def inside(ray, axial, radius):
    return np.count_nonzero(ray(radius, 0) > axial) % 2 == 1


def slab(mesh, start, end):
    lo = m4.clip(mesh, lambda t: t[..., 0] - start)
    return m4.clip(lo, lambda t: end - t[..., 0])


def check_stop(parts, side, offset=0):
    """Identify both roles from solid occupancy, then test full volumes.

    For a closed mesh, an annulus free of boundary triangles has constant
    occupancy. Test one interior point as well to exclude fully missing stock.
    """
    center = ORIGIN + [0, SIDES[side] * offset, 0]
    meshes = {name: (t - center) @ frame(SIDES[side]).T for name, t in parts.items()}
    rays = {name: m4.Rays(mesh, 0) for name, mesh in meshes.items()}
    seats = [
        name for name, ray in rays.items() if np.any(abs(ray(1.65, 0) - SEAT) < m4.TOL)
    ]
    stops = [name for name, ray in rays.items() if inside(ray, 66.0, 1.5)]
    if len(seats) != 1 or len(stops) != 1 or seats == stops:
        raise ValueError(f"M2 {side}: expected a unique head seat and separate stop")
    for kind, radius, start, end in SEGMENTS:
        owner = stops[0] if kind == "pilot" else seats[0]
        for name, mesh in meshes.items():
            label = f"M2 {side} {name} {kind}"
            ray = rays[name]
            mid = (start + end) / 2
            section = slab(mesh, start + m4.TOL, end - m4.TOL)
            lo, hi = m4.radial_bounds(section)
            if np.any(lo < radius - m4.TOL) or inside(ray, mid, 0):
                raise ValueError(f"{label}: obstruction in gauge volume")
            if name != owner:
                continue
            if np.any((lo < radius + 0.23) & (hi > radius + m4.TOL)) or not inside(
                ray, mid, radius + 0.1
            ):
                raise ValueError(f"{label}: oversized bore or missing stock")
            if kind == "shaft":
                backing = slab(mesh, SEAT - 0.3, SEAT - m4.TOL)
                low, high = m4.radial_bounds(backing)
                if np.any(
                    (low < 2.25 - m4.TOL) & (high > radius + m4.TOL)
                ) or not inside(ray, SEAT - 0.15, 1.65):
                    raise ValueError(f"{label}: unsupported head seat")
    # Continuous empty pilot through both faces, including the axial tolerance
    # bands at the transitions. Even a thin membrane at the exit must fail.
    for name, mesh in meshes.items():
        low, _ = m4.radial_bounds(slab(mesh, 59.9, 76.1))
        if np.any(low < 0.8 - m4.TOL):
            raise ValueError(f"M2 {side} {name}: blocked through passage")
    return seats[0], stops[0]


def check(parts, offset=0):
    # The frame joint's 35 mm gauge starts above X=321 mm. Pass the pair
    # spanning that region to the two-body checker, regardless of names.
    frame_parts = {name: t for name, t in parts.items() if t[..., 0].max() > 321}
    return {
        "M4 head seats": m4.check(frame_parts, offset=offset),
        "M2 (head seat, tapped stop)": {s: check_stop(parts, s, offset) for s in SIDES},
    }


def stop_mesh():
    """Closed stepped cylinder in local coordinates, only for visualization."""
    a = np.arange(128) * (2 * np.pi / 128)
    rings = [
        np.column_stack((np.full_like(a, x), r * np.cos(a), r * np.sin(a)))
        for _, r, start, end in SEGMENTS
        for x in (start, end)
    ]
    faces = []
    for a, b in pairwise(rings):
        c, d = np.roll(a, -1, axis=0), np.roll(b, -1, axis=0)
        faces.extend([np.stack([a, c, b], axis=1), np.stack([c, d, b], axis=1)])
    for ring, step in [(rings[0], 1), (rings[-1], -1)]:
        hub = np.broadcast_to(ring.mean(axis=0), ring.shape)
        faces.append(np.stack([hub, ring, np.roll(ring, step, axis=0)], axis=1))
    return np.concatenate(faces)


def export(folder, offset=0):
    m4.export(folder, offset=offset)
    for side, sign in SIDES.items():
        t = stop_mesh() @ frame(sign) + ORIGIN + [0, sign * offset, 0]
        data = np.zeros(len(t), dtype="3f4,(3,3)f4,u2")
        normals = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        data["f0"] = normals / np.linalg.norm(normals, axis=1)[:, None]
        data["f1"] = t
        (folder / f"M2-{side}.stl").write_bytes(
            bytes(80) + len(t).to_bytes(4, "little") + data.tobytes()
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--design", type=Path, default=HERE / "Dispenser.sc")
    parser.add_argument("--export", type=Path)
    args = parser.parse_args()
    snapshot = os.environ.get("RIBBON_SNAPSHOT")
    if snapshot:
        params = json.loads(Path(snapshot).read_text())["params"]
    else:
        data = json.loads(
            subprocess.check_output(["solidcraft-cli", "eval", str(args.design)])
        )
        params = {p["name"]: p["value"] for p in data["params"] if not p["model"]}
    offset = params["HalfLane"] - 72
    print(check(assembly(args.design), offset))
    if args.export:
        export(args.export, offset)
