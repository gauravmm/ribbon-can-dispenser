"""Model and replay checks for fixes to the upper feed path."""

import math
import unittest
from types import SimpleNamespace
from xml.etree import ElementTree

import numpy as np
from branches17 import BASE, focused, misses, variant
from model import track_split, upper, xml
from search import design, key, sample


def vertices(g, name):
    case = sample(100325, "A", 0) | {"cad": design(g)}
    root = ElementTree.fromstring(xml(case))
    geom = root.find(f".//geom[@name='{name}']")
    mesh = root.find(f".//mesh[@name='{geom.get('mesh')}']")
    offset = np.fromstring(geom.get("pos", "0 0 0"), sep=" ")
    return (
        np.fromstring(mesh.attrib["vertex"], sep=" ").reshape(-1, 3) + offset
    ) * 1000


class Branches(unittest.TestCase):
    def test_frozen_witnesses(self):
        failures = list(misses())
        self.assertEqual(len(failures), 10)
        cases = {key(r["case"], BASE) for r in failures}
        self.assertEqual(cases, {r["key"] for r in failures})
        self.assertEqual(len(cases), 10)
        self.assertTrue({"c25004a534ec3e5052ea", "ef8394c2a778239a0509"} <= cases)
        self.assertTrue(cases <= {key(c, BASE) for c, _ in focused()})

    def test_zero_features_preserve_model(self):
        for profile in "ABC":
            c = sample(100326, profile, 5)
            self.assertEqual(
                xml(c | {"cad": design(BASE)}), xml(c | {"cad": design(variant())})
            )

    def test_ledge_matches_track_on_both_sides(self):
        g = variant(1.45, 0.8, 1)
        p = SimpleNamespace(**design(g)["params"])
        for side in [-1, 1]:
            for segment in [
                "frontsill0",
                "frontsill1",
                "frontsill2",
                "backsill0",
                "backsill1",
            ]:
                mesh = vertices(g, f"{segment}_{side}")
                self.assertAlmostEqual(min(side * mesh[:, 1]), 72, places=6)
                for x in np.unique(mesh[:, 0]):
                    top = max(mesh[mesh[:, 0] == x, 2])
                    guide = max(0, min((x - 52) / 42, (121 - x) / 27))
                    self.assertAlmostEqual(
                        top, upper(p, min(x, 353)) + 0.8 * guide, places=6
                    )

    def test_upper_rail_lead_keeps_underside_and_split(self):
        g = variant(lead=0.4)
        p = SimpleNamespace(**design(g)["params"])
        seam = track_split(p, False)
        for side in [-1, 1]:
            mesh = vertices(g, f"upperLead_{side}")
            self.assertAlmostEqual(max(mesh[:, 0]), seam + 16, places=6)
            for x, _, z in mesh:
                if x < seam + 4:
                    self.assertAlmostEqual(
                        x + z * math.tan(p.SeamAngle), p.JointBase, places=6
                    )
                gap = upper(p, x) - z
                if gap > 1:
                    self.assertAlmostEqual(
                        gap * math.cos(p.UpperSlope), p.Divider, places=6
                    )
                else:
                    self.assertAlmostEqual(gap, 0.4 * (1 - (x - seam) / 16), places=6)


class GateTests(unittest.TestCase):
    def test_failure_stops_before_held_out_draw(self):
        import tempfile
        from pathlib import Path
        from unittest.mock import patch

        import campaign17

        with (
            tempfile.TemporaryDirectory() as work,
            patch.object(campaign17, "geometry", return_value=(BASE, "example")),
            patch.object(campaign17, "ROOT", Path(work)),
            patch.object(campaign17, "score", return_value=False),
            patch.object(campaign17, "run_panel") as run,
            patch.object(campaign17, "independent") as draw,
        ):
            root = Path(work)
            for name in (
                "first.json",
                "first17.json",
                "campaign17.py",
                "run.py",
                "model.py",
                "search.py",
                "accept.py",
                "focused.py",
                "ribbon17.json",
            ):
                (root / name).write_text("{}")
            with self.assertRaisesRegex(SystemExit, "Failed stress"):
                campaign17.evaluate(root, 1)
            self.assertEqual(run.call_count, 1)
            draw.assert_not_called()
            (root / "model.py").write_text("# changed")
            with self.assertRaisesRegex(ValueError, "different candidate"):
                campaign17.evaluate(root, 1)
            self.assertEqual(run.call_count, 1)


