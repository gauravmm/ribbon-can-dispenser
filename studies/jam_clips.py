"""Rebuild the homepage montage with FFmpeg (drawtext, libx264) and DejaVu Sans."""

from pathlib import Path
from subprocess import run

ROOT = Path(__file__).resolve().parent / "lineage"
OUTPUT = ROOT / "method"
# Replay stem, first frame at 24 fps, generation, observed failure
CLIPS = (
    ("v1b", 42, "v1", "Rear escape"),  # can_only-001
    ("v12", 0, "v12", "Entrance pinch"),  # B-002
    ("v13b", 0, "v13", "Seam catch"),  # C-042
)


def ffmpeg(*args):
    run(["ffmpeg", "-loglevel", "error", "-y", *args], check=True)


def main():
    OUTPUT.mkdir(exist_ok=True)
    inputs = []
    graph = []
    for i, (stem, start, version, label) in enumerate(CLIPS):
        inputs.extend(["-i", ROOT / "media" / f"{stem}.mp4"])
        graph.append(
            f"[{i}:v]trim=start_frame={start}:end_frame={start + 72},"
            "setpts=PTS-STARTPTS,"
            "drawbox=0:0:iw:64:0x103b40:fill,"
            "drawbox=0:0:100:64:0xffad66:fill,"
            rf"drawtext=font='DejaVu Sans\:style=Bold':text='{version}':"
            "fontsize=32:fontcolor=0x103b40:x=(100-tw)/2:y=(64-th)/2,"
            rf"drawtext=font='DejaVu Sans\:style=Bold':text='{label}':"
            "fontsize=34:fontcolor=white:x=124:y=(64-th)/2,"
            "drawbox=606:28:140:8:0x477274:fill,"
            f"drawbox={606 + i * 48}:28:44:8:0xffad66:fill[c{i}]"
        )
    graph.append("[c0][c1][c2]concat=n=3:v=1:a=0[out]")
    movie = OUTPUT / "jams.mp4"
    ffmpeg(
        *inputs,
        "-filter_complex",
        ";".join(graph),
        "-map",
        "[out]",
        "-an",
        "-c:v",
        "libx264",
        "-threads",
        "3",
        "-pix_fmt",
        "yuv420p",
        "-crf",
        "18",
        "-movflags",
        "+faststart",
        movie,
    )
    ffmpeg(
        "-ss", "1.7", "-i", movie, "-frames:v", "1", "-q:v", "2", OUTPUT / "jams.jpg"
    )


if __name__ == "__main__":
    main()
