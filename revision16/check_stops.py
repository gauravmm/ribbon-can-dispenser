"""Inspect assembled and bed-oriented v16 STLs in the current directory.

Run ../sim/.venv312/bin/python check_stops.py from revision16.
Dimensions in mm. Tests nominal fit, not screw strength or printed tolerances.
"""

import json
import os
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from revision15.check_cleanup import Rays
from revision15.screw_gauges import clip as clip_halfspace
from revision16.close_faces import clip, detect, triangles


def normals(mesh):
    return np.cross(mesh[:, 1] - mesh[:, 0], mesh[:, 2] - mesh[:, 0])


def volume(mesh):
    return np.einsum("ij,ij->", normals(mesh), mesh[:, 0]) / 6


def insertion(front, stop, axis, sign, travel):
    """Continuous swept test of a straight translation from outside to final pose.

    In a projection normal to travel, the axial separation of two planar facets
    is affine. Its extremes on their common footprint occur at polygon vertices.
    Test all approaching face pairs. Shared edges and seated contact are allowed.
    """
    lower, upper = stop.min((0, 1)), stop.max((0, 1))
    lower[axis] += min(0, travel * sign)
    upper[axis] += max(0, travel * sign)
    near = front[np.all((front.max(1) >= lower) & (front.min(1) <= upper), axis=1)]
    a = near[normals(near)[:, axis] * sign > 1e-8]
    b = stop[normals(stop)[:, axis] * sign < -1e-8]
    # Right-handed basis about the outward axis so the clipping polygon is CCW.
    indices = [(axis + 1) % 3, (axis + 2) % 3]
    if sign < 0:
        indices.reverse()

    def project(mesh):
        xy = mesh[:, :, indices]
        transform = np.concatenate([xy, np.ones((*xy.shape[:2], 1))], axis=2)
        return xy, np.linalg.solve(transform, mesh[:, :, axis, None] * sign)

    faces, planes = project(a)
    moving, offset = project(b)
    lo, hi = faces.min(1), faces.max(1)
    overlaps = 0
    for i, m in enumerate(moving):
        hits = np.flatnonzero(np.all((lo < m.max(0)) & (hi > m.min(0)), axis=1))
        for j in hits:
            polygon = clip(m, faces[j])
            if len(polygon) < 3:
                continue
            x, y = np.array(polygon).T
            if abs(x @ np.roll(y, 1) - y @ np.roll(x, 1)) < 1e-8:
                continue
            gap = np.column_stack([x, y, np.ones_like(x)]) @ (offset[i] - planes[j])
            if gap.min() < -0.001 and gap.max() > -travel + 0.001:
                raise AssertionError(("interference", axis, a[j], b[i], gap))
            overlaps += 1
    return overlaps


def key_fit(front, stop):
    # Reflect into the positive-Y half of the rack before measuring both keys.
    tab = stop[stop[:, :, 2].max(1) < 2.01]
    np.testing.assert_allclose(
        [tab.min((0, 1)), tab.max((0, 1))], [[-0.5, 65, 2], [2.5, 69, 2]], atol=0.001
    )
    # The pocket has 0.2 mm per side and depth allowance. A 45° lead
    # shortens only the key tip. The body bears directly against the cheek.
    body = Rays(stop, 2)
    for y, z in ((62.9, 4), (63.5, 3.5), (64.5, 2.5), (65.1, 2), (69.1, 4)):
        np.testing.assert_allclose(body(1, y)[0], z, atol=0.001)
    cheek, back = Rays(front, 1), Rays(stop, 1)
    for z in (6, 14, 18, 22):
        np.testing.assert_allclose(cheek(1, z)[0], 72, atol=0.001)
        np.testing.assert_allclose(back(1, z)[-1], 72, atol=0.001)
    assert not len(back(1, 10)) and not len(cheek(1, 10)), "blocked screw axis"
    floor = Rays(front, 2)
    for x in (-0.69, 1, 2.69):
        for y in (62.81, 66, 69.19):
            np.testing.assert_allclose(floor(x, y)[:2], [0, 1.8], atol=0.001)
    for x, y in ((-0.71, 66), (2.71, 66), (1, 62.79), (1, 69.21)):
        np.testing.assert_allclose(floor(x, y)[:2], [0, 4], atol=0.001)
    # A point inside the key enters solid floor when rotated about the single
    # screw in either direction. Verify the witness against both actual meshes.
    for sign in (-1, 1):
        x = 1 + sign * 1.48
        y = 66
        z = 3
        assert body(x, y)[0] < z < body(x, y)[1]
        theta = sign * np.deg2rad(3)
        dx, dz = x - 1, z - 10
        rx = 1 + dx * np.cos(theta) - dz * np.sin(theta)
        rz = 10 + dx * np.sin(theta) + dz * np.cos(theta)
        hits = floor(rx, y)
        assert hits[0] < rz < hits[1], ("free rotation", sign, rx, rz, hits)


