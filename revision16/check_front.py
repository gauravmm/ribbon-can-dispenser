"""Measure the filled strips and verify clearance directly above them."""

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from revision15.check_cleanup import Rays, triangles
from revision15.screw_gauges import check


def inspect_band(front, xs, depth, profile, label):
    section = front[
        (front[:, :, 0].min(1) <= max(xs)) & (front[:, :, 0].max(1) >= min(xs))
    ]
    height, wall = Rays(section, 2), Rays(section, 1)
    worst = 0
    for x in xs:
        crest = profile(x)
        for side in (-1, 1):
            for offset in (0.01, depth / 2, depth - 0.01):
                hits = height(x, side * (72 + offset))
                error = abs(hits[-1] - crest)
                assert error < 0.03, (label, x, offset, crest, hits)
                worst = max(worst, error)
            # A fill above the lip or bevel would encroach on the relief.
            hits = side * wall(x, crest + 0.04)
            assert abs(min(hits[hits > 0]) - (72 + depth)) < 0.005, (label, x, hits)
    print(label, len(xs) * 8, "probes, worst height error", round(float(worst), 5))


def lip(stops):
    # Each independent stop keeps the inner tangent at x=4 and grows
    # towards the door. Check the entire crown, including the rounded edges.
    for name, part in stops.items():
        side = -1 if name == "StopLeft" else 1
        height = Rays(part, 2)
        depth = Rays(part, 0)
        for y in [60.1, 63, 66, 69, 71.9]:
            for x in np.linspace(-1.95, 3.95, 119):
                r = 1.68
                expected = 25.5 - r + np.sqrt(r * r - max(0, abs(x - 1) - (3 - r)) ** 2)
                hits = height(x, side * y)
                assert len(hits) and abs(hits[-1] - expected) < 0.03, (
                    name,
                    x,
                    y,
                    hits,
                    expected,
                )
            for z in [4.1, 8, 13, 18, 23.75]:
                hits = depth(side * y, z)
                np.testing.assert_allclose([hits[0], hits[-1]], [-2, 4], atol=0.001)
        print(name, "6 mm body and rounded crown OK")


def guide(front):
    def crest(x):
        rail = 106.38124533 - (x - 38) * np.tan(np.deg2rad(2.25))
        return rail + 1.2 * min((x - 52) / 42, (121 - x) / 27)

    inspect_band(
        front, np.r_[np.linspace(80.01, 110.49, 123), 94], 0.9, crest, "loading guide"
    )


if __name__ == "__main__":
    parts = {n: triangles(n + ".stl") for n in ("Front", "Turnaround")}
    lip({n: triangles(n + ".stl") for n in ("StopLeft", "StopRight")})
    guide(parts["Front"])
    # Reuse the v15 gauges only while the fastener datums stay fixed.
    base = Path(__file__).resolve().parents[1]
    p = json.loads((Path.cwd().parent / "sim/ribbon16.json").read_text())["params"]
    old = json.loads((base / "sim/ribbon15.json").read_text())["params"]
    assert all(p[k] == old[k] for k in ("SeatX", "BoltY", "BoltZ"))
    print("M4 seats", check(parts))
