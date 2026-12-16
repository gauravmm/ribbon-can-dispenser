"""Complete known panels for a failed candidate without opening a holdout."""

import argparse
import json
from pathlib import Path

from accept import run_panel
from campaign17 import diagnostics, evaluate, independent, panels, score
from compare15 import geometry
from limits17 import run as run_limits
from search import ROOT


def known():
    yield from panels()
    # Reuse the retired seed to test mixed lots without claiming independence.
    yield "mixed", independent(720104)


def reproduce(folder, jobs):
    # Verify the same lock and reproduce the rejection before any diagnostics.
    try:
        evaluate(folder, jobs)
    except SystemExit as exc:
        if not str(exc).startswith("Failed stress."):
            raise
    else:
        raise ValueError("Expected the recorded stress rejection")
    cad = json.loads((ROOT / "ribbon17.json").read_text())
    for name, inputs in known():
        if name == "stress":
            continue
        print(name, flush=True)
        trials = run_panel(name, inputs, cad, 17, geometry(17)[0], folder, jobs)
        score("validation" if name == "mixed" else name, trials)
    run_limits(folder, jobs)
    for rev in (16, 17):
        g, sha = geometry(rev)
        for prefix, cases in zip(("fine", "new"), diagnostics(rev), strict=True):
            run_panel(f"{prefix}{rev}", cases, {"sha256": sha}, rev, g, folder, jobs)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--jobs", type=int, default=24)
    args = parser.parse_args()
    reproduce(args.folder, args.jobs)
