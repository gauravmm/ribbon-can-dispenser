"""Generate standalone SolidCraft history for the flat or radiused pickup."""

import json
from pathlib import Path
import argparse

cli = argparse.ArgumentParser()
cli.add_argument("--round", action="store_true")
cli.add_argument("--angle", type=float, default=30)
cli.add_argument("--margin", type=float, default=8)
cli.add_argument("--version", type=int, choices=(8, 9, 10), default=8)
args = cli.parse_args()
ramp = args.version >= 9
keeper = args.version == 10
from math import radians, cos, tan, sin

lower_deg, upper_deg = 4.45, 2.25
guide, brace, nose = 130, 61 if ramp else 59, 353 if keeper else 350
a, u = radians(lower_deg), radians(upper_deg)
feed = 62 + 348 * sin(a) + 34 / cos(u) - 29 / cos(u)
commands = []


def add(command, **params):
    commands.append(dict(command=command, params=params))


def param(name, expression, **kw):
    add("parameters.add", name=name, expression=expression, **kw)


def profile(name, plane, points, distance, offset=0):
    add("sketch.create", plane=plane, name=name + " profile", offset=offset)
    add("sketch.line", points=points, closed=True, infer=False)
    add("sketch.solve")
    add("sketch.finish")
    add(
        "solid.extrude",
        name=name,
        distance=distance,
        operation="join",
        targets=["Ribbon"],
    )


# Envelope and reference queues
param("CanDia", "58 mm")
param("CanLength", "140 mm")
param("DepthLimit", "420 mm")
param("InstallGap", "2 mm")
param("RackDepth", "DepthLimit-InstallGap")
param("HeightLimit", "165 mm")
param("EndWall", "4 mm")
param("BaseRise", "4 mm")
param("WebMin", "3 mm")
param("WebDrop", "2 mm")
param("WebBlend", "10 mm")
param("Divider", "WebMin+WebDrop")
param("TurnExtra", f"{356 - nose} mm")
param("LowerSlope", f"{lower_deg} deg")
param("UpperSlope", f"{upper_deg} deg")
param("LowerCount", "7", unit="")
param("UpperCount", "6", unit="")
if ramp:
    ramp_start, heel_deg = 356, 11.5
    h = radians(heel_deg)
    param("RampStart", f"{ramp_start} mm")
    param("HeelSlope", f"{heel_deg} deg")
    param("FrontCentre", "EndWall+CanDia/2")
    param(
        "RampZ",
        "BaseRise+CanDia/2-CanDia/2/cos(LowerSlope)+(RampStart-FrontCentre)*tan(LowerSlope)",
    )
    param("LastX", "(LowerCount-1)*CanDia*cos(LowerSlope)")
    param(
        "LastRise",
        "RampZ+(LastX+FrontCentre-RampStart)*tan(HeelSlope)+CanDia/2/cos(HeelSlope)-BaseRise-CanDia/2",
    )
param("NoseX", "RackDepth-EndWall-CanDia-TurnExtra")
param(
    "TopStart",
    "BaseRise+CanDia+6*CanDia*sin(LowerSlope)+(Divider+CanDia/2)/cos(UpperSlope)",
)
add("component.create", name="100PLUS - reference cans")
add("component.create", name="Lower row", grounded=False)
add(
    "solid.cylinder",
    name="Lower can",
    axis=[0, 1, 0],
    base=[0, "-CanLength/2", 0],
    height="CanLength",
    diameter="CanDia",
    body_name="Lower can",
)
add("sketch.create", plane="XZ", name="Lower path")
add(
    "sketch.line",
    points=[[0, 0], ["RackDepth*cos(LowerSlope)", "-RackDepth*sin(LowerSlope)"]],
    infer=False,
)
add(
    "sketch.solve",
)
add(
    "sketch.finish",
)
add(
    "solid.pattern.path",
    path_sketch="Lower path",
    path=["l1"],
    count="LowerCount-1" if ramp else "LowerCount",
    spacing="CanDia",
    bodies=["Lower can"],
    orientation="identical",
    name="Lower queue",
)
if ramp:
    add(
        "solid.cylinder",
        name="Lower can (7)",
        body_name="Lower can (7)",
        axis=[0, 1, 0],
        base=["LastX", "-CanLength/2", "LastRise"],
        height="CanLength",
        diameter="CanDia",
    )
