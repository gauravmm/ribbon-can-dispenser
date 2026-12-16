"""Bounded, resumable geometry search for the closed-wall dispenser."""

import argparse
import copy
import csv
import hashlib
import json
import math
import random
import time
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed

from run import ROOT, make, run

CONFIG = json.loads((ROOT / "first.json").read_text())
CAD = json.loads((ROOT / "ribbon9.json").read_text())
OUT = ROOT / "runs" / "search"
OUT.mkdir(parents=True, exist_ok=True)


def design(g, exact=True):
    cad = copy.deepcopy(CAD)
    p = cad["params"]
    gap, nose, heel = g[:3]
    p.update(
        SideGap=gap,
        HalfLane=70 + gap,
        NoseX=nose,
        TurnExtra=356 - nose,
        TipCutoff=nose - 6,
        HeelSlope=math.radians(heel),
    )
    if len(g) > 3:
        assert gap == 2
        p.update(LeadDepth=g[3], LeadRun=12, EntryInset=g[4], EntryTop=g[5])
    if len(g) > 6:
        p["EntryRise"] = g[6]
    if len(g) > 7:
        p.update(FeedRelief=g[7], MouthInset=g[8])
    if len(g) > 9:
        p.update(EntryStart=g[9], EntryCrest=g[10], EntryEnd=g[11])
    if len(g) > 12:
        p["PickupRelief"] = g[12]
    if len(g) > 13:
        p.update(ReturnRelief=g[13], SillTop=g[14])
    if len(g) > 15:
        p["StopExtra"] = g[15]
    if len(g) > 19:
        length, tolerance = g[19:]
        half = (length + tolerance) / 2 + gap
        p.update(
            CanLength=length,
            LengthTolerance=tolerance,
            HalfLane=half,
            BoltY=half - 32,
            PinY=half - p["RailReach"] / 2,
            StopY=half - p["RailReach"] / 2,
        )
    if len(g) > 18:
        p["UpperLead"] = g[18]
    if len(g) > 17:
        p["FlushSill"] = g[17]
    if len(g) > 16 and g[16] != 2.25:
        p["UpperSlope"] = math.radians(g[16])
        p["TopStart"] = (
            p["BaseRise"]
            + p["CanDia"]
            + 6 * p["CanDia"] * math.sin(p["LowerSlope"])
            + (p["Divider"] + p["CanDia"] / 2) / math.cos(p["UpperSlope"])
        )
    x = cad["positions"][6][0]
    z = (
        p["RampZ"]
        + (x - p["RampStart"]) * math.tan(p["HeelSlope"])
        + 29 / math.cos(p["HeelSlope"])
    )
    p["LastRise"] = z - 33
    cad["positions"][6][2] = z
    for i in range(6):
        cad["positions"][7 + i][0] = nose - i * 58 * math.cos(p["UpperSlope"])
        if len(g) > 16:
            cad["positions"][7 + i][2] = p["TopStart"] + i * 58 * math.sin(
                p["UpperSlope"]
            )
    if (
        exact
        and len(g) >= 12
        and (len(g) <= 16 or g[16] == 2.25)
        and (nose, heel) == (353, 11.5)
    ):
        # Reuse the exact SolidCraft station coordinates, including sub-picometre
        # rounding. Tiny changes can diverge after repeated contact events.
        cad["positions"] = json.loads((ROOT / "ribbon12.json").read_text())["positions"]
    return cad


BASE = [2, 350, 11.5]


def sample(seed, profile, k):
    c = make(CONFIG | {"seed": seed}, CAD, profile, k)
    del c["cad"]
    c["closed_turnaround"] = True
    return c


def evaluate(row):
    cad = design(row["g"], row.get("exact", True))
    if row.get("snapshot"):
        cad = json.loads((ROOT / f"ribbon{row.get('revision', 11)}.json").read_text())
        assert cad["sha256"] == row["snapshot"]
    c = row["case"] | {"cad": cad}
    r = run(c)
    return row | {"result": r}


def mode(row):
    r = row["result"]
    if r["status"] == "pass":
        return "pass"
    if r["status"] in ("invalid", "invalid_start", "escape", "overheight"):
        return "unsafe"
    x, z = r["x"] or 0, r["z"] or 0
    return (
        row["case"]["id"][0]
        + "-"
        + (
            "pickup"
            if r["status"] == "pickup_timeout"
            else "feed"
            if z > 90 and x < 325
            else "turn"
            if x > 345
            else "joint"
            if x > 290
            else r["status"]
        )
    )


