"""Render actual saved poses, orbiting the stalled can in a perspective cutaway."""

import argparse
import json
import os
import subprocess
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

os.environ.setdefault("MUJOCO_GL", "egl")
os.environ.setdefault("LP_NUM_THREADS", "2")
import mujoco as mj
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from recording import History


def render(job):
    folder, dest = job
    tag = folder.parent.name
    path = dest / f"v{tag}.mp4"
    poster = path.with_suffix(".jpg")
    if path.exists() and poster.exists():
        return
    h = History(folder)
    result = json.loads((folder / "result.json").read_text())
    m = h.model
    i = result["can"]
    start = {
        "1": 5,
        "1b": 12,
        "9": 0.35,
        "9c": 5.4,
        "10": 5,
        "11": 6.6,
        "14": 4.8,
        "14b": 3,
        "15": 4.8,
        "16": 0.5,
        "17": 0.5,
    }.get(tag, 0)
    end = min(
        h.times[-1],
        start + {"1": 4.8, "12": 4, "13": 5, "14": 5, "14b": 4, "15": 5}.get(tag, 3.4),
    )
    x = np.clip(result["x"], 108, 334) * 0.001
    z = np.clip(result["z"], 67, 109) * 0.001
    if tag == "1b":
        x = 0.315
    w, height = 768, 432
    m.vis.global_.offwidth = w
    m.vis.global_.offheight = height
    m.vis.global_.orthographic = 0
    m.vis.global_.fovy = 31
    m.vis.quality.offsamples = 2
    m.vis.headlight.ambient[:] = [0.51, 0.51, 0.51]
    m.vis.headlight.diffuse[:] = [0.5, 0.5, 0.5]
    m.vis.headlight.specular[:] = [0.12, 0.12, 0.12]
    m.vis.rgba.haze[:] = [0.055, 0.14, 0.17, 1]
    camera = mj.MjvCamera()
    mj.mjv_defaultFreeCamera(m, camera)
    camera.lookat[:] = [x, 0, z]
    for j in range(m.ngeom):
        g = m.geom(j)
        if g.name.startswith(("shell", "rim")):
            g.rgba[:] = (
                [1, 0.38, 0.05, 1]
                if m.geom_bodyid[j] == i + 1
                else [0.27, 0.73, 0.72, 0.78]
            )
        elif not g.name.startswith("pair"):
            alpha = (
                0.13
                if abs(g.pos[1]) > 0.071
                or g.name.startswith(("seam", "frontBrace", "end", "closed"))
                else 0.75
            )
            if g.name.startswith(("feedWeb", "upper", "nose")) and result["z"] < 90:
                alpha = 0.18
            g.rgba[:] = [0.97, 0.88, 0.68, alpha]
    font = ImageFont.truetype("DejaVuSans-Bold.ttf", 16)
    tmp = path.with_suffix(".part.mp4")
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{w}x{height}",
        "-r",
        "24",
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-threads",
        "2",
        "-preset",
        "veryfast",
        "-crf",
        "19",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(tmp),
    ]
    with (
        mj.Renderer(m, height, w) as renderer,
        subprocess.Popen(cmd, stdin=subprocess.PIPE) as process,
    ):
        for frame in range(120):
            fraction = frame / 119
            t = start + (end - start) * min(1, fraction / 0.84)
            idx = min(len(h.times) - 1, int(h.times.searchsorted(t)))
            data = h.seek(idx)
            orbit = 0.5 - 0.5 * np.cos(np.pi * fraction)
            camera.azimuth = 95 + orbit * 27 if x > 0.21 else 85 - orbit * 27
            camera.elevation = -9 - orbit * (43 if result["z"] > 95 else 19)
            camera.distance = 0.57 - 0.124 * orbit
            if tag in ("16", "17"):
                # Follow the affected can into the stall, then move overhead
                # to show its yaw relative to the two receiving rails.
                camera.lookat[:] = [
                    max(0.13, min(x, data.xpos[i + 1, 0]))
                    if h.active[idx, i]
                    else 0.13,
                    0,
                    0.12,
                ]
                camera.azimuth = 76 + 32 * orbit
                camera.elevation = -12 - 57 * orbit
                camera.distance = 0.52 - 0.14 * orbit
            renderer.update_scene(data, camera=camera)
            renderer.scene.flags[mj.mjtRndFlag.mjRND_SHADOW] = 0
            img = Image.fromarray(renderer.render())
            pen = ImageDraw.Draw(img)
            pen.rounded_rectangle((12, 12, 236, 44), 7, fill="#092b31")
            pen.text(
                (24, 28),
                f"{folder.name}   /   CAN {i + 1}   /   {data.time:.2f} s",
                font=font,
                anchor="lm",
                fill="#fff4db",
            )
            if frame == 104:
                img.save(poster, quality=89)
            process.stdin.write(img.tobytes())
        process.stdin.close()
        if process.wait():
            raise RuntimeError(tag)
    tmp.replace(path)
    print(path, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("inputs", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--jobs", type=int, default=4)
    args = p.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(args.jobs) as pool:
        list(
            pool.map(
                render,
                [
                    (f.parent, args.out)
                    for f in sorted(args.inputs.glob("*/*/result.json"))
                ],
            )
        )