add("component.activate", component="100PLUS - reference cans")
add(
    "occurrence.move",
    occurrence="Lower row",
    translate=["EndWall+CanDia/2", 0, "BaseRise+CanDia/2"],
    capture=True,
)
add("component.create", name="Upper row", grounded=False)
add(
    "solid.cylinder",
    name="Upper can",
    axis=[0, 1, 0],
    base=[0, "-CanLength/2", 0],
    height="CanLength",
    diameter="CanDia",
    body_name="Upper can",
)
add("sketch.create", plane="XZ", name="Upper path")
add(
    "sketch.line",
    points=[[0, 0], ["-RackDepth*cos(UpperSlope)", "-RackDepth*sin(UpperSlope)"]],
    infer=False,
)
add(
    "sketch.solve",
)
add(
    "sketch.finish",
)
add(
    "solid.pattern.path",
    path_sketch="Upper path",
    path=["l1"],
    count="UpperCount",
    spacing="CanDia",
    bodies=["Upper can"],
    orientation="identical",
    name="Upper queue",
)
add("component.activate", component="100PLUS - reference cans")
add(
    "occurrence.move",
    occurrence="Upper row",
    translate=["NoseX", 0, "TopStart"],
    capture=True,
)
add("component.activate", component="root")

# Frame and joint dimensions
param("SplitAt", "312 mm")
param("SideGap", "2 mm")
param("SideWall", "4 mm")
param("HalfLane", "CanLength/2+SideGap")
param("RailReach", "12 mm")
param("LipRise", "21.5 mm")

if not ramp:
    param("FrontCentre", "EndWall+CanDia/2")
param("ReturnRadius", "CanDia/2+3.5 mm")
param("GuideTop", f"{guide} mm")
param("BraceAt", "92 mm")
param("BraceWaist", "16 mm")
param("BraceRadius", "26.5 mm")
param("BraceZ", f"{brace} mm")
param("RibbonBend", "50 mm")
param("CrownRadius", "2 mm")
param("StopTop", "GuideTop")
param("JawInset", "20 mm")
param("FeedInset", "JawInset+14 mm")
param("GuideRound", "1.6 mm")
param("BraceRelief", "0.9 mm")
param("SeamAngle", f"{args.angle:g} deg")
param("SeamMargin", f"{args.margin:g} mm")
param("SeamReach", "(BraceRadius+SeamMargin)/cos(SeamAngle)")
param("SeamWaist", "2*(SeamReach-BraceRadius)")
param("JointBase", "SplitAt+BraceZ*tan(SeamAngle)")
param(
    "FloorCutoff",
    "FrontCentre+((WebMin+WebDrop+CanDia/2)/cos(LowerSlope)-BaseRise-CanDia/2)/tan(LowerSlope)",
)
param("HeelCutoff", "RackDepth-EndWall-ReturnRadius-2 mm")
param("FeedCutoff", "FeedInset+4 mm")
param("TipCutoff", "NoseX-6 mm")
param(
    "FeedLipZ", "TopStart+(NoseX-FeedCutoff)*tan(UpperSlope)-CanDia/2/cos(UpperSlope)"
)
param("PinBore", "2.1 mm")
param("PinDepth", "6.5 mm")
param("PinY", "HalfLane-RailReach/2")
param(
    "PinZ",
    "(TopStart+(NoseX-JointBase)*tan(UpperSlope)-(CanDia+Divider)/2/cos(UpperSlope))/(1-tan(SeamAngle)*tan(UpperSlope))",
)
param("PinX", "JointBase-PinZ*tan(SeamAngle)")
param("BoltY", "HalfLane-32 mm")
param("BoltZ", "8 mm")
param("BoltX", "JointBase-BoltZ*tan(SeamAngle)")
param("Grip", "14 mm")
param("HeadDepth", "3.2 mm")
param("HeadBore", "9 mm")
param("BoltBore", "4.5 mm")
param("ThreadBore", "3.4 mm")
param("BoltLength", "30 mm")
param("SeatX", "BoltX+Grip")
param("BlockStart", "SeatX-BoltLength-5 mm")
param("BlockEnd", "SeatX+HeadDepth")
param("Bevel", "10 mm")
param("BevelStart", "FeedInset+6 mm")
param("BevelRun", "175 mm")
param(
    "BevelHeight",
    "(TopStart+(NoseX-BevelStart)*tan(UpperSlope))*cos(UpperSlope)-CanDia/2-Divider",
)

