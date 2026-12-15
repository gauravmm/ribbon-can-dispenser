"""Replay a saved trial with MuJoCo Studio history. Render without stepping physics."""

import argparse
import os
import json
import subprocess
from pathlib import Path
import numpy as np


def export(
    folder,
    target,
    start=0,
    end=None,
    fps=50,
    focus=(),
    speed=1.0,
    width=960,
    view="side",
):
    import mujoco as mj
    from recording import History
    from PIL import Image, ImageDraw, ImageFont

    folder = Path(folder)
    h = History(folder)
    m = h.model
    end = min(h.times[-1], h.times[-1] if end is None else end)
    if not (0 <= start < end and fps > 0 and speed > 0):
        raise ValueError("Check duration and rate")
    height = 2 * round(width * 0.235)
    m.stat.extent = 0.52
    m.stat.center[:] = [0.21, 0, 0.08]
    m.vis.global_.offwidth = width
    m.vis.global_.offheight = height
    m.vis.quality.offsamples = 2
    m.vis.headlight.ambient[:] = [0.48, 0.48, 0.48]
    m.vis.headlight.diffuse[:] = [0.5, 0.5, 0.5]
    m.vis.headlight.specular[:] = [0.08, 0.08, 0.08]
    m.vis.rgba.haze[:] = [0.07, 0.18, 0.20, 1]
    m.vis.global_.orthographic = 1
    m.vis.global_.fovy = 24
    azimuth, elevation, fovy = {
        "side": (90, 0, 24),
        "oblique": (60, -28, 38),
        "top": (90, -90, 23),
    }[view]
    m.vis.global_.fovy = fovy
    camera = mj.MjvCamera()
    mj.mjv_defaultFreeCamera(m, camera)
    camera.azimuth, camera.elevation, camera.distance = azimuth, elevation, 0.6
    camera.lookat[:] = [0.215, 0, 0.08]
    for i in range(m.ngeom):
        g = m.geom(i)
        if g.name.startswith(("shell", "rim")):
            j = int(m.geom_bodyid[i]) - 1
            g.rgba[:] = (
                [0.99, 0.41, 0.09, 1] if j + 1 in focus else [0.39, 0.82, 0.80, 1]
            )
        elif not g.name.startswith("pair"):
            if abs(g.pos[1]) > 0.072:
                g.rgba[:] = [0.92, 0.88, 0.76, 0 if view == "side" else 0.26]
            else:
                g.rgba[:] = [0.99, 0.91, 0.74, 1]
    params = json.loads((Path(folder) / "case.json").read_text())["cad"]["params"]
    plan = json.loads((folder / "case.json").read_text()).get("plan")
    events = json.loads((Path(folder) / "events.json").read_text())

    def font(size):
        try:
            return ImageFont.truetype("DejaVuSans-Bold.ttf", size)
        except OSError:
            return ImageFont.load_default(size)

    label = font(round(width / 46))
    note = font(round(width / 64))
    cmd = [
        "ffmpeg",
        "-loglevel",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{width}x{height}",
        "-r",
        str(fps),
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-threads",
        "3",
        "-preset",
        "fast",
        "-crf",
        "20",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(target),
    ]
    opt = mj.MjvOption()
    opt.flags[mj.mjtVisFlag.mjVIS_STATIC] = 1
    with (
        mj.Renderer(m, height, width) as renderer,
        subprocess.Popen(cmd, stdin=subprocess.PIPE) as process,
    ):
        # Include the final pose once, even for a fractional end frame.
        span = (end - start) * fps / speed
        for frame in range(int(np.ceil(span - 1e-7)) + 1):
            t = min(end, start + frame * speed / fps)
            idx = min(int(h.times.searchsorted(t - 1e-8)), len(h.times) - 1)
            data = h.seek(idx)
            if view == "top":
                for j in np.flatnonzero(h.active[idx]):
                    m.geom(f"shell{j}").rgba[3] = (
                        0.52 if data.xpos[j + 1, 2] > 0.065 else 1
                    )
            renderer.update_scene(data, camera=camera, scene_option=opt)
            renderer.scene.flags[mj.mjtRndFlag.mjRND_SHADOW] = 0
            pix = renderer.render()
            pic = Image.fromarray(pix)
            pen = ImageDraw.Draw(pic)
            lens = renderer.scene.camera[0]
            k = height / (lens.frustum_top - lens.frustum_bottom)

            def xy(x, z):
                return (
                    width * 0.5 + k * (x - camera.lookat[0]),
                    height * 0.5 - k * (z - camera.lookat[2]),
                )

            if view != "side":
                # Project world-space labels through the actual renderer camera.
                right = np.cross(lens.forward, lens.up)

                def project(point):
                    delta = point - camera.lookat
                    return width / 2 + k * np.dot(
                        right, delta
                    ), height / 2 - k * np.dot(lens.up, delta)

                line = [
                    project(np.array([params["SplitAt"] / 1000, y, 0]))
                    for y in (-0.078, 0.078)
                ]
                pen.line(line, fill="#e9ceb2", width=1)
                for j in np.flatnonzero(h.active[idx]):
                    anchor = data.xpos[j + 1].copy()
                    if view == "top":
                        anchor[1] += 0.038 if anchor[2] > 0.065 else -0.038
                    pen.text(
                        project(anchor),
                        str(j + 1),
                        font=label,
                        fill="#ffffff",
                        stroke_width=2,
                        stroke_fill="#12363b",
                        anchor="mm",
                    )
                pen.text(
                    (18, 22),
                    f"{data.time:05.2f} s",
                    font=note,
                    fill="#f7e7c6",
                    anchor="lm",
                )
                pen.text(
                    (width - 18, 22),
                    f"{folder.name}   /   {view.upper()}",
                    font=note,
                    fill="#c2dada",
                    anchor="rm",
                )
                process.stdin.write(pic.tobytes())
                continue
            seam = xy(params.get("JointBase", params["SplitAt"]) / 1000, 0)[0]
            slope = np.tan(params.get("SeamAngle", 0))
            zero = xy(0, 0)[1]
            for y in range(40, height - 34, 10):
                pen.line(
                    (
                        seam + (y - zero) * slope,
                        y,
                        seam + (y + 4 - zero) * slope,
                        y + 4,
                    ),
                    fill="#748f92",
                    width=1,
                )
            pen.text(
                (seam, height - 22), "SEAM", font=note, fill="#c2dada", anchor="mm"
            )
            pen.text(
                (18, 22), f"{data.time:05.2f} s", font=note, fill="#f7e7c6", anchor="lm"
            )
            served = sum(
                1 for at, op, _ in events if op == "pickup" and at <= data.time + 1e-6
            )
            caption = f"{served} / {h.active.shape[1]} PICKED UP"
            if plan:
                caption = f"{h.active[idx].sum()} IN RACK   /   {served} REMOVED"
                pen.text(
                    (width / 2, 22), folder.name, font=note, fill="#c2dada", anchor="mm"
                )
            pen.text((width - 18, 22), caption, font=note, fill="#f7e7c6", anchor="rm")
            if folder.name == "shoulders-006":
                _, cy = xy(0, params["HeightLimit"] / 1000)
                pen.line((70, cy, width - 70, cy), fill="#ff9c6b", width=2)
                pen.text(
                    (70, cy - 11), "165 mm", font=note, fill="#ff9c6b", anchor="lm"
                )
            for j in np.flatnonzero(h.active[idx]):
                x, _, z = data.qpos[7 * j : 7 * j + 3]
                pen.text(xy(x, z), str(j + 1), font=label, fill="#09282c", anchor="mm")
                direction = data.xmat[j + 1].reshape(3, 3)[:, 0]
                u, v = xy(x + 0.021 * direction[0], z + 0.021 * direction[2])
                pen.ellipse((u - 3, v - 3, u + 3, v + 3), fill="#1c4547")
            process.stdin.write(pic.tobytes())
        process.stdin.close()
        if process.wait():
            raise RuntimeError("ffmpeg failed")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("case", type=Path)
    p.add_argument("video", type=Path)
    p.add_argument("--start", type=float, default=0)
    p.add_argument("--end", type=float)
    p.add_argument("--fps", type=int, default=50)
    p.add_argument("--speed", type=float, default=1)
    p.add_argument("--focus", nargs="+", type=int, default=[])
    p.add_argument("--view", choices=["side", "oblique", "top", "all"], default="all")
    args = p.parse_args()
    if os.name == "posix" and not os.environ.get("DISPLAY"):
        os.environ.setdefault("MUJOCO_GL", "egl")
    for view in ["side", "oblique", "top"] if args.view == "all" else [args.view]:
        output = (
            args.video
            if view == "side" or args.view != "all"
            else args.video.with_name(args.video.stem + "-" + view + args.video.suffix)
        )
        export(
            args.case,
            output,
            args.start,
            args.end,
            args.fps,
            args.focus,
            args.speed,
            view=view,
        )
