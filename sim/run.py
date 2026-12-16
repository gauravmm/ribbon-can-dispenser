import argparse
import csv
import json
import random
import sys
from concurrent.futures import ProcessPoolExecutor
from math import cos, radians, sin
from pathlib import Path
from types import SimpleNamespace

import mujoco as mj
import numpy as np
from focused import Focus
from model import lower, track_split, upper, xml
from recording import Recorder

ROOT = Path(__file__).resolve().parent
PER_CAN = {
    "end_inset",
    "diameter",
    "length",
    "mass_g",
    "offset",
    "yaw_deg",
    "push_m_s",
    "drop",
}


def make(cfg, cad, name, k):
    spec = cfg["profiles"][name]
    keys = set(cfg["nominal"])
    unknown = (
        set(cfg["ranges"]) | set(spec.get("set", {})) | set(spec.get("vary", []))
    ) - keys
    if unknown:
        raise ValueError(f"Unknown variation keys: {sorted(unknown)}")
    if spec["mode"] == "packed" and spec["count"] > len(cad["positions"]):
        raise ValueError("Packed profile exceeds the CAD reference count")
    seed = f"{cfg['seed']}:{spec.get('pair', name)}:{k}"
    rng = random.Random(seed)

    def sample(key):
        if key in spec.get("set", {}):
            if k and key in cfg["ranges"]:
                rng.random()
            return spec["set"][key]
        if k and key in cfg["ranges"]:
            val = rng.uniform(*cfg["ranges"][key])
            if key in spec.get("vary", cfg["ranges"]):
                return val
        return cfg["nominal"][key]

    rack = {key: sample(key) for key in sorted(cfg["nominal"].keys() - PER_CAN)}
    cans = [{key: sample(key) for key in sorted(PER_CAN)} for i in range(spec["count"])]
    return dict(
        **({"plan": spec["plan"]} if "plan" in spec else {}),
        id=f"{name}-{k:03}",
        seed=seed,
        mode=spec["mode"],
        rack=rack,
        cans=cans,
        cad=cad,
        **{
            key: cfg[key] for key in ["dt", "time_limit_s", "hold_s", "load_interval_s"]
        },
    )


