"""Replay or resume both v9 samples with only the two rear windows filled."""
import csv
import json
import sys
from concurrent.futures import ProcessPoolExecutor

import mujoco
import numpy

from analyse import summarize
from report import report
from run import ROOT, worker


def replay(suffix):
    source = ROOT / "runs" / ("v9" + suffix)
    dest = ROOT / "runs" / ("v9closed" + suffix)
    dest.mkdir(exist_ok=True)
    versions = dict(mujoco=mujoco.__version__, numpy=numpy.__version__, python=sys.version)
    assert versions == json.loads((source / "versions.json").read_text())
    (dest / "versions.json").write_text(json.dumps(versions))
    (dest / "config.json").write_bytes((source / "config.json").read_bytes())
    cases = sorted(source.glob("*/case.json"))
    assert len(cases) == 183
    pending = []
    for path in cases:
        case = json.loads(path.read_text()) | {"closed_turnaround": True}
        folder = dest / case["id"]
        if (folder / "result.json").exists():
            assert json.loads((folder / "case.json").read_text()) == case
        else:
            pending.append((case, folder))
    print(dest, len(pending), "remaining", flush=True)
    with ProcessPoolExecutor(24) as pool:
        for result in pool.map(worker, pending):
            print(result["id"], result["status"], flush=True)
    with (dest / "results.csv").open("w") as stream:
        for i, path in enumerate(cases):
            row = json.loads((dest / path.parent.name / "result.json").read_text())
            if not i:
                writer = csv.DictWriter(stream, fieldnames=row)
                writer.writeheader()
            writer.writerow(row)
    summarize(dest)
    report(dest)


if __name__ == "__main__":
    replay("")
    replay("fresh")
