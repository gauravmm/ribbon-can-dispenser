"""Build a portable, self-contained run explorer with side and plan projections."""

import csv
import json
import sys
from pathlib import Path


def read(path):
    return json.loads(path.read_text())


def compress(frame):
    t, bodies = frame
    return [
        t,
        [
            [
                i,
                round(x * 1000, 2),
                round(y * 1000, 2),
                round(z * 1000, 2),
                round(2 * (b * f - w * g), 5),
                round(2 * (f * g + w * b), 5),
            ]
            for i, x, y, z, w, b, f, g in bodies
        ],
    ]


def report(root):
    cases = []
    with (root / "results.csv").open() as f:
        for row in csv.DictReader(f):
            path = root / row["id"]
            c = read(path / "case.json")
            c["result"] = row
            c["events"] = read(path / "events.json")
            t = read(path / "trace.json")
            c["frames"] = [compress(frame) for frame in t]
            cases.append(c)
    template = Path(__file__).with_name("viewer.html").read_text()
    raw = json.dumps(cases, separators=(",", ":")).replace("<", "\\u003c")
    (root / "report.html").write_text(template.replace("/*DATA*/", raw))


if __name__ == "__main__":
    report(Path(sys.argv[1]))
