"""Check sensitivity to pickup arc discretization on matched full-rack cases."""

from run import ROOT, worker, ProcessPoolExecutor
import csv, json

if __name__ == "__main__":
    dest = ROOT / "runs/v7fine"
    dest.mkdir()
    cases = []
    for i in range(61):
        id = f"B-{i:03}"
        c = json.loads((ROOT / "runs/v7" / id / "case.json").read_text())
        cases.append((dict(c, pickup_facets=48), dest / id))
    with ProcessPoolExecutor(18) as pool, (dest / "results.csv").open("w") as f:
        for i, r in enumerate(pool.map(worker, cases)):
            if not i:
                w = csv.DictWriter(f, fieldnames=r.keys())
                w.writeheader()
            w.writerow(r)
            f.flush()
