"""Resume a paired study after verifying completed trial inputs."""

from run import ROOT, make, worker, ProcessPoolExecutor
import csv, json, sys
from pathlib import Path


def resume(v, jobs):
    root = ROOT / "runs" / f"v{v}"
    cfg = json.loads((root / "config.json").read_text())
    cad = json.loads((ROOT / f"ribbon{str(v).removesuffix('fresh')}.json").read_text())
    pending = []
    cases = [make(cfg, cad, s, k) for s in "ABC" for k in range(61)]
    for c in cases:
        d = root / c["id"]
        if (d / "result.json").exists():
            assert json.loads((d / "case.json").read_text()) == c
        else:
            pending.append((c, d))
    print(len(pending), "remaining", flush=True)
    with ProcessPoolExecutor(jobs) as pool:
        for r in pool.map(worker, pending):
            print(r["id"], r["status"], flush=True)
    with (root / "results.csv").open("w") as f:
        for i, c in enumerate(cases):
            r = json.loads((root / c["id"] / "result.json").read_text())
            if not i:
                w = csv.DictWriter(f, fieldnames=r.keys())
                w.writeheader()
            w.writerow(r)


if __name__ == "__main__":
    resume(sys.argv[1], int(sys.argv[2]))
