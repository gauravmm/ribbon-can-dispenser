"""Measure the filled strips and verify clearance directly above them."""

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from revision15.check_cleanup import Rays, triangles
from revision15.screw_gauges import check


def inspect_band(front, xs, depth, profile, label, half):
    section = front[
        (front[:, :, 0].min(1) <= max(xs)) & (front[:, :, 0].max(1) >= min(xs))
    ]
    height, wall = Rays(section, 2), Rays(section, 1)
    worst = 0
    for x in xs:
        crest = profile(x)
        for side in (-1, 1):
            for offset in (0.01, depth / 2, depth - 0.01):
                hits = height(x, side * (half + offset))
                assert len(hits), (label, x, offset, "missing support")
                error = abs(hits[-1] - crest)
                assert error < 0.03, (label, x, offset, crest, hits)
                worst = max(worst, error)
            # A fill above the lip or bevel would encroach on the relief.
            hits = side * wall(x, crest + 0.04)
            assert abs(min(hits[hits > 0]) - (half + depth)) < 0.005, (label, x, hits)
    print(label, len(xs) * 8, "probes, worst height error", round(float(worst), 5))


def lip(stops, half):
    # Each independent stop keeps the inner tangent at x=4 and grows
    # towards the door. Check the entire crown, including the rounded edges.
    for name, part in stops.items():
        side = -1 if name == "StopLeft" else 1
        height = Rays(part, 2)
        depth = Rays(part, 0)
        for y in np.linspace(half - 11.9, half - 0.1, 5):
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


def guide(front, p):
    # Derive the profile independently of the CAD’s relief sketch and GuidePeak.
    a, b, c = p["EntryStart"], p["EntryCrest"], p["EntryEnd"]

    def crest(x):
        rail = p["FeedLipZ"] - (x - p["FeedCutoff"]) * np.tan(p["UpperSlope"])
        rise = p["EntryRise"] * max(0, min((x - a) / (b - a), (c - x) / (c - b)))
        return rail + rise if p.get("FlushSill") else max(104, rail + rise)

    xs = np.linspace(80.01, c + 1, 169)
    if b > 80:
        xs = np.append(xs, b)
    inspect_band(front, xs, p["FeedRelief"], crest, "loading guide", p["HalfLane"])

    # The wall crest alone cannot detect a bevel that is too wide or narrow.
    local = front[(front[:, :, 0].min(1) <= c) & (front[:, :, 0].max(1) >= 80)]
    top = Rays(local, 2)
    for x in np.r_[np.linspace(80.01, c, 33), max(80.01, b)]:
        rail = p["FeedLipZ"] - (x - p["FeedCutoff"]) * np.tan(p["UpperSlope"])
        for f in (0.05, 0.4, 0.85, 1.1):
            target = rail + p["EntryRise"] * max(
                0, min((x - a) / (b - a), (c - x) / (c - b)) - f
            )
            for side in (-1, 1):
                hits = top(x, side * (p["HalfLane"] - f * p["EntryInset"]))
                assert len(hits) and abs(hits[-1] - target) < 0.025, (
                    "entrance bevel",
                    x,
                    side,
                    f,
                    target,
                    hits,
                )


def flush_sill(parts, p):
    # The inclined joint crosses the side wall. Probe the assembled union.
    mesh = np.concatenate(list(parts.values()))
    nose = p["NoseX"]
    end = p["RackDepth"] - p["EndWall"]

    def profile(x):
        return (
            p["TopStart"]
            - p["CanDia"] / 2 / np.cos(p["UpperSlope"])
            + max(0, nose - x) * np.tan(p["UpperSlope"])
        )

    xs = np.r_[
        np.arange(p["EntryEnd"] + 0.01, end, 1),
        nose - 0.05,
        nose,
        nose + 0.05,
        end - 0.05,
    ]
    inspect_band(mesh, xs, p["FeedRelief"], profile, "flush upper sill", p["HalfLane"])


if __name__ == "__main__":
    parts = {n: triangles(n + ".stl") for n in ("Front", "Turnaround")}
    here = Path.cwd()
    snapshot = here.parent / "sim" / (here.name.replace("revision", "ribbon") + ".json")
    p = json.loads(snapshot.read_text())["params"]
    lip({n: triangles(n + ".stl") for n in ("StopLeft", "StopRight")}, p["HalfLane"])
    guide(parts["Front"], p)
    if p.get("FlushSill"):
        flush_sill(parts, p)
    # Shift the two gauges with their respective side walls.
    base = Path(__file__).resolve().parents[1]
    old = json.loads((base / "sim/ribbon15.json").read_text())["params"]
    assert all(p[k] == old[k] for k in ("SeatX", "BoltZ"))
    print("M4 seats", check(parts, offset=p["HalfLane"] - old["HalfLane"]))