# Continuous cheek and running lips
add("component.create", name="Gravity dispenser - PLA")
add(
    "solid.box",
    name="Continuous side web",
    corner=[0, "-HalfLane-SideWall", 0],
    length="RackDepth",
    width="SideWall",
    height="GuideTop",
    operation="new",
    body_name="Ribbon",
)
add(
    "solid.box",
    name="Pickup opening",
    corner=["-2 mm", "-HalfLane-SideWall-1 mm", "BraceZ-BraceRadius"],
    length="(BraceAt-BraceWaist/2-BraceRadius)-(-2 mm)",
    width="SideWall+RailReach+2 mm",
    height="2*BraceRadius",
    operation="cut",
    targets=["Ribbon"],
)
add(
    "solid.cylinder",
    name="Pickup opening right arc",
    base=["BraceAt-BraceWaist/2-BraceRadius", "-HalfLane-SideWall-1 mm", "BraceZ"],
    axis=[0, 1, 0],
    diameter="2*BraceRadius",
    height="SideWall+RailReach+2 mm",
    operation="cut",
    targets=["Ribbon"],
)
add(
    "solid.fillet",
    name="Lower jaw rounding",
    radius=5,
    edges=[[0, -74, brace - 26.5]],
    body="Ribbon",
)
if args.round:
    param("PickupRadius", "CanDia/2")
    param(
        "RimCenter",
        "FrontCentre-sqrt((PickupRadius+EndWall*0.42)^2-(PickupRadius-LipRise+EndWall*0.42)^2)",
    )
    lip_wall = "FrontCentre"
else:
    lip_wall = "EndWall"
profile(
    "Pickup and lower track",
    "XZ",
    [
        [0, 0],
        ["RackDepth", 0],
        ["RackDepth", "-StopTop"],
        ["RackDepth-EndWall", "-StopTop"],
        [
            "RackDepth-EndWall",
            "-(RampZ+(RackDepth-EndWall-RampStart)*tan(HeelSlope))"
            if ramp
            else "-(BaseRise+CanDia/2-CanDia/2/cos(LowerSlope)+(RackDepth-EndWall-FrontCentre)*tan(LowerSlope))",
        ],
        *([["RampStart", "-RampZ"]] if ramp else []),
        ["FrontCentre+CanDia/2*tan(LowerSlope/2)", "-(BaseRise)"],
        [lip_wall, "-BaseRise"],
        [lip_wall, "-(BaseRise+LipRise)"],
        [0, "-(BaseRise+LipRise)"],
    ],
    "RailReach",
    "-HalfLane",
)
if args.round:
    add(
        "solid.cylinder",
        name="Can radius cradle",
        base=["FrontCentre", "-HalfLane", "BaseRise+PickupRadius"],
        axis=[0, 1, 0],
        diameter="2*PickupRadius",
        height="RailReach+1 mm",
        operation="cut",
        targets=["Ribbon"],
    )

