"""Rebuild the selected design and check its SolidCraft bodies, gauges and STLs.

Run verify.py REVISION [OUTPUT_ROOT [GEOMETRY_JSON_PATH]]. For a v17
experiment, pass a scratch root and an input JSON file. The v16 keyed
builder accepts optional trailing upper slope (degrees), flush sill (0/1)
and upper lead depth (mm), followed by an optional pair giving nominal
can length and its tolerance in mm. Exports go under the supplied root.
"""

import json
import math
import os
import subprocess
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
repo = here.parent
rev = int(sys.argv[1]) if len(sys.argv) > 1 else 11
keyed = rev in (16, 17)
source = repo / ("revision16" if keyed else f"revision{rev}")
root = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else repo
folder = root / f"revision{rev}"
geometry_path = repo / folder.name / "geometry.json"
if len(sys.argv) > 3:
    geometry_path = Path(sys.argv[3]).resolve()
elif rev >= 17 and (folder / "geometry.json").is_file():
    geometry_path = folder / "geometry.json"
geometry = geometry_path.read_text()
folder.mkdir(parents=True, exist_ok=True)
(root / "sim").mkdir(exist_ok=True)
os.chdir(folder)
py = sys.executable
env = os.environ | {"RIBBON_SNAPSHOT": str(root / "sim" / f"ribbon{rev}.json")}


def run(*args):
    subprocess.run(args, check=True, env=env)


def solid(commands, *args):
    run(
        "solidcraft-cli",
        "run",
        commands,
        *args,
        "--results",
        "--json-out",
        "checks.json",
    )
    return json.loads(Path("checks.json").read_text())[-1]


run(
    py,
    (source if rev == 15 or keyed else here) / "build.py",
    geometry,
)
check = solid("Dispenser.json", "--save", "Dispenser.sc")
assert not check["count"] and not check["unchecked"]
d = json.loads(subprocess.check_output(["solidcraft-cli", "eval", "Dispenser.sc"]))
parts = ["Front", "Turnaround"]
if keyed:
    parts.extend(["StopLeft", "StopRight"])
assert all(b["closed"] for b in d["bodies"])
assert len(d["bodies"]) == 13 + len(parts)
assert set(parts) <= {b["name"] for b in d["bodies"]}

g = json.loads(geometry)
length, tolerance = g[19:] if len(g) > 19 else (140, 0)
width = length + tolerance + 12
for b in d["bodies"]:
    box = b["bbox"]
    assert box["max"][0] <= 418.0001 and box["min"][0] >= (
        -2.0001 if keyed else -0.0001
    )
    assert max(box["max"][1], -box["min"][1]) <= width / 2 + 0.0001
    if len(g) > 19:
        if " can" in b["name"]:
            assert math.isclose(box["max"][1] - box["min"][1], length, abs_tol=1e-5)
        elif b["name"] in ("Front", "Turnaround"):
            assert math.isclose(box["max"][1] - box["min"][1], width, abs_tol=1e-5)
    assert box["max"][2] < 165
    print(b["name"], box["max"])
snap = subprocess.check_output([py, repo / "sim" / "snapshot.py", "Dispenser.sc"])
if keyed:
    params = json.loads(snap)["params"]
    if len(g) > 19:
        assert params["CanLength"] == length and params["LengthTolerance"] == tolerance
        assert math.isclose(params["HalfLane"], width / 2 - 4)
        assert math.isclose(params["BoltY"], width / 2 - 36)
    for i, key in [
        (3, "LeadDepth"),
        (4, "EntryInset"),
        (6, "EntryRise"),
        (10, "EntryCrest"),
        (13, "ReturnRelief"),
        (14, "SillTop"),
        (15, "StopExtra"),
    ]:
        assert math.isclose(params[key], g[i], abs_tol=1e-6), (key, params[key], g[i])
    assert params.get("FlushSill", 0) == (g[17] if len(g) > 17 else 0)
    requested = g[16] if len(g) > 16 else 2.25
    assert math.isclose(math.degrees(params["UpperSlope"]), requested, abs_tol=1e-6)
Path(env["RIBBON_SNAPSHOT"]).write_bytes(snap)
run(py, repo / "revision5" / "check_joint.py")
Path("print").mkdir(exist_ok=True)
exports = source if keyed else repo / "revision9"
solid(exports / "export.json", "--in", "Dispenser.sc")
run(py, repo / "revision3" / "check.py")
solid(exports / "assembled.json", "--in", "Dispenser.sc")
run(py, repo / "revision4" / "check_webs.py", "--joint")
run(py, here / "check_inlet.py")
if rev >= 14:
    run(py, repo / "revision3/sweep.py", ".", *parts)
if rev == 15 or keyed:
    run(py, repo / "revision15/check_cleanup.py")
if keyed:
    if len(g) > 18:
        run(py, repo / "revision17/upper_lead.py", str(g[18]))
    run(py, source / "check_front.py")
    run(py, source / "check_stops.py")
    run(py, source / "screw_gauges.py", "--design", "Dispenser.sc")
