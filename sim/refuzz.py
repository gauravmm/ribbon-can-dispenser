"""Seed later campaigns from the fixed bank, older searches and actual regressions."""

import argparse
import copy
import json
import random
import time
import zipfile
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor

from search import CONFIG, OUT, ROOT, bank, batch, key, mode, mutate, rows, sample


def eligible(r):
    return mode(r) not in ("pass", "unsafe")


def campaign(n, seconds, jobs):
    path = OUT / f"fuzz{n}.jsonl"
    initial = list(bank())
    assert len(initial) == 366
    anchor = [r for r in initial if eligible(r)]
    parent_geometry = json.loads(
        (ROOT.parent / f"revision{9 + n}" / "geometry.json").read_text()
    )
    failures = []
    for p in sorted(OUT.glob("regress*.jsonl")):
        failures.extend(r for r in rows(p) if eligible(r))
    if n >= 3:
        latest = [r for r in rows(OUT / f"regress{n - 1}.jsonl") if eligible(r)]
        if latest:
            failures = latest
    # A failed holdout becomes development data for the next design.
    for p in sorted(OUT.glob("holdout*.jsonl")):
        tested = list(rows(p))
        if len(tested) == 603 and tested[0]["revision"] == 9 + n:
            failures.extend(r for r in tested if eligible(r))
    if n in (7, 8):
        # Retire both v16 samples. Include every distinct production-step stall.
        with zipfile.ZipFile(ROOT.parent / "revision16/physics/Results.zip") as z:
            failures = [
                r
                for panel in ("fresh", "validation", "stress")
                for r in map(json.loads, z.read(panel + ".jsonl").splitlines())
                if eligible(r)
            ]
        assert len(failures) == 10
        if n == 8:
            with zipfile.ZipFile(ROOT.parent / "revision17/physics/AttemptA.zip") as z:
                parent_geometry = json.loads(z.read("geometry.json"))
                failures.extend(
                    r
                    for r in map(json.loads, z.read("validation.jsonl").splitlines())
                    if eligible(r)
                )
    assert failures
    old = defaultdict(list)
    for p in sorted(OUT.glob("fuzz*.jsonl")):
        if p != path:
            for r in rows(p):
                if eligible(r):
                    old[mode(r)].append(r)
    fresh = defaultdict(list)
    history = list(rows(path))
    seen = {r["key"] for r in history}
    if n in (7, 8):
        assert all(
            r["g"][0] == 2 and r["g"][15] == 2 and key(r["case"], r["g"]) == r["key"]
            for r in history
        )
    for r in [*failures, *history]:
        if eligible(r):
            fresh[mode(r)].append(r)
    previous = history[-1].get("elapsed", 0) if history else 0
    if n >= 3 and history:
        previous = max(previous, time.time() - history[0]["started"])
    start = time.monotonic() - previous
    started = time.time() - previous
    with ProcessPoolExecutor(jobs) as pool:
        while time.monotonic() - start < seconds:
            rng = random.Random(800000 * n + len(history))
            f = sum(eligible(r) for r in history)
            debt = 0.45 * len(history) - f
            items = []
            cursor = len(history)
            while len(items) < jobs:
                i = cursor
                cursor += 1
                j = i % 12
                g = parent_geometry.copy()
                src = "fresh"
                strategy = "new"
                if j == 0:
                    c = sample(410000 + n, "ABC"[i // 12 % 3], i + 1)
                else:
                    if j <= 2:
                        p = rng.choice(anchor if j == 1 else initial)
                        strategy = "anchor"
                    elif j == 3:
                        p = rng.choice(old[rng.choice(sorted(old))])
                        strategy = "carry"
                    elif j < 7:
                        p = rng.choice(failures)
                        strategy = "regression"
                    else:
                        bucket = rng.choice(sorted(fresh))
                        if debt > 3:
                            bucket = rng.choices(
                                sorted(fresh), [len(fresh[k]) for k in sorted(fresh)]
                            )[0]
                        p = rng.choice(fresh[bucket])
                        strategy = "adaptive"
                    src = p["key"]
                    if len(p["g"]) == len(g):
                        g = p["g"].copy()
                    if j <= 4 or debt < -3 or rng.random() < 0.12:
                        c, _ = mutate(rng, p, rng.choice([0.003, 0.02, 0.08]))
                        g[1] = rng.choice([350, 351, 352, 353])
                        g[2] = rng.choice([10.5, 11.5, 12, 13])
                        g[3] = rng.choice([0, 0.2, 0.45])
                        if n == 8:
                            g[1:4] = parent_geometry[1:4]
                            g[4] = rng.choice([1.35, 1.45, 1.5, 1.55, 1.6])
                            g[6] = rng.choice([0.55, 0.65, 0.8, 0.9, 1.0])
                            g[10] = rng.choice([84, 86, 90, 94, 98])
                        elif n >= 4:
                            g[1] = rng.choice([351, 352, 353, 353.5])
                            g[2] = rng.choice([10, 10.75, 11.5, 12, 12.5])
                            g[3] = rng.choice([0, 0.15, 0.25, 0.35, 0.45])
                        elif n >= 3:
                            g[1:4] = parent_geometry[1:4]
                            g[4] = rng.choice([1.62, 1.68, 1.72, 1.76, 1.8, 1.85])
                            g[6] = rng.choice([0.9, 1.1, 1.25, 1.4])
                            g[10] = rng.choice([94, 97, 100, 103])
                        elif len(history) >= 300 and j in (1, 2, 3):
                            g[4] = rng.choice([1.6, 1.75, 1.9, 2, 2.1])
                            g[6] = rng.choice([1.2, 1.5, 1.8])
                            g[7] = rng.choice([0.5, 0.7, 0.9])
                            g[9:] = rng.choice(
                                [[45, 95, 126], [54, 92, 120], [64, 89, 111]]
                            )
                        strategy += "-broad"
                    else:
                        # Isolate sensitivity to one active physical variable.
                        c = copy.deepcopy(p["case"])
                        d = 0.0008 if debt > 5 else 0.006
                        which = rng.choice(
                            [
                                "friction",
                                "step",
                                "rolling_mm",
                                "pitch_deg",
                                "roll_deg",
                                "twist",
                                "inertia_factor",
                                "width_delta",
                                "heel",
                                "nose",
                            ]
                        )
                        if which in ("heel", "nose"):
                            idx = 1 if which == "nose" else 2
                            g[idx] = round(
                                max(
                                    350 if idx == 1 else 10,
                                    min(
                                        353.5 if idx == 1 else 13.5,
                                        g[idx] + rng.gauss(0, 4 * d),
                                    ),
                                ),
                                6,
                            )
                            if g[idx] == p["g"][idx]:
                                continue
                        else:
                            lo, hi = CONFIG["ranges"][which]
                            x = c["rack"][which]
                            y = max(lo, min(hi, x + rng.gauss(0, d * (hi - lo))))
                            if x == y:
                                continue
                            c["rack"][which] = y
                        strategy += "-" + which
                k = key(c, g)
                if k in seen:
                    continue
                items.append(
                    {"case": c, "g": g, "parent": src, "key": k, "strategy": strategy}
                )
                seen.add(k)
            for row in items:
                row["started"] = started
                row["elapsed"] = round(time.monotonic() - start, 1)
            for r in batch(pool, path, items):
                history.append(r)
                if eligible(r):
                    fresh[mode(r)].append(r)
            print(
                round(time.monotonic() - start),
                len(history),
                Counter(map(mode, history)),
                flush=True,
            )


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("number", type=int)
    ap.add_argument("--seconds", type=float, default=600)
    ap.add_argument("--jobs", type=int, default=24)
    a = ap.parse_args()
    campaign(a.number, a.seconds, a.jobs)
