"""Compare the v15 cleanup replay to v14 and optionally archive a complete match.

Run from the repository root after accept.py --revision 15 finishes:
    sim/.venv312/bin/python sim/compare15.py "$EVAL_DIR" --archive
"""

import argparse
import gzip
import hashlib
import json
from pathlib import Path

from accept import ARCHIVE, ROOT, archive, key, panels, rows, score

SOURCES = {
    "original": ("regress4", 366),
    "validation": ("holdout720102", 603),
    "stress": ("round12", 168),
    "sensitivity": ("fineCAD14", 12),
}


def geometry(revision):
    folder = ROOT.parent / f"revision{revision}"
    digest = hashlib.sha256((folder / "Dispenser.sc").read_bytes()).hexdigest()
    if digest != json.loads((ROOT / f"ribbon{revision}.json").read_text())["sha256"]:
        raise ValueError(f"v{revision} snapshot does not match the CAD")
    return json.loads((folder / "geometry.json").read_text()), digest


def identity(case):
    # The same seed and ID can occur at multiple timesteps or with mutated inputs.
    return case["seed"], case["id"], key(case, [])


def expected():
    """Reconstruct v15 input metadata from the panels and outcomes from v14."""
    g14, digest14 = geometry(14)
    g15, digest15 = geometry(15)
    for name, cases in panels():
        source, count = SOURCES[name]
        reference = {}
        for row in archive(source):
            if row["g"] != g14:
                continue
            case = row["case"]
            uid = identity(case)
            # The round12 geometry sweep predates snapshot metadata.
            if source != "round12" and (
                row["snapshot"] != digest14 or row["revision"] != 14
            ):
                raise ValueError(f"{source} {uid} wrong v14 snapshot")
            if (
                uid in reference
                or row["key"] != key(case, g14)
                or row["result"]["id"] != case["id"]
            ):
                raise ValueError(f"{source} {uid} invalid reference")
            reference[uid] = row
        if len(reference) != count or len(cases) != count:
            raise ValueError(f"{name} expected {count} reference cases")
        wanted = {}
        for case, parent in cases:
            uid = identity(case)
            row = reference.pop(uid, None)
            if row is None or row["case"] != case:
                raise ValueError(f"{name} {uid} mismatched reference case")
            wanted[uid] = {
                "case": case,
                "parent": parent,
                "key": key(case, g15),
                "g": g15,
                "revision": 15,
                "snapshot": digest15,
                "result": row["result"],
            }
        yield name, wanted


def compare(name, wanted, records):
    """Accept shuffled execution order but reject any missing or changed field."""
    matched = {}
    for row in records:
        uid = identity(row["case"])
        if uid in matched or uid not in wanted:
            raise ValueError(f"{name} {uid} duplicate or unexpected case")
        baseline = wanted[uid]
        if row != baseline:
            for a, b in [(row["result"], baseline["result"]), (row, baseline)]:
                fields = sorted(
                    k
                    for k in set(a) | set(b)
                    if k not in a or k not in b or a[k] != b[k]
                )
                if fields:
                    raise ValueError(f"{name} {uid} changed fields {fields}")
        matched[uid] = row
    missing = wanted.keys() - matched.keys()
    if missing:
        raise ValueError(
            f"{name} missing {len(missing)} cases, including {min(missing)}"
        )
    return [matched[uid] for uid in wanted]


def validate(folder=None):
    verified = {}
    for name, wanted in expected():
        records = (
            archive("v15-" + name)
            if folder is None
            else rows(folder / (name + ".jsonl"))
        )
        trials = compare(name, wanted, records)
        if not score(name, trials):
            raise ValueError(f"{name} acceptance failed")
        verified[name] = trials
    if verified.keys() != SOURCES.keys():
        raise ValueError("Incomplete panel inventory")
    return verified


def save(verified, destination):
    for name, trials in verified.items():
        path = destination / f"v15-{name}.jsonl.gz"
        data = "".join(
            json.dumps(r, separators=(",", ":"), sort_keys=True, allow_nan=False) + "\n"
            for r in trials
        )
        path.write_bytes(gzip.compress(data.encode(), mtime=0))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "folder",
        type=Path,
        nargs="?",
        help="Raw v15 JSONL directory. Defaults to the saved v15 archives.",
    )
    parser.add_argument(
        "--archive",
        action="store_true",
        help="Save all verified panels under studies/search",
    )
    args = parser.parse_args()
    if args.archive and args.folder is None:
        parser.error("--archive requires a JSONL directory")
    verified = validate(args.folder)
    if args.archive:
        save(verified, ARCHIVE)
    print(
        sum(map(len, verified.values())), "v15 cases matched v14 on every result field"
    )


if __name__ == "__main__":
    main()
