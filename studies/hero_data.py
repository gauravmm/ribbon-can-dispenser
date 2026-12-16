"""Rebuild the v17 WebGL replay using the Python environment in sim/."""

import hashlib
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "studies/lineage/hero"
FPS = 30
sys.path.insert(0, str(ROOT / "sim"))
from accept import sample
from campaign17 import resized
from run import worker


def export_assembly(work, cad):
    """Export the assembled parts directly so their mating datums stay aligned."""
    source = ROOT / "revision17/Dispenser.sc"
    assert hashlib.sha256(source.read_bytes()).hexdigest() == cad["sha256"]
    script = json.loads((ROOT / "revision16/assembled.json").read_text())
    # Avoid tens of thousands of subpixel triangles around the two small bores.
    for export in script:
        if export["params"]["path"].startswith("Stop"):
            export["params"]["quality"] = "standard"
    target = work / "assembly.json"
    target.write_text(json.dumps(script))
    subprocess.run(
        ["solidcraft-cli", "run", target, "--in", source, "--quiet"],
        cwd=work,
        check=True,
    )

    def part(name):
        stl = np.fromfile(work / (name + ".stl"), dtype="3f4,(3,3)f4,u2", offset=84)
        return stl["f1"].reshape(-1, 3).astype(float)

    front, rear = part("Front"), part("Turnaround")
    for side, name in [(-1, "StopLeft"), (1, "StopRight")]:
        stop = part(name)
        np.testing.assert_allclose(np.ptp(stop, axis=0), [6, 12, 23.5], atol=0.001)
        np.testing.assert_allclose(
            np.min(stop * [1, side, 1], axis=0), [-2, 63.35, 2], atol=0.001
        )
        # Keep both independent stop meshes in the existing dispenser layer.
        front = np.vstack((front, stop))
    np.testing.assert_allclose(
        np.ptp(np.vstack((front, rear)), axis=0), [420, 158.7, 130], atol=0.001
    )
    mesh(front, "front.bin")
    mesh(rear, "turn.bin")


def mesh(xyz, filename):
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
    print(filename, len(vertices), "vertices,", len(faces), "faces")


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
    cad = json.loads((ROOT / "sim/ribbon17.json").read_text())
    with TemporaryDirectory() as tmp:
        export_assembly(Path(tmp), cad)
        clips = [clip(resized(sample(720104, p, 0)), cad, Path(tmp) / p) for p in "ABC"]
    (DEST / "motion.json").write_text(
        json.dumps(
            {
                "revision": 17,
                "seed": 720104,
                "snapshot": cad["sha256"],
                "fps": FPS,
                "clips": clips,
            },
            separators=(",", ":"),
            allow_nan=False,
        )
    )


if __name__ == "__main__":
    main()
