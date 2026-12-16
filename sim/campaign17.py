"""Validate a locked keyed-stop candidate. Never draw fresh cases before the gates."""

import argparse
import hashlib
import json
from pathlib import Path

import mujoco
from accept import panels as legacy_panels, run_panel, score as legacy_score
from run import make
from branches17 import misses
from compare15 import geometry
from search import ROOT, mode, sample


def resized(case, length=146.2):
    return case | {"cans": [can | {"length": length} for can in case["cans"]]}


def replay(seed):
    return [(resized(sample(seed, p, i)), str(seed)) for p in "ABC" for i in range(201)]


def panels():
    for name, inputs in legacy_panels():
        yield name, [(resized(c), parent) for c, parent in inputs]
    yield "retired", replay(720103)
    yield "previous", replay(720104)


def score(name, trials):
    if name in ("retired", "previous", "fresh"):
        name = "validation"
    return legacy_score(name, trials, baseline_case=lambda c: resized(c, 140))


def independent(seed):
    config = json.loads((ROOT / "first17.json").read_text()) | {"seed": seed}
    cad = json.loads((ROOT / "ribbon17.json").read_text())
    result = []
    for profile in "ABC":
        for i in range(201):
            c = make(config, cad, profile, i)
            del c["cad"]
            result.append((c | {"closed_turnaround": True}, str(seed)))
    return result


def diagnostics(rev):
    pairs = [(r["case"] | {"dt": r["case"]["dt"] / 2}, r["key"]) for r in misses()]

    def adapt(inputs):
        return [(resized(c) if rev == 17 else c, parent) for c, parent in inputs]

    return adapt(pairs), adapt(changed_witness())


def changed_witness():
    # A-054 was the sole new standard-step miss relative to v16.
    case = sample(720102, "A", 54)
    return [(case | {"dt": case["dt"] / 2}, "validation")]


def evaluate(folder, jobs):
    folder.mkdir(exist_ok=True, parents=True)
    g, digest = geometry(17)
    cad = json.loads((ROOT / "ribbon17.json").read_text())
    lock = folder / "lock.json"
    metadata = {"revision": 17, "sha256": digest, "geometry": g, "seed": 720105}
    metadata["mujoco"] = mujoco.__version__
    metadata["inputs"] = {
        name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
        for name in [
            "first.json",
            "first17.json",
            "campaign17.py",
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
    for panel in (
        "stress",
        "sensitivity",
        "original",
        "validation",
        "retired",
        "previous",
    ):
        cases = replay[panel]
        if not score(panel, run(panel, cases)):
            raise SystemExit(f"Failed {panel}. Leave 720105 sealed.")
    for rev in [16, 17]:
        params, sha = geometry(rev)
        pairs, extra = diagnostics(rev)
        results = run_panel(
            f"fine{rev}", pairs, {"sha256": sha}, rev, params, folder, jobs
        )
        print(
            f"v{rev} half step", [(r["parent"], mode(r)) for r in results], flush=True
        )
        run_panel(f"new{rev}", extra, {"sha256": sha}, rev, params, folder, jobs)
    if not score("validation", run("fresh", independent(720105))):
        raise SystemExit("Fresh gate failed. Retire seed 720105.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--jobs", type=int, default=22)
    args = parser.parse_args()
    evaluate(args.folder, args.jobs)
