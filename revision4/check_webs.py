"""Check the default assembled STLs using vertical rays through both tracks."""

import json, os
from pathlib import Path
import numpy as np

params = (
    json.loads(Path(os.environ["RIBBON_SNAPSHOT"]).read_text())["params"]
    if "RIBBON_SNAPSHOT" in os.environ
    else {}
)


def heights(t, x, y):
    a, b, c = t.transpose(1, 0, 2)
    u = b - a
    v = c - a
    det = u[:, 0] * v[:, 1] - v[:, 0] * u[:, 1]
    det[abs(det) < 1e-10] = np.nan
    dx = x - a[:, 0]
    dy = y - a[:, 1]
    r = (dx * v[:, 1] - dy * v[:, 0]) / det
    s = (dy * u[:, 0] - dx * u[:, 1]) / det
    ok = (r >= -1e-7) & (s >= -1e-7) & (r + s <= 1 + 1e-7)
    return np.unique((a[:, 2] + r * u[:, 2] + s * v[:, 2])[ok].round(4))


import sys

rail = params.get("HalfLane", 72) - params.get("RailReach", 12)
full_joint = "--joint" in sys.argv
angle = np.array([params.get(k, np.deg2rad(3)) for k in ["LowerSlope", "UpperSlope"]])
cos = np.cos(angle)
for part, xs in [("Front", [54, 125, 285]), ("Turnaround", [338, 342])]:
    t = np.fromfile(part + ".stl", dtype="3f4,(3,3)f4,u2", offset=84)["f1"].astype(
        float
    )
    if full_joint and part == "Turnaround":
        other = np.fromfile("Front.stl", dtype="3f4,(3,3)f4,u2", offset=84)[
            "f1"
        ].astype(float)
        # The inclined joint crosses the vertical probe. Ignore the mating faces.
        t = np.concatenate([t, other])
    for x in xs:
        lips = (
            np.array(
                [
                    33 + (x - 33) * np.tan(angle[0]),
                    params.get("TopStart", 114.259572536)
                    + (params.get("NoseX", 350) - x) * np.tan(angle[1]),
                ]
            )
            - 29 / cos
        )
        for y in [0, *(side * (rail - d) for side in (-1, 1) for d in (1, 5, 9, 20))]:
            h = heights(t, x, y)
            if full_joint and 317 < x < 355:
                h = np.array([min(h), max(h[h < 40]), min(h[h > 40]), max(h)])
            recess = min(2, (rail - abs(y)) / 5)
            np.testing.assert_allclose((lips - h[[1, -1]]) * cos, recess, atol=0.001)
            if full_joint and 317 < x < 355:
                assert abs(h[0]) < 0.001
                np.testing.assert_allclose((lips[1] - h[-2]) * cos[1], 5, atol=0.001)
            else:
                np.testing.assert_allclose((lips - h[::2]) * cos, 5, atol=0.001)
    print(part, "both webs OK")
    if part == "Front":
        assert not len(heights(t, 37, 0))
        assert len(heights(t, 42, 0)) == 2
    else:
        assert not np.any(heights(t, params.get("TipCutoff", 344) + 1, 0) > 40)
        assert not len(heights(t, 380, 0))