def run(case, folder=None, *, observe_step=None):
    p = SimpleNamespace(**case["cad"]["params"])
    a = case["rack"]
    model = xml(case)
    m = mj.MjModel.from_xml_string(model)
    d = mj.MjData(m)
    q = d.qpos.reshape(-1, 7)
    v = d.qvel.reshape(-1, 6)
    cans = case["cans"]
    n = len(cans)
    focus = Focus(case) if "plan" in case else None
    packed = case["mode"] == "packed"
    events = []
    trace = []
    recorder = Recorder(m) if folder else None
    active = []
    loaded = served = 0
    entry = case["cad"]["positions"][-1][0] + a["entry_delta"]
    timeout = case["time_limit_s"]
    next_load = 0
    ready_since = None
    deadline = timeout
    worst = 0
    max_height = 0
    max_skew = 0

    def emit(event, i):
        events.append([round(d.time, 5), event, i])

    def insert(i, packed=packed):
        c = cans[i]
        r = c["diameter"] / 2
        x = case["cad"]["positions"][i][0] if packed else entry
        is_low = packed and i < p.LowerCount
        z = (lower(p, x) if is_low else upper(p, x)) + r / cos(
            (
                p.HeelSlope
                if hasattr(p, "RampStart") and x > p.RampStart
                else p.LowerSlope
            )
            if is_low
            else p.UpperSlope
        )
        if x >= track_split(p, is_low):
            shift = a["step"] + abs(a["twist"])
            if hasattr(p, "SeamAngle") and x - track_split(p, is_low) < 5:
                shift = max(
                    0, shift
                )  # Straddles both halves, start above the higher edge.
            if hasattr(p, "KeyGap"):
                shift = min(p.KeyGap, max(-p.KeyGap, shift))
            z += shift
        yaw = 0 if packed else radians(c["yaw_deg"])
        q[i, :3] = (
            np.array([x, c["offset"], z + (0.15 if packed else c["drop"])]) * 0.001
        )
        q[i, 3:] = [cos(yaw / 2), 0, 0, sin(yaw / 2)]
        v[i] = 0
        if not packed:
            v[i, 0] = c["push_m_s"]
        # Reject insertion at the candidate pose if any contact would start in penetration.
        mj.mj_forward(m, d)
        for contact in d.contact:
            if i + 1 in m.geom_bodyid[contact.geom] and contact.dist < -1e-7:
                q[i, :3] = [i, 0, -1]
                v[i] = 0
                return False
        active.append(i)
        emit("insert", i)
        if recorder:
            recorder.capture(d, active)
        return True

    def finish(status, i=-1):
        movement = ""
        gap_x = ""
        if active and trace:
            # Largest gap in the FIFO sequence often points to where the train separated.
            old = {
                j: np.array(xyz[:3]) * 1000
                for j, *xyz in trace[max(0, len(trace) - 34)][1]
            }
            movement = round(
                max(
                    (
                        float(np.linalg.norm(q[j, :3] * 1000 - old[j]))
                        for j in active
                        if j in old
                    ),
                    default=0,
                ),
                2,
            )
            prev = np.array([0.03, 0, 0.033])
            best = 0
            for j in active:
                dist = float(np.linalg.norm(q[j, :3] - prev))
                if dist > best:
                    gap_x = round(float(q[j, 0] * 1000), 2)
                    best = dist
                prev = q[j, :3]
        if folder:
            folder.mkdir(exist_ok=True, parents=True)
            (folder / "case.json").write_text(json.dumps(case, indent=2))
            (folder / "model.xml").write_text(model)
            recorder.capture(d, active)
            recorder.save(folder)
            (folder / "events.json").write_text(json.dumps(events))
            (folder / "trace.json").write_text(json.dumps(trace, separators=(",", ":")))
        if i >= 0:
            w, b, f, g = q[i, 3:]
            skew = round(
                float(np.degrees(np.arcsin(np.clip(2 * (b * f - w * g), -1, 1)))), 2
            )
        else:
            skew = ""
        pos = (q[i, :3] * 1000).round(2).tolist() if i >= 0 else [""] * 3
        return {
            **(focus.finish(folder, d, q, active, status) if focus else {}),
            "id": case["id"],
            "status": status,
            "loaded": loaded,
            "served": served,
            "seconds": round(d.time, 3),
            "last_motion_mm": movement,
            "gap_x": gap_x,
            "can": i,
            "skew_deg": skew,
            "max_skew_deg": round(float(max_skew), 2),
            "x": pos[0],
            "y": pos[1],
            "z": pos[2],
            "peak_mm": round(max_height, 2),
            "penetration_mm": round(worst, 3),
        }

    if packed:
        if n > len(case["cad"]["positions"]):
            return finish("invalid_start")
        for i in range(focus.begin if focus else n):
            if not insert(i):
                return finish("invalid_start")
            loaded += 1
    batch = max(1, round(0.01 / case["dt"]))
    tick = 0
    while served < n:
        if d.time > (2 * n + 1) * timeout:
            return finish("invalid")
        if not focus and loaded < n and d.time >= next_load:
            if insert(loaded):
                loaded += 1
                next_load = d.time + case["load_interval_s"]
                deadline = d.time + timeout
            elif d.time > deadline:
                return finish("entry_blocked", max(0, loaded - 1))
        if observe_step is None:
            mj.mj_step(m, d, nstep=batch)
        else:
            # Keep the scoring cadence unchanged while inspecting short impacts.
            for _ in range(batch):
                mj.mj_step(m, d)
                observe_step(m, d)
        tick += 1
        if d.warning.number.any() or not np.isfinite(q).all():
            return finish("invalid")
        if d.ncon:
            worst = max(worst, -1000 * d.contact.dist.min())
        if recorder:
            recorder.capture(d, active)
        if tick % 3 == 1:
            trace.append(
                [round(d.time, 4), [[i, *q[i].round(7).tolist()] for i in active]]
            )
        for i in active:
            x, y, z = q[i, :3] * 1000
            c = cans[i]
            w, b, f, g = q[i, 3:]
            max_skew = max(
                max_skew, np.degrees(np.arcsin(min(1, abs(2 * (b * f - w * g)))))
            )
            up = abs(2 * (f * g + w * b))
            top = (
                z
                + c["length"] / 2 * up
                + c["diameter"] / 2 * max(0, 1 - up * up) ** 0.5
            )
            max_height = max(max_height, top)
            if x < 0 or x > p.RackDepth or z < 0 or abs(y) > p.HalfLane:
                return finish("escape", i)
            if top > p.HeightLimit:
                return finish("overheight", i)
        if focus:
            signal = focus.sample(m, d, active, q, v)
            if signal == "wait":
                continue
            if signal != "advance":
                return finish(
                    signal, active[0] if signal == "pickup_timeout" else focus.largest
                )
            if loaded < n:
                if not insert(loaded, packed=False):
                    return finish("entry_blocked", active[-1])
                focus.reset(d.time, "add", loaded)
                loaded += 1
            elif served < focus.targets:
                i = active.pop(0)
                emit("pickup", i)
                q[i, :3] = [i, 0, -1]
                v[i] = 0
                if recorder:
                    recorder.capture(d, active)
                served += 1
                focus.reset(d.time, "remove", i)
            else:
                return finish("late" if focus.late else "pass")
            continue
        if loaded < n:
            continue
        i = active[0]
        x, y, z = q[i, :3] * 1000
        if x < 42 and z < 43 and abs(v[i, 0]) < 0.04:
            if ready_since is None:
                ready_since = d.time
            if d.time - ready_since >= case["hold_s"]:
                emit("pickup", i)
                active.pop(0)
                q[i, :3] = [i, 0, -1]
                v[i] = 0
                if recorder:
                    recorder.capture(d, active)
                served += 1
                ready_since = None
                deadline = d.time + timeout
        else:
            ready_since = None
        if served < n and d.time > deadline:
            region = "turn" if x > p.NoseX - 4 else ("upper" if z > 80 else "lower")
            return finish("timeout_" + region, i)
    return finish("pass")


