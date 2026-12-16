"""Build the cross-linked notebook. Publish only the explicit static file set."""

import argparse
import csv
import json
import re
import shutil
import subprocess
from html import escape
from pathlib import Path

here = Path(__file__).resolve().parent
root = here.parent
repo = "https://github.com/gauravmm/ribbon-can-dispenser"
old = "https://artifacts.manek.sg/82c91550-bd2e-4626-b949-d67d8964fcfe/"
skill = "skills/iterative-hardware-designs"
data = json.loads((here / "lineage/versions.json").read_text())
cases = json.loads((here / "lineage/witnesses.json").read_text())
files = []


for asset in ("rear.png", "rear-v14.png", "span.svg"):
    shutil.copyfile(root / "revision15" / asset, here / "lineage" / asset)


def page(path, title, body):
    base = "../" if "/" in path else ""
    tab = title if path == "index.html" else f"{title} · Ribbon can dispenser"
    html = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(tab)}</title><link rel="stylesheet" href="{base}lineage/style.css"></head>
<body><header><a class="brand" href="{base}index.html"><b>◉</b> Ribbon can dispenser</a><nav><a href="{base}index.html#map">Feature map</a><a href="{base}notes/index.html">Notebook</a><a href="{base}notes/skill.html">Design skill</a><a href="{repo}">GitHub ↗</a></nav></header>
<main>{body}</main><footer><a href="{base}index.html">Ribbon history</a><a href="{base}versions/v17.html">Current design · v17</a><a href="{base}notes/archive.html">Study archive</a></footer></body></html>"""
    target = here / path
    target.parent.mkdir(exist_ok=True)
    target.write_text(html + "\n")
    files.append(path)


def video(key, cap, prefix=""):
    src = prefix + "lineage/media/" + key
    return f'<figure><video controls playsinline preload="none" poster="{src}.jpg" aria-label="{escape(cap)}" src="{src}.mp4"></video><figcaption>{cap}</figcaption></figure>'


def label(k):
    return "v9 closed" if k == "9c" else "v" + k


def node(k, title, note, branch=False):
    cls = "branch" if branch else "last" if k == "17" else ""
    return f'<a class="node {cls}" href="versions/v{k}.html"><strong>{label(k)} · {title}</strong><span>{note}</span></a>'


# Each row follows one physical feature. Lateral links record alternate solutions.
graph = [
    (
        (
            "1",
            "Bridge and butt joint",
            "Seven printed parts. The low stop let a can climb out.",
        ),
        (
            "1",
            "Taller stop alone",
            "A virtual 111 mm wall still wedged in cycle 002. Dropped as a standalone fix.",
        ),
    ),
    (
        (
            "2",
            "Keys and a 118 mm stop",
            "Loading recovered. Only 30/60 single pickups passed.",
        ),
        None,
    ),
    (
        (
            "3",
            "Forward seam",
            "Two prints. Keep 58.4 mm of track before the divider tip.",
        ),
        ("3", "Rear seam", "Shorter print, only 18.8 mm before the tip. Set aside."),
    ),
    (("4", "Recessed webs", "Tie the rails together below the contact surface."), None),
    (
        (
            "5",
            "Internal joint",
            "Replace projecting tabs with pins and screws. Width fell to 152 mm.",
        ),
        None,
    ),
    (
        ("6", "Flat seat", "37/60 full-rack pickups. Retained for the slope trials."),
        (
            "7",
            "Rounded seat",
            "21/60 full-rack pickups. Dropped after the matched comparison.",
        ),
    ),
    (
        (
            "8",
            "Split slopes",
            "Speed the lower queue and ease pressure above. The heel still caught cans.",
        ),
        None,
    ),
    (
        ("9", "Steep heel", "120/120 single pickups. Prefer the simpler return."),
        (
            "10",
            "Guide and longer divider",
            "Same total as v9. Drop the bar after new load stalls. Reuse the divider in v12.",
        ),
    ),
    (
        (
            "9c",
            "Close the side openings",
            "One additional load cleared. Skew persisted, so move guidance upstream.",
        ),
        None,
    ),
    (
        (
            "11",
            "Guide the entrance",
            "Bevels and cheeks clear six old failures. Eleven new stalls appear.",
        ),
        (
            "11",
            "Large bevel and 13° heel",
            "Reject the combination. Keep the entrance concept and restore the 11.5° heel.",
        ),
    ),
    (
        (
            "12",
            "Combine guide and longer divider",
            "120/120 loads. A tight crest and the pickup brace caused new catches.",
        ),
        None,
    ),
    (
        (
            "13",
            "Clear the pickup brace",
            "359/360 original cases. Seven fresh failures point to the seam and sill.",
        ),
        (
            "13",
            "Single changes",
            "Lead-in alone 43/50. Wall recess alone 44/50. Combine both in the next screen.",
        ),
    ),
    (
        (
            "14",
            "Combine the fixes",
            "Deeper lead-in and recess reached 48/50. An earlier bevel then helped reach 597/600 on fresh inputs.",
        ),
        None,
    ),
    (
        (
            "15",
            "Final tweaks and DFM check",
            "Close rear slots, follow the ramp and give each M4 pilot a flat entry. Repeat all four simulation panels.",
        ),
        None,
    ),
    (
        (
            "16",
            "Print the stops separately",
            "A keyed foot and one screw replace each overhang. Two new stress failures prompted contact replays.",
        ),
        (
            "16",
            "Integral stops",
            "Filling the front slots joined the parts but kept the overhang. Split them for flat printing.",
        ),
    ),
    (
        (
            "17",
            "Lower the entrance guide",
            "Keep the crest at 94 mm and reduce the rise to 0.65 mm. Resizing for measured cans exposed a new jam.",
        ),
        (
            "17",
            "Move the crest forward",
            "At 86 mm the guide cleared 164/165 stress cases but only 596/600 on the validation replay. Retain the original position.",
        ),
    ),
]
flow = "".join(
    '<div class="row">'
    + node(*main)
    + (node(*alt, branch=True) if alt else "")
    + "</div>"
    for main, alt in graph
)


# Compare only numbered releases with the same 360 original randomized cases.
# Fresh validation uses other inputs and stays separate from this series.
def hero_player():
    modes = '<option value="solid">Solid</option><option value="ghost">Ghost</option><option value="hidden">Hide</option>'
    return f"""<div class="player">
