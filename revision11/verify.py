"""Rebuild the selected design and check its SolidCraft bodies, gauges and STLs."""

import json
import os
import subprocess
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
repo = here.parent
rev = int(sys.argv[1]) if len(sys.argv) > 1 else 11
source = repo / f"revision{rev}"
root = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else repo
folder = root / source.name
folder.mkdir(exist_ok=True)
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
    (source if rev == 15 else here) / "build.py",
    (source / "geometry.json").read_text(),
)
check = solid("Dispenser.json", "--save", "Dispenser.sc")
assert not check["count"] and not check["unchecked"]
d = json.loads(subprocess.check_output(["solidcraft-cli", "eval", "Dispenser.sc"]))
assert all(b["closed"] for b in d["bodies"]) and len(d["bodies"]) == 15
for b in d["bodies"]:
    box = b["bbox"]
    assert box["max"][0] <= 418.0001 and box["min"][0] >= -0.0001
    assert box["max"][1] <= 76.0001 and box["min"][1] >= -76.0001
    assert box["max"][2] < 165
    print(b["name"], box["max"])
snap = subprocess.check_output([py, repo / "sim" / "snapshot.py", "Dispenser.sc"])
Path(env["RIBBON_SNAPSHOT"]).write_bytes(snap)
run(py, repo / "revision5" / "check_joint.py")
Path("print").mkdir(exist_ok=True)
solid(repo / "revision9" / "export.json", "--in", "Dispenser.sc")
run(py, repo / "revision3" / "check.py")
solid(repo / "revision9" / "assembled.json", "--in", "Dispenser.sc")
run(py, repo / "revision4" / "check_webs.py", "--joint")
run(py, here / "check_inlet.py")
if rev >= 14:
    run(py, repo / "revision3/sweep.py", ".")
if rev == 15:
    run(py, source / "check_cleanup.py")
