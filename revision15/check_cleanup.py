"""Probe the actual assembled STL surfaces, in mm, independently of CAD recipes."""

import json
from pathlib import Path

import numpy as np


def triangles(path):
    return np.fromfile(path, dtype="3f4,(3,3)f4,u2", offset=84)["f1"].astype(float)


class Rays:
    """Intersect axis-parallel lines with triangles by projected barycentric coordinates."""

    def __init__(self, mesh, axis):
        a, b, c = mesh[:, :, [*sorted({0, 1, 2} - {axis}), axis]].transpose(1, 0, 2)
        u, v = b - a, c - a
        det = u[:, 0] * v[:, 1] - v[:, 0] * u[:, 1]
        keep = abs(det) > 1e-9
        self.a, self.u, self.v, self.det = a[keep], u[keep], v[keep], det[keep]

    def __call__(self, x, y):
        a, u, v, det = self.a, self.u, self.v, self.det
        dx, dy = x - a[:, 0], y - a[:, 1]
        r = (dx * v[:, 1] - dy * v[:, 0]) / det
        s = (dy * u[:, 0] - dx * u[:, 1]) / det
        mask = (r >= -1e-7) & (s >= -1e-7) & (r + s <= 1 + 1e-7)
        return np.unique(np.round((a[:, 2] + r * u[:, 2] + s * v[:, 2])[mask], 5))


def close(value, target):
    assert abs(value - target) < 0.03, (value, target)


def rear_skin(mesh, depth=0.9, half=72):
    # Both relief bands must stay behind the outside surface.
    # Include the rolled lower corner and the rounded upper crown.
    rays = Rays(mesh[mesh[:, :, 0].max(axis=1) > 410], 0)
    for side in (-1, 1):
        for offset in (0.12, 0.45, 0.78, depth * 0.95):
            for z in np.arange(32.125, 130, 0.25):
                expected = 418.0
                if z < 50:
                    expected = 368 + np.sqrt(50**2 - (50 - z) ** 2)
                if z > 128:
                    expected = 416 + np.sqrt(2**2 - (z - 128) ** 2)
                hit = rays(side * (half + offset), z)
                assert len(hit) and abs(hit[-1] - expected) < 0.03, (
                    "rear slot",
                    side,
                    offset,
                    z,
                    hit,
                    expected,
                )


def lower_span(mesh, p):
    """Check both sides of the grade change, the rail blend and the free end."""
    start, stop = p["RampStart"], p["HeelCutoff"]
    rail = p["HalfLane"] - p["RailReach"]
    vertices = mesh.reshape(-1, 3)
    end = vertices[abs(vertices[:, 1]) < rail - 0.001, 0].max()
    assert abs(end - 379.5) < 0.001 and abs(end - stop) < 0.001, ("web reach", end)
    rays = Rays(mesh[mesh[:, :, 0].max(axis=1) >= start - 1], 2)
    slopes = np.array([p["LowerSlope"], p["HeelSlope"]])
    assert p["WebMin"] == 3 and p["WebDrop"] == 2
    errors = []
    for x in [
        start - 0.5,
        start,
        start + 0.1,
        start + 0.25,
        *np.arange(start + 0.5, stop, 0.5),
        stop - 0.01,
    ]:
        # Offset both track planes along their normals. Their upper envelope
        # is the mitred surface, even where the underside changes slope later.
        levels = p["RampZ"] + (x - start) * np.tan(slopes)
        floor = max(levels - (p["WebMin"] + p["WebDrop"]) / np.cos(slopes))
        for y in (
            0,
            *(side * (rail - d) for side in (-1, 1) for d in (11, 5, 0.01, -0.01)),
        ):
            inset = np.clip((rail - abs(y)) / p["WebBlend"], 0, 1)
            top = max(levels - inset * p["WebDrop"] / np.cos(slopes))
            hits = rays(x, y)
            assert len(hits), ("missing lower span", x, y)
            errors.append((abs(hits[-1] - top), x, y, "top"))
            if x > p["BlockEnd"] and abs(y) < rail:
                assert len(hits) == 2, ("lower span section", x, y, hits)
                errors.append((abs(hits[0] - floor), x, y, "underside"))
    worst = max(errors)
    assert worst[0] < 0.001, ("lower span profile", worst)
    print(
        f"Lower span ends at {end:.2f} mm, {len(errors)} probes, maximum error {worst[0]:.5f} mm"
    )