profile(
    "Upper feed track",
    "XZ",
    [
        [
            "FeedInset",
            "-(FeedLipZ+(FeedCutoff-FeedInset)*tan(UpperSlope)-Divider/cos(UpperSlope))",
        ],
        ["NoseX", "-(TopStart-CanDia/2/cos(UpperSlope)-Divider/cos(UpperSlope))"],
        ["NoseX", "-(TopStart-CanDia/2/cos(UpperSlope))"],
        ["FeedInset", "-(FeedLipZ+(FeedCutoff-FeedInset)*tan(UpperSlope))"],
    ],
    "RailReach",
    "-HalfLane",
)
add(
    "solid.fillet",
    name="Loading rail edge",
    radius=2,
    edges=[[34, -66, feed + (nose - 34) * tan(u)]],
    body="Ribbon",
)
add(
    "solid.fillet",
    body="Ribbon",
    name="Swept heel",
    radius="ReturnRadius",
    edges=[
        [
            414,
            -66,
            33 - 29 / cos(a) + (ramp_start - 33) * tan(a) + (414 - ramp_start) * tan(h)
            if ramp
            else 33 - 29 / cos(a) + 381 * tan(a),
        ]
    ],
)
add(
    "solid.fillet",
    name="Ribbon base",
    radius="RibbonBend",
    edges=[[418, -66, 0]],
    body="Ribbon",
)
add(
    "solid.fillet",
    name="Ribbon crown",
    radius="CrownRadius",
    edges=[[418, -66, guide]],
    body="Ribbon",
)
add(
    "solid.fillet",
    name="Continuous rear guide rim",
    radius="GuideRound",
    edges=[[414, -66, guide]],
    body="Ribbon",
)
add(
    "solid.fillet",
    body="Ribbon",
    name="Bullnose",
    radius="Divider*0.44",
    edges=[[nose, -66, feed - 5 / cos(u)], [nose, -66, feed]],
)
add(
    "solid.fillet",
    body="Ribbon",
    name="Pickup rim",
    radius="EndWall*0.42",
    edges=[[0, -66, 25.5], [5 if args.round else 4, -66, 25.5]],
)

# Feed reinforcement
add("construct.plane.offset", base="YZ", offset="BevelStart", name="Feed section datum")
add(
    "construct.plane.at_angle",
    base="Feed section datum",
    axis={"origin": ["BevelStart", 0, 0], "dir": [0, 1, 0]},
    angle="UpperSlope",
    name="Feed section",
)
profile(
    "Feed underside bevel",
    "Feed section",
    [
        ["-HalfLane", "BevelHeight-Bevel"],
        ["-HalfLane+Bevel", "BevelHeight"],
        ["-HalfLane+Bevel", "BevelHeight+1 mm"],
        ["-HalfLane", "BevelHeight+1 mm"],
    ],
    "BevelRun",
    0,
)

# Cut through the cheek and reinforcement together
add(
    "solid.box",
    name="Centre opening",
    corner=[
        "BraceAt+BraceWaist/2+BraceRadius",
        "-HalfLane-SideWall-1 mm",
        "BraceZ-BraceRadius",
    ],
    length="(SplitAt-SeamReach)-(BraceAt+BraceWaist/2+BraceRadius)",
    width="SideWall+RailReach+2 mm",
    height="2*BraceRadius",
    operation="cut",
    targets=["Ribbon"],
)
add(
    "solid.cylinder",
    name="Centre opening left arc",
    base=["BraceAt+BraceWaist/2+BraceRadius", "-HalfLane-SideWall-1 mm", "BraceZ"],
    axis=[0, 1, 0],
    diameter="2*BraceRadius",
    height="SideWall+RailReach+2 mm",
    operation="cut",
    targets=["Ribbon"],
)
add(
    "solid.cylinder",
    name="Centre opening right arc",
    base=["SplitAt-SeamReach", "-HalfLane-SideWall-1 mm", "BraceZ"],
    axis=[0, 1, 0],
    diameter="2*BraceRadius",
    height="SideWall+2 mm",
    operation="cut",
    targets=["Ribbon"],
)
add(
    "solid.box",
    name="Return opening",
    corner=["SplitAt+SeamReach", "-HalfLane-SideWall-1 mm", "BraceZ-BraceRadius"],
    length="(RackDepth-RibbonBend)-(SplitAt+SeamReach)",
    width="SideWall+2 mm",
    height="2*BraceRadius",
    operation="cut",
    targets=["Ribbon"],
)
add(
    "solid.cylinder",
    name="Return opening left arc",
    base=["SplitAt+SeamReach", "-HalfLane-SideWall-1 mm", "BraceZ"],
    axis=[0, 1, 0],
    diameter="2*BraceRadius",
    height="SideWall+2 mm",
    operation="cut",
    targets=["Ribbon"],
)
add(
    "solid.cylinder",
    name="Return opening right arc",
    base=["RackDepth-RibbonBend", "-HalfLane-SideWall-1 mm", "BraceZ"],
    axis=[0, 1, 0],
    diameter="2*BraceRadius",
    height="SideWall+2 mm",
    operation="cut",
    targets=["Ribbon"],
)
add(
    "solid.box",
    name="Set back upper jaw",
    corner=[-1, "-HalfLane-SideWall-1 mm", "BraceZ"],
    length="JawInset+1 mm",
    width="SideWall+2 mm",
    height="GuideTop",
    operation="cut",
    targets=["Ribbon"],
)
add(
    "solid.fillet",
    name="Swept loading end",
    radius="GuideTop-BraceZ-BraceRadius-2 mm",
    edges=[[20, -74, guide]],
    body="Ribbon",
)
add(
    "solid.box",
    name="Rear brace relief",
    corner=["SplitAt-SeamReach-2 mm", "-HalfLane-BraceRelief", "BraceZ-BraceRadius"],
    length="2*SeamReach+4 mm",
    width="BraceRelief+1 mm",
    height="2*BraceRadius",
    operation="cut",
    targets=["Ribbon"],
)
add(
    "solid.box",
    name="Window end flat",
    corner=["SplitAt-SeamReach-1 mm", "-HalfLane-SideWall-1 mm", "BraceZ-BraceRadius"],
    length="SeamReach-BraceWaist/2-BraceRadius+1 mm",
    width="SideWall+2 mm",
    height="2*BraceRadius",
    operation="cut",
    targets=["Ribbon"],
)

