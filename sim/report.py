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
            if (path / "transitions.json").exists():
                c["transitions"] = read(path / "transitions.json")
                c["diagnostics"] = read(path / "diagnostics.json")
            c["events"] = read(path / "events.json")
            t = read(path / "trace.json")
            c["frames"] = [compress(frame) for frame in t]
            cases.append(c)
    template = Path(__file__).with_name("viewer.html").read_text()
    if cases and "plan" in cases[0]:
        template = template.replace(
            "A pass requires every can to settle at pickup in order.",
            "A pass requires every requested action and a settled, continuous queue after each action.",
        )
        template = (
            template[: template.index("<p>Single, partial")]
            + """<p>A adds four cans to five. B removes one from thirteen. C removes two from eight. Both removal tests wait for the entire queue to advance and settle before the next action. Gap tolerance is 5 mm. Each transition has an eight-second window. Can IDs in the input log are zero-based.</p>"""
            + template[template.index('<small id="source"') :]
        )
        template = template.replace(
            "t.id.startsWith('cycle-')&&t.result.status==='timeout_turn'",
            "t.id==='B-000'",
        )
    raw = json.dumps(cases, separators=(",", ":")).replace("<", "\\u003c")
    (root / "report.html").write_text(template.replace("/*DATA*/", raw))


if __name__ == "__main__":
    report(Path(sys.argv[1]))