def worker(pair):
    case, path = pair
    result = run(case, path)
    (path / "result.json").write_text(json.dumps(result, indent=2))
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cad", type=Path, default=ROOT / "ribbon1.json")
    parser.add_argument("--config", type=Path, default=ROOT / "cases.json")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument(
        "--samples",
        type=int,
        default=5,
        help="random cases per profile in addition to nominal",
    )
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--profiles", nargs="+")
    parser.add_argument("--replay", type=Path, help="a saved case.json")
    parser.add_argument("--dt", type=float)
    parser.add_argument("--seed", type=int)
    parser.add_argument("--closed-turnaround", action="store_true")
    args = parser.parse_args()
    if args.samples < 0 or args.jobs < 1:
        parser.error("Use nonnegative samples and positive jobs")
    if args.replay:
        cases = [json.loads(args.replay.read_text())]
    else:
        cfg = json.loads(args.config.read_text())
        cad = json.loads(args.cad.read_text())
        if args.seed is not None:
            cfg["seed"] = args.seed
        cases = [
            make(cfg, cad, name, k)
            for name in args.profiles or cfg["profiles"]
            for k in range(args.samples + 1)
        ]
    if not cases or len({c["id"] for c in cases}) != len(cases):
        parser.error("Choose distinct profiles")
    for case in cases:
        if args.closed_turnaround:
            case["closed_turnaround"] = True
        if args.dt is not None:
            case["dt"] = args.dt
        if not (
            0 < case["dt"] <= 0.001
            and case["mode"] in ("packed", "load")
            and case["cans"]
            and case["load_interval_s"] < case["time_limit_s"]
            and case["hold_s"] < case["time_limit_s"]
        ):
            parser.error("Check timestep, mode, count, load interval and timeout")
        if Path(case["id"]).name != case["id"] or case["id"] in (".", "..", ""):
            parser.error("Unsafe case name")
        if not (
            0 <= case["load_interval_s"]
            and 0 <= case["hold_s"]
            and case["time_limit_s"] > 0
        ):
            parser.error("Bad timing")
        for c in case["cans"]:
            if min(c["mass_g"], c["length"], c["diameter"]) <= 0:
                parser.error("Invalid can dimensions or mass")
    args.out.mkdir(parents=True, exist_ok=False)
    if not args.replay:
        (args.out / "config.json").write_text(json.dumps(cfg, indent=2))
    (args.out / "versions.json").write_text(
        json.dumps(
            {"mujoco": mj.__version__, "numpy": np.__version__, "python": sys.version}
        )
    )
    with (
        ProcessPoolExecutor(max_workers=args.jobs) as pool,
        (args.out / "results.csv").open("w") as f,
    ):
        for i, row in enumerate(
            pool.map(worker, [(c, args.out / c["id"]) for c in cases])
        ):
            if not i:
                writer = csv.DictWriter(f, fieldnames=row.keys())
                writer.writeheader()
            writer.writerow(row)
            f.flush()
            print(row["id"], row["status"], row["served"], flush=True)
    from report import report

    report(args.out)


if __name__ == "__main__":
    main()
