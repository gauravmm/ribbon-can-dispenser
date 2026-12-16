"""Check static navigation, all chapter links and the codec of each short replay."""

import json
import subprocess
import sys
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


def check(root):
    root = root.resolve()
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
    assert len(videos) == 22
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
                    "stream=codec_name,duration",
                    "-of",
                    "json",
                    path,
                ]
            )
        )["streams"][0]
        assert stream["codec_name"] == "h264" and float(stream["duration"]) >= 4.9, path
    print(len(pages), "pages and", len(videos), "videos checked")


if __name__ == "__main__":
    check(Path(sys.argv[1]))
