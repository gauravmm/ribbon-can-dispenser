"""Render three successful, separate v14 validation sequences."""

import json
import os
import subprocess
import sys
from pathlib import Path

os.environ.setdefault("MUJOCO_GL", "egl")
from accept import ROOT, archive
from playback import export
from run import worker


def main():
    dest = ROOT.parent / "studies/lineage/media"
    work = Path(sys.argv[1]).resolve()
    cad = json.loads((ROOT / "ribbon14.json").read_text())
    labels = [
        "Load four onto five",
        "Remove one from thirteen",
        "Remove two from eight",
    ]
    for profile, label in zip("ABC", labels, strict=True):
        row = next(
            r for r in archive("holdout720102") if r["case"]["id"] == profile + "-001"
        )
        assert row["snapshot"] == cad["sha256"]
        folder = work / row["case"]["id"]
        result = worker((row["case"] | {"cad": cad}, folder))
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
            f"pad=1024:550:0:68:color=0x103b40,drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:text='v14   /   {profile}-001     {label}':x=24:y=20:fontsize=23:fontcolor=white,drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:text='PASS':x=w-100:y=22:fontsize=20:fontcolor=0x9cedcb",
            "-threads",
            "3",
            "-crf",
            "18",
            work / (profile + "-titled.mp4"),
        ]
        subprocess.run(cmd, check=True)
    (work / "clips.txt").write_text("".join(f"file '{p}-titled.mp4'\n" for p in "ABC"))
    final = dest / "successful-v14.mp4"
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
