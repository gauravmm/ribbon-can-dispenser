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
    assert (motion["revision"], motion["seed"]) == (17, 720104)
    cases = [("A-000", 5, 9), ("B-000", 13, 12), ("C-000", 8, 6)]
    for clip, (case, initial, final) in zip(motion["clips"], cases, strict=True):
        assert clip["id"] == case
        assert all(can[1] == 146.2 for can in clip["cans"])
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


def check_campaigns(root):
    witnesses = json.loads((root / "lineage/witnesses.json").read_text())
    motion = json.loads((root / "lineage/hero/motion.json").read_text())
    home = (root / "index.html").read_text()
    for version, panel, seed in (
        (16, "fresh", 720103),
        (17, "previous", 720104),
        (17, "mixed", 720104),
    ):
        case, status = witnesses[str(version)]
        digest = case["cad"]["sha256"]
        with zipfile.ZipFile(root / f"campaigns/v{version}/Results.zip") as bundle:
            if version == 17:
                outcome = json.loads(bundle.read("outcome.json"))
                assert outcome["accepted"] is False and outcome["holdout"] == "sealed"
                assert len(outcome["panels"]["stress"]["misses"]) == 3
                assert "fresh.jsonl" not in bundle.namelist()
                assert json.loads(bundle.read("lock.json"))["seed"] == 720105
                assert (
                    bundle.read("Trials.csv")
                    == (root / "campaigns/v17/Trials.csv").read_bytes()
                )
            trials = list(map(json.loads, bundle.open(panel + ".jsonl")))
            assert all(
                r["snapshot"] == digest and r["revision"] == version for r in trials
            )
            assert len(trials) == 603 and all(
                r["case"]["seed"].split(":")[0] == str(seed) for r in trials
            )
            scores = []
            for task in "ABC":
                rows = [r for r in trials if r["case"]["id"].startswith(task)]
                assert len(rows) == 201
                scores.append(sum(r["result"]["status"] == "pass" for r in rows) - 1)
                assert any(
                    r["case"]["id"] == task + "-000" and r["result"]["status"] == "pass"
                    for r in rows
                )
            if version == 16:
                assert scores == [197, 200, 200]
            else:
                label = (
                    "146.2 mm · replay"
                    if panel == "previous"
                    else "mixed lengths · reused"
                )
                cells = "".join(f"<td>{n}/200</td>" for n in scores)
                assert f"{label} 720104</td>{cells}<td>{sum(scores)}/600</td>" in home
                lengths = {can["length"] for r in trials for can in r["case"]["cans"]}
                if panel == "previous":
                    assert lengths == {146.2}
                else:
                    assert (
                        len(lengths) > 600
                        and min(lengths) >= 145.7
                        and max(lengths) <= 146.7
                    )
            panel = "stress"
            assert any(
                row["case"] == {k: v for k, v in case.items() if k != "cad"}
                and row["result"]["status"] == status
                for row in map(json.loads, bundle.open(panel + ".jsonl"))
            )
    with zipfile.ZipFile(root / "search/v17.zip") as bundle:
        assert (
            hashlib.sha256(bundle.read("Dispenser.sc")).hexdigest()
            == motion["snapshot"]
            == digest
        )
        assert {
            p
            for p in bundle.namelist()
            if p.startswith("print/") and p.endswith(".stl")
        } == {
            f"print/{p}.stl" for p in ("Front", "Turnaround", "StopLeft", "StopRight")
        }
        assert (
            bundle.read("Joint.html") == (root / "lineage/hero/joint.html").read_bytes()
        )
        assert (
            bundle.read("physics/Results.zip")
            == (root / "campaigns/v17/Results.zip").read_bytes()
        )
        tip = bundle.read("physics/TipReplay.json")
        assert tip == (root / "campaigns/v17/TipReplay.json").read_bytes()
        assert json.loads(tip)["snapshot"] == digest
        assert len(json.loads(bundle.read("Fit.json"))) == 87
        for part in ("Front", "Turnaround", "StopLeft", "StopRight"):
            name = f"print/{part}.stl"
            assert bundle.read(name) == (
                Path(__file__).resolve().parents[1] / "revision17" / name
            ).read_bytes()
    assert home.count("data-score=") == 10 and "three stress cases" in home
    assert "successful-v17.mp4" in home and (root / "lineage/hero/embed.html").is_file()


def check(root):
    root = root.resolve()
    check_release(root)
    check_campaigns(root)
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
    assert len(videos) == 28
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
        if path.name == "successful-v17.mp4":
            assert int(stream["nb_frames"]) == frames
        if path.name == "jams.mp4":
            assert abs(float(stream["duration"]) - 9) < 0.05
    print(len(pages), "pages and", len(videos), "videos checked")


if __name__ == "__main__":
    check(Path(sys.argv[1]))
