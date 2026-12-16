"""Replay dispenser acceptance cases against an exported SolidCraft snapshot."""

import argparse
import gzip
import hashlib
import json
import random
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from search import ROOT, bank, batch, key, mode, rows, sample

ARCHIVE = ROOT.parent / "studies/search"


def archive(name):
    with gzip.open(ARCHIVE / (name + ".jsonl.gz")) as stream:
        yield from map(json.loads, stream)


def panels():
    yield "original", [(r["case"], r["key"]) for r in bank()]
    yield (
        "validation",
        [(sample(720102, p, i), "720102") for p in "ABC" for i in range(201)],
    )
    yield (
        "stress",
        json.loads(gzip.decompress((ARCHIVE / "panel12.json.gz").read_bytes())),
    )
    yield "sensitivity", [(r["case"], r["parent"]) for r in archive("fineCAD14")]


def run_panel(name, cases, cad, revision, g, folder, jobs):
    expected = []
    for c, parent in cases:
        expected.append(
            {
                "case": c,
                "parent": parent,
                "key": key(c, g),
                "g": g,
                "revision": revision,
                "snapshot": cad["sha256"],
            }
        )

    def uid(r):
        return r["case"]["seed"], r["case"]["id"], r["key"]

    path = folder / (name + ".jsonl")
    done = list(rows(path))
    wanted = {uid(r): r for r in expected}
    seen = set()
    for r in done:
        assert (
            uid(r) not in seen
            and {k: v for k, v in r.items() if k != "result"} == wanted[uid(r)]
        )
        seen.add(uid(r))
    assert len(wanted) == len(expected)
    pending = [r for r in expected if uid(r) not in seen]
    random.Random(323).shuffle(pending)
    with ProcessPoolExecutor(jobs) as pool:
        for i in range(0, len(pending), jobs * 4):
            done.extend(batch(pool, path, pending[i : i + jobs * 4]))
            print(name, len(done), "/", len(expected), flush=True)
    assert {uid(r) for r in done} == set(wanted)
    return done


def score(name, trials, *, baseline_case=lambda c: c):
    controls = [r for r in trials if r["case"]["id"].endswith("-000")]
    scored = [r for r in trials if r not in controls]
    passed = sum(mode(r) == "pass" for r in scored)
    counts = {
        "original": (360, 6),
        "validation": (600, 3),
        "stress": (165, 3),
        "sensitivity": (12, 0),
    }
    valid = (len(scored), len(controls)) == counts[name] and all(
        mode(r) != "unsafe" and r["result"]["peak_mm"] <= 165 for r in trials
    )
    ok = valid and all(mode(r) == "pass" for r in controls)
    if name in ("original", "validation"):
        ok &= passed * 200 >= 199 * len(scored)
    else:
        # Known sensitivity/stress misses may improve. A new miss must be reviewed.
        source = {"stress": "round12", "sensitivity": "fineCAD14"}[name]
        baseline = json.loads((ROOT.parent / "revision14/geometry.json").read_text())
        allowed = {
            (key(baseline_case(r["case"]), []), r["result"]["status"])
            for r in archive(source)
            if r["g"] == baseline and mode(r) != "pass"
        }
        ok &= all(
            (key(baseline_case(r["case"]), []), r["result"]["status"]) in allowed
            for r in scored
            if mode(r) != "pass"
        )
    print(
        name,
        passed,
        len(scored),
        "controls",
        len(controls),
        "peak",
        max(r["result"]["peak_mm"] for r in trials),
        "skew",
        max(r["result"]["max_skew_deg"] for r in trials),
        ok,
        flush=True,
    )
    for r in trials:
        if mode(r) != "pass":
            print(
                r["case"]["seed"],
                r["case"]["id"],
                r["key"],
                r["case"]["dt"],
                r["result"]["status"],
                flush=True,
            )
    return ok


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--revision", type=int, default=14)
    parser.add_argument("--jobs", type=int, default=24)
    args = parser.parse_args()
    source = ROOT.parent / f"revision{args.revision}"
    cad = json.loads((ROOT / f"ribbon{args.revision}.json").read_text())
    assert (
        hashlib.sha256((source / "Dispenser.sc").read_bytes()).hexdigest()
        == cad["sha256"]
    )
    g = json.loads((source / "geometry.json").read_text())
    args.folder.mkdir(exist_ok=True, parents=True)
    ok = True
    for name, cases in panels():
        results = run_panel(name, cases, cad, args.revision, g, args.folder, args.jobs)
        ok &= score(name, results)
    if not ok:
        raise SystemExit("Acceptance failed")


if __name__ == "__main__":
    main()
