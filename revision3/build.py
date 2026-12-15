"""Two single-piece frames, cut together after completing the race geometry."""

import json, sys
from pathlib import Path

root = Path(__file__).resolve().parent
a = json.loads((root.parent / "revision2/Dispenser.json").read_text())
angle = float(sys.argv[1]) if len(sys.argv) > 1 else 30
edge = float(sys.argv[2]) if len(sys.argv) > 2 else 8
out = Path(sys.argv[3]) if len(sys.argv) > 3 else root / "Dispenser.json"
b = []
L = "Ribbon"


def add(cmd, **p):
    b.append(dict(command=cmd, params=p))


def parameter(k, val):
    add("parameters.add", name=k, expression=val)


def plane(name, x, z, angle):
    add("construct.plane.offset", base="YZ", offset=x, name=name + " datum")
    add(
        "construct.plane.at_angle",
        base=name + " datum",
        axis=dict(origin=[x, 0, z], dir=[0, 1, 0]),
        angle=angle,
        name=name,
    )


def extrude(name, depth, op="join", symmetric=False):
    add("sketch.solve")
    add("sketch.finish")
    add(
        "solid.extrude",
        name=name,
        distance=depth,
        direction="symmetric" if symmetric else "positive",
        operation=op,
        targets=[L],
    )


def shape(name, pl, pts, depth, offset=0, symmetric=False):
    add("sketch.create", name=name + " outline", plane=pl, offset=offset)
    add("sketch.line", points=pts, closed=True, infer=False)
    extrude(name, depth, symmetric=symmetric)


def local(i):
    return json.loads(
        json.dumps(a[i]).replace("Front frame L", L).replace("Return frame L", L)
    )


for i, c in enumerate(a[:65]):
    p = c["params"]
    if p.get("name") in ("KeyLength", "KeyGap", "RearTie", "PilotDia", "HeadDia"):
        continue
    if i == 64:
        for k, v in [
            ("SeamAngle", f"{angle:g} deg"),
            ("SeamMargin", f"{edge:g} mm"),
            ("SeamReach", "(BraceRadius+SeamMargin)/cos(SeamAngle)"),
            ("SeamWaist", "2*(SeamReach-BraceRadius)"),
            ("JointBase", "SplitAt+BraceZ*tan(SeamAngle)"),
            ("BaseTieH", "12 mm"),
            ("TieRun", "10 mm"),
            ("TabDepth", "10 mm"),
            ("TabWidth", "11 mm"),
            ("TabHalf", "6 mm"),
            ("LugY", "HalfLane+SideWall+TabWidth/2"),
            ("SeatDia", "4.2 mm"),
            ("SeatDepth", "3.2 mm"),
            ("Bevel", "10 mm"),
            ("BevelStart", "FeedInset+6 mm"),
            ("BevelRun", "175 mm"),
            (
                "BevelHeight",
                "(TopStart+(NoseX-BevelStart)*tan(UpperSlope))*cos(UpperSlope)-CanDia/2-Divider",
            ),
            (
                "UpperJoint",
                "(JointBase-(TopStart-CanDia/2/cos(UpperSlope)+NoseX*tan(UpperSlope))*tan(SeamAngle))/(1-tan(UpperSlope)*tan(SeamAngle))",
            ),
        ]:
            parameter(k, v)
    b.append(c)
# full cheek and the two window radii
for i in [65, 66, 67, 68, 69, 70, 86, 87, 88, 71, 72, 73]:
    c = local(i)
    if i == 65:
        c["params"].update(length="RackDepth", name="Continuous side web")
    if i in [68, 70, 86, 87]:
        c = json.loads(
            json.dumps(c)
            .replace("SplitAt-BraceWaist/2-BraceRadius", "SplitAt-SeamReach")
            .replace("SplitAt+BraceWaist/2+BraceRadius", "SplitAt+SeamReach")
        )
    b.append(c)
# entire lower rail, stop and feed in one continuous section each
for i in range(74, 85):
    c = local(i)
    if i == 75:
        c["params"]["points"] = (
            [a[75]["params"]["points"][0]]
            + a[90]["params"]["points"][1:-1]
            + a[75]["params"]["points"][3:]
        )
    if i == 80:
        c = json.loads(json.dumps(c).replace("SplitAt", "NoseX"))
    b.append(c)
