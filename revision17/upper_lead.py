"""Optional upper receiving rail bevel and assembled STL acceptance check.

Depth is measured vertically at the *nominal* rail/seam crossing. The
inclined joint meets the bevel slightly farther down the receiving rail.
Run this script with the requested depth in mm, from the assembled export
folder, setting RIBBON_SNAPSHOT to the evaluated parameter snapshot.
"""

import json
import math
import os
import sys
from pathlib import Path

RUN = 16.0


def add_upper_lead(commands, depth):
    """Append a turnaround-only cutter. Zero depth leaves the CAD unmodified."""
    if not math.isfinite(depth) or depth < 0:
        raise ValueError("UpperLead must be finite and nonnegative")
    if depth == 0:
        return

    def add(command, **params):
        commands.append({"command": command, "params": params})

    for name, expression in [
        ("UpperLead", f"{depth:g} mm"),
        ("UpperLeadRun", f"{RUN:g} mm"),
        (
            "UpperSeamX",
            "(JointBase-(FeedLipZ+FeedCutoff*tan(UpperSlope))*tan(SeamAngle))/(1-tan(SeamAngle)*tan(UpperSlope))",
        ),
        ("UpperSeamZ", "FeedLipZ+(FeedCutoff-UpperSeamX)*tan(UpperSlope)"),
    ]:
        add("parameters.add", name=name, expression=expression)
    # Cross both rails with one cutter to keep the web blends continuous.
    # The recessed center of the web lies below the entire cut.
    add("sketch.create", name="Upper lead-in profile", plane="XZ", offset="-HalfLane")
    add(
        "sketch.line",
        points=[
            [
                "UpperSeamX-1 mm",
                "-(UpperSeamZ-UpperLead+1 mm*(tan(UpperSlope)-UpperLead/UpperLeadRun))",
            ],
            ["UpperSeamX+UpperLeadRun", "-(UpperSeamZ-UpperLeadRun*tan(UpperSlope))"],
            ["UpperSeamX+UpperLeadRun", "-(UpperSeamZ+1 mm)"],
            ["UpperSeamX-1 mm", "-(UpperSeamZ+1 mm)"],
        ],
        closed=True,
        infer=False,
    )
    add("sketch.solve")
    add("sketch.finish")
    add(
        "solid.extrude",
        name="Upper receiving lead-in",
        distance="2*HalfLane",
        operation="cut",
        targets=["Turnaround"],
    )


def check(depth):
    import numpy as np

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from revision15.check_cleanup import Rays, triangles

    p = json.loads(Path(os.environ["RIBBON_SNAPSHOT"]).read_text())["params"]
    if not math.isclose(p.get("UpperLead", 0), depth, abs_tol=1e-6):
        raise ValueError("CAD lead depth differs from request")
    m = math.tan(p["UpperSlope"])
    if not 0 <= depth < RUN * m:
        raise ValueError("Upper lead must still descend toward the turnaround")
    # Independent construction from socket axis and divider thickness.
    c = math.cos(p["UpperSlope"])
    tilt = math.tan(p["SeamAngle"])
    seam = p["PinX"] - tilt * p["Divider"] / (2 * c * (1 - tilt * m))
    edge = seam + tilt * depth / (1 - tilt * (m - depth / RUN))

    def top(x):
        return p["PinZ"] + p["Divider"] / (2 * c) - (x - p["PinX"]) * m

    def receiving(x):
        return top(x) - depth * max(0, 1 - (x - seam) / RUN)

    def close(actual, expected):
        np.testing.assert_allclose(actual, expected, atol=0.003, rtol=0)

    front = Rays(triangles("Front.stl"), 2)
    back = Rays(triangles("Turnaround.stl"), 2)
    roofs = []
    for side in (-1, 1):
        for y in (p["HalfLane"] - 11.9, p["PinY"], p["HalfLane"] - 0.1):
            close(front(seam - 0.05, side * y)[-1], top(seam - 0.05))
            # Probe either side of the true inclined-plane intersection.
            assert not np.any(back(edge - 0.02, side * y) > p["PinZ"] - 3)
            for x in [
                edge + 0.02,
                *(seam + t for t in (0.5, 1, 2, 4, 8, 12, 15.9, 16, 16.1, 18)),
            ]:
                close(back(x, side * y)[-1], receiving(x))
        y = side * p["PinY"]
        for x in np.linspace(p["PinX"], p["PinX"] + p["PinDepth"] - 0.005, 33):
            hits = back(x, y)
            close(hits[-1], receiving(x))
            # The tessellated hole is a few microns inside the true cylinder.
            np.testing.assert_allclose(
                hits[-2], p["PinZ"] + p["PinBore"] / 2, atol=0.01, rtol=0
            )
            roofs.append(hits[-1] - hits[-2])
        assert back(p["PinX"] + p["PinDepth"] + 0.05, y)[-2] < p["PinZ"]
    for x in (seam + 3, seam + 10, seam + 16):
        close(back(x, 0)[-1], top(x) - p["WebDrop"] / c)
    # Since the rail descends and the socket is horizontal, its thinnest
    # vertical roof is at the far end, above the cylindrical crown.
    roof = receiving(p["PinX"] + p["PinDepth"]) - p["PinZ"] - p["PinBore"] / 2
    if roof <= 0 or abs(min(roofs) - roof) > 0.011:
        raise ValueError("Dowel socket roof broken or inconsistent with design")
    print(
        f"Upper lead {depth:g} mm, nominal X {seam:.3f}, cut edge X {edge:.3f}, "
        f"minimum vertical socket roof {roof:.3f} mm (sampled mesh {min(roofs):.3f} mm)"
    )


if __name__ == "__main__":
    check(float(sys.argv[1]))
