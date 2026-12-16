"""Probe the loading boundary by moving known troublesome cans to earlier slots."""

import argparse
import copy
import random
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor

from search import OUT, bank, batch, key, mode, rows


def probe(number, seconds, jobs):
    rng = random.Random(50120 + number)
    path = OUT / f"fuzz{number}-edge.jsonl"
    initial = [r for r in bank() if mode(r) == "A-feed"]
    history = list(rows(path))
    known = {r["key"] for r in history}
    start = time.monotonic()
    with ProcessPoolExecutor(jobs) as pool:
        while time.monotonic() - start < seconds:
            broad = list(rows(OUT / f"fuzz{number}.jsonl"))
            extra = [r for r in broad if mode(r) == "A-feed"]
            total = broad + history
            rate = sum(mode(r) not in ("pass", "unsafe") for r in total) / len(total)
            items = []
            while len(items) < jobs:
                parent = rng.choice(initial if rng.random() < 0.4 else extra or initial)
                case = copy.deepcopy(parent["case"])
                i = parent["result"]["loaded"] - 1
                target = rng.choice([5, 5, 6, 7])
                cans = case["cans"]
                cans[i], cans[target] = cans[target], cans[i]
                can = cans[target]
                sign = rng.choice([-1, 1])
                can.update(
                    yaw_deg=sign * rng.uniform(0.51, 0.60),
                    offset=sign * rng.uniform(0.36, 0.8),
                )
                case["rack"]["width_delta"] = rng.uniform(-0.5, -0.1)
                # Probe less constrained lanes once the corpus is failure-rich.
                gap = rng.uniform(1.65, 1.95) if rate < 0.43 else rng.uniform(1.8, 2.8)
                g = [round(gap, 5), *parent["g"][1:]]
                k = key(case, g)
                if k not in known:
                    items.append(
                        {
                            "case": case,
                            "g": g,
                            "parent": parent["key"],
                            "key": k,
                            "slot": target,
                        }
                    )
                    known.add(k)
            history.extend(batch(pool, path, items))
            print(
                round(time.monotonic() - start),
                len(history),
                round(rate, 3),
                Counter(map(mode, history)),
                flush=True,
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("number", type=int)
    parser.add_argument("--seconds", type=int, required=True)
    parser.add_argument("--jobs", type=int, default=10)
    args = parser.parse_args()
    probe(args.number, args.seconds, args.jobs)
