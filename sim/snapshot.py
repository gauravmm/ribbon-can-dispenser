"""Refresh the evaluated SolidCraft inputs. All lengths are in mm, angles radians."""

import hashlib
import json
import subprocess
import sys
from pathlib import Path


def snapshot(src):
    d = json.loads(subprocess.check_output(["solidcraft-cli", "eval", str(src)]))
    assert not any(f["warning"] or f["error"] for f in d["timeline"])
    params = {p["name"]: p["value"] for p in d["params"] if not p["model"]}
    cans = [b["center_of_mass"] for b in d["bodies"] if " can" in b["name"]]
    assert len(cans) == params["LowerCount"] + params["UpperCount"]
    return {
        "sha256": hashlib.sha256(src.read_bytes()).hexdigest(),
        "params": params,
        "positions": cans,
    }


if __name__ == "__main__":
    print(json.dumps(snapshot(Path(sys.argv[1])), indent=2))
