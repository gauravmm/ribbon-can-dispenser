"""Build the cross-linked notebook. Publish only the explicit static file set."""

import argparse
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


def page(path, title, body):
    base = "../" if "/" in path else ""
    tab = title if path == "index.html" else f"{title} · Ribbon can dispenser"
    html = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(tab)}</title><link rel="stylesheet" href="{base}lineage/style.css"></head>
<body><header><a class="brand" href="{base}index.html"><b>◉</b> Ribbon can dispenser</a><nav><a href="{base}index.html#map">Feature map</a><a href="{base}notes/index.html">Notebook</a><a href="{base}notes/skill.html">Design skill</a><a href="{repo}">GitHub ↗</a></nav></header>
<main>{body}</main><footer><a href="{base}index.html">Ribbon history</a><a href="{base}versions/v14.html">Current design · v14</a><a href="{base}notes/archive.html">Study archive</a></footer></body></html>"""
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
    cls = "branch" if branch else "last" if k == "14" else ""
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
]
flow = "".join(
    '<div class="row">'
    + node(*main)
    + (node(*alt, branch=True) if alt else "")
    + "</div>"
    for main, alt in graph
)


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
    return f'<div class="scroll"><table><thead><tr><th>Original samples</th><th>Load</th><th>One</th><th>Two</th><th>Total</th></tr></thead><tbody>{rows}<tr class="end"><td>v14 · fresh validation</td><td>197/200</td><td>200/200</td><td>200/200</td><td>597/600</td></tr></tbody></table></div>'


page(
    "index.html",
    "Agentic CAD",
    f"""
<div class="hero"><div>
<h1>Agentic CAD</h1><p>Two printed parts guide cans down a pair of sloping tracks. Explore how the design reached <strong>597 passes in 600 fresh simulations</strong> and where it still jams.</p>
<div class="buttons"><a class="btn" href="notes/skill.html">Read the design skill ↗</a><a class="btn secondary" href="search/v14.zip">Get v14 CAD + STL</a></div></div>
{video("successful-v14", "Three successful v14 simulations. Four cans load, then separate trials show one and two pickups. Seed 720102.")}</div>
<section id="method" aria-labelledby="method-title">
<h2 id="method-title">How we make CAD agentic</h2>
<p>We give the agent an editable model, physical constraints and a definition of success. It can then change a dimension, test the result and use each failure to decide what to try next.</p>
<ol class="method-steps">
<li><h3>Test the geometry</h3><p>Turn design rules into <a href="notes/acceptance.html">executable tests</a>. For Ribbon, the agent checks that the parts fit together and moves a virtual can along a fixed path to catch interference before running physics.</p></li>
<li><h3>Search for jams</h3><p>A <a href="notes/policy.html">simulation fuzzer</a> varies geometry, friction, shelf tilt and loading angle. It samples near known jams while keeping the original cases. We aim for 40–50% failures during discovery so the agent gets plenty of examples to diagnose.</p></li>
<li><h3>Measure success</h3><p>The agent compares fixes on identical inputs, then tests the best design on fresh trials. Our target was <a href="#results">99.5% successful sequences</a> across three tasks. An escape or a can rising above 165 mm disqualifies the design.</p></li>
</ol>
<p class="method-example"><strong>One fix in practice.</strong> When a can caught at the joint, the agent tested a shallow lead-in and a wall recess separately. They cleared 43 and 44 of the same 50 difficult cases. A deeper combination cleared 48 and became part of <a href="versions/v14.html">v14</a>.</p>
</section>
<section id="map"><h2>How the features evolved</h2><p>Follow the green path down to the current design. Orange branches show alternatives and why they were dropped or partly reused. Select any step for a perspective replay.</p><div class="flow">{flow}</div></section>
<section><h2>Where the cans stopped</h2><div class="clips">{video("v13", "v13 · A skewed can meets both edges of the rear sill.")}{video("v14", "v14 · A remaining loading failure at the entrance.")}</div></section>
<section id="results"><h2>Performance by version</h2><p>The original tests load four cans onto five, remove one from thirteen or remove two from eight. Early versions used one sample of 60 per task. From v8 onward the comparison uses two samples. Controls and targeted stress cases are separate.</p>{table()}<p>All three failures in the final validation were loads. The observed 99.5% applies to this equal mix of simulated tasks. A physical prototype still needs friction, fit and shelf clearance checks.</p></section>
<div class="buttons"><a class="btn" href="notes/index.html">Explore the notebook</a><a href="notes/acceptance.html">Tests and seeded evals</a><a href="search/trials.csv">9,043 trial records</a></div>""",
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
        if rev in ("1", "2", "3", "4", "5", "14")
        else ""
    )
    extras += (
        f'<a href="{repo}/tree/main/revision{rev}">View v{rev} files ↗</a>'
        if k != "9c"
        else '<a href="../closed/public/Comparison.html">Closed-wall study</a>'
    )
    if k == "14":
        extras += '<a class="btn" href="../search/v14.zip">CAD and print files</a>'
    links = "".join(
        f'<a href="v{j}.html">{label(j)} · {data[j][0]}</a>'
        for j in list(data)[max(0, idx - 1) : idx + 2]
        if j != k
    )
    page(
        f"versions/v{k}.html",
        label(k) + " · " + title,
        f"""<div class="intro"><small>Design history &nbsp; / &nbsp; {label(k)}</small><h1>{title}</h1><p>{change}</p><p>{result}</p><div class="buttons">{extras}</div></div>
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
for n in (1, 2, 3, 4, 5, 14):
    notes[f"assembly-{n}"] = (f"v{n} assembly", root / f"revision{n}/Assembly.md")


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
        "v14.zip": "../search/v14.zip",
        "trials.csv": "../search/trials.csv",
        "../../revision14/detail.png": "../lineage/detail.png",
        "detail.png": "../lineage/detail.png",
    }.items():
        md = md.replace("](" + a + ")", "](" + b + ")")
    if slug == "simulation":
        md = re.sub(
            r"\[([^\]]+)\]\((runs/[^)]+|Highlights.html)\)", r"\1 (local export)", md
        )
    more = ""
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
            ("Method", ["skill", "example", "acceptance", "policy"]),
            ("Experiments", ["search", "simulation"]),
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
<p><a href="../index.html#map">Feature map and version videos</a></p></article>''',
)


def stage(dest):
    for item in (
        files
        + [
            "lineage/style.css",
            "lineage/detail.png",
            "lineage/witnesses.json",
            "search/v14.zip",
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
