"""Exercise short, nominal and long cans at all three lane tolerances."""

import hashlib
import json
from concurrent.futures import ProcessPoolExecutor

from run import ROOT, make, run

CONFIG = json.loads((ROOT / "first17.json").read_text())


def cases():
    cad = json.loads((ROOT / "ribbon17.json").read_text())
    path = ROOT.parent / "revision17/Dispenser.sc"
    assert hashlib.sha256(path.read_bytes()).hexdigest() == cad["sha256"]
    p = cad["params"]
    length, tolerance = p["CanLength"], p["LengthTolerance"]
    assert (length, tolerance) == (146.2, 0.5)
    for profile in "ABC":
        for size in (length - tolerance, length, length + tolerance):
            for width in (-0.5, 0, 0.5):
                cfg = CONFIG | {
                    "nominal": CONFIG["nominal"]
                    | {"length": size, "width_delta": width}
                }
                case = make(cfg, cad, profile, 0)
                case["id"] = f"{profile}-L{size:.1f}-W{width:+.1f}"
                case["closed_turnaround"] = True
                yield case
        for i in range(1, 21):
            case = make(CONFIG, cad, profile, i)
            case["closed_turnaround"] = True
            yield case


if __name__ == "__main__":
    trials = list(cases())
    with ProcessPoolExecutor(16) as pool:
        results = list(pool.map(run, trials))
    evidence = []
    for case, result in zip(trials, results, strict=True):
        cad = case.pop("cad")
        evidence.append({"snapshot": cad["sha256"], "case": case, "result": result})
        print(
            case["id"],
            case["cans"][0]["length"],
            case["rack"]["width_delta"],
            result["status"],
            result["peak_mm"],
        )
    (ROOT.parent / "revision17/Fit.json").write_text(json.dumps(evidence, indent=2))
    assert all(r["peak_mm"] <= 165 and r["status"] == "pass" for r in results)
