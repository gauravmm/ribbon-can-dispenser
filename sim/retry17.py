"""Retain the failed v17 gate and extend the matched screens."""

import json
import sys
import zipfile

from accept import panels
from branches17 import ROOT, focused, mode, sample, screen, variant
from search import OUT, key, rows


def witnesses():
    cases = {}
    for c, why in focused():
        cases[key(c, [])] = c, why
    with zipfile.ZipFile(ROOT.parent / "revision17/physics/AttemptA.zip") as z:
        for r in map(json.loads, z.read("validation.jsonl").splitlines()):
            if mode(r) != "pass":
                cases.setdefault(key(r["case"], []), (r["case"], "attempt-a"))
    for c, why in dict(panels())["sensitivity"]:
        if c["id"] in ("A-023", "A-056") and c["dt"] < 0.0001:
            cases[key(c, [])] = c, "sensitivity-" + why
    c = sample(720102, "A", 54)
    cases[key(c, [])] = c, "v15-miss"
    return list(cases.values())


if __name__ == "__main__":
    n, jobs = map(int, sys.argv[1:3])
    if n == 16:
        inputs = [
            (c, w)
            for c, w in witnesses()
            if c["id"]
            in (
                "A-145",
                "A-168",
                "A-101",
                "A-115",
                "A-071",
                "A-023",
                "A-054",
                "A-019",
                "A-118",
                "A-015",
                "A-041",
                "A-189",
                "A-172",
            )
            and not w.startswith("discovery")
            and w not in ("0d994c1ea036e1d4591f", "b0db8fe4947c60b3d154")
        ]
        candidates = [
            variant(i, h, crest=x)
            for i, h, x in [
                (1.55, 0.9, 86),
                (1.55, 0.7, 86),
                (1.55, 0.9, 90),
                (1.6, 0.8, 90),
                (1.5, 0.75, 88),
                (1.5, 0.9, 92),
                (1.6, 0.65, 94),
                (1.55, 0.65, 98),
                (1.45, 0.65, 92),
                (1.65, 0.8, 86),
                (1.55, 0.8, 84),
                (1.6, 0.95, 88),
            ]
        ]
    elif n == 17:
        inputs = [
            (c, w)
            for c, w in witnesses()
            if w
            in (
                "c25004a534ec3e5052ea",
                "ef8394c2a778239a0509",
                "attempt-a",
                "sensitivity-A-023",
            )
        ]
        candidates = [
            variant(i, h, crest=x)
            for i, h, x in [
                (1.55, 0.85, 86),
                (1.55, 0.8, 86),
                (1.5, 0.9, 86),
                (1.6, 0.9, 86),
                (1.55, 0.9, 87),
                (1.55, 0.9, 88),
                (1.6, 0.65, 92),
                (1.6, 0.65, 96),
                (1.6, 0.75, 94),
                (1.6, 0.85, 94),
                (1.65, 0.65, 94),
                (1.55, 0.65, 94),
                (1.6, 0.6, 94),
                (1.45, 0.8, 90),
                (1.45, 0.8, 92),
                (1.55, 0.85, 88),
                (1.5, 0.7, 94),
                (1.6, 0.7, 90),
                (1.6, 0.9, 90),
                (1.55, 0.8, 90),
            ]
        ]
    elif n == 18:
        # Extend the screen with controls, the remaining old cases, new
        # discoveries and half-step repeats of the new v16 regressions.
        previous = {
            key(c, []) for c, _ in json.loads((OUT / "panel17.json").read_text())
        }
        inputs = [(c, w) for c, w in witnesses() if key(c, []) not in previous]
        for c, w in witnesses():
            if w in ("c25004a534ec3e5052ea", "ef8394c2a778239a0509", "attempt-a"):
                inputs.append((c | {"dt": c["dt"] / 2}, "fine-" + w))
        ids = set()
        for r in rows(OUT / "fuzz8.jsonl"):
            label = (r["case"]["id"], mode(r))
            if (
                key(r["case"], []) in previous
                or any(key(c, []) == key(r["case"], []) for c, _ in inputs)
                or label in ids
                or mode(r) in ("pass", "unsafe")
            ):
                continue
            ids.add(label)
            inputs.append((r["case"], "fuzz8-" + r["key"]))
            if len(ids) == 8:
                break
        candidates = json.loads(sys.argv[-1]) if len(sys.argv) == 4 else []
        if not candidates:
            raise ValueError("Supply JSON array of finalists")
    else:
        raise ValueError(n)
    screen(n, candidates, inputs, jobs)
