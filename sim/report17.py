"""Audit the complete campaign against the frozen panels before packaging."""

import csv
import io
import sys
import zipfile
from pathlib import Path

from accept import panels, score
from branches17 import BASE, misses
from campaign17 import changed_witness, independent
from compare15 import geometry, identity
from search import ROOT, key, mode, rows


def audit(source):
    sources = dict(panels())
    sources["retired"] = independent(720103)
    sources["fresh"] = independent(720104)
    pairs = [(r["case"] | {"dt": r["case"]["dt"] / 2}, r["key"]) for r in misses()]
    sources.update(
        fine16=pairs, fine17=pairs, new16=changed_witness(), new17=changed_witness()
    )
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
        if not name.startswith(("fine", "new")):
            passed = score(
                "validation" if name in ("fresh", "retired") else name, records
            )
            if not passed:
                raise ValueError(f"Failed {name}")
        yield name, sorted(records, key=lambda r: identity(r["case"]))


def save(source):
    data = dict(audit(source))
    dest = ROOT.parent / "revision17/physics"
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
        z.write(source / "lock.json", "lock.json")
        z.write(dest / "Trials.csv", "Trials.csv")


if __name__ == "__main__":
    save(Path(sys.argv[1]))
