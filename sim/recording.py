"""Portable MuJoCo integration states plus the external queue membership."""

import hashlib
from pathlib import Path

import mujoco as mj
import numpy as np

SPEC = mj.mjtState.mjSTATE_INTEGRATION


class Recorder:
    def __init__(self, model):
        self.model = model
        self.frames = []
        self.visible = []
        self.times = []

    def capture(self, data, active):
        state = np.empty(mj.mj_stateSize(self.model, SPEC))
        mj.mj_getState(self.model, data, state, SPEC)
        # Multiple placements at one instant form one displayed pose.
        if self.times and self.times[-1] == data.time:
            self.frames.pop()
            self.times.pop()
            self.visible.pop()
        self.times.append(data.time)
        self.frames.append(state)
        self.visible.append([i in active for i in range(self.model.nq // 7)])

    def save(self, folder):
        digest = hashlib.sha256((folder / "model.xml").read_bytes()).hexdigest()
        np.savez_compressed(
            folder / "history.npz",
            times=self.times,
            states=self.frames,
            active=self.visible,
            spec=int(SPEC),
            model_sha256=digest,
            version=mj.__version__,
        )


class History:
    """Persist all states on disk and scrub through a bounded MuJoCo Studio history."""

    def __init__(self, folder):
        from mujoco.studio import sim, ux

        self.folder = Path(folder)
        xml = (self.folder / "model.xml").read_bytes()
        self.model = mj.MjModel.from_xml_string(xml.decode())
        self.data = mj.MjData(self.model)
        with np.load(self.folder / "history.npz", allow_pickle=False) as f:
            if str(f["model_sha256"]) != hashlib.sha256(xml).hexdigest():
                raise ValueError("History belongs to another MJCF file")
            if str(f["version"]) != mj.__version__ or int(f["spec"]) != int(SPEC):
                raise ValueError("Use the MuJoCo version recorded in history.npz")
            self.times, self.states, self.active = f["times"], f["states"], f["active"]
        self.history = sim.SimHistory()
        self.ui = ux.UxState()
        self.start = self.end = 0

    def seek(self, index):
        from mujoco.studio import ux

        if not 0 <= index < len(self.times):
            raise IndexError(index)
        h, m, d = self.history, self.model, self.data
        if not self.start <= index < self.end:
            self.start = index
            mj.mj_setState(m, d, self.states[index], SPEC)
            ux.reset_history(h, self.ui, m, d)
            self.end = min(len(self.times), index + h.capacity())
            for state in self.states[index + 1 : self.end]:
                mj.mj_setState(m, d, state, SPEC)
                ux.record_history(h, self.ui, m, d)
        ux.load_history_frame(h, m, d, index - self.end + 1)
        mj.mj_forward(m, d)
        if abs(d.time - self.times[index]) > 1e-9:
            raise RuntimeError("Studio history time mismatch")
        return d
