"""Audit and summarize saved focused runs. Only evaluates contacts at saved poses."""

import csv
import json
import sys
from collections import Counter
from pathlib import Path
import numpy as np
import mujoco as mj
from recording import History


def load(path):
    return json.loads(path.read_text())


def summarize(root):
    cases = {}
    rows = []
    for result in csv.DictReader((root / "results.csv").open()):
        name = result["id"]
        path = root / name
        c = load(path / "case.json")
        cases[name] = c
        t = load(path / "transitions.json")
        events = load(path / "events.json")
        pickups = [i for _, e, i in events if e == "pickup"]
        assert pickups == list(range(int(result["served"])))
        assert [i for _, e, i in events if e == "insert"] == list(
            range(int(result["loaded"]))
        )
        assert t[0]["phase"] == "settle" and t[0]["status"] == "settled"
        if result["status"] == "pass":
            assert len(pickups) == c["plan"]["pickups"]
            assert int(result["loaded"]) == len(c["cans"])
        h = History(path)
        d = h.seek(len(h.times) - 1)
        m = h.model
        assert abs(d.time - float(result["seconds"])) < 0.001
        xyz = d.qpos.reshape(-1, 7)[:, :3] * 1000
        touch = set()
        for i, contact in enumerate(d.contact):
            f = np.empty(6)
            mj.mj_contactForce(m, d, i, f)
            if f[0] > 0.01:
                touch.add(tuple(sorted(m.geom(g).name for g in contact.geom)))

        def hit(a, b):
            return any(
                (x == a and y.startswith(b)) or (y == a and x.startswith(b))
                for x, y in touch
            )

        arrival = [e["arrival"] for e in t if e["phase"] == "remove"]
        row = dict(
            **result,
            dt_ms=c["dt"] * 1000,
            first_ready_s=arrival[0] if arrival else None,
            second_ready_s=arrival[1] if len(arrival) > 1 else None,
            first_response=t[1]["status"],
            final_x8=round(float(xyz[7, 0]), 2) if h.active[-1, 7] else "",
            final_z8=round(float(xyz[7, 2]), 2) if h.active[-1, 7] else "",
            stop8=int(hit("shell7", "stop_")),
            contact78=int(hit("pair6", "pair7")),
            contact89=int(hit("pair7", "pair8")),
            seam6=int(hit("shell5", "seam")),
            lip2=int(hit("shell1", "lip")),
            contacts=" ".join("/".join(p) for p in sorted(touch)),
            **c["rack"],
        )
        rows.append(row)
    for i in range(len(cases) // 3):
        a, b, c = [cases[f"{n}-{i:03}"] for n in "ABC"]
        assert (
            a["rack"] == b["rack"] == c["rack"]
            and a["cans"][:8] == b["cans"][:8] == c["cans"]
        )
        assert all(can["length"] == 140 for can in a["cans"] + b["cans"] + c["cans"])
    with (root / "audit.csv").open("w") as f:
        w = csv.DictWriter(f, fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)
    for n in "ABC":
        rr = [r for r in rows if r["id"][0] == n and not r["id"].endswith("000")]
        print(n, Counter(r["status"] for r in rr))
        for key in [
            "first_ready_s",
            "second_ready_s",
            "peak_contact_N",
            "max_skew_deg",
        ]:
            vals = [float(r[key]) for r in rr if r[key] is not None]
            if vals:
                print(
                    key, len(vals), np.round(np.percentile(vals, [0, 50, 95, 100]), 3)
                )
        print(
            "turn stop/7-8/8-9",
            Counter(
                (r["stop8"], r["contact78"], r["contact89"])
                for r in rr
                if r["status"] == "transfer_timeout"
            ),
        )
        print(
            "gap",
            [
                (r["id"], r["seam6"], r["step"])
                for r in rr
                if r["status"] == "gap_timeout"
            ],
        )
    return {r["id"]: r for r in rows}


if __name__ == "__main__":
    x, y = [summarize(Path(p)) for p in sys.argv[1:]]
    for n in "ABC":
        print(
            n,
            "changed",
            [
                (k, x[k]["status"], r["status"])
                for k, r in y.items()
                if k.startswith(n) and x[k]["status"] != r["status"]
            ],
        )
