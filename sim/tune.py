"""Run paired design screens, the immutable regression bank and a sealed holdout."""

import argparse
import json
import random
import time
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor

from search import OUT, ROOT, bank, batch, key, mode, rows, sample


def screen(stage, count):
    rng = random.Random(40800 + stage)
    initial = list(bank())
    cases = {}

    def keep(row, source):
        c = row["case"]
        cases.setdefault(key(c, []), (c, source))

    for r in initial:
        if mode(r) != "pass":
            keep(r, "sentinel")
    pools = defaultdict(list)
    for path in sorted(OUT.glob("fuzz*.jsonl")):
        for r in rows(path):
            if mode(r) not in ("pass", "unsafe"):
                pools[mode(r), r["case"]["id"]].append(r)
    for path in sorted(OUT.glob("round*.jsonl")):
        if int(path.stem[5:]) >= stage:
            continue
        for r in rows(path):
            if mode(r) != "pass":
                pools[mode(r), r["case"]["id"]].append(r)
    for group in pools.values():
        rng.shuffle(group)
    while len(cases) < count // 2 and any(pools.values()):
        for k in sorted(pools):
            if pools[k]:
                keep(pools[k].pop(), k[0])
                if len(cases) >= count // 2:
                    break
    for n in "ABC":
        keep({"case": sample(100325, n, 0)}, "control")
    # A small rotating set of low-margin successes, from the permanent bank.
    for n in "ABC":
        prior = [r for r in initial if r["case"]["id"][0] == n and mode(r) == "pass"]
        prior.sort(key=lambda r: r["result"]["seconds"], reverse=True)
        for r in rng.sample(prior[:15], 2):
            keep(r, "slow")
    i = 0
    while len(cases) < count:
        keep({"case": sample(530000 + stage, "ABC"[i % 3], i // 3 + 1)}, "new")
        i += 1
    return list(cases.values())


def execute(name, candidates, inputs, jobs, revision=11):
    start = time.monotonic()
    path = OUT / (name + ".jsonl")
    expected = []
    for c, source in inputs:
        for g in candidates:
            expected.append({"case": c, "g": g, "key": key(c, g), "parent": source})

    # Nominal inputs of the two historic seeds coincide, retain both controls.
    def uid(r):
        return r["case"]["seed"], r["case"]["id"], r["key"]

    identity = set(map(uid, expected))
    assert len(identity) == len(expected)
    complete = list(rows(path))
    if name.startswith(("regress", "holdout", "fineCAD")):
        g = json.loads((ROOT.parent / f"revision{revision}/geometry.json").read_text())
        assert candidates == [g]
        digest = json.loads((ROOT / f"ribbon{revision}.json").read_text())["sha256"]
        assert all(r["snapshot"] == digest for r in complete)
        for row in expected:
            row["snapshot"] = digest
            row["revision"] = revision
    done = set(map(uid, complete))
    assert done <= identity and len(done) == len(complete)
    remaining = [r for r in expected if uid(r) not in done]
    random.Random(323).shuffle(remaining)
    print(name, len(remaining), "pending", flush=True)
    with ProcessPoolExecutor(jobs) as pool:
        for i in range(0, len(remaining), jobs * 4):
            complete.extend(batch(pool, path, remaining[i : i + jobs * 4]))
            print(round(time.monotonic() - start), len(complete), flush=True)
    for g in candidates:
        h = [r for r in complete if r["g"] == g]
        print(
            g,
            len(h),
            Counter(mode(r) for r in h),
            "peak",
            max(r["result"]["peak_mm"] for r in h),
            "skew",
            max(r["result"]["max_skew_deg"] for r in h),
        )
        for r in sorted(h, key=uid):
            if mode(r) != "pass":
                print(
                    r["parent"],
                    r["case"]["seed"],
                    r["case"]["id"],
                    mode(r),
                    r["result"]["status"],
                )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("name")
    parser.add_argument("candidates", type=json.loads)
    parser.add_argument("--jobs", type=int, default=24)
    parser.add_argument("--count", type=int, default=48)
    parser.add_argument("--revision", type=int, default=11)
    opts = parser.parse_args()
    if opts.name.startswith("round"):
        inputs = screen(int(opts.name[5:]), opts.count)
    elif opts.name.startswith("regress"):
        inputs = [(r["case"], "original") for r in bank()]
        assert len(inputs) == 366
    elif opts.name.startswith("holdout"):
        seed = int(opts.name[7:])
        assert len(opts.candidates) == 1
        inputs = [(sample(seed, n, i), "holdout") for n in "ABC" for i in range(201)]
    else:
        raise ValueError(opts.name)
    execute(opts.name, opts.candidates, inputs, opts.jobs, opts.revision)


if __name__ == "__main__":
    main()
