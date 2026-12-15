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
    if i == 8:
        parameter("WebMin", "3 mm")
        parameter("WebDrop", "2 mm")
        parameter("WebBlend", "10 mm")
        # The divider is the thinnest full-height lip supporting a web.
        p["expression"] = "WebMin+WebDrop"
    if p.get("name") in (
        "FrontTie",
        "ClearDia",
        "KeyLength",
        "KeyGap",
        "RearTie",
        "PilotDia",
        "HeadDia",
    ):
        continue
    if i == 64:
        for k, v in [
            ("SeamAngle", f"{angle:g} deg"),
            ("SeamMargin", f"{edge:g} mm"),
            ("SeamReach", "(BraceRadius+SeamMargin)/cos(SeamAngle)"),
            ("SeamWaist", "2*(SeamReach-BraceRadius)"),
            ("JointBase", "SplitAt+BraceZ*tan(SeamAngle)"),
            (
                "FloorCutoff",
                "FrontCentre+((WebMin+WebDrop+CanDia/2)/cos(LowerSlope)-BaseRise-CanDia/2)/tan(LowerSlope)",
            ),
            ("HeelCutoff", "RackDepth-EndWall-ReturnRadius-2 mm"),
            ("FeedCutoff", "FeedInset+4 mm"),
            ("TipCutoff", "NoseX-6 mm"),
            (
                "FeedLipZ",
                "TopStart+(NoseX-FeedCutoff)*tan(UpperSlope)-CanDia/2/cos(UpperSlope)",
            ),
            ("PinBore", "2.1 mm"),
            ("PinDepth", "6.5 mm"),
            ("PinY", "HalfLane-RailReach/2"),
            (
                "PinZ",
                "(TopStart+(NoseX-JointBase)*tan(UpperSlope)-(CanDia+Divider)/2/cos(UpperSlope))/(1-tan(SeamAngle)*tan(UpperSlope))",
            ),
            ("PinX", "JointBase-PinZ*tan(SeamAngle)"),
            ("BoltY", "HalfLane-32 mm"),
            ("BoltZ", "8 mm"),
            ("BoltX", "JointBase-BoltZ*tan(SeamAngle)"),
            ("Grip", "14 mm"),
            ("HeadDepth", "3.2 mm"),
            ("HeadBore", "9 mm"),
            ("BoltBore", "4.5 mm"),
            ("ThreadBore", "3.4 mm"),
            ("BoltLength", "30 mm"),
            ("SeatX", "BoltX+Grip"),
            ("BlockStart", "SeatX-BoltLength-5 mm"),
            ("BlockEnd", "SeatX+HeadDepth"),
            ("Bevel", "10 mm"),
            ("BevelStart", "FeedInset+6 mm"),
            ("BevelRun", "175 mm"),
            (
                "BevelHeight",
                "(TopStart+(NoseX-BevelStart)*tan(UpperSlope))*cos(UpperSlope)-CanDia/2-Divider",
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
# Reuse the side openings as exact trimming tools for the underside bevel.
for i in (66, 67, 68, 69):
    tool = local(i)
    t = tool["params"]
    t["name"] = "Bevel trim " + t["name"]
    t["width" if i % 2 == 0 else "height"] = "SideWall+RailReach+2 mm"
    b.append(tool)


# One continuous section per race, split with the cheeks at the inclined seam.
# Local sketch axes are transverse and normal to the rolling surface.
def web(name, x, end, angle, lip, pivot=0):
    plane(name + " station", x, pivot, angle)
    y = "-HalfLane+RailReach"
    flat = lip + "-WebDrop"
    bottom = flat + "-WebMin"
    shape(
        name,
        name + " station",
        [[y, bottom], [0, bottom], [0, flat], [y + "+WebBlend", flat], [y, lip]],
        f"({end}-{x})/cos({angle})",
    )


web("Feed web", "FeedCutoff", "TipCutoff", "UpperSlope", "FeedLipZ", "FeedLipZ")
web("Return web", "FloorCutoff", "HeelCutoff", "-LowerSlope", "WebMin+WebDrop")


# Fill the space under the recessed web up to the joint, preserving its top.
def block_height(x):
    return f"BaseRise+CanDia/2-(CanDia/2+WebDrop+WebMin/2)/cos(LowerSlope)+({x}-FrontCentre)*tan(LowerSlope)"


shape(
    "Full height base joint",
    "XZ",
    [
        ["BlockStart", 0],
        ["BlockEnd", 0],
        ["BlockEnd", "-(" + block_height("BlockEnd") + ")"],
        ["BlockStart", "-(" + block_height("BlockStart") + ")"],
    ],
    "HalfLane-RailReach+1 mm",
    "-HalfLane+RailReach-1 mm",
)


def bore(name, x, y, z, dia, length, body=L):
    add(
        "solid.cylinder",
        name=name,
        base=[x, y, z],
        axis=[1, 0, 0],
        diameter=dia,
        height=length,
        operation="cut",
        targets=[body],
    )


bore("Recessed button head", "SeatX", "-BoltY", "BoltZ", "HeadBore", "HeadDepth+1 mm")
add("solid.mirror", name="Symmetric half", bodies=[L], plane="XZ", combine=True)
add("solid.split_body", body=L, plane="Inclined seam", name="Seam cut")
b.append(a[139])
add("body.rename", body="Ribbon", name="Turnaround")
add("body.rename", body="Ribbon (1)", name="Front")
# Finish clearance to the angled joint on the rear part only.
for side, y in [("left", "-BoltY"), ("right", "BoltY")]:
    for body in ("Front", "Turnaround"):
        bore(
            body + " locating socket " + side,
            "PinX-PinDepth",
            y.replace("Bolt", "Pin"),
            "PinZ",
            "PinBore",
            "2*PinDepth",
            body,
        )
    bore(
        "M4 pilot " + side,
        "SeatX-BoltLength-2 mm",
        y,
        "BoltZ",
        "ThreadBore",
        "BoltLength+3 mm",
        "Front",
    )
    bore(
        "M4 clearance " + side,
        "BlockStart",
        y,
        "BoltZ",
        "BoltBore",
        "BlockEnd-BlockStart+1 mm",
        "Turnaround",
    )
for body, color in [("Turnaround", "#D5BA94"), ("Front", "#EFE5D7")]:
    add("body.print_face", body=body, point=[312, -74.5, 53])
    add("appearance.assign", bodies=[body], color=color)
b.extend(a[150:152])
out.write_text(json.dumps(b, indent=2))
