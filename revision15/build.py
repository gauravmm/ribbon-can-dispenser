"""Print cleanup over the validated v14 feed geometry."""

import json
import subprocess
import sys
from pathlib import Path

repo = Path(__file__).resolve().parents[1]
subprocess.run(
    [
        sys.executable,
        repo / "revision11/build.py",
        sys.argv[1]
        if len(sys.argv) > 1
        else (repo / "revision15/geometry.json").read_text(),
    ],
    check=True,
)
path = Path("Dispenser.json")
commands = []


def add(cmd, **params):
    commands.append({"command": cmd, "params": params})


def return_web():
    # Bisect the grade change. The common section lies at the intersection
    # of both offset planes for every point along the tapered rail blend.
    add("parameters.add", name="Mitre", expression="(LowerSlope+HeelSlope)/2")
    add(
        "parameters.add",
        name="HeelZ",
        expression="RampZ+(HeelCutoff-RampStart)*tan(HeelSlope)",
    )
    for label, x, z, angle, scale, previous in [
        (
            "Web mitre",
            "RampStart",
            "RampZ",
            "Mitre",
            "cos(Mitre-LowerSlope)",
            "Return web profile",
        ),
        ("Web end", "HeelCutoff", "HeelZ", "0 deg", "cos(HeelSlope)", "Web mitre"),
    ]:
        plane = "YZ"
        offset = x
        if label == "Web mitre":
            add("construct.plane.offset", base="YZ", offset=x, name="Mitre datum")
            add(
                "construct.plane.at_angle",
                base="Mitre datum",
                axis={"origin": [x, 0, z], "dir": [0, 1, 0]},
                angle="-" + angle,
                name="Mitre station",
            )
            plane, offset = "Mitre station", 0
        add("sketch.create", plane=plane, offset=offset, name=label)
        rail = "-HalfLane+RailReach"
        bottom = f"{z}-(WebMin+WebDrop)/{scale}"
        top = f"{z}-WebDrop/{scale}"
        add(
            "sketch.line",
            points=[
                [rail, bottom],
                [0, bottom],
                [0, top],
                [rail + "+WebBlend", top],
                [rail, z],
            ],
            closed=True,
            infer=False,
        )
        add("sketch.solve")
        add("sketch.finish")
        add(
            "solid.loft",
            name="Return web to " + label,
            sections=[{"sketch": previous}, {"sketch": label}],
            operation="join",
            targets=["Ribbon"],
        )


for step in json.loads(path.read_text()):
    p = step["params"]
    name = p.get("name", "")
    if name == "ThreadBore":
        p["expression"] = "3.3 mm"
    if name == "BoltBore":
        add("parameters.add", name="PilotEntry", expression="2 mm")
    if name.startswith("M4 pilot"):
        # Clear the entire inclined seam before starting the thread.
        add(
            "solid.cylinder",
            name=name.replace("pilot", "entry"),
            base=["BoltX-PilotEntry", *p["base"][1:]],
            axis=[1, 0, 0],
            diameter="BoltBore",
            height="PilotEntry+BoltBore",
            operation="cut",
            targets=["Front"],
        )
        # Start in the open space ahead of the base joint. The cut targets
        # only Front, and runs past the angled interface on the opposite end.
        p["base"][0] = "BlockStart-1 mm"
        p["height"] = "BlockEnd-BlockStart+2 mm"
    if name in ("Sill clearance", "Upper wall clearance"):
        start = "SplitAt" if name == "Sill clearance" else "80 mm"
        p["length"] = f"RackDepth-EndWall-{start}"
    if name == "Return web":
        return_web()
    elif name == "Closed wall clearance":
        # Stop the relief at the inner face of the end wall. Follow the heel
        # with an arc, leaving the running track solid under the pocket.

        add("parameters.add", name="PocketRadius", expression="ReturnRadius+2.5 mm")
        add(
            "sketch.create",
            plane="XZ",
            offset="-HalfLane-ReturnRelief",
            name="Rear clearance profile",
        )
        rear = "RackDepth-EndWall"
        tangent = "RackDepth-EndWall-PocketRadius"
        low = "BraceRadius-BraceZ"
        high = "-BraceRadius-BraceZ"
        level = "BraceRadius-BraceZ-PocketRadius"
        add(
            "sketch.line",
            points=[
                [rear, level],
                [rear, high],
                ["SplitAt", high],
                ["SplitAt", low],
                [tangent, low],
            ],
            infer=False,
        )
        add(
            "sketch.arc.center_point",
            center=[tangent, level],
            start=[tangent, low],
            end=[rear, level],
            clockwise=True,
            connect=True,
        )
        add("sketch.solve")
        add("sketch.finish")
        add(
            "solid.extrude",
            name=name,
            distance="ReturnRelief",
            operation="cut",
            targets=["Ribbon"],
        )
    else:
        commands.append(step)
path.write_text(json.dumps(commands, indent=2))
