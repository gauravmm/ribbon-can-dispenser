"""Preserve both front rail-to-wall joints while relieving the exposed wall."""

import json
import subprocess
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
geometry = sys.argv[1] if len(sys.argv) > 1 else (here / "geometry.json").read_text()
# KeyGap is reserved for the v2 seam in the contact model.
g = json.loads(geometry)
stop_extra = g[15]
flush = g[17] if len(g) > 17 else 0
assert flush in (0, 1)
assert stop_extra == 2
subprocess.run(
    [sys.executable, here.parent / "revision15/build.py", geometry], check=True
)
path = Path("Dispenser.json")
source = json.loads(path.read_text())
commands = []


def add(command, **params):
    commands.append({"command": command, "params": params})


def upper_pocket():
    # Trace the crest of the triangular guide in side view until it crosses
    # the old 104 mm pocket floor. Keep the entire can-facing surface.
    add(
        "parameters.add",
        name="GuideFall",
        expression="tan(UpperSlope)+EntryRise/(EntryEnd-EntryCrest)",
    )
    add(
        "parameters.add",
        name="GuidePeak",
        expression="FeedLipZ-(EntryCrest-FeedCutoff)*tan(UpperSlope)+EntryRise",
    )
    add(
        "sketch.create",
        name="Upper relief profile",
        plane="XZ",
        offset="-HalfLane-FeedRelief",
    )
    start = (
        "(80 mm-EntryStart)/(EntryCrest-EntryStart)"
        if g[10] > 80
        else "(EntryEnd-80 mm)/(EntryEnd-EntryCrest)"
    )
    points = [[80, f"-(FeedLipZ-(80 mm-FeedCutoff)*tan(UpperSlope)+EntryRise*{start})"]]
    if g[10] > 80:
        points.append(["EntryCrest", "-GuidePeak"])
    if flush:
        # Retain the wall below the rail plane, including the entire slope
        # of the guide. Beyond the nose the pocket floor stays horizontal.
        tip = "-(TopStart-CanDia/2/cos(UpperSlope))"
        points += [
            ["EntryEnd", "-(FeedLipZ-(EntryEnd-FeedCutoff)*tan(UpperSlope))"],
            ["NoseX", tip],
            ["RackDepth-EndWall", tip],
        ]
    else:
        points += [
            ["EntryCrest+(GuidePeak-104 mm)/GuideFall", -104],
            ["RackDepth-EndWall", -104],
        ]
    add(
        "sketch.line",
        points=[*points, ["RackDepth-EndWall", -132], [80, -132]],
        closed=True,
        infer=False,
    )
    add("sketch.solve")
    add("sketch.finish")
    add(
        "solid.extrude",
        name="Upper wall clearance",
        distance="FeedRelief",
        operation="cut",
        targets=["Ribbon"],
    )


def stop(side):
    name = "StopLeft" if side < 0 else "StopRight"

    def y(expr):
        return f"-({expr})" if side < 0 else expr

    # Thicken towards the open end. Keep the inside face, height and
    # pickup radius fixed.
    add(
        "solid.box",
        name=name + " blank",
        body_name=name,
        operation="new",
        corner=[
            "-StopExtra",
            y("HalfLane" if side < 0 else "HalfLane-RailReach"),
            "BaseRise",
        ],
        length="EndWall+StopExtra",
        width="RailReach",
        height="LipRise",
    )
    add(
        "solid.fillet",
        body=name,
        name=name + " rim",
        radius="EndWall*0.42",
        edges=[[-2, 66 * side, 25.5], [4, 66 * side, 25.5]],
    )
    # A flat print face at |y|=60 leaves the screw bore vertical.
    add(
        "sketch.create",
        name=name + " key profile",
        plane="YZ",
        offset="StopX-KeyWidth/2",
    )
    add(
        "sketch.line",
        points=[
            [y("StopY-KeyLength/2"), "BaseRise"],
            [y("StopY-KeyLength/2+KeyDepth"), "BaseRise-KeyDepth"],
            [y("StopY+KeyLength/2"), "BaseRise-KeyDepth"],
            [y("StopY+KeyLength/2"), "BaseRise"],
        ],
        closed=True,
        infer=False,
    )
    add("sketch.solve")
    add("sketch.finish")
    add(
        "solid.extrude",
        name=name + " key",
        targets=[name],
        operation="join",
        distance="KeyWidth",
    )
    add(
        "solid.box",
        name=name + " pocket",
        targets=["Front"],
        operation="cut",
        corner=[
            "StopX-KeyWidth/2-StopKeyGap",
            f"{y('StopY')}-KeyLength/2-StopKeyGap",
            "BaseRise-KeyDepth-StopKeyGap",
        ],
        length="KeyWidth+2*StopKeyGap",
        width="KeyLength+2*StopKeyGap",
        height="KeyDepth+StopKeyGap+1 mm",
    )
    for label, diameter, depth, part in [
        ("button seat", "StopSeat", "StopSeatDepth", "Front"),
        ("clearance", "StopClearance", "SideWall+1 mm", "Front"),
        ("tap", "StopPilot", "SideWall+RailReach+1 mm", name),
    ]:
        add(
            "solid.cylinder",
            name=name + " " + label,
            operation="cut",
            targets=[part],
            base=["StopX", y("HalfLane+SideWall+1 mm"), "StopZ"],
            axis=[0, -side, 0],
            diameter=diameter,
            height=depth + "+1 mm",
        )
    add("body.print_face", body=name, point=[1, 60 * side, 18])
    add("appearance.assign", bodies=[name], color="#D48549")