# Carry the can end continuously across the rear opening.
if keeper:
    param("KeeperHeight", "16 mm")
    param("KeeperStart", "SplitAt-11 mm")
    param("KeeperEnd", "RackDepth-RibbonBend+BraceRadius+4 mm")
    add(
        "solid.box",
        name="Rear anti-skew guide",
        corner=["KeeperStart", "-HalfLane-SideWall", "BraceZ-KeeperHeight/2"],
        length="KeeperEnd-KeeperStart",
        width="SideWall",
        height="KeeperHeight",
        operation="join",
        targets=["Ribbon"],
    )

# Recessed webs and base
add(
    "construct.plane.offset",
    base="YZ",
    offset="FeedCutoff",
    name="Feed web station datum",
)
add(
    "construct.plane.at_angle",
    base="Feed web station datum",
    axis={"origin": ["FeedCutoff", 0, "FeedLipZ"], "dir": [0, 1, 0]},
    angle="UpperSlope",
    name="Feed web station",
)
profile(
    "Feed web",
    "Feed web station",
    [
        ["-HalfLane+RailReach", "FeedLipZ-WebDrop-WebMin"],
        [0, "FeedLipZ-WebDrop-WebMin"],
        [0, "FeedLipZ-WebDrop"],
        ["-HalfLane+RailReach+WebBlend", "FeedLipZ-WebDrop"],
        ["-HalfLane+RailReach", "FeedLipZ"],
    ],
    "(TipCutoff-FeedCutoff)/cos(UpperSlope)",
    0,
)
add(
    "construct.plane.offset",
    base="YZ",
    offset="FloorCutoff",
    name="Return web station datum",
)
add(
    "construct.plane.at_angle",
    base="Return web station datum",
    axis={"origin": ["FloorCutoff", 0, 0], "dir": [0, 1, 0]},
    angle="-LowerSlope",
    name="Return web station",
)
profile(
    "Return web",
    "Return web station",
    [
        ["-HalfLane+RailReach", "WebMin+WebDrop-WebDrop-WebMin"],
        [0, "WebMin+WebDrop-WebDrop-WebMin"],
        [0, "WebMin+WebDrop-WebDrop"],
        ["-HalfLane+RailReach+WebBlend", "WebMin+WebDrop-WebDrop"],
        ["-HalfLane+RailReach", "WebMin+WebDrop"],
    ],
    "(HeelCutoff-FloorCutoff)/cos(-LowerSlope)",
    0,
)
profile(
    "Full height base joint",
    "XZ",
    [
        ["BlockStart", 0],
        ["BlockEnd", 0],
        [
            "BlockEnd",
            "-(BaseRise+CanDia/2-(CanDia/2+WebDrop+WebMin/2)/cos(LowerSlope)+(BlockEnd-FrontCentre)*tan(LowerSlope))",
        ],
        [
            "BlockStart",
            "-(BaseRise+CanDia/2-(CanDia/2+WebDrop+WebMin/2)/cos(LowerSlope)+(BlockStart-FrontCentre)*tan(LowerSlope))",
        ],
    ],
    "HalfLane-RailReach+1 mm",
    "-HalfLane+RailReach-1 mm",
)
add(
    "solid.cylinder",
    name="Recessed button head",
    base=["SeatX", "-BoltY", "BoltZ"],
    axis=[1, 0, 0],
    diameter="HeadBore",
    height="HeadDepth+1 mm",
    operation="cut",
    targets=["Ribbon"],
)

