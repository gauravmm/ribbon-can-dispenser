"""Monitor a single through-turn loading or dispensing experiment."""

import json

import mujoco as mj
import numpy as np


class Focus:
    def __init__(self, case):
        self.case = case
        self.plan = case["plan"]
        self.begin = self.plan["initial"]
        self.low = int(case["cad"]["params"]["LowerCount"])
        self.targets = self.plan["pickups"]
        self.n = len(case["cans"])
        self.radii = np.array([c["diameter"] / 2 for c in case["cans"]])
        self.phase = "settle"
        self.since = None
        self.start = 0
        self.times = []
        self.peak = np.zeros(self.n)
        self.force_t = np.zeros(self.n)
        self.partners = [""] * self.n
        self.skew = np.zeros(self.n)
        self.lastgap = None
        self.late = False
        self.arrival = None
        self.front_since = None
        self.largest = 0
        self.current = -1

    def sample(self, m, d, active, q, v):
        # Contact data is from the last integration substep of each 10 ms block.
        force = np.empty(6)
        for c in range(d.ncon):
            mj.mj_contactForce(m, d, c, force)
            g1, g2 = d.contact[c].geom
            for a, b in ((g1, g2), (g2, g1)):
                i = m.geom_bodyid[a] - 1
                if i >= 0 and force[0] > self.peak[i]:
                    self.peak[i] = force[0]
                    self.force_t[i] = d.time
                    self.partners[i] = m.geom(b).name
        w, b, f, g = q[:, 3:].T
        self.skew = np.maximum(
            self.skew, np.rad2deg(np.arcsin(np.clip(abs(2 * (b * f - w * g)), 0, 1)))
        )
        xyz = q[active, :3] * 1000
        r = self.radii[active]
        gaps = np.linalg.norm(np.diff(xyz, axis=0), axis=1) - r[:-1] - r[1:]
        j = int(np.argmax(gaps))
        self.lastgap = round(float(gaps[j]), 3)
        self.largest = active[j + 1]
        now = d.time
        front = active[0]
        ready = xyz[0, 0] < 42 and xyz[0, 2] < 43 and abs(v[front, 0]) < 0.04
        if ready:
            if self.front_since is None:
                self.front_since = now
            if (
                self.arrival is None
                and now - self.front_since >= self.case["hold_s"] - 1e-7
            ):
                self.arrival = round(self.front_since - self.start, 4)
        else:
            self.front_since = None
        # Count the bottom stations in FIFO order. A can in mid-turn is not seated.
        count = min(len(active), self.low)
        seated = bool(
            np.all(xyz[:count, 2] < 65) and np.all(np.diff(xyz[:count, 0]) > 0)
        )
        if count < len(active):
            seated &= bool(
                np.all(xyz[count:, 2] >= 65) and np.all(np.diff(xyz[count:, 0]) < 0)
            )
        quiet = np.max(np.linalg.norm(v[active, :3], axis=1)) < 0.04
        if ready and quiet and seated and self.lastgap <= self.plan["gap_mm"]:
            if self.since is None:
                self.since = now
            if now - self.since >= self.case["hold_s"] - 1e-7:
                if (
                    self.phase == "remove"
                    and self.arrival is not None
                    and self.arrival > 4
                ):
                    self.late = True
                self.log(now, "settled")
                return "advance"
        else:
            self.since = None
        if now - self.start >= self.case["time_limit_s"] - 1e-7:
            if self.phase == "settle":
                return "setup_timeout"
            if not ready:
                return "pickup_timeout"
            if not seated:
                return "transfer_timeout"
            if self.lastgap > self.plan["gap_mm"]:
                return "gap_timeout"
            return "motion_timeout"
        return "wait"

    def log(self, t, status):
        self.times.append(
            dict(
                phase=self.phase,
                can=self.current,
                start=round(self.start, 4),
                end=round(t, 4),
                elapsed=round(t - self.start, 4),
                arrival=self.arrival,
                status=status,
                gap_mm=self.lastgap,
                gap_can=self.largest,
            )
        )

    def reset(self, t, phase, i):
        self.phase = phase
        self.start = t
        self.current = i
        self.since = self.front_since = self.arrival = None

    def finish(self, folder, d, q, active, status):
        if status not in ("pass", "late"):
            self.log(d.time, status)
        if folder:
            (folder / "transitions.json").write_text(json.dumps(self.times, indent=2))
            rows = [
                dict(
                    can=i,
                    active=i in active,
                    peak_normal_N=round(float(self.peak[i]), 4),
                    peak_time=round(float(self.force_t[i]), 4),
                    partner=self.partners[i],
                    skew_deg=round(float(self.skew[i]), 4),
                    xyz_mm=(1000 * q[i, :3]).round(3).tolist() if i in active else None,
                )
                for i in range(self.n)
            ]
            (folder / "diagnostics.json").write_text(json.dumps(rows, indent=2))
        return dict(
            phase=self.phase,
            actions=sum(
                e["status"] == "settled" and e["phase"] != "settle" for e in self.times
            ),
            residual_gap=self.lastgap,
            gap_can=self.largest,
            peak_contact_N=round(float(self.peak.max()), 3),
        )
