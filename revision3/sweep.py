"""Sample the design path against assembled STL edges clipped to the maximum axial envelope."""

import itertools
import json
import os
import sys
from math import cos, pi, radians, tan
from pathlib import Path

import numpy as np

params = (
    json.loads(Path(os.environ["RIBBON_SNAPSHOT"]).read_text())["params"]
    if "RIBBON_SNAPSHOT" in os.environ
    else {}
)


# The longest centered gauge contains the shorter envelopes at every pose.
half = (params.get("CanLength", 140) + params.get("LengthTolerance", 0)) / 2
print("Axial gauge", 2 * half, "mm")


def edges(path):
    t = np.fromfile(path, dtype="3f4,(3,3)f4,u2", offset=84)["f1"].astype(float)
    segments = []
    for side in [-1, 1]:
        points = []
        for a, b in zip(t.transpose(1, 0, 2), np.roll(t, 1, axis=1).transpose(1, 0, 2)):
            cross = (a[:, 1] * side > half) != (b[:, 1] * side > half)
            p, q = a[cross], b[cross]
            points.append(
                (
                    np.where(cross)[0],
                    p + (q - p) * ((side * half - p[:, 1:2]) / (q[:, 1:2] - p[:, 1:2])),
                )
            )
            if side == 1:
                d = b - a
                u = np.divide(
                    [-half, half] - a[:, 1:2],
                    d[:, 1:2],
                    out=np.tile([0.0, 1.0], (len(a), 1)),
                    where=d[:, 1:2] != 0,
                )
                keep = (np.minimum(a[:, 1], b[:, 1]) <= half) & (
                    np.maximum(a[:, 1], b[:, 1]) >= -half
                )
                segments.append(
                    (a[:, None, :] + np.clip(u, 0, 1)[:, :, None] * d[:, None, :])[keep]
                )
        ids = np.concatenate([p[0] for p in points])
        segments.append(
            np.concatenate([p[1] for p in points])[ids.argsort()].reshape(-1, 2, 3)
        )
    return np.concatenate(segments)[:, :, [0, 2]]


def line(p, q):
    return np.linspace(p, q, 501)


def arc(x, y, r, a, b):
    t = line(a, b)
    return np.stack([x + r * np.cos(t), y + r * np.sin(t)], axis=1)


base = Path(sys.argv[1])
s = np.unique(
    np.concatenate(
        [
            edges(base / (name + ".stl"))
            for name in (sys.argv[2:] or ["Front", "Turnaround"])
        ]
    ).round(5),
    axis=0,
)
a = s[:, 0]
d = s[:, 1] - a
dd = np.maximum((d * d).sum(1), 1e-15)
A = params.get("LowerSlope", radians(3))
U = params.get("UpperSlope", radians(3))
N = params.get("NoseX", 350)
Z = params.get("TopStart", 114.259572536)
R = 31.2
X = N - 2.2
Y = Z + (N - X) * tan(U) - R / cos(U)
P = 381.5
Q = 33 + (P - 33) * tan(A) + 3.5 / cos(A)
H = params.get("HeelSlope", A)
knee = None
if H != A:
    Q = params["RampZ"] + (P - params["RampStart"]) * tan(H) + 32.5 / cos(H)
    k = params["RampStart"] - 29 * (1 / cos(H) - 1 / cos(A)) / (tan(H) - tan(A))
    knee = (k, 33 + (k - 33) * tan(A))
top = arc(X, Y, R, pi / 2 - U, 0)
heel = arc(P, Q, 3.5, 0, H - pi / 2)
entry = (64, Z + (N - 64) * tan(U))
sections = list(
    zip(
        ["feed", "turn", "drop", "heel", "return", "lift", "exit"],
        [
            line(entry, top[0]),
            top,
            line(top[-1], heel[0]),
            heel,
            line(heel[-1], (33, 33))
            if knee is None
            else np.vstack([line(heel[-1], knee), line(knee, (33, 33))]),
            line((33, 33), (33, 55.5)),
            line((33, 55.5), (-30, 55.5)),
        ],
    )
)
if "ReturnRelief" in params:
    # Bring a horizontal 58 mm diameter gauge through the front, under the shelf.
    ceiling = params["HeightLimit"] - 29
    sections[:0] = [
        ("insert", line((-30, ceiling), (64, ceiling))),
        ("lower", line((64, ceiling), entry)),
    ]
    assert sum(len(points) for _, points in sections) == 5010
    for (_, points), (_, following) in itertools.pairwise(sections):
        np.testing.assert_allclose(points[-1], following[0], atol=1e-7)
    assert max(points[:, 1].max() for _, points in sections) + 29 <= 165
for name, section in sections:
    worst = 100
    for p in section:
        delta = p - a
        u = np.clip((delta * d).sum(1) / dd, 0, 1)
        residual = delta - u[:, None] * d
        dist = np.linalg.norm(residual, axis=1)
        if dist.min() < worst:
            i = dist.argmin()
            worst = dist[i]
            loc = p
            hit = p - residual[i]
    print(name, round(worst - 29, 4), loc, hit)
    assert worst >= 28.95, (name, loc, hit, worst - 29)
