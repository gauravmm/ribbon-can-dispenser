"""Rebuild the v15 WebGL replay using the Python environment in sim/."""

import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "studies/lineage/hero"
FPS = 30
sys.path.insert(0, str(ROOT / "sim"))
from accept import sample
from run import worker


def mesh(name, angle, filename):
    """Undo print orientation, preserving the actual v15 rail and joint details."""
    path = ROOT / "revision15/print" / (name + ".stl")
    triangles = np.fromfile(path, dtype="3f4,(3,3)f4,u2", offset=84)["f1"]
    c, s = np.cos(np.radians(angle)), np.sin(np.radians(angle))
    xyz = triangles.reshape(-1, 3).astype(float) @ [[c, 0, s], [0, 1, 0], [-s, 0, c]]
    xyz[:, 0] += -xyz[:, 0].min() if name == "Front" else 418 - xyz[:, 0].max()
    xyz[:, 2] -= xyz[:, 2].min()
    np.testing.assert_allclose(np.ptp(xyz, axis=0)[1:], [152, 130], atol=0.001)

    # First uint16 is vertex count, then packed XYZ, then triangle indices.
    packed = np.rint((xyz + 80) * 125)
    assert packed.min() >= 0 and packed.max() <= 65535
    vertices, indices = np.unique(packed, axis=0, return_inverse=True)
    assert len(vertices) <= 65535
    np.testing.assert_allclose(vertices[indices.ravel()] / 125 - 80, xyz, atol=0.00401)
    a, b, d = packed.reshape(-1, 3, 3).transpose(1, 0, 2)
    keep = np.any(np.cross(b - a, d - a), axis=1)
    faces = indices.reshape(-1, 3)[keep]
    data = np.concatenate(([len(vertices)], vertices.ravel(), faces.ravel()))
    (DEST / filename).write_bytes(data.astype("<u2").tobytes())
    print(name, len(vertices), "vertices,", len(faces), "faces")


def clip(case, cad, folder):
    """Use the same cases and frame selection as sim/success.py and playback.py."""
    result = worker((case | {"cad": cad}, folder))
    assert result["status"] == "pass"
    cans = [[c["diameter"] / 2, c["length"], c["end_inset"]] for c in case["cans"]]
    with np.load(folder / "history.npz") as history:
        times = history["times"]
        count = int(np.ceil(times[-1] * FPS - 1e-7)) + 1
        targets = np.minimum(np.arange(count) / FPS, times[-1])
        idx = times.searchsorted(targets - 1e-8)
        active = history["active"][idx]
        # MuJoCo integration state begins with time followed by free-joint qpos.
        states = history["states"][idx]
        np.testing.assert_allclose(states[:, 0], times[idx])
        q = states[:, 1 : 1 + 7 * len(cans)].reshape(count, len(cans), 7)
    poses = q[:, :, [0, 1, 2, 4, 5, 6, 3]].copy()
    poses[:, :, :3] = np.round(poses[:, :, :3] * 1000, 3)
    poses[:, :, 3:] = np.round(poses[:, :, 3:], 5)
    np.testing.assert_allclose(
        np.linalg.norm(poses[active][:, 3:], axis=1), 1, atol=1e-5
    )
    assert active[-1].sum() == result["loaded"] - result["served"]
    frames = [
        [
            pose.tolist() if visible else None
            for pose, visible in zip(frame, mask, strict=True)
        ]
        for frame, mask in zip(poses, active, strict=True)
    ]
    print(case["id"], count, "frames,", int(active[-1].sum()), "cans left")
    return {"id": case["id"], "cans": cans, "frames": frames}


def main():
    DEST.mkdir(exist_ok=True)
    mesh("Front", 120, "front.bin")
    mesh("Turnaround", -60, "turn.bin")
    cad = json.loads((ROOT / "sim/ribbon15.json").read_text())
    with TemporaryDirectory() as tmp:
        clips = [clip(sample(720102, p, 1), cad, Path(tmp) / p) for p in "ABC"]
    (DEST / "motion.json").write_text(
        json.dumps({"fps": FPS, "clips": clips}, separators=(",", ":"), allow_nan=False)
    )


if __name__ == "__main__":
    main()
