"""Render three successful, separate validation sequences."""

import argparse
import json
import os
import subprocess
from pathlib import Path

os.environ.setdefault("MUJOCO_GL", "egl")
from accept import ROOT, sample
from campaign17 import resized
from playback import export
from run import worker


def main():
    dest = ROOT.parent / "studies/lineage/media"
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("--revision", type=int, choices=(14, 15, 17), default=17)
    args = parser.parse_args()
    revision = args.revision
    work = args.work.resolve()
    cad = json.loads((ROOT / f"ribbon{revision}.json").read_text())
    labels = [
        "Load four onto five",
        "Remove one from thirteen",
        "Remove two from eight",
    ]
    seed, index = (720104, 0) if revision == 17 else (720102, 1)
    for profile, label in zip("ABC", labels, strict=True):
        case = sample(seed, profile, index)
        if revision == 17:
            case = resized(case)
        folder = work / case["id"]
        result = worker((case | {"cad": cad}, folder))
        assert result["status"] == "pass"
        print(profile, result["seconds"], flush=True)
        video = work / (profile + ".mp4")
        export(folder, video, fps=30, width=1024, view="side", speed=1.0)
        cmd = [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-i",
            video,
            "-vf",
            f"pad=1024:550:0:68:color=0x103b40,drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:text='v{revision}   /   {case['id']}     {label}':x=24:y=20:fontsize=23:fontcolor=white,drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:text='PASS':x=w-100:y=22:fontsize=20:fontcolor=0x9cedcb",
            "-threads",
            "3",
            "-crf",
            "18",
            work / (profile + "-titled.mp4"),
        ]
        subprocess.run(cmd, check=True)
    (work / "clips.txt").write_text("".join(f"file '{p}-titled.mp4'\n" for p in "ABC"))
    final = dest / f"successful-v{revision}.mp4"
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-f",
            "concat",
            "-i",
            work / "clips.txt",
            "-c",
            "copy",
            "-movflags",
            "+faststart",
            final,
        ],
        check=True,
    )
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-ss",
            "0.25",
            "-i",
            work / "B-titled.mp4",
            "-frames:v",
            "1",
            "-q:v",
            "2",
            final.with_suffix(".jpg"),
        ],
        check=True,
    )


if __name__ == "__main__":
    main()