<div id="fallback">{video("successful-v17", "Three successful nominal v17 simulations. Four cans load, then separate trials show one and two pickups. Seed 720104.")}</div>
<figure id="replay" hidden>
<div class="deck">
<div class="toolbar"><select id="trial" aria-label="Simulation"></select><strong>✓ PASS</strong></div>
<canvas aria-label="Rotatable 3D replay of the v17 dispenser" tabindex="0"></canvas>
<div class="toolbar"><button id="play" type="button">Play</button>
<input id="seek" type="range" min="0" step="any" value="0" aria-label="Replay time">
<output id="clock"></output>
<select id="speed" aria-label="Playback speed"><option value=".25">¼×</option><option value=".5">½×</option><option value="1" selected>1×</option><option value="2">2×</option></select>
</div></div>
<div class="layers">
<label>Cans <select id="cans">{modes}</select></label>
<label>Dispenser <select id="parts">{modes}</select></label>
<button type="button" id="reset">Reset view</button>
<button type="button" id="expand" hidden>Fullscreen</button>
</div>
<figcaption>Drag to rotate. Scroll or pinch to zoom. Three separate v17 controls from seed 720104.</figcaption>
</figure></div>
<script src="lineage/viewer.js" defer></script>
<script src="lineage/player.js" defer></script>"""


def success_plot():
    points = []
    grid = []
    marks = []

    def y(rate):
        return 175 - (rate - 93) * 18

    for rate in (94, 96, 98, 100):
        grid.append(
            f'<path d="M64 {y(rate)}H380" stroke="#c1d4cc"/><text x="54" y="{y(rate) + 5}" text-anchor="end">{rate}%</text>'
        )
    for i in range(8, 18):
        count = sum(data[str(i)][3])
        rate = 100 * count / 360
        x = 74 + (i - 8) * 33
        h = y(rate)
        points.append(f"{x},{h:.2f}")
        summary = f"v{i} · {count}/360 passed ({rate:.2f}%)"
        marks.append(f"""<a href="versions/v{i}.html" aria-label="{summary}" data-score="{summary}">
        <title>{summary}</title><rect x="{x - 16}" y="39" width="32" height="159" fill="transparent"/>
        <circle cx="{x}" cy="{h:.2f}" r="5.6" fill="#07655f" stroke="#fff" stroke-width="2"/>
        <text x="{x}" y="195" text-anchor="middle">v{i}</text></a>""")
    return f"""<figure class="method-media">
    <svg class="results-plot" viewBox="0 0 400 225" aria-label="Success by version on the original 360 randomized cases. Select a point to see the version." role="group">
    <text x="17" y="25" font-weight="700">Success rate</text>
    <path d="M223 20h35" stroke="#ac420d" stroke-dasharray="6 4" stroke-width="2.4"/><text x="265" y="25" fill="#983c12" font-weight="650">99.5% target</text>
    {"".join(grid)}
    <path d="M64 {y(99.5)} H380" stroke="#ac420d" stroke-dasharray="6 4" stroke-width="2"/>
    <polyline points="{" ".join(points)}" stroke="#07655f" stroke-width="3.5" fill="none" stroke-linejoin="round"/>
    {"".join(marks)}
    <text x="218" y="217" text-anchor="middle" font-size="13">Design generation</text>
    </svg><figcaption id="score-label">v17 · 360/360 passed (100.00%)</figcaption></figure>"""


def carousel():
    tests = [
        (
            "Can path",
            "A 58 × 146.7 mm gauge follows the upper rail, rounds the bend and exits along the lower rail in 5,010 sampled positions.",
        ),
        (
            "Entry bevel",
            "Four probes check the inlet bevel at x = 94 mm, where it rises 0.65 mm over 1.55 mm.",
        ),
        (
            "Dowel fit",
            "A 2 mm diameter, 12 mm long pin spans the rail joint inside a 2.1 mm bore.",
        ),
        (
            "M4 fit · v15",
            "v15 checks both screws. The turnaround has a Ø9 × 3.2 mm head recess and Ø4.5 mm clearance. The clearance extends 2 mm into the front on axis before a flat shoulder and a Ø3.3 mm through pilot extending 5 mm beyond the tip.",
        ),
    ]
    slides = "".join(
        f'<img src="lineage/method/test-{n}.svg" width="800" height="450" alt="{alt}" data-caption="{name}">'
        for n, (name, alt) in enumerate(tests, 1)
    )
    return f"""<figure class="method-media" id="test-carousel" role="group" aria-label="Geometry tests" aria-roledescription="carousel">
    <div class="test-strip" tabindex="0" aria-label="{len(tests)} tests. Swipe or use the arrow keys.">{slides}</div>
    <figcaption><button type="button" aria-label="Previous geometry test">←</button>
    <span aria-live="polite" aria-atomic="true">1 / {len(tests)} · {tests[0][0]}</span>
    <button type="button" aria-label="Next geometry test">→</button></figcaption></figure>"""


def measured_row(panel, label):
    with (root / "revision17/physics/Trials.csv").open() as stream:
        rows = [
            r
            for r in csv.DictReader(stream)
            if r["panel"] == panel and not r["case"].endswith("-000")
        ]
    cells = ""
    for task in ("A", "B", "C", ""):
        cases = [r for r in rows if r["case"].startswith(task)]
        count = sum(r["status"] == "pass" for r in cases)
        assert len(cases) == (200 if task else 600)
        cells += f"<td>{count}/{len(cases)}</td>"
    return f'<tr class="end"><td>v17 · {label}</td>{cells}</tr>'


def table():
    rows = ""
    for k, (title, _, __, scores, ___) in data.items():
        n = 60 if k in ("1", "2", "6", "7") else 120
        stats = (
            '<td colspan="4">Retrospective replay only</td>'
            if not scores
            else "".join(f"<td>{v}/{n}</td>" for v in [*scores])
            + f"<td>{sum(scores)}/{3 * n}</td>"
        )
        rows += f'<tr><td><a href="versions/v{k}.html">{label(k)} · {title}</a></td>{stats}</tr>'
    return f'<div class="scroll"><table><thead><tr><th>Original samples</th><th>Load</th><th>One</th><th>Two</th><th>Total</th></tr></thead><tbody>{rows}<tr class="end"><td>v14 · fresh 720102</td><td>197/200</td><td>200/200</td><td>200/200</td><td>597/600</td></tr><tr class="end"><td>v15 · replay 720102</td><td>197/200</td><td>200/200</td><td>200/200</td><td>597/600</td></tr><tr class="end"><td>v16 · fresh 720103</td><td>197/200</td><td>200/200</td><td>200/200</td><td>597/600</td></tr>{measured_row("previous", "146.2 mm · replay 720104")}{measured_row("mixed", "mixed lengths · reused 720104")}</tbody></table></div>'


page(
    "index.html",
    "Agentic CAD",
    f"""
