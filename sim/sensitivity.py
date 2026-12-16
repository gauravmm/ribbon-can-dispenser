"""Replay fixed failure witnesses with half the original integration step."""

import argparse
import json
from concurrent.futures import ProcessPoolExecutor

from search import OUT, ROOT, batch, key, mode, rows
from tune import execute


def witnesses():
    selected = {}
    for r in rows(OUT / "regress1.jsonl"):
        if mode(r) != "pass" and r["result"]["id"] in (
            "A-023",
            "A-056",
            "B-026",
            "C-022",
            "C-010",
        ):
            selected.setdefault(r["case"]["id"], r)
    for r in rows(OUT / "fuzz2.jsonl"):
        if r["result"]["status"] == "overheight":
            selected.setdefault("height", r)
    assert len(selected) == 6
    return selected


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--revision", type=int)
    args = ap.parse_args()
    if args.revision:
        candidate = json.loads(
            (ROOT.parent / f"revision{args.revision}/geometry.json").read_text()
        )
        pairs = [
            (r["case"] | {"dt": dt}, source)
            for source, r in witnesses().items()
            for dt in (0.000125, 0.0000625)
        ]
        execute(f"fineCAD{args.revision}", [candidate], pairs, 12, args.revision)
    else:
        path = OUT / "fine11.jsonl"
        done = {r["key"] for r in rows(path)}
        pending = []
        for r in witnesses().values():
            c = r["case"] | {"dt": 0.0000625}
            k = key(c, r["g"])
            if k not in done:
                pending.append({"case": c, "g": r["g"], "key": k, "parent": r["key"]})
        with ProcessPoolExecutor(6) as pool:
            batch(pool, path, pending)