def print_face(mesh, bed):
    np.testing.assert_allclose(volume(bed), volume(mesh), rtol=0.0005)
    np.testing.assert_allclose(
        [bed[:, :, 2].min(), bed[:, :, 2].max()], [0, 12], atol=0.001
    )
    base = bed[bed[:, :, 2].max(axis=1) < 0.001]
    area = -normals(base)[:, 2].sum() / 2
    expected = 6 * 21.5 - 2 * 1.68**2 * (1 - np.pi / 4) - np.pi * 0.8**2
    assert abs(area - expected) < 0.1, ("insufficient flat bed face", area, expected)
    # Allow the 45-degree lead-in along the key.
    n = normals(bed[bed[:, :, 2].max(axis=1) > 0.001])
    assert np.all(n[:, 2] >= -0.708 * np.linalg.norm(n, axis=1)), "overhanging stop"
    return area


def main():
    snapshot = os.environ.get("RIBBON_SNAPSHOT")
    offset = (
        json.loads(Path(snapshot).read_text())["params"]["HalfLane"] - 72
        if snapshot
        else 0
    )
    names = ["Front", "Turnaround", "StopLeft", "StopRight"]
    assembled = {name: triangles(name + ".stl") for name in names}
    printed = {name: triangles("print/" + name + ".stl") for name in names}
    for prefix, parts in [("assembled", assembled), ("print", printed)]:
        for name, mesh in parts.items():
            gaps = detect(mesh)
            assert not gaps, (prefix, name, gaps)
    print("No same-body planar gaps below 1 mm with at least 1 mm² overlap")
    for side, name in [(-1, "StopLeft"), (1, "StopRight")]:
        front = assembled["Front"]
        stop = assembled[name]
        if side < 0:
            front = front[:, ::-1] * [1, -1, 1]
            stop = stop[:, ::-1] * [1, -1, 1]
        # Translate the entire mirrored pair into the original stop fixture.
        front = front - [0, offset, 0]
        stop = stop - [0, offset, 0]
        local = front[
            (front[:, :, 0].min(1) < 5)
            & (front[:, :, 1].max(1) > 59)
            & (front[:, :, 2].min(1) < 30)
        ]
        np.testing.assert_allclose(
            [stop.min((0, 1)), stop.max((0, 1))],
            [[-2, 60, 2], [4, 72, 25.5]],
            atol=0.001,
        )
        # The former unsupported rim must be absent from the front piece.
        projection = local
        for axis, direction, limit in (
            (0, -1, 4.001),
            (1, 1, 59.9),
            (1, -1, 71.999),
            (2, 1, 4.001),
            (2, -1, 25.51),
        ):
            projection = clip_halfspace(
                projection,
                lambda t, axis=axis, direction=direction, limit=limit: (
                    direction * (t[:, :, axis] - limit)
                ),
            )
        assert not len(projection), ("integral projection", projection[:2])
        key_fit(local, stop)
        entry = insertion(front, stop + [0, 0, 3], 0, -1, 10)
        seat = insertion(front, stop, 2, 1, 3)
        assert seat > 0
        # A deliberate 0.23 mm offset exceeds the 0.2 mm pocket clearance.
        for shift in (-0.23, 0.23):
            try:
                insertion(front, stop + [shift, 0, 0], 2, 1, 3)
            except AssertionError as error:
                if error.args[0][0] != "interference":
                    raise
            else:
                raise AssertionError(("misplaced key still fits", shift))
        area = print_face(stop, printed[name])
        print(
            name,
            "insertion clear, key blocks ±3° rotation, swept pairs",
            entry + seat,
            "flat area",
            round(area, 2),
            "mm²",
        )


if __name__ == "__main__":
    main()
