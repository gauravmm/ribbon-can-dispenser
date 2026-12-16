"""Replay the two measured-can height failures using their exact archived inputs."""

import hashlib
import json
import math
from concurrent.futures import ProcessPoolExecutor

import mujoco as mj
import numpy as np
from run import ROOT, make, run

SOURCE = ROOT.parent / "revision17"
WINDOW = 0.15


def cases():
    cad = json.loads((ROOT / "ribbon17.json").read_text())
    digest = hashlib.sha256((SOURCE / "Dispenser.sc").read_bytes()).hexdigest()
    assert digest == cad["sha256"]
    # Freeze the full original inputs independently of future campaign exports.
    cfg = json.loads((ROOT / "first17.json").read_text()) | {"seed": 720104}
    for task, expected in {
        "B": "5ca783b3cf1d34788bc8e6702e3a41f2f30858151b79bd42f9cb2bc795d8c645",
        "C": "86f2415304265b6c8bf1281788b5c05f82dd6374816926e55d55843d4a95bdfe",
    }.items():
        case = make(cfg, cad, task, 116)
        del case["cad"]
        case["closed_turnaround"] = True
        assert (
            hashlib.sha256(json.dumps(case, sort_keys=True).encode()).hexdigest()
            == expected
        )
        yield case | {"cad": cad}


class Monitor:
    """Measure can eight at every physics step during initial settling."""

    def __init__(self, case):
        self.can = case["cans"][7]
        self.peak_mm = self.depth_mm = self.impulse_ns = self.force_n = 0.0
        self.shell = None
        self.wrench = np.zeros(6)

    def __call__(self, model, data):
        if data.time > WINDOW + 1e-9:
            return
        if self.shell is None:
            self.shell = model.geom("shell7").id
        q = data.qpos[49:56]
        up = abs(2 * (q[5] * q[6] + q[3] * q[4]))
        top = (
            q[2] * 1000
            + (
                self.can["length"] * up
                + self.can["diameter"] * math.sqrt(max(0, 1 - up**2))
            )
            / 2
        )
        self.peak_mm = max(self.peak_mm, float(top))
        normal = 0.0
        for idx in np.flatnonzero((data.contact.geom == self.shell).any(axis=1)):
            contact = data.contact[idx]
            self.depth_mm = max(self.depth_mm, -1000 * contact.dist)
            mj.mj_contactForce(model, data, idx, self.wrench)
            normal += self.wrench[0]
        self.force_n = max(self.force_n, float(normal))
        self.impulse_ns = max(self.impulse_ns, float(normal * model.opt.timestep))


def replay(case):
    monitor = Monitor(case)
    result = run(case, observe_step=monitor)
    return {
        "case": case["id"],
        "legacy": case.get("legacy_tip", False),
        "step_ms": case["dt"] * 1000,
        "status": result["status"],
        "served": result["served"],
        "rack_peak_mm": result["peak_mm"],
        "can8_peak_mm": round(monitor.peak_mm, 5),
        "contact_depth_mm": round(monitor.depth_mm, 6),
        "normal_force_N": round(monitor.force_n, 4),
        "step_impulse_Ns": round(monitor.impulse_ns, 7),
    }


if __name__ == "__main__":
    inputs = list(cases())
    jobs = [c | {"legacy_tip": True} for c in inputs] + [
        c | {"dt": c["dt"] / k} for k in (1, 2, 4, 8) for c in inputs
    ]
    with ProcessPoolExecutor(8) as pool:
        outcomes = list(pool.map(replay, jobs))
    evidence = {
        "snapshot": inputs[0]["cad"]["sha256"],
        "mujoco": mj.__version__,
        "monitor_seconds": WINDOW,
        "inputs": "c689522 / Results.zip / mixed.jsonl / 720104",
        "code": {
            name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
            for name in ("model.py", "run.py", "tip17.py")
        },
        "results": outcomes,
    }
    print(json.dumps(outcomes, indent=2))
    (SOURCE / "physics/TipReplay.json").write_text(
        json.dumps(evidence, indent=2) + "\n"
    )
