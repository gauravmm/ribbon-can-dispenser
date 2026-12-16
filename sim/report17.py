"""Audit the complete campaign against the frozen panels before packaging."""

import argparse
import csv
import hashlib
import io
import json
import zipfile
from pathlib import Path

from branches17 import BASE
from campaign17 import diagnostics, independent, panels, score
from compare15 import geometry, identity
from limits17 import WATCH, probes
from replay17 import known
from search import ROOT, key, mode, rows


def audit(source, diagnostic=False):
    lock = json.loads((source / "lock.json").read_text())
    if (lock["geometry"], lock["sha256"]) != geometry(17) or lock["seed"] != 720105:
        raise ValueError("Wrong CAD or reserved seed")
    for filename, digest in lock["inputs"].items():
        if hashlib.sha256((ROOT / filename).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Changed campaign input {filename}")
    sources = dict(known() if diagnostic else panels())
    if diagnostic:
        if (source / "fresh.jsonl").exists():
            raise ValueError("Unexpected holdout results after rejection")
        sources["limits"] = probes()
    else:
        if not (source / "fresh.jsonl").is_file():
            raise ValueError(
                "Missing independent results. Use --diagnostic for the rejected build."
            )
        sources["fresh"] = independent(720105)
    for rev in (16, 17):
        sources[f"fine{rev}"], sources[f"new{rev}"] = diagnostics(rev)
    for name, cases in sources.items():
        rev = 16 if name.endswith("16") else 17
        g, digest = geometry(rev)
        records = list(rows(source / (name + ".jsonl")))
        expected = {identity(c): (c, parent) for c, parent in cases}
        if len(expected) != len(cases):
            raise ValueError(f"Duplicate inputs in {name}")
        for r in records:
            c = r["case"]
            if (
                expected.pop(identity(c), None) != (c, r["parent"])
                or r["revision"] != rev
                or r["g"] != g
                or r["snapshot"] != digest
                or r["key"] != key(c, g)
            ):
                raise ValueError(f"Unexpected or duplicate trial in {name}")
        if expected:
            raise ValueError(f"Incomplete {name}")
        if not name.startswith(("fine", "new", "limits")):
            passed = score("validation" if name == "mixed" else name, records)
            if diagnostic and name == "stress":
                missed = {r["key"] for r in records if mode(r) != "pass"}
                if passed or missed != WATCH:
                    raise ValueError("Expected the three recorded v17 stress failures")
            if not passed and not diagnostic:
                raise ValueError(f"Failed {name}")
        yield name, sorted(records, key=lambda r: identity(r["case"]))


def save(source, diagnostic=False):
    data = dict(audit(source, diagnostic))
    dest = ROOT.parent / "revision17/physics"
    summary = {
        "revision": 17,
        "accepted": not diagnostic,
        "holdout": "sealed" if diagnostic else "evaluated",
        "panels": {},
    }
    buf = io.StringIO()
    output = csv.writer(buf, lineterminator="\n")
    output.writerow(
        [
            "panel",
            "revision",
            "seed",
            "case",
            "key",
            "input_key",
            "dt_ms",
            "status",
            "peak_mm",
            "skew_deg",
            "x",
            "z",
            "gap_mm",
        ]
    )
    for name, records in data.items():
        print(name)
        summary["panels"][name] = {
            "trials": len(records),
            "passes_including_controls": sum(mode(r) == "pass" for r in records),
            "peak_mm": max(r["result"]["peak_mm"] for r in records),
            "misses": [r["key"] for r in records if mode(r) != "pass"],
        }
        for profile in "ABC":
            h = [
                r
                for r in records
                if r["case"]["id"].startswith(profile)
                and not r["case"]["id"].endswith("-000")
            ]
            print(profile, sum(mode(r) == "pass" for r in h), len(h))
        for r in records:
            c, res = r["case"], r["result"]
            output.writerow(
                [
                    name,
                    r["revision"],
                    c["seed"],
                    c["id"],
                    r["key"],
                    key(c, []),
                    c["dt"] * 1000,
                    res["status"],
                    res["peak_mm"],
                    res["max_skew_deg"],
                    res["x"],
                    res["z"],
                    res["residual_gap"],
                ]
            )
            if mode(r) != "pass":
                print(
                    c["id"],
                    r["parent"],
                    res["status"],
                    res["x"],
                    res["z"],
                    key(c, BASE),
                )
    (dest / "Trials.csv").write_text(buf.getvalue())
    with zipfile.ZipFile(
        dest / "Results.zip", "w", compression=zipfile.ZIP_DEFLATED
    ) as z:
        for name in data:
            z.write(source / (name + ".jsonl"), name + ".jsonl")
        z.writestr("outcome.json", json.dumps(summary, indent=2))
        z.write(source / "lock.json", "lock.json")
        z.write(dest / "Trials.csv", "Trials.csv")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument(
        "--diagnostic",
        action="store_true",
        help="Archive a rejected design without a fresh sample",
    )
    args = parser.parse_args()
    save(args.folder, args.diagnostic)
