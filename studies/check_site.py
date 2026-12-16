"""Check static navigation, all chapter links and the codec of each short replay."""

import gzip
import hashlib
import json
import struct
import subprocess
import sys
import zipfile
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit


class Doc(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.ids = set()
        self.paths = []
        self.feed(path.read_text())

    def handle_starttag(self, tag, attrs):
        for k, v in attrs:
            if k == "href" and v:
                assert not urlsplit(v).path.lower().endswith(".mp4"), v
            if k == "id":
                self.ids.add(v)
            if k in ("src", "href", "poster") and v and not urlsplit(v).scheme:
                self.paths.append(urlsplit(v))


def check_player(root):
    lineage = root / "lineage"
    for name in ("three.core.min.js", "three.module.min.js", "three-license.txt"):
        assert (lineage / "vendor" / name).stat().st_size > 0
    for name in ("front", "turn"):
        mesh = (lineage / "hero" / f"{name}.bin").read_bytes()
        count = struct.unpack_from("<H", mesh)[0]
        indices = mesh[2 + 6 * count :]
        assert indices and len(indices) % 6 == 0
        assert all(i < count for (i,) in struct.iter_unpack("<H", indices))
    motion = json.loads((lineage / "hero/motion.json").read_text())
    assert motion["fps"] == 30
    cases = [("A-001", 5, 9), ("B-001", 13, 12), ("C-001", 8, 6)]
    for clip, (case, initial, final) in zip(motion["clips"], cases, strict=True):
        assert clip["id"] == case
        frames = clip["frames"]
        assert sum(map(bool, frames[0])) == initial
        assert sum(map(bool, frames[-1])) == final
        for frame in frames:
            assert len(frame) == len(clip["cans"])
            for pose in frame:
                if pose is not None:
                    assert len(pose) == 7
                    assert abs(sum(q * q for q in pose[3:]) - 1) < 0.0001
    return sum(len(c["frames"]) for c in motion["clips"])


def check_release(root):
    with zipfile.ZipFile(root / "search/v15.zip") as bundle:
        digest = hashlib.sha256(bundle.read("Dispenser.sc")).hexdigest()
    witness = json.loads((root / "lineage/witnesses.json").read_text())["15"][0]
    assert witness["cad"]["sha256"] == digest
    for panel, count in (
        ("original", 366),
        ("validation", 603),
        ("stress", 168),
        ("sensitivity", 12),
    ):
        with gzip.open(root / f"search/v15-{panel}.jsonl.gz") as stream:
            records = list(map(json.loads, stream))
        assert len(records) == count
        assert all(r["snapshot"] == digest and r["revision"] == 15 for r in records)
        if panel in ("original", "validation"):
            totals = [
                sum(
                    r["result"]["status"] == "pass"
                    for r in records
                    if r["case"]["id"].startswith(task)
                    and not r["case"]["id"].endswith("-000")
                )
                for task in "ABC"
            ]
            assert totals == ([120] * 3 if panel == "original" else [197, 200, 200]), (
                totals
            )


def check(root):
    root = root.resolve()
    check_release(root)
    frames = check_player(root)
    pages = {p: Doc(p) for p in root.rglob("*.html")}
    for path, doc in pages.items():
        for link in doc.paths:
            dest = (path.parent / link.path).resolve() if link.path else path
            assert dest.is_relative_to(root) and dest.is_file(), (path, link)
            if link.fragment:
                assert link.fragment in pages[dest].ids, (path, link)
    for k in json.loads((Path(__file__).parent / "lineage/versions.json").read_text()):
        assert (root / f"versions/v{k}.html") in pages
        assert any(
            u.path.endswith(".mp4") for u in pages[root / f"versions/v{k}.html"].paths
        )
    videos = list(root.rglob("*.mp4"))
    assert len(videos) == 25
    for path in videos:
        stream = json.loads(
            subprocess.check_output(
                [
                    "ffprobe",
                    "-v",
                    "error",
                    "-select_streams",
                    "v:0",
                    "-show_entries",
                    "stream=codec_name,duration,nb_frames",
                    "-of",
                    "json",
                    path,
                ]
            )
        )["streams"][0]
        assert stream["codec_name"] == "h264" and float(stream["duration"]) >= 4.9, path
        if path.name == "successful-v15.mp4":
            assert int(stream["nb_frames"]) == frames
        if path.name == "jams.mp4":
            assert abs(float(stream["duration"]) - 9) < 0.05
    print(len(pages), "pages and", len(videos), "videos checked")


if __name__ == "__main__":
    check(Path(sys.argv[1]))