lower_profile = False
for step in source:
    p = step["params"]
    name = p.get("name")
    if flush and name == "Sill clearance":
        continue
    if name == "Continuous side web" and len(g) > 17:
        add("parameters.add", name="FlushSill", expression=str(int(flush)), unit="")
    if name in ("Pickup rim", "Upper wall clearance"):
        continue
    if name == "Continuous side web":
        for key, value in [
            ("StopExtra", f"{stop_extra:g} mm"),
            ("StopY", "HalfLane-RailReach/2"),
            ("StopX", "(EndWall-StopExtra)/2"),
            ("StopZ", "10 mm"),
            ("StopSeat", "4.5 mm"),
            ("StopSeatDepth", "1.8 mm"),
            ("StopClearance", "2.2 mm"),
            ("StopPilot", "1.6 mm"),
            ("KeyWidth", "3 mm"),
            ("KeyLength", "6 mm"),
            ("KeyDepth", "2 mm"),
            ("StopKeyGap", "0.2 mm"),
        ]:
            add("parameters.add", name=key, expression=value)
        p["corner"][0] = "-StopExtra"
        p["length"] = "RackDepth+StopExtra"
    if name in ("Set back upper jaw", "Pickup opening"):
        p["corner"][0] = "-StopExtra-1 mm"
        p["length"] = (
            "JawInset"
            if name == "Set back upper jaw"
            else "BraceAt-BraceWaist/2-BraceRadius"
        ) + "+StopExtra+1 mm"
    if name == "Lower jaw rounding":
        p["edges"][0][0] = -2
    if name == "Pickup brace clearance":
        p["corner"][0] = "EndWall"
        p["length"] = "128 mm-EndWall"
    if lower_profile:
        assert step["command"] == "sketch.line"
        p["points"] = [
            ["-StopExtra", 0],
            *p["points"][1:-3],
            ["-StopExtra", "-BaseRise"],
        ]
        lower_profile = False
    if name == "Pickup and lower track profile":
        lower_profile = True
    if name == "Guide section":
        upper_pocket()
    if step["command"] == "browser.visibility":
        stop(-1)
        stop(1)
        if len(g) > 18:
            sys.path.insert(0, str(here.parent))
            from revision17.upper_lead import add_upper_lead

            add_upper_lead(commands, g[18])
    commands.append(step)
if len(g) > 19:
    # Model the nominal cans, but dimension the lane for the longest can.
    length, tolerance = g[19:]
    assert length > tolerance >= 0
    shift = (length + tolerance - 140) / 2
    for step in commands:
        p = step["params"]
        if p.get("name") == "CanLength":
            p["expression"] = f"{length:g} mm"
        if p.get("name") == "HalfLane":
            p["expression"] = "(CanLength+LengthTolerance)/2+SideGap"
        # Edge/face selectors are pick coordinates, not model expressions.
        picks = p.get("edges", [])
        if step["command"] == "body.print_face":
            picks = [p["point"]]
        for point in picks:
            if point[1]:
                point[1] += shift if point[1] > 0 else -shift
    commands.insert(
        2,
        {
            "command": "parameters.add",
            "params": {"name": "LengthTolerance", "expression": f"{tolerance:g} mm"},
        },
    )
path.write_text(json.dumps(commands, indent=2))