for i in range(99, 105):
    b.append(local(i))
cut = local(132)
cut["params"].update(
    name="Rear brace relief",
    corner=["SplitAt-SeamReach-2 mm", "-HalfLane-BraceRelief", "BraceZ-BraceRadius"],
    length="2*SeamReach+4 mm",
)
b.append(cut)
# Add stock to the concave corner, producing a 45 degree underside on the feed rail.
plane("Feed section", "BevelStart", 0, "UpperSlope")
shape(
    "Feed underside bevel",
    "Feed section",
    [
        ["-HalfLane", "BevelHeight-Bevel"],
        ["-HalfLane+Bevel", "BevelHeight"],
        ["-HalfLane+Bevel", "BevelHeight+1 mm"],
        ["-HalfLane", "BevelHeight+1 mm"],
    ],
    "BevelRun",
)
plane("Inclined seam", "SplitAt", "BraceZ", "-SeamAngle")
for station, t in [("Lower", "12 mm"), ("Upper", "100 mm")]:
    lo, hi = t + "-TabHalf", t + "+TabHalf"
    outer = "-LugY-TabWidth/2"
    inner = "-HalfLane-SideWall"
    shape(
        station + " clamp tab",
        "Inclined seam",
        [[outer, lo], [inner, lo], [inner, hi], [outer, hi]],
        "2*TabDepth",
        symmetric=True,
    )
    for label, dia, depth in [
        (" clearance", "ClearDia", "2*TabDepth+2 mm"),
        (" locating seat", "SeatDia", "2*SeatDepth"),
    ]:
        add("sketch.create", name=station + label + " circle", plane="Inclined seam")
        add("sketch.circle.center", center=["-LugY", t], diameter=dia)
        extrude(station + label, depth, "cut", True)


# Build half of each integral stretcher, then mirror and fuse at y=0.
def span(name, xz):
    shape(
        name,
        "XZ",
        [[x, f"-({z})"] for x, z in xz],
        "HalfLane-RailReach+1 mm",
        "-HalfLane+RailReach-1 mm",
    )


span(
    "Lower joint bridge",
    [
        ("JointBase-TieRun", "0 mm"),
        ("JointBase+TieRun", "0 mm"),
        ("JointBase+TieRun-BaseTieH*tan(SeamAngle)", "BaseTieH"),
        ("JointBase-TieRun-BaseTieH*tan(SeamAngle)", "BaseTieH"),
    ],
)


def surface(x):
    return f"TopStart-CanDia/2/cos(UpperSlope)+(NoseX-({x}))*tan(UpperSlope)"


left = "UpperJoint-14 mm"
right = "NoseX-6 mm"
span(
    "Upper return bridge",
    [
        (left, surface(left) + "-Divider/cos(UpperSlope)"),
        (right, surface(right) + "-Divider/cos(UpperSlope)"),
        (right, surface(right)),
        (left, surface(left)),
    ],
)
# Swept bridge arms build inward from the sides as the front is printed.
for name, x, z, h, w in [
    ("Front foot", "FrontTie-55 mm", 0, 6, 16),
    ("Front spreader", "FeedInset+10 mm", 89, 6, 11),
]:
    y = "-HalfLane+RailReach-4 mm"
    shape(
        name,
        "XY",
        [[x, 0], [x + "+90 mm", y], [x + f"+{90 + w} mm", y], [x + f"+{w} mm", 0]],
        h,
        z,
    )
add("solid.mirror", name="Symmetric half", bodies=[L], plane="XZ", combine=True)
add("solid.split_body", body=L, plane="Inclined seam", name="Seam cut")
b.append(a[139])
add("body.rename", body="Ribbon", name="Turnaround")
add("body.rename", body="Ribbon (1)", name="Front")
for body, color in [("Turnaround", "#D5BA94"), ("Front", "#EFE5D7")]:
    add("body.print_face", body=body, point=[312, -74.5, 53])
    add("appearance.assign", bodies=[body], color=color)
b.extend(a[150:152])
out.write_text(json.dumps(b, indent=2))
