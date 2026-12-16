"""Extend the archived Study 04 web export with the closed-wall experiment."""
import base64
import csv
import json
import sys
import zipfile
from pathlib import Path

here = Path(__file__).resolve().parent
source = Path(sys.argv[1])  # Previous public export with skew close-ups
runs = here.parent / "sim" / "runs"
media = here / "closed"
out = media / "public"
out.mkdir(exist_ok=True)
records = []
for suffix, seed in [("", 100325), ("fresh", 100326)]:
    before = runs / ("v9" + suffix)
    after = runs / ("v9closed" + suffix)
    old = {r["id"]: r for r in csv.DictReader((before / "audit.csv").open())}
    new = {r["id"]: r for r in csv.DictReader((after / "audit.csv").open())}
    assert len(old) == 183 and old.keys() == new.keys()
    for key, r in new.items():
        original = json.loads((before / key / "case.json").read_text())
        assert original["seed"].startswith(str(seed))
        assert json.loads((after / key / "case.json").read_text()) == original | {
            "closed_turnaround": True
        }
        if key.endswith("000"):
            assert r["status"] == old[key]["status"] == "pass"
        records.append([seed, key, old[key]["status"], r["status"],
                        old[key]["max_skew_deg"], r["max_skew_deg"], r["peak_mm"]])
    explorer = (after / "report.html").read_text().replace(
        "Through the turn", f"v9 · Closed walls · {seed}"
    ).replace("Ribbon / Feed trials", f"Closed walls / {seed}").replace(
        "Replay the simulated queue", "Both turnaround openings are filled. The side projection hides the walls. Replay the simulated queue"
    ).replace("'CAD  '", "'Closed walls · base CAD  '")
    (out / f"closed-{seed}.html").write_text(explorer)
with (out / "wall-comparison.csv").open("w") as f:
    writer = csv.writer(f)
    writer.writerow(["seed","trial","open_status","closed_status","open_peak_skew_deg",
                     "closed_peak_skew_deg","closed_peak_height_mm"])
    writer.writerows(records)
assert [r[:2] for r in records if r[2] != r[3]] == [[100325, "A-047"]]
assert [sum(r[3] == "pass" and r[1].startswith(k) and not r[1].endswith("000")
            for r in records) for k in "ABC"] == [116,120,118]
assert [max(float(r[i]) for r in records) for i in (4,5,6)] == [10.1,3.82,163.7]


def video(key):
    def uri(ext, mime):
        data = base64.b64encode((media / f"{key}.{ext}").read_bytes()).decode()
        return f"data:{mime};base64,{data}"
    return f'<video aria-label="{key} open and closed walls" controls playsinline muted preload="none" poster="{uri("png","image/png")}" src="{uri("mp4","video/mp4")}"></video>'


intro = """<h1>Closed walls reduce skew</h1>
<p>Filling both turnaround openings cut the largest recorded skew from <strong>10.10° to 3.82°</strong>. One more loading trial passed. Every previously successful trial still passed.</p>
<table><tr><th>v9 walls</th><th>Load</th><th>Take one</th><th>Take two</th><th>Overall</th></tr>
<tr><th>Open</th><td>115/120</td><td>120/120</td><td>118/120</td><th>353/360 · 98.1%</th></tr>
<tr class="best"><th>Closed</th><td>116/120</td><td>120/120</td><td>118/120</td><th>354/360 · 98.3%</th></tr></table>
<p>We repeated all 366 v9 trials with the same inputs, divider, slopes and lane width. All six nominal controls passed separately. A single extra pass gives little evidence of an overall reliability gain. The clearest benefit was keeping the sixth can aligned.</p>
<p><strong>Simulation only.</strong> The v9 CAD and print files still have open sidewalls. The closed model adds a flush 4 mm panel on each side from x = 312 to 394.5 mm and z = 34.5 to 87.5 mm.</p>"""
details = f"""<section id="closed"><h2>Watch can 6 at the turn</h2>
<p>These overhead replays show the same three seconds at half speed. Open walls are on the left, closed walls on the right. The angle follows the orange can. The trial peak includes every can over the full run.</p>
<h3>A-047 · Original sample · Recovered</h3>
<p>Peak skew fell from 9.84° to 1.03°. Can 6 reached the queue and all four additions settled.</p>{video("A-047")}
<h3>A-050 · Fresh sample · Later stall</h3>
<p>Peak skew fell from 10.10° to 3.27°. Cans 6 and 7 settled. Can 8 then stalled on the upper track, leaving a 167.8 mm gap at timeout.</p>{video("A-050")}
<h3>What still failed</h3>
<p>The first sample passed 179/180 randomized trials, up from 178. The fresh sample stayed at 175/180. Four loading trials timed out in the fresh sample (A-009, A-044, A-050 and A-054). Two consecutive pickups failed in C-015 in the original sample and C-047 in the fresh sample.</p>
<p>The highest can reached 163.7 mm, leaving 1.3 mm below the height limit. The simplified lower centre web showed no contact in 179,694 saved poses. Contact between samples remains possible.</p></section>"""
links = """<div class="links"><a class="print" href="#closed">Watch paired replays ↓</a>
<a href="wall-comparison.csv">Matched results CSV</a><a href="Trial-records.zip?v=closed1">All 1,464 trial records</a>
<a download href="Comparison.html">Offline comparison</a><a href="#original">Original designs &amp; files ↓</a></div>"""
for name in ("index.html", "Comparison.html"):
    page = (source / name).read_text()
    online = name == "index.html"
    start = page.index("<h1>")
    end = page.index("<section>")
    nav = page[page.index('<div class="links">'):end] if online else ""
    nav = nav.replace("Download v9 CAD &amp; print files","v9 open-wall CAD &amp; print files").replace("?v=skew1","?v=closed1")
    explorers = """<div class="links"><a href="closed-100325.html#A-047">Explore original sample · 183 trials</a>
    <a href="closed-100326.html#A-050">Explore fresh sample · 183 trials</a></div>""" if online else ""
    page = (page[:start].replace("STUDY 04","STUDY 05") + intro + (links if online else "")
            + details + explorers + '<h2 id="original">Study 04 · Original v8–v10 comparison</h2>'
            + '<p>In the original 1,098 trials, open-wall v9 and v10 tied overall. The simpler v9 left more room at the turn.</p>'
            + nav + page[end:])
    assert page.count("<video ") == 17
    (out / name).write_text(page)
with zipfile.ZipFile(source / "Trial-records.zip") as old, zipfile.ZipFile(
    out / "Trial-records.zip", "w", zipfile.ZIP_DEFLATED
) as bundle:
    for name in old.namelist():
        if name != "Comparison.html":
            bundle.writestr(name, old.read(name))
    for name in ("Comparison.html", "wall-comparison.csv"):
        bundle.write(out / name, name)
    for suffix, seed in [("",100325), ("fresh",100326)]:
        folder = "v9closed" + suffix
        bundle.write(out / f"closed-{seed}.html", folder + "/report.html")
        for name in ("audit.csv","versions.json","config.json"):
            bundle.write(runs / folder / name, folder + "/" + name)
