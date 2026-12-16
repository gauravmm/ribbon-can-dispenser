"""Compare the exported lip and guide surfaces to their collision coordinates."""

import json
import math
from pathlib import Path

import numpy as np

here = Path.cwd()
p = json.loads(
    (
        here.parent / "sim" / ("ribbon" + here.name.removeprefix("revision") + ".json")
    ).read_text()
)["params"]


def triangles(name):
    return np.fromfile(name + ".stl", dtype="3f4,(3,3)f4,u2", offset=84)["f1"].astype(
        float
    )


def top(t, x, y):
    # Intersect an upward vertical ray with each projected triangle.
    a, b, c = t.transpose(1, 0, 2)
    u = b - a
    v = c - a
    det = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]
    det[abs(det) < 1e-10] = np.nan
    dx = x - a[:, 0]
    dy = y - a[:, 1]
    r = (dx * v[:, 1] - dy * v[:, 0]) / det
    s = (dy * u[:, 0] - dx * u[:, 1]) / det
    valid = (r >= -1e-7) & (s >= -1e-7) & (r + s <= 1 + 1e-7)
    return max((a[:, 2] + r * u[:, 2] + s * v[:, 2])[valid])


half = p["HalfLane"]
front = triangles("Front")
turn = triangles("Turnaround")
a = p.get("EntryStart", 64)
b = p.get("EntryCrest", 89)
c = p.get("EntryEnd", 111)
errors = []
for side in (-1, 1):
    assert top(turn, 365, side * (half + 2)) > 129.9
    # A horizontal ray in the side-to-side direction measures the end guide
    # projection, independently of the chamfered rail top.
    cheek = front[:, :, [0, 2, 1]].copy()
    cheek[:, :, 2] *= -side
    cheek = cheek[cheek[:, :, 2].max(axis=1) < -half + p["RailReach"]]
    for x, z, inner in [
        (p["BraceAt"], 31, half + p.get("PickupRelief", 0)),
        (p["BraceAt"], 52, half + p.get("PickupRelief", 0)),
        (65, 115, half - p["MouthInset"]),
        (150, 115, half + p["FeedRelief"]),
    ]:
        errors.append(abs(-top(cheek, x, z) - inner))
    if "ReturnRelief" in p:
        back = turn[:, :, [0, 2, 1]].copy()
        back[:, :, 2] *= -side
        back = back[back[:, :, 2].max(axis=1) < -half + p["RailReach"]]
        for x, z, depth in [
            (360, 57, p["ReturnRelief"]),
            (400, 59, p["ReturnRelief"]),
            (
                350,
                100,
                p["FeedRelief"] if p.get("FlushSill") or p["SillTop"] < 100 else 0,
            ),
        ]:
            errors.append(abs(-top(back, x, z) - (half + depth)))
        if p["LeadDepth"]:
            low = front[front[:, :, 2].max(axis=1) < 42]
            for dx in (1, 6, 11):
                height = (
                    p["SeamRailZ"]
                    - dx * math.tan(p["LowerSlope"])
                    - p["LeadDepth"] * (1 - dx / p["LeadRun"])
                )
                errors.append(
                    abs(top(low, p["SeamRailX"] - dx, side * (half - 7)) - height)
                )
    for x in ((a + b) / 2, b, (b + c) / 2):
        base = (
            p["TopStart"]
            - 29 / math.cos(p["UpperSlope"])
            + (p["NoseX"] - x) * math.tan(p["UpperSlope"])
        )
        for f in (0.2, 0.35, 0.7, 1.15):
            depth = p["EntryInset"] * f
            height = p["EntryRise"] * max(
                0, min((x - a) / (b - a), (c - x) / (c - b)) - f
            )
            # Where the mouth cheek covers the bevel its 122 mm top is exposed.
            inset = p["MouthInset"] * max(0, min(1, (x - 41) / 16, (80 - x) / 7))
            expected = 122 if depth < inset else base + height
            errors.append(abs(top(front, x, side * (half - depth)) - expected))
print(f"{len(errors)} inlet checks, maximum error {max(errors):.5f} mm")
assert max(errors) < 0.025
