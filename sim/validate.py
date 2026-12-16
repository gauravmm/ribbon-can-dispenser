"""Stop at the first failed gate. Do not generate a holdout until regression passes."""

import argparse
import hashlib
import json
from collections import Counter

from search import OUT, ROOT, bank, mode, rows, sample
from tune import execute


def gate(name, geometry, cases, revision, jobs):
    execute(name, [geometry], cases, jobs, revision)
    trials = list(rows(OUT / (name + ".jsonl")))
    assert len(trials) == len(cases)
    controls = [r for r in trials if r["case"]["id"].endswith("-000")]
    random = [r for r in trials if r not in controls]
    passed = sum(mode(r) == "pass" for r in random)
    for n in "ABC":
        print(
            name,
            n,
            Counter(r["result"]["status"] for r in random if r["case"]["id"][0] == n),
        )
    print(
        name,
        passed,
        len(random),
        sum(mode(r) == "pass" for r in controls),
        len(controls),
        flush=True,
    )
    return (
        passed * 200 >= len(random) * 199
        and all(mode(r) == "pass" for r in controls)
        and all(mode(r) != "unsafe" and r["result"]["peak_mm"] <= 165 for r in trials)
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("attempt", type=int)
    cli.add_argument("revision", type=int)
    cli.add_argument("--jobs", type=int, default=24)
    a = cli.parse_args()
    folder = ROOT.parent / f"revision{a.revision}"
    g = json.loads((folder / "geometry.json").read_text())
    cad = json.loads((ROOT / f"ribbon{a.revision}.json").read_text())
    assert (
        hashlib.sha256((folder / "Dispenser.sc").read_bytes()).hexdigest()
        == cad["sha256"]
    )
    original = [(r["case"], "original") for r in bank()]
    assert len(original) == 366
    if not gate(f"regress{a.attempt}", g, original, a.revision, a.jobs):
        raise SystemExit("Regression failed. Holdout not opened.")
    used = sorted(OUT.glob("holdout*.jsonl"))
    seed = 720101
    for f in used:
        first = next(rows(f), None)
        if not first or first["snapshot"] == cad["sha256"]:
            break
        seed += 1
    holdout = [(sample(seed, n, i), "holdout") for n in "ABC" for i in range(201)]
    if not gate(f"holdout{seed}", g, holdout, a.revision, a.jobs):
        raise SystemExit("Holdout failed. Retire this seed.")
    print("Accepted", cad["sha256"])
