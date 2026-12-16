"""Check dowel, screw, rear access and window envelopes without saving gauges."""

import json, os
from pathlib import Path
import subprocess, tempfile

params = (
    json.loads(Path(os.environ["RIBBON_SNAPSHOT"]).read_text())["params"]
    if "RIBBON_SNAPSHOT" in os.environ
    else {}
)

commands = []


def gauge(name, x, y, z, dia, length):
    commands.append(
        dict(
            command="solid.cylinder",
            params=dict(
                name=name,
                body_name=name,
                base=[x, y, z],
                axis=[1, 0, 0],
                diameter=dia,
                height=length,
                operation="new",
            ),
        )
    )


for side, sign in [("left", "-"), ("right", "")]:
    gauge(side + " dowel", "PinX-6 mm", sign + "PinY", "PinZ", 2, 12)
    # Head envelope extends to clear the rear of the frame for insertion.
    gauge(side + " button and access", "SeatX", sign + "BoltY", "BoltZ", 8, 90)
    gauge(side + " shank", "BoltX+2 mm", sign + "BoltY", "BoltZ", 4, "Grip-2 mm")
    gauge(
        side + " pilot core",
        "SeatX-BoltLength",
        sign + "BoltY",
        "BoltZ",
        params.get("ThreadBore", 3.4) - 0.1,
        "BoltLength-Grip+2 mm",
    )
# A flat gauge directly below the top of the central window covers both bevels.
half = params.get("HalfLane", 72)
for y in (-half - 5, half - 1):
    name = "Window " + str(y)
    commands.append(
        dict(
            command="solid.box",
            params=dict(
                name=name,
                body_name=name,
                corner=[127, y, params.get("BraceZ", 53) + 23],
                length=96,
                width=6,
                height=3.45,
                operation="new",
            ),
        )
    )
commands.append(dict(command="inspect.interference", params={}))
with tempfile.TemporaryDirectory() as d:
    p = Path(d) / "gauges.json"
    out = Path(d) / "results.json"
    p.write_text(json.dumps(commands))
    subprocess.run(
        [
            "solidcraft-cli",
            "run",
            str(p),
            "--in",
            "Dispenser.sc",
            "--results",
            "--json-out",
            str(out),
        ],
        check=True,
    )
    r = json.loads(out.read_text())[-1]
    print(r["checked"], r["interferences"], r["unchecked"])
    assert (
        r["checked"] == (27 if "StopExtra" in params else 25)
        and not r["count"]
        and not r["unchecked"]
    )
