"""Recreate motion evidence with the original case and per-version contact model."""

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from run import ROOT, worker


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    cases = json.loads((ROOT.parent / "studies/lineage/witnesses.json").read_text())
    with ProcessPoolExecutor(8) as pool:
        pending = {}
        for tag, (case, status) in cases.items():
            folder = args.out / tag / case["id"]
            if not (folder / "result.json").exists():
                pending[tag] = pool.submit(worker, (case, folder))
        for f in pending.values():
            f.result()
    for tag, (case, status) in cases.items():
        folder = args.out / tag / case["id"]
        assert json.loads((folder / "case.json").read_text()) == case
        r = json.loads((folder / "result.json").read_text())
        print(tag, case["id"], status, r["status"], r["x"], r["can"], flush=True)
        assert r["status"] == status


if __name__ == "__main__":
    main()