class KeyedBuild(unittest.TestCase):
    def test_isolated_rebuild_matches_delivered_meshes(self):
        import json
        import subprocess
        import sys
        import tempfile
        from pathlib import Path

        from search import ROOT

        src = ROOT.parent / "revision17"
        with tempfile.TemporaryDirectory() as temp:
            subprocess.run(
                [sys.executable, ROOT.parent / "revision11/verify.py", "17", temp],
                check=True,
            )
            built = Path(temp) / "revision17"
            self.assertEqual(
                (src / "Dispenser.json").read_bytes(),
                (built / "Dispenser.json").read_bytes(),
            )
            snapshot = json.loads((Path(temp) / "sim/ribbon17.json").read_text())
            self.assertEqual(
                snapshot["params"],
                json.loads((ROOT / "ribbon17.json").read_text())["params"],
            )
            p = snapshot["params"]
            self.assertEqual(p["HalfLane"], 75.35)
            self.assertEqual(p["RackDepth"] + p["StopExtra"], 420)
            self.assertGreater(
                2 * (p["HalfLane"] - p["EntryInset"]) - 0.5, p["CanLength"]
            )
            for name in ("Front", "Turnaround", "StopLeft", "StopRight"):

                def facets(folder, name=name):
                    mesh = np.fromfile(
                        folder / "print" / (name + ".stl"), "3f4,(3,3)f4,u2", offset=84
                    )
                    return sorted(t.tobytes() for t in mesh["f1"])

                self.assertTrue(facets(src) == facets(built), name)


class SearchArchive(unittest.TestCase):
    def test_unique_trials_and_paired_coverage(self):
        self.check_search("Search.zip", 7, 463, 210, [(13, 6), (14, 8), (15, 3)])
        self.check_search("SearchB.zip", 8, 374, 150, [(16, 12), (17, 20), (18, 3)])

    def check_search(self, archive, campaign, size, stalls, screens):
        import json
        import zipfile
        from collections import defaultdict

        from search import ROOT, mode

        with zipfile.ZipFile(ROOT.parent / "revision17/physics" / archive) as bundle:
            self.assertIsNone(bundle.testzip())
            corpus = list(
                map(json.loads, bundle.read(f"fuzz{campaign}.jsonl").splitlines())
            )
            self.assertEqual(len(corpus), size)
            self.assertEqual(len({r["key"] for r in corpus}), len(corpus))
            self.assertEqual(sum(mode(r) != "pass" for r in corpus), stalls)
            self.assertEqual(
                {r["strategy"].split("-")[0] for r in corpus},
                {"new", "adaptive", "anchor", "carry", "regression"},
            )
            for r in corpus:
                self.assertEqual((r["g"][0], r["g"][15]), (2, 2))
                self.assertEqual(key(r["case"], r["g"]), r["key"])
            for n, count in screens:
                inputs = json.loads(bundle.read(f"panel{n}.json"))
                expected = {(key(c, []), why) for c, why in inputs}
                batches = defaultdict(list)
                for r in map(json.loads, bundle.read(f"round{n}.jsonl").splitlines()):
                    self.assertEqual(key(r["case"], r["g"]), r["key"])
                    batches[tuple(r["g"])].append((key(r["case"], []), r["parent"]))
                self.assertEqual(len(batches), count)
                for batch in batches.values():
                    self.assertCountEqual(batch, expected)