<div class="hero"><div>
<h1>Agentic CAD</h1><p>A gravity-fed dispenser holds 13 cans in four printed parts. We released v17 for hardware testing with 146.2 ± 0.5 mm cans. It passed all 360 original trials. In <strong>three stress cases</strong>, the seventh can stalled on the upper track.</p>
<div class="buttons"><a class="btn" href="notes/skill.html">Read the design skill ↗</a><a class="btn secondary" href="search/v17.zip">Get v17 CAD + STL</a><a href="versions/v17.html">v17 · Lower loading guide</a></div></div>
{hero_player()}</div>
<section id="method" aria-labelledby="method-title">
<h2 id="method-title">How we make CAD agentic</h2>
<p>We give the agent an editable model, physical constraints and a definition of success. It can then change a dimension, test the result and use each failure to decide what to try next.</p>
<ol class="method-steps">
<li><h3>Test the geometry</h3>{carousel()}<p>Turn design rules into <a href="notes/acceptance.html">executable tests</a>. For Ribbon, the agent moves a can along a fixed path and checks the joints. The M4 gauge checks the head recess, shaft clearance and flat entry to the smaller pilot hole.</p></li>
<li><h3>Search for jams</h3>
<figure class="method-media"><video id="jams" poster="lineage/method/jams.jpg" controls muted playsinline loop preload="none" src="lineage/method/jams.mp4" aria-label="Rear escape, entrance pinch and seam catch, three seconds each"></video>
<figcaption>Three failures · 3 seconds each</figcaption></figure><p>A <a href="notes/policy.html">simulation fuzzer</a> varies geometry, friction, shelf tilt and loading angle. It samples near known jams while keeping the original cases. We aim for 40–50% failures during discovery so the agent gets plenty of examples to diagnose.</p></li>
<li><h3>Measure success</h3>{success_plot()}<p>We aim for 99.5% success, with no escapes or cans above 165 mm. The chart tracks 360 regression cases, resized for v17. A new jam in a <a href="#results">stress test</a> blocks independent validation even when the chart reaches 100%.</p></li>
</ol>
<script src="lineage/method.js" defer></script>
<p class="method-example"><strong>One fix in practice.</strong> When a can caught at the joint, the agent tested a shallow lead-in and a wall recess separately. They cleared 43 and 44 of the same 50 difficult cases. A deeper combination cleared 48 and became part of <a href="versions/v14.html">v14</a>.</p>
</section>
<section id="map"><h2>How the features evolved</h2><p>Follow the green path down to the current design. Orange branches show alternatives and why they were dropped or partly reused. Select any step for a perspective replay.</p><div class="flow">{flow}</div></section>
<section><h2>Where the cans stopped</h2><div class="clips">{video("v16", "v16 · Stress case A-168 stalled on the upper track. This helped prompt a lower entrance guide.")}{video("v17", "v17 · In stress case A-145, can seven stopped just before the bend.")}</div></section>
<section id="results"><h2>Performance by version</h2><p>The original tests load four cans onto five, remove one from thirteen or remove two from eight. Early versions used one sample of 60 per task. From v8 onward the comparison uses two samples. Controls and targeted stress cases are separate.</p>{table()}<p>The v17 panels use a retired seed. The first fixes every can at 146.2 mm. The second varies each length from 145.7 to 146.7 mm. The mixed-length replay passed 599/600. The highest sampled can across the campaign reached 163.70 mm. We accepted the <a href="notes/physics-17.html">A-145 loading jams</a> for this release. The automated stress check still fails and the fresh sample remains sealed. Check printed friction and shelf fit before relying on these numbers. The rack uses the full 420 mm depth, with just 0.543 mm of clearance on the centered insertion path.</p></section>
<div class="buttons"><a class="btn" href="notes/index.html">Explore the notebook</a><a href="notes/acceptance.html">Tests and seeded evals</a><a href="search/trials.csv">9,043 earlier trial records</a></div>""",
)

for idx, (k, (title, change, result, scores, clips)) in enumerate(data.items()):
    rev = k.rstrip("c")
    caption = ""
    if k in ("3", "4", "5"):
        caption = "<p>Retrospective diagnostic. This full-rack replay uses the CAD-derived rail and wall model with the same B-001 inputs as v6. The original study was static. External clamps, detailed ties and deflection are omitted. The model treats the v3 rails as open between supports.</p>"

    def clip(tag):
        c, status = cases[tag]
        return video(
            "v" + tag,
            f"{c['id']} · {status.replace('_', ' ')} · seed {c['seed'].split(':')[0]} · {1000 * c['dt']:g} ms.",
            "../",
        )

    extras = (
        f'<a href="../notes/assembly-{rev}.html">Assembly notes</a>'
        if rev in ("1", "2", "3", "4", "5", "14", "15", "16", "17")
        else ""
    )
    extras += (
        f'<a href="{repo}/tree/main/revision{rev}">View v{rev} files ↗</a>'
        if k != "9c"
        else '<a href="../closed/public/Comparison.html">Closed-wall study</a>'
    )
    if k in ("14", "15", "17"):
        extras += f'<a class="btn" href="../search/v{k}.zip">CAD and print files</a>'
    if k in ("16", "17"):
        extras += f'<a href="../notes/physics-{k}.html">Simulation results</a><a href="../lineage/hero/joint.html">Explore the stop joint</a>'
    dfm = ""
    if k == "15":
        dfm = """<section><h2>Checking the printed parts</h2>