def bank():
    for seed, suffix in [(100325, ""), (100326, "fresh")]:
        archive = ROOT.parent / "studies" / "turn-audits" / f"v9closed{suffix}.csv"
        with archive.open() as stream:
            records = sorted(csv.DictReader(stream), key=lambda r: r["id"])
        assert [r["id"] for r in records] == [
            f"{p}-{i:03d}" for p in "ABC" for i in range(61)
        ]
        for r in records:
            for field in ("seconds", "x", "z"):
                r[field] = float(r[field]) if r[field] else None
            r["loaded"] = int(r["loaded"])
            yield {
                "case": sample(seed, r["id"][0], int(r["id"][2:])),
                "g": BASE,
                "result": r,
                "key": str(seed) + "/" + r["id"],
            }


def rows(path):
    if path.exists():
        with path.open() as stream:
            for line in stream:
                yield json.loads(line)


def key(c, g):
    x = [c["plan"], c["rack"], c["cans"], g]
    if c["dt"] != CONFIG["dt"]:
        x.append(c["dt"])
    return hashlib.sha256(json.dumps(x, sort_keys=True).encode()).hexdigest()[:20]


def mutate(rng, parent, radius):
    c = copy.deepcopy(parent["case"])
    for k, (lo, hi) in CONFIG["ranges"].items():
        for obj in [c["rack"]] if k in c["rack"] else c["cans"]:
            if rng.random() < 0.55:
                x = obj[k] + rng.gauss(0, radius * (hi - lo))
                obj[k] = max(lo, min(hi, x))
    g = [
        round(max(lo, min(hi, x + rng.gauss(0, radius * scale))), 5)
        for x, (lo, hi, scale) in zip(
            parent["g"], [(1.65, 3.25, 1.5), (347, 353, 6), (9, 14, 5)]
        )
    ]
    g[0] = 2
    return c, g


def batch(pool, path, items):
    futures = [pool.submit(evaluate, row) for row in items]
    done = []
    with path.open("a") as f:
        for task in as_completed(futures):
            result = task.result()
            print(json.dumps(result, separators=(",", ":")), file=f, flush=True)
            done.append(result)
    return done


def discover(name, budget, jobs):
    path = OUT / (name + ".jsonl")
    initial = list(bank())
    assert len(initial) == 366
    roots = [r for r in initial if mode(r) not in ("pass", "unsafe")]
    found = defaultdict(list)

    def remember(row):
        m = mode(row)
        if m not in ("pass", "unsafe"):
            found[m].append(row)

    for r in roots:
        remember(r)
    for f in sorted(OUT.glob("fuzz*.jsonl")):
        for r in rows(f):
            remember(r)
    history = list(rows(path))
    seen = {r["key"] for r in history}
    start = time.monotonic()
    with ProcessPoolExecutor(jobs) as pool:
        while time.monotonic() - start < budget:
            rng = random.Random(name + "-" + str(len(history)))
            fails = sum(mode(r) not in ("pass", "unsafe") for r in history)
            radius = max(
                0.002,
                min(
                    0.22,
                    0.035
                    * math.exp(max(-3, min(2, (fails - 0.45 * len(history)) / 12))),
                ),
            )
            todo = []
            cursor = len(history)
            while len(todo) < jobs:
                i = cursor
                cursor += 1
                j = i % 12
                if j in (0, 1):
                    c = sample(410000 + int(name[4:]), "ABC"[(i // 12 + j) % 3], i + 1)
                    g = BASE
                    parent = "fresh"
                else:
                    if j in (2, 3, 4):
                        src = rng.choice(roots)
                    elif j == 5:
                        src = rng.choice(initial)
                    else:
                        src = rng.choice(found[rng.choice(sorted(found))])
                    parent = src["key"]
                    c, g = mutate(rng, src, radius if j != 5 else 0.2)
                if j >= 6 and fails < 0.46 * len(history):
                    src = rng.choice(found["A-feed"])
                    c, g = mutate(rng, src, 0.014)
                    parent = src["key"]
                    idx = rng.choice([5, 6, 7])
                    sign = rng.choice([-1, 1])
                    c["cans"][idx].update(
                        offset=sign * rng.uniform(0.58, 0.8),
                        yaw_deg=sign * rng.uniform(0.54, 0.6),
                    )
                    c["rack"]["width_delta"] = rng.uniform(-0.5, -0.25)
                k = key(c, g)
                if k in seen:
                    continue
                seen.add(k)
                todo.append(
                    {"case": c, "g": g, "parent": parent, "key": k, "radius": radius}
                )
            results = batch(pool, path, todo)
            for r in results:
                remember(r)
            history.extend(results)
            print(
                round(time.monotonic() - start),
                len(history),
                round(radius, 4),
                Counter(map(mode, history)),
                flush=True,
            )


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("name")
    cli.add_argument("--seconds", type=float, default=600)
    cli.add_argument("--jobs", type=int, default=24)
    args = cli.parse_args()
    discover(args.name, args.seconds, args.jobs)
