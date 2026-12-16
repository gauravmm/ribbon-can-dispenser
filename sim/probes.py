"""Run matched component screens. Freeze each panel before starting workers."""

import argparse
import json
import random

from search import OUT, bank, key, mode, rows, sample
from tune import execute


def panel(which, count):
    selected = {}
    rng = random.Random(821 + which)

    def keep(c, why):
        if len(selected) < count:
            selected.setdefault(key(c, []), (c, why))

    profiles = {4: "C", 5: "AB", 7: "B", 8: "A"}.get(which, "ABC")

    def relevant(r):
        return r["case"]["id"][0] in profiles

    fixed = list(bank())
    for r in fixed:
        if relevant(r) and mode(r) != "pass":
            keep(r["case"], "sentinel")
    for p in sorted(OUT.glob("regress*.jsonl")) + sorted(OUT.glob("holdout*.jsonl")):
        for r in rows(p):
            if relevant(r) and mode(r) != "pass":
                keep(r["case"], "regression")
    for profile in profiles:
        keep(sample(100325, profile, 0), "control")
    if which in (6, 9, 12):
        for r in fixed:
            if r["case"]["id"].startswith("A-"):
                keep(r["case"], "fixed")
        assert sum(c["id"].startswith("A-") for c, _ in selected.values()) >= 121
        for r in rows(OUT / f"round{which - 1}.jsonl"):
            if mode(r) != "pass":
                keep(r["case"], f"round{which - 1}")
    if which == 4:
        # The return path is independent of the loading guide for C.
        for r in fixed:
            if r["case"]["id"] == "B-030":
                keep(r["case"], "full-rack")
    if which >= 10:
        # Draw compact matched screens from distinct families before fresh inputs.
        for f in sorted(OUT.glob("fuzz*.jsonl"), reverse=True):
            fails = [
                r for r in rows(f) if relevant(r) and mode(r) not in ("pass", "unsafe")
            ]
            rng.shuffle(fails)
            covered = set()
            for r in fails:
                if mode(r) not in covered:
                    keep(r["case"], f.stem)
                    covered.add(mode(r))
                if len(covered) >= 3:
                    break
        for k in range(9, which):
            seen = set()
            for r in rows(OUT / f"round{k}.jsonl"):
                if relevant(r) and mode(r) != "pass" and r["case"]["id"] not in seen:
                    keep(r["case"], f"round{k}")
                    seen.add(r["case"]["id"])
                    if len(seen) == 5:
                        break
    elif which >= 5:
        for p in sorted(OUT.glob("fuzz*.jsonl")):
            fails = [r for r in rows(p) if relevant(r) and mode(r) != "pass"]
            rng.shuffle(fails)
            unique = set()
            for r in fails:
                fingerprint = (mode(r), r["case"]["id"])
                if fingerprint not in unique:
                    keep(r["case"], mode(r))
                    unique.add(fingerprint)
                if len(unique) >= 6:
                    break
        if which > 5:
            for k in range(4, which):
                failures = [
                    r
                    for r in rows(OUT / f"round{k}.jsonl")
                    if relevant(r) and mode(r) != "pass"
                ]
                rng.shuffle(failures)
                for r in failures[:6]:
                    keep(r["case"], f"round{k}")
    else:
        for p in sorted(OUT.glob("fuzz*.jsonl")):
            fails = [r for r in rows(p) if relevant(r) and mode(r) != "pass"]
            rng.shuffle(fails)
            for r in fails[:3]:
                keep(r["case"], mode(r))
    rng.shuffle(fixed)
    for r in fixed:
        if relevant(r) and len(selected) < int(count * (0.9 if which == 4 else 0.72)):
            keep(r["case"], "fixed")
    i = 0
    while len(selected) < count:
        p = profiles[i % len(profiles)]
        keep(sample(530000 + which, p, i // len(profiles) + 1), "new")
        i += 1
    return list(selected.values())


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("number", type=int)
    ap.add_argument("geometries", type=json.loads)
    ap.add_argument("--count", type=int, default=48)
    ap.add_argument("--jobs", type=int, default=24)
    args = ap.parse_args()
    frozen = OUT / f"panel{args.number}.json"
    if not frozen.exists():
        frozen.write_text(json.dumps(panel(args.number, args.count)))
    inputs = json.loads(frozen.read_text())
    assert len(inputs) == args.count
    execute("round" + str(args.number), args.geometries, inputs, args.jobs)