<div class="clips"><figure><img src="../lineage/method/test-4.svg" alt="M4 gauge with a perpendicular shoulder inside the front block"><figcaption>The Ø4.5 mm bore extends 2 mm past the joint on axis. The Ø3.3 mm pilot leaves 14 mm for engagement and 5 mm beyond the tip.</figcaption></figure>
<figure><img src="../lineage/span.svg" alt="Old span falls below the new edge at the ramp"><figcaption>The span now meets the rail along both edges. Its end stays at 379.5 mm, just before the heel curve.</figcaption></figure></div>
<p>We checked both screw seats, probed the rear skin at 2,352 points and swept a can through 5,010 positions. The <a href="../notes/steps.html">square step check</a> reports 28 sidewall spans under 1 mm for review, including two entrance projections. The recess shoulders remain square.</p>
<p><a href="../notes/assembly-15.html">See the rear wall before and after the fix</a> · <a href="../notes/acceptance.html">Review the regression results</a></p></section>"""
    if k == "16":
        dfm = """<section><h2>How the stop fits</h2><p>The foot drops into the rail pocket with 0.2 mm clearance on each side. The pocket limits rotation around the screw. The flat inner face rests on the print bed. Check <a href="../notes/assembly-16.html#assemble-the-stops">assembly and screw fit</a> before loading the rack.</p></section>"""
    if k == "17":
        dfm = """<section><h2>Why the crest stayed at 94 mm</h2><p>An earlier crest at 86 mm cleared 164/165 stress cases but fell one pass short of the validation target. A second round of <a href="../notes/assembly-17.html">guide experiments</a> kept the original position and reduced the rise. The measured cans required a 150.7 mm lane. In the resized frame, one previously passing loading case stalled near the bend.</p><p>The 420 × 158.7 mm assembly needs room behind the closed door. The corrected divider contact model kept both pickup replays below the shelf. A centered can cleared the 165 mm shelf by 0.543 mm during insertion. Test hand access and printed friction on the physical rack.</p></section>"""
    links = "".join(
        f'<a href="v{j}.html">{label(j)} · {data[j][0]}</a>'
        for j in list(data)[max(0, idx - 1) : idx + 2]
        if j != k
    )
    page(
        f"versions/v{k}.html",
        label(k) + " · " + title,
        f"""<div class="intro"><small>Design history &nbsp; / &nbsp; {label(k)}</small><h1>{title}</h1><p>{change}</p><p>{result}</p><div class="buttons">{extras}</div></div>{dfm}
