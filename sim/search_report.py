"""Summarize all discovery, screen and validation results without pooling them."""

import csv
import gzip
import json
from collections import Counter
from pathlib import Path

from search import OUT, mode, rows


def summarize(folder):
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / "trials.csv").open("w") as out:
        w = csv.writer(out, lineterminator="\n")
        w.writerow(
            [
                "set",
                "seed",
                "id",
                "parent",
                "key",
                "geometry",
                "mode",
                "status",
                "loaded",
                "served",
                "x",
                "z",
                "max_skew_deg",
                "peak_mm",
                "dt",
            ]
        )
        for panel in OUT.glob("panel*.json"):
            (folder / (panel.name + ".gz")).write_bytes(
                gzip.compress(panel.read_bytes(), mtime=0)
            )
        for p in sorted(OUT.glob("*.jsonl")):
            h = list(rows(p))
            data = p.read_bytes()
            if p.stem in {"round4", "round5", "round6", "fuzz2", "fine11"}:
                data = b"".join(
                    (
                        json.dumps(r | {"exact": False}, separators=(",", ":")) + "\n"
                    ).encode()
                    for r in h
                )
            target = folder / (p.name + ".gz")
            if not target.exists() or gzip.decompress(target.read_bytes()) != data:
                target.write_bytes(gzip.compress(data, mtime=0))
            for r in h:
                c = r["case"]
                w.writerow(
                    [
                        p.stem,
                        c["seed"],
                        c["id"],
                        r["parent"],
                        r["key"],
                        r["g"],
                        mode(r),
                        *[
                            r["result"][k]
                            for k in [
                                "status",
                                "loaded",
                                "served",
                                "x",
                                "z",
                                "max_skew_deg",
                                "peak_mm",
                            ]
                        ],
                        c["dt"],
                    ]
                )
            if p.stem.startswith("fuzz"):
                print(p.stem, len(h), Counter(map(mode, h)))
                continue
            for g in sorted({tuple(r["g"]) for r in h}):
                cases = [r for r in h if tuple(r["g"]) == g]
                print(p.stem, g, len(cases), Counter(map(mode, cases)))
                for profile in "ABC":
                    group = [r for r in cases if r["case"]["id"][0] == profile]
                    controls = [r for r in group if r["case"]["id"].endswith("-000")]
                    rand = [r for r in group if r not in controls]
                    print(
                        profile,
                        sum(mode(r) == "pass" for r in rand),
                        "/",
                        len(rand),
                        "controls",
                        sum(mode(r) == "pass" for r in controls),
                        "/",
                        len(controls),
                    )


if __name__ == "__main__":
    summarize(Path(__file__).resolve().parents[1] / "studies" / "search")
