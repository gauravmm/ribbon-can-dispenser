"""Validate a locked keyed-stop candidate. Never draw fresh cases before the gates."""

import argparse
import hashlib
import json
from pathlib import Path

import mujoco
from accept import panels, run_panel, score
from branches17 import misses
from compare15 import geometry
from search import ROOT, mode, sample


def independent(seed):
    return [(sample(seed, p, i), str(seed)) for p in "ABC" for i in range(201)]


def changed_witness():
    # A-054 was the sole new standard-step miss relative to v16.
    case = sample(720102, "A", 54)
    return [(case | {"dt": case["dt"] / 2}, "validation")]


def evaluate(folder, jobs):
    folder.mkdir(exist_ok=True, parents=True)
    g, digest = geometry(17)
    cad = json.loads((ROOT / "ribbon17.json").read_text())
    lock = folder / "lock.json"
    metadata = {"revision": 17, "sha256": digest, "geometry": g, "seed": 720104}
    metadata["mujoco"] = mujoco.__version__
    metadata["inputs"] = {
        name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
        for name in [
            "first.json",
            "model.py",
            "run.py",
            "focused.py",
            "search.py",
            "accept.py",
            "ribbon17.json",
        ]
    }
    if not lock.exists():
        lock.write_text(json.dumps(metadata, indent=2))
    if json.loads(lock.read_text()) != metadata:
        raise ValueError("Campaign directory belongs to a different candidate")

    def run(name, inputs):
        return run_panel(name, inputs, cad, 17, g, folder, jobs)

    replay = dict(panels())
    for panel in ("stress", "sensitivity", "original", "validation", "retired"):
        cases = independent(720103) if panel == "retired" else replay[panel]
        if not score("validation" if panel == "retired" else panel, run(panel, cases)):
            raise SystemExit(f"Failed {panel}. Leave 720104 sealed.")
    for rev in [16, 17]:
        params, sha = geometry(rev)
        pairs = [(r["case"] | {"dt": r["case"]["dt"] / 2}, r["key"]) for r in misses()]
        results = run_panel(
            f"fine{rev}", pairs, {"sha256": sha}, rev, params, folder, jobs
        )
        print(
            f"v{rev} half step", [(r["parent"], mode(r)) for r in results], flush=True
        )
        run_panel(
            f"new{rev}", changed_witness(), {"sha256": sha}, rev, params, folder, jobs
        )
    if not score("validation", run("fresh", independent(720104))):
        raise SystemExit("Fresh gate failed. Retire seed 720104.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--jobs", type=int, default=22)
    args = parser.parse_args()
    evaluate(args.folder, args.jobs)