<h2>Failure replay</h2><p class="muted">Orange marks the affected can. The camera moves around recorded poses to expose depth. Clips show the onset of a failure. The eval follows the full sequence.</p>{caption}<div class="clips">{"".join(clip(t) for t in clips)}</div>
<p><a href="../index.html#results">Compare results</a> · <a href="../notes/acceptance.html">Check definitions</a></p><section><h3>Nearby revisions</h3><nav>{links}</nav></section>""",
    )

notes = {
    "skill": ("Iterative hardware designs", root / skill / "SKILL.md"),
    "example": ("Dispenser example", root / skill / "references/dispenser.md"),
    "acceptance": ("Acceptance tests and evals", here / "Acceptance.md"),
    "policy": ("Fuzzing policy", root / "sim/FUZZING.md"),
    "search": ("Campaigns and results", here / "search/README.md"),
    "simulation": ("Earlier trials and modeling assumptions", root / "sim/README.md"),
}
notes["steps"] = ("Square step inspection", root / "revision15/SquareSteps.md")
for n in (1, 2, 3, 4, 5, 14, 15):
    notes[f"assembly-{n}"] = (f"v{n} assembly", root / f"revision{n}/Assembly.md")


for n in (16, 17):
    notes[f"assembly-{n}"] = (
        f"v{n} design and assembly",
        root / f"revision{n}/README.md",
    )
    notes[f"physics-{n}"] = (
        f"v{n} simulation results",
        root / f"revision{n}/physics/Report.md",
    )


notes["tip-17"] = ("v17 divider contact replay", root / "revision17/physics/TipReplay.md")


def markdown(text):
    return subprocess.check_output(
        ["pandoc", "--from=gfm", "--to=html5", "--wrap=none"], input=text, text=True
    )


for slug, (title, src) in notes.items():
    md = re.sub(r"\A---\n.*?\n---\n", "", src.read_text(), flags=re.DOTALL)
    for a, b in {
        "../../sim/FUZZING.md": "policy.html",
        "../../../sim/FUZZING.md": "policy.html",
        "../../../studies/search/README.md": "search.html",
        "../../../studies/index.html": "../index.html",
        "references/dispenser.md": "example.html",
        "TipReplay.md": "tip-17.html",
        "TipReplay.json": "../campaigns/v17/TipReplay.json",
        "SquareSteps.md": "steps.html",
        **{a: "../lineage/" + a for a in ("rear.png", "rear-v14.png", "span.svg")},
        "v14.zip": "../search/v14.zip",
        "trials.csv": "../search/trials.csv",
        "../../revision14/detail.png": "../lineage/detail.png",
        "detail.png": "../lineage/detail.png",
    }.items():
        md = md.replace("](" + a + ")", "](" + b + ")")
    if slug.startswith(("physics-", "assembly-")) and slug.endswith(("-16", "-17")):
        revision = slug[-2:]
        for a, b in {
            "physics/Report.md": f"physics-{revision}.html",
            "Joint.html": "../lineage/hero/joint.html",
            "../revision16/Joint.html": "../lineage/hero/joint.html",
            "../revision16/README.md#assemble-the-stops": "assembly-16.html#assemble-the-stops",
            "print/": "../search/v17.zip",
            "../README.md#reproduce-the-checks": repo + "#reproduce-the-checks",
            "../README.md": "assembly-17.html",
            "../sim/FUZZING.md": "policy.html",
            "../../sim/ribbon17.json": repo + "/blob/main/sim/ribbon17.json",
            **{
                name: "../campaigns/v" + revision + "/" + Path(name).name
                for name in (
                    "Results.zip",
                    "Trials.csv",
                    "physics/Trials.csv",
                    "physics/Search.zip",
                    "physics/SearchB.zip",
                    "physics/AttemptA.zip",
                )
            },
        }.items():
            md = md.replace("](" + a + ")", "](" + b + ")")
    if slug == "simulation":
        md = re.sub(
            r"\[([^\]]+)\]\((runs/[^)]+|Highlights.html)\)", r"\1 (local export)", md
        )
    more = ""
    if slug.startswith("physics-"):
        campaign = "../campaigns/v" + slug[-2:]
        more = f'<div class="buttons"><a class="btn" href="{campaign}/Results.zip">Download simulation records</a><a href="{campaign}/Trials.csv">Trial table</a></div>'
    if slug == "acceptance":
        more = '<p>This page documents the v14 and v15 checks. See the <a href="assembly-17.html">four-part design</a> and <a href="physics-17.html">current acceptance results</a> for v17.</p>'
    if slug == "skill":
        more = f'<div class="buttons"><a class="btn" href="{repo}/tree/main/{skill}">Skill folder on GitHub ↗</a><a href="example.html">Worked example</a></div>'
    body = (
        markdown(md)
        .replace("<table>", '<div class="scroll"><table>')
        .replace("</table>", "</table></div>")
    )
    page(
        "notes/" + slug + ".html",
        title,
        f'<article><a href="index.html">Notebook</a>{more}{body}</article>',
    )
page(
    "notes/index.html",
    "Design notebook",
    """<article><small>Field notes / Ribbon</small><h1>Design notebook</h1><p>Start with the workflow, follow the experiments or look up the hardware for an earlier build.</p>"""
    + "".join(
        "<h2>"
        + heading
        + "</h2><ul>"
        + "".join(
            f'<li><a href="{slug}.html">{notes[slug][0]}</a></li>' for slug in slugs
        )
        + "</ul>"
        for heading, slugs in [
            ("Method", ["skill", "example", "acceptance", "steps", "policy"]),
            ("Experiments", ["physics-17", "tip-17", "physics-16", "search", "simulation"]),
            (
                "Assembly and print notes",
                [s for s in notes if s.startswith("assembly")],
            ),
        ]
    )
    + """<a class="btn" href="archive.html">Original reports and downloads</a></article>""",
)
page(
    "notes/archive.html",
    "Study archive",
    f'''<article><small>Evidence / Ribbon</small><h1>Study archive</h1><p>The archived reports use their original revision names. Recommendations in these pages describe the design at that time.</p>
<h2>01–02 · Diagnose the turnaround</h2><p><a href="{old}archive.html">Original study archive</a> · <a href="simulation.html">Modeling notes</a></p>
<h2>03 · Flat or rounded seat</h2><p><a href="simulation.html#study-03--flat-and-radiused-pickup">Study notes</a> · <a href="{old}study03.zip">Paired study download</a></p>
<h2>04–05 · Slopes, heel and side walls</h2><p><a href="../closed/public/Comparison.html">Comparison with 17 videos</a> · <a href="{old}study05.html">Previous public page and interactive replays</a> · <a href="../closed/public/Trial-records.zip">1,464 trial records</a></p>
<h2>06 · Guided loading and acceptance</h2><p><a href="search.html">Campaigns and decisions</a> · <a href="../search/trials.csv">9,043 trial index</a> · <a href="{repo}/tree/main/studies/search">Compressed inputs and outcomes</a> · <a href="acceptance.html">Replay criteria</a></p>
<h2>07 · Removable stops and guide experiments</h2><p><a href="physics-16.html">v16 stress results</a> · <a href="assembly-17.html">v17 search branches</a> · <a href="physics-17.html">v17 independent sample</a></p>
<p><a href="../index.html#map">Feature map and version videos</a></p></article>''',
)


def stage(dest):
    for n in (16, 17):
        campaign = dest / f"campaigns/v{n}"
        campaign.mkdir(parents=True, exist_ok=True)
        bundles = ["Results.zip", "Trials.csv"]
        if n == 17:
            bundles.extend(("TipReplay.json", "Search.zip", "SearchB.zip", "AttemptA.zip"))
        for name in bundles:
            shutil.copyfile(root / f"revision{n}/physics" / name, campaign / name)
    (dest / "lineage/hero").mkdir(parents=True, exist_ok=True)
    shutil.copyfile(root / "revision16/Joint.html", dest / "lineage/hero/joint.html")
    for item in (
        files
        + [
            "lineage/style.css",
            "lineage/method.js",
            "lineage/player.js",
            "lineage/viewer.js",
            "lineage/vendor/three-license.txt",
            "lineage/vendor/three.core.min.js",
            "lineage/vendor/three.module.min.js",
            "lineage/hero/embed.html",
            "lineage/hero/motion.json",
            "lineage/hero/front.bin",
            "lineage/hero/turn.bin",
            "lineage/method/jams.mp4",
            "lineage/method/jams.jpg",
            *(f"lineage/method/test-{i}.svg" for i in range(1, 5)),
            "lineage/detail.png",
            "lineage/witnesses.json",
            "search/v14.zip",
            "search/v15.zip",
            "search/v17.zip",
            *(
                f"search/v15-{name}.jsonl.gz"
                for name in ("original", "validation", "stress", "sensitivity")
            ),
            *(f"lineage/{a}" for a in ("rear.png", "rear-v14.png", "span.svg")),
            "search/trials.csv",
            "closed/public/Comparison.html",
            "closed/public/Trial-records.zip",
        ]
        + [
            str(p.relative_to(here))
            for p in (here / "lineage/media").iterdir()
            if p.suffix in (".mp4", ".jpg") and ".part." not in p.name
        ]
    ):
        assert not (here / item).is_symlink()
        (dest / item).parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(here / item, dest / item)
        (dest / item).chmod(0o644)
    for item in dest.rglob("*"):
        if item.is_dir():
            item.chmod(0o755)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--site", type=Path)
    args = parser.parse_args()
    if args.site:
        stage(args.site)
