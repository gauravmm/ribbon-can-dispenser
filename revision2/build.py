"""Produce the revised standalone SolidCraft commands from the backed-up first article."""

import json
from pathlib import Path

here = Path(__file__).resolve().parent
a = json.loads((here.parent / "revision1" / "Dispenser.json").read_text())
b = []


def add(command, **params):
    b.append(dict(command=command, params=params))


def joint(name, front, x, z, depth, height, width):
    add(
        "solid.box",
        name=name,
        corner=[x, "-HalfLane-SideWall", z],
        length=depth,
        width=width,
        height=height,
        operation="cut" if front else "join",
        targets=["Front frame L" if front else "Return frame L"],
    )


for i, c in enumerate(a):
    p = c["params"]
    if c["command"] == "parameters.add":
        d = {
            "TurnExtra": "6 mm",
            "LipRise": "21.5 mm",
            "StopTop": "GuideTop",
            "CrownRadius": "2 mm",
        }
        if p["name"] in d:
            p["expression"] = d[p["name"]]
    if i == 60:
        for k, val in [
            ("GuideRound", "1.6 mm"),
            ("BraceRelief", "0.9 mm"),
            ("KeyLength", "5 mm"),
            ("KeyGap", "0.15 mm"),
        ]:
            add("parameters.add", name=k, expression=val)
    if i == 86:
        p["points"][2:4] = [["RackDepth", "-StopTop"]]
    if i == 97:
        p["edges"] = [[418, -66, 118]]
    if i == 98:
        add(
            "solid.fillet",
            name="Continuous rear guide rim",
            radius="GuideRound",
            edges=[[414, -66, 118]],
            body="Return frame L",
        )
        p["edges"] = [[350, -66, 80.2], [350, -66, 85.2]]
    if i == 99:
        p["edges"] = [[0, -66, 25.5], [4, -66, 25.5]]
    if i == 127:
        for f in [True, False]:
            # Inside pocket across both halves of the bow-tie, outside face unbroken.
            add(
                "solid.box",
                name="Brace end clearance " + ("front" if f else "rear"),
                corner=[
                    "SplitAt-BraceWaist/2-BraceRadius-2 mm",
                    "-HalfLane-BraceRelief",
                    "BraceZ-BraceRadius",
                ],
                length="BraceWaist+2*BraceRadius+4 mm",
                width="BraceRelief+1 mm",
                height="2*BraceRadius",
                operation="cut",
                targets=["Front frame L" if f else "Return frame L"],
            )
        for name, z, h, w in [
            ("Base", 12, 4, "RailReach+SideWall"),
            ("Upper", 91, 7, "SideWall"),
        ]:
            joint(
                name + " socket",
                True,
                "SplitAt-KeyLength-2*KeyGap",
                f"{z} mm-KeyGap",
                "KeyLength+2*KeyGap",
                f"{h} mm+2*KeyGap",
                w,
            )
            joint(name + " key", False, "SplitAt-KeyLength", z, "KeyLength", h, w)
    b.append(c)
(here / "Dispenser.json").write_text(json.dumps(b, indent=4))
