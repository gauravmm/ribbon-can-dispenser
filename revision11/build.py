"""Generate a closed turnaround with loading guides from the locked v9 history."""

import json
import math
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
gap, nose, heel, lead, inset, top, *options = json.loads(
    sys.argv[1] if len(sys.argv) > 1 else (here / "geometry.json").read_text()
)
rise, relief, mouth = (options + [0, 0, 0])[:3]
upper = options[10] if len(options) > 10 else 2.25
assert gap == 2
start, crest, end = options[3:6] or [64, 89, 111]
assert 36 < start < crest < end < 215
steps = json.loads((here.parent / "revision9" / "Dispenser.json").read_text())
commands = []


def add(command, **params):
    commands.append({"command": command, "params": params})


def param(name, expression):
    add("parameters.add", name=name, expression=expression)


def extrude(name, plane, offset, points, distance, op, body):
    add("sketch.create", name=name + " profile", plane=plane, offset=offset)
    add("sketch.line", points=points, closed=True, infer=False)
    add("sketch.solve")
    add("sketch.finish")
    add("solid.extrude", name=name, distance=distance, operation=op, targets=[body])


for step in steps:
    p = step["params"]
    name = p.get("name", "")
    if name.startswith("Return opening"):
        continue
    if name == "TurnExtra":
        p["expression"] = f"{356 - nose:g} mm"
    if name == "HeelSlope":
        p["expression"] = f"{heel:g} deg"
    if name == "UpperSlope" and upper != 2.25:
        p["expression"] = f"{upper:.15g} deg"
    if name == "Bullnose":
        for edge in p["edges"]:
            edge[0] = nose
    if name == "Loading rail edge":
        p["edges"][0][2] += (nose - 350) * math.tan(math.radians(2.25))
        if upper != 2.25:
            # Track z at the rounding edge depends on both nose position and grade.
            old, new = math.radians(2.25), math.radians(upper)
            edge = p["edges"][0]
            edge[2] += (nose - edge[0]) * (math.tan(new) - math.tan(old)) + 5 * (
                1 / math.cos(new) - 1 / math.cos(old)
            )
    if name == "Swept heel":
        p["edges"][0][2] += 58 * (
            math.tan(math.radians(heel)) - math.tan(math.radians(11.5))
        )
    if name == "Rear brace relief":
        p["length"] = "SeamReach+2 mm"
    if name == "Symmetric half":
        if len(options) > 7:
            param("ReturnRelief", f"{options[7]:.15g} mm")
            param("SillTop", f"{options[8]:.15g} mm")
            if options[7]:
                add(
                    "solid.box",
                    name="Closed wall clearance",
                    corner=["SplitAt", "-HalfLane-ReturnRelief", "BraceZ-BraceRadius"],
                    length="RackDepth-SplitAt+1 mm",
                    width="ReturnRelief",
                    height="2*BraceRadius",
                    operation="cut",
                    targets=["Ribbon"],
                )
        if len(options) > 6 and options[6]:
            param("PickupRelief", f"{options[6]:g} mm")
            add(
                "solid.box",
                name="Pickup brace clearance",
                corner=[-1, "-HalfLane-PickupRelief", 15],
                length=129,
                width="PickupRelief",
                height="BraceZ+BraceRadius-15 mm",
                operation="cut",
                targets=["Ribbon"],
            )
        param("EntryInset", f"{inset:.15g} mm")
        param("EntryTop", f"{top:g} mm")
        param("LeadDepth", f"{lead:.15g} mm")
        param("LeadRun", "12 mm")
        if mouth:
            param("FeedRelief", f"{relief:g} mm")
            if len(options) > 7 and options[8] < 104:
                add(
                    "solid.box",
                    name="Sill clearance",
                    corner=["SplitAt", "-HalfLane-FeedRelief", "SillTop"],
                    length="RackDepth-SplitAt+1 mm",
                    width="FeedRelief",
                    height="104 mm-SillTop",
                    operation="cut",
                    targets=["Ribbon"],
                )
            param("MouthInset", f"{mouth:g} mm")
            add(
                "solid.box",
                name="Upper wall clearance",
                corner=[80, "-HalfLane-FeedRelief", 104],
                length="RackDepth-80 mm+1 mm",
                width="FeedRelief",
                height=28,
                operation="cut",
                targets=["Ribbon"],
            )
            extrude(
                "Entrance cheeks",
                "XY",
                "104 mm",
                [
                    [41, "-HalfLane-0.2 mm"],
                    [41, "-HalfLane"],
                    [57, "-HalfLane+MouthInset"],
                    [73, "-HalfLane+MouthInset"],
                    [80, "-HalfLane"],
                    [80, "-HalfLane-0.2 mm"],
                ],
                "18 mm",
                "join",
                "Ribbon",
            )
        if rise:
            param("EntryRise", f"{rise:.15g} mm")

            if options[3:]:
                for label, x in (
                    ("EntryStart", start),
                    ("EntryCrest", crest),
                    ("EntryEnd", end),
                ):
                    param(label, f"{x:.15g} mm")
                start, crest, end = "EntryStart", "EntryCrest", "EntryEnd"

            def surface(x):
                if isinstance(x, str):
                    return f"FeedLipZ-({x}-FeedCutoff)*tan(UpperSlope)"
                return f"FeedLipZ-({x} mm-FeedCutoff)*tan(UpperSlope)"

            add("sketch.create", plane="YZ", name="Guide section", offset=crest)
            add(
                "sketch.line",
                closed=True,
                infer=False,
                points=[
                    ["-HalfLane", surface(crest)],
                    ["-HalfLane+EntryInset", surface(crest)],
                    ["-HalfLane", surface(crest) + "+EntryRise"],
                ],
            )
            add("sketch.solve")
            add("sketch.finish")
            for station in (start, end):
                apex = f"Guide station {station}"
                add("sketch.create", plane="YZ", name=apex, offset=station)
                add("sketch.point", id="apex", point=["-HalfLane", surface(station)])
                add("sketch.solve")
                add("sketch.finish")
                add(
                    "solid.loft",
                    name=f"Loading bevel {station}",
                    sections=[
                        {"sketch": "Guide section"},
                        {"sketch": apex, "point": "apex"},
                    ],
                    operation="join",
                    targets=["Ribbon"],
                )
        elif inset:
            extrude(
                "Loading guide",
                "XY",
                "103 mm",
                [
                    [42, "-HalfLane-0.2 mm"],
                    [42, "-HalfLane"],
                    [75, "-HalfLane+0.6 mm"],
                    [89, "-HalfLane+EntryInset"],
                    [106, "-HalfLane"],
                    [106, "-HalfLane-0.2 mm"],
                ],
                "EntryTop-103 mm",
                "join",
                "Ribbon",
            )
    commands.append(step)
    if name == "Front" and lead:
        param(
            "SeamRailX",
            "(JointBase-(RampZ-RampStart*tan(LowerSlope))*tan(SeamAngle))/(1+tan(LowerSlope)*tan(SeamAngle))",
        )
        param("SeamRailZ", "RampZ+(SeamRailX-RampStart)*tan(LowerSlope)")
        # Extend the cutting plane slightly beyond the seam so that the cut
        # reaches the inclined face. Only the front half is machined.
        extrude(
            "Return lead-in",
            "XZ",
            "-HalfLane",
            [
                ["SeamRailX-LeadRun", "-(SeamRailZ-LeadRun*tan(LowerSlope))"],
                [
                    "SeamRailX+1 mm",
                    "-(SeamRailZ-LeadDepth+1 mm*(tan(LowerSlope)-LeadDepth/LeadRun))",
                ],
                ["SeamRailX+1 mm", "-(SeamRailZ+1 mm)"],
                ["SeamRailX-LeadRun", "-(SeamRailZ+1 mm)"],
            ],
            "2*HalfLane",
            "cut",
            "Front",
        )
add("inspect.interference")
Path("Dispenser.json").write_text(json.dumps(commands, indent=2))