def measure(front, back, p):
    sill = (
        (p["TopStart"] - 29 / np.cos(p["UpperSlope"]))
        if p.get("FlushSill")
        else p["SillTop"]
    )
    fx, bx = Rays(front, 0), Rays(back, 0)
    fy, by = Rays(front, 1), Rays(back, 1)
    fz, bz = Rays(front, 2), Rays(back, 2)
    for side in (-1, 1):
        y, z = side * p["BoltY"], 8
        # The tap and screw must have a continuous passage, not just open mouths.
        for dy, dz in [(0, 0), (1.56, 0), (-1.56, 0), (0, 1.56), (0, -1.56)]:
            assert not any(fx(y + dy, z + dz) > p["BlockStart"] - 1), "blind M4 pilot"
        for dy, dz in [(0, 0), (2.1, 0), (-2.1, 0), (0, 2.1), (0, -2.1)]:
            assert not len(bx(y + dy, z + dz)), "blocked screw clearance"
        for rays, xs, cy, cz, diameter in [
            ((fy, fz), [p["BlockStart"] + 0.2, 331, 340], y, z, 3.3),
            ((by, bz), [345, 351, p["SeatX"] - 0.25], y, z, 4.5),
            ((by, bz), [p["SeatX"] + 0.2, p["BlockEnd"] - 0.2], y, z, 9),
            (
                (fy, fz),
                [p["PinX"] - 6, p["PinX"] - 1],
                side * p["PinY"],
                p["PinZ"],
                2.1,
            ),
            (
                (by, bz),
                [p["PinX"] + 1, p["PinX"] + 6],
                side * p["PinY"],
                p["PinZ"],
                2.1,
            ),
        ]:
            for x in xs:
                for ray, at, center in [(rays[0], cz, cy), (rays[1], cy, cz)]:
                    hits = ray(x, at) - center
                    close(min(hits[hits > 0]), diameter / 2)
                    close(max(hits[hits < 0]), -diameter / 2)
        shoulder = bx(y + 3, z)
        close(shoulder[-1], p["BlockEnd"] - 3.2)
        close(p["BlockEnd"] - shoulder[-1], 3.2)
        close(max(fx(side * p["PinY"], p["PinZ"])), p["PinX"] - 6.5)
        close(min(bx(side * p["PinY"], p["PinZ"])), p["PinX"] + 6.5)
        for ray, x, h, thickness in [
            (fy, 92, 52, 3.6),
            (fy, 92, 89, 4),
            (fy, 65, 115, 4.5),
            (fy, 150, 115, 3.1),
            (fy, 308, 61, 3.1),
            (by, 325, 61, 4 - p["ReturnRelief"]),
            (by, 360, 60, 4 - p["ReturnRelief"]),
            (by, 400, 60, 4 - p["ReturnRelief"]),
            (by, 360, sill - 0.1, 4),
            (by, 360, sill + 0.1, 4 - p["FeedRelief"]),
            (by, 360, 115, 3.1),
        ]:
            hits = np.sort(side * ray(x, h))
            close(hits[-1], p["HalfLane"] + 4)
            close(hits[-1] - hits[-2], thickness)


def relief_report(front, back, p):
    # Find planar facets spanning the nominal wall to the pocket bottom.
    # A face covering the full cut depth at a fixed x or z is a square step.
    # Report current geometry without requiring square edges in future.
    for name, mesh, axis, coordinate, left, right, depth in [
        ("pickup", front, 0, 128, 15, 34.5, 0.4),
        ("joint brace", front, 2, 87.5, 275, 295, 0.9),
        ("closed turn", back, 2, 87.5, 320, 414, p["ReturnRelief"]),
        (
            "sill",
            back,
            2,
            p["TopStart"] - 29 / np.cos(p["UpperSlope"])
            if p.get("FlushSill")
            else p["SillTop"],
            p["NoseX"] if p.get("FlushSill") else 312,
            414,
            p["FeedRelief"],
        ),
        ("upper wall", front, 0, 80, 104, 130, 0.9),
    ]:
        if not depth:
            continue
        for sign in [-1, 1]:
            mid = mesh[:, :, 2 - axis].mean(axis=1)
            band = sign * mesh[:, :, 1]
            select = (
                (abs(mesh[:, :, axis] - coordinate).max(axis=1) < 1e-4)
                & (mid > left)
                & (mid < right)
                & (band.min(axis=1) >= p["HalfLane"] - 0.001)
                & (band.max(axis=1) <= p["HalfLane"] + depth + 0.001)
            )
            span = np.ptp(band[select]) if select.any() else 0
            print(
                name,
                sign,
                "square shoulder"
                if abs(span - depth) < 0.001
                else "inspect transition",
                f"{span:.3f} mm",
            )


if __name__ == "__main__":
    here = Path.cwd()
    snapshot = here.parent / "sim" / (here.name.replace("revision", "ribbon") + ".json")
    params = json.loads(snapshot.read_text())["params"]
    back = triangles("Turnaround.stl")
    rear_skin(
        back, max(params["FeedRelief"], params["ReturnRelief"]), params["HalfLane"]
    )
    lower_span(back, params)
    front = triangles("Front.stl")
    measure(front, back, params)
    relief_report(front, back, params)
    print("Rear skin, sidewalls, tap passages, screw seats and dowel sockets OK")
