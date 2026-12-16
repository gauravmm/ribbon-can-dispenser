"""Freeze matched screens for the keyed dispenser and replay exact v16 stalls."""

import argparse
import json
import zipfile

from search import OUT, ROOT, bank, key, mode, rows, sample
from tune import execute

BASE = json.loads((ROOT.parent / "revision16/geometry.json").read_text())


def variant(inset=1.65, rise=1.2, flush=0, lead=0, crest=94, slope=2.25):
    g = BASE + [slope, flush, lead]
    g[4], g[6], g[10] = inset, rise, crest
    return g


def misses():
    with zipfile.ZipFile(ROOT.parent / "revision16/physics/Results.zip") as z:
        for panel in ("stress", "fresh", "validation"):
            for row in map(json.loads, z.read(panel + ".jsonl").splitlines()):
                if mode(row) != "pass":
                    yield row


def focused():
    cases = {}

    def keep(c, why):
        cases.setdefault(key(c, []), (c, why))

    for r in misses():
        keep(r["case"], r["key"])
    for profile in "ABC":
        keep(sample(100325, profile, 0), "control")
    for r in bank():
        if mode(r) != "pass":
            keep(r["case"], "original")
    found = set()
    for r in rows(OUT / "fuzz7.jsonl"):
        m = mode(r)
        if m not in ("pass", "unsafe") and m not in found:
            keep(r["case"], "discovery-" + m)
            found.add(m)
    return list(cases.values())


def screen(n, candidates, inputs, jobs):
    name = f"round{n}"
    path = OUT / f"panel{n}.json"
    if not path.exists():
        path.write_text(json.dumps(inputs))
    execute(name, candidates, json.loads(path.read_text()), jobs)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--jobs", type=int, default=22)
    parser.add_argument("number", choices=[13, 14, 15], type=int, nargs="?", default=13)
    args = parser.parse_args()
    if args.number == 15:
        from accept import panels

        # Extend the preceding comparison. Keep panel13 scores separate
        # from finer-timestep repeats and the additional sentinels.
        cases = list(dict(panels())["sensitivity"])
        cases.extend(
            (r["case"] | {"dt": r["case"]["dt"] / 2}, r["key"]) for r in misses()
        )
        cases.append((sample(720102, "A", 54), "v15-miss"))
        for r in rows(OUT / "fuzz7.jsonl"):
            if mode(r) != "pass" and r["case"]["id"] not in {c["id"] for c, _ in cases}:
                cases.append((r["case"], r["key"]))
                if len(cases) == 28:
                    break
        for r in bank():
            if r["case"]["id"] in (
                "A-000",
                "B-000",
                "C-000",
                "B-030",
                "C-042",
                "A-009",
            ) and r["case"]["seed"].startswith("100325:"):
                cases.append((r["case"], "fixed"))
        screen(
            15,
            [
                variant(1.45, 0.8, slope=2.32),
                variant(1.45, 0.8, crest=88, slope=2.32),
                variant(1.55, 0.9, crest=86),
            ],
            cases,
            args.jobs,
        )
        raise SystemExit
    if args.number == 14:
        # Retest the isolated entrance against a different taper, an earlier
        # crest, a step correction, and small increases in upper grade.
        cases = json.loads((OUT / "panel13.json").read_text())
        screen(
            14,
            [
                variant(1.45, 0.8, lead=0.4),
                variant(1.45, 0.8, slope=2.32),
                variant(1.45, 0.8, lead=0.35, slope=2.32),
                variant(1.25, 0.7),
                variant(1.55, 0.9, crest=86),
                variant(1.55, 0.9, crest=86, lead=0.35),
                variant(1.6, 0.7, crest=100),
                variant(1.45, 0.8, crest=88, slope=2.32),
            ],
            cases,
            args.jobs,
        )
        raise SystemExit
    screen(
        13,
        [
            BASE,
            variant(1.45, 0.8),
            variant(flush=1),
            variant(lead=0.4),
            variant(1.45, 0.8, 1),
            variant(1.45, 0.8, 1, 0.4),
        ],
        focused(),
        args.jobs,
    )