# Mirror and split
add("solid.mirror", name="Symmetric half", bodies=["Ribbon"], plane="XZ", combine=True)
add("construct.plane.offset", base="YZ", offset="SplitAt", name="Inclined seam datum")
add(
    "construct.plane.at_angle",
    base="Inclined seam datum",
    axis={"origin": ["SplitAt", 0, "BraceZ"], "dir": [0, 1, 0]},
    angle="-SeamAngle",
    name="Inclined seam",
)
add("solid.split_body", body="Ribbon", plane="Inclined seam", name="Seam cut")
add("body.rename", body="Ribbon", name="Turnaround")
add("body.rename", body="Ribbon (1)", name="Front")

# Drill both mating sockets together
add(
    "solid.cylinder",
    name="locating socket left",
    base=["PinX-PinDepth", "-PinY", "PinZ"],
    axis=[1, 0, 0],
    diameter="PinBore",
    height="2*PinDepth",
    operation="cut",
    targets=["Front", "Turnaround"],
)
add(
    "solid.cylinder",
    name="M4 pilot left",
    base=["SeatX-BoltLength-2 mm", "-BoltY", "BoltZ"],
    axis=[1, 0, 0],
    diameter="ThreadBore",
    height="BoltLength+3 mm",
    operation="cut",
    targets=["Front"],
)
add(
    "solid.cylinder",
    name="M4 clearance left",
    base=["BlockStart", "-BoltY", "BoltZ"],
    axis=[1, 0, 0],
    diameter="BoltBore",
    height="BlockEnd-BlockStart+1 mm",
    operation="cut",
    targets=["Turnaround"],
)
add(
    "solid.cylinder",
    name="locating socket right",
    base=["PinX-PinDepth", "PinY", "PinZ"],
    axis=[1, 0, 0],
    diameter="PinBore",
    height="2*PinDepth",
    operation="cut",
    targets=["Front", "Turnaround"],
)
add(
    "solid.cylinder",
    name="M4 pilot right",
    base=["SeatX-BoltLength-2 mm", "BoltY", "BoltZ"],
    axis=[1, 0, 0],
    diameter="ThreadBore",
    height="BoltLength+3 mm",
    operation="cut",
    targets=["Front"],
)
add(
    "solid.cylinder",
    name="M4 clearance right",
    base=["BlockStart", "BoltY", "BoltZ"],
    axis=[1, 0, 0],
    diameter="BoltBore",
    height="BlockEnd-BlockStart+1 mm",
    operation="cut",
    targets=["Turnaround"],
)
add("body.print_face", body="Turnaround", point=[312, -74.5, brace])
add("appearance.assign", bodies=["Turnaround"], color="#D5BA94")
add("body.print_face", body="Front", point=[312, -74.5, brace])
add("appearance.assign", bodies=["Front"], color="#EFE5D7")
add("browser.visibility", items=["Upper path", "Lower path"], visible=False)
add(
    "inspect.interference",
)
Path("Dispenser.json").write_text(json.dumps(commands, indent=2))
