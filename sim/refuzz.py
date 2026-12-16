"""Seed later campaigns from the fixed bank, older searches and actual regressions."""

import argparse
import copy
import json
import random
import time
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
        (ROOT.parent / "revision11" / "geometry.json").read_text()
    )
    failures = []
    for p in sorted(OUT.glob("regress*.jsonl")):
        failures.extend(r for r in rows(p) if eligible(r))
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
    for r in [*failures, *history]:
        if eligible(r):
            fresh[mode(r)].append(r)
    previous = history[-1].get("elapsed", 0) if history else 0
    start = time.monotonic() - previous
    with ProcessPoolExecutor(jobs) as pool:
        while time.monotonic() - start < seconds:
            rng = random.Random(800000 * n + len(history))
            f = sum(eligible(r) for r in history)
            debt = 0.45 * len(history) - f
            items = []
            while len(items) < jobs:
                i = len(history) + len(items)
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
