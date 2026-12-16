"""Check whether v17's three stress stalls persist at the measured endpoints."""

import argparse
import json
from pathlib import Path

from accept import run_panel
from campaign17 import panels, resized
from compare15 import geometry
from search import ROOT, key

# Freeze by full input key because all three cases share seed and label.
WATCH = {"636c27225ddaef7578cd", "19a9541d41a2bb1f7ef6", "3c94c09a32519bdb309e"}


def probes():
    g, _ = geometry(17)
    matches = {key(c, g): c for c, _ in dict(panels())["stress"] if key(c, g) in WATCH}
    assert matches.keys() == WATCH
    return [
        (resized(c, length) | {"dt": c["dt"] / divisor}, parent)
        for parent, c in matches.items()
        for length in (145.7, 146.2, 146.7)
        for divisor in (1, 2)
        if (length, divisor) != (146.2, 1)
    ]


def run(folder, jobs):
    cad = json.loads((ROOT / "ribbon17.json").read_text())
    return run_panel("limits", probes(), cad, 17, geometry(17)[0], folder, jobs)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--jobs", type=int, default=6)
    args = parser.parse_args()
    run(args.folder, args.jobs)
