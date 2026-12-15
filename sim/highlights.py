"""Combine selected saved cases into a portable review page."""

import json
from pathlib import Path

from report import compress, read

SELECTION = [
    ("check", "cycle-002", "Turn stall after six pickups"),
    ("sweep", "cycle-000", "Nominal full cycle"),
    ("sweep", "can_only-001", "Rear escape at 14.76 s"),
    ("check", "cycle-005", "Lower seam stall"),
    ("flush", "flush_0-005", "Same inputs with a level seam"),
    ("flush", "flush_25-005", "Level seam and 111 mm stop"),
    ("small_step", "cycle-002", "Turn stall at 0.125 ms"),
    ("sweep", "cycle-002", "Turn stall at 0.5 ms"),
    ("stops", "cycle_25-002", "111 mm stop, same inputs"),
    ("small_step", "cycle-000", "Nominal inputs at 0.125 ms"),
]


def build(root):
    trials = []
    for folder, name, title in SELECTION:
        path = root / "runs" / folder / name
        case = read(path / "case.json")
        case["label"] = title
        case["path"] = str(path.relative_to(root))
        case["result"] = read(path / "result.json")
        case["events"] = read(path / "events.json")
        case["frames"] = [compress(f) for f in read(path / "trace.json")]
        trials.append(case)
    html = (root / "viewer.html").read_text()
    html = (
        html[: html.index("<h2>Outcomes")]
        + """<h2>What to look for</h2>
    <p>In the first replay, can 7 stops at the heel and can 8 perches between it and the top edge of the rear stop. The same configuration recurs at all three timesteps. Play the last few seconds before the stall to see how it forms.</p>
    <p>In the escape replay, watch can 12 climb over the rear edge just after 14 seconds. The simulation ends when its centre crosses the frame boundary. In the seam comparison, watch where can 6 comes to rest.</p>
    <p>These are selected diagnostics from 502 simulations. The 111 mm stop and aligned seam are virtual changes. Contact and end geometry remain uncalibrated.</p>
    <div hidden><table><thead id="head"></thead><tbody id="body"></tbody></table></div>
    """
        + html[html.index('<small id="source"') :]
    )
    html = html.replace("new Option(t.id+", "new Option(t.label+")
    (root / "Highlights.html").write_text(
        html.replace("/*DATA*/", json.dumps(trials, separators=(",", ":")))
    )


if __name__ == "__main__":
    build(Path(__file__).resolve().parent)
