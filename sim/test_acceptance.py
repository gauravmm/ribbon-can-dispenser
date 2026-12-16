"""Build in isolation, check the delivered CAD and bind each eval to its inputs."""

import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

import numpy as np
from accept import ARCHIVE, archive, panels, score
from search import ROOT, key, mode

REPO = ROOT.parent
SOURCE = REPO / "revision14"
SNAP = json.loads((ROOT / "ribbon14.json").read_text())


class Geometry(unittest.TestCase):
    def test_dimensions_and_loading_clearances(self):
        p = SNAP["params"]
        self.assertEqual(
            (p["RackDepth"], 2 * p["HalfLane"], p["HeightLimit"]), (418, 144, 165)
        )
        self.assertEqual((p["LowerCount"], p["UpperCount"]), (7, 6))
        self.assertEqual((p["CanDia"], p["CanLength"]), (58, 140))
        self.assertTrue(
            p["FeedInset"]
            < p["EntryStart"]
            < p["EntryCrest"]
            < p["EntryEnd"]
            < p["SplitAt"]
        )
        self.assertGreater(p["EntryRise"], 0)
        # Narrowest production tolerance in first.json. Check both guiding surfaces.
        for feature in ("EntryInset", "MouthInset"):
            self.assertGreater(p[feature], 0)
            self.assertGreater(2 * (p["HalfLane"] - p[feature]) - 0.5, p["CanLength"])
        self.assertGreater(p["LeadDepth"], 0)
        self.assertGreater(p["RampZ"], p["BaseRise"])
        for name in ("ReturnRelief", "PickupRelief", "FeedRelief"):
            self.assertGreaterEqual(p["SideWall"] - p[name], p["WebMin"])
        self.assertGreater(p["RackDepth"] - p["EndWall"] - p["NoseX"], p["CanDia"])

    def test_revision_inventory(self):
        for n in range(1, 17):
            with self.subTest(revision=n):
                src = REPO / f"revision{n}"
                snapshot = json.loads((ROOT / f"ribbon{n}.json").read_text())
                self.assertEqual(
                    snapshot["sha256"],
                    hashlib.sha256((src / "Dispenser.sc").read_bytes()).hexdigest(),
                )
                self.assertEqual(len(snapshot["positions"]), 13)
                self.assertTrue(json.loads((src / "Dispenser.json").read_text()))
                pieces = list((src / "print").glob("*.stl"))
                self.assertEqual(len(pieces), 7 if n < 3 else (4 if n == 16 else 2))
                for piece in pieces:
                    with piece.open("rb") as stream:
                        stream.seek(80)
                        count = int.from_bytes(stream.read(4), "little")
                    self.assertGreater(count, 0)
                    self.assertEqual(piece.stat().st_size, 84 + 50 * count)

    def test_release(self):
        self.assertEqual(
            hashlib.sha256((SOURCE / "Dispenser.sc").read_bytes()).hexdigest(),
            SNAP["sha256"],
        )
        with zipfile.ZipFile(ARCHIVE / "v14.zip") as bundle:
            for f in (
                "Dispenser.json",
                "Dispenser.sc",
                "geometry.json",
                "print/Front.stl",
                "print/Turnaround.stl",
            ):
                self.assertEqual(
                    hashlib.sha256(bundle.read(f)).digest(),
                    hashlib.sha256((SOURCE / f).read_bytes()).digest(),
                )
        subprocess.run(
            [sys.executable, REPO / "revision3/check.py", SOURCE / "print"], check=True
        )

    def test_rebuild_and_fixed_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(
                [sys.executable, REPO / "revision11/verify.py", "14", tmp], check=True
            )
            rebuilt = Path(tmp) / SOURCE.name
            self.assertEqual(
                (rebuilt / "Dispenser.json").read_bytes(),
                (SOURCE / "Dispenser.json").read_bytes(),
            )
            copy = json.loads((Path(tmp) / "sim/ribbon14.json").read_text())
            self.assertEqual(copy["params"], SNAP["params"])
            np.testing.assert_allclose(
                copy["positions"], SNAP["positions"], atol=1e-8, rtol=0
            )
            for name in ("Front", "Turnaround"):
                # Compare facets irrespective of exporter headers and traversal order.
                def facets(folder, name=name):
                    mesh = np.fromfile(
                        folder / f"print/{name}.stl", dtype="3f4,(3,3)f4,u2", offset=84
                    )["f1"]
                    return sorted(t.tobytes() for t in mesh)

                self.assertTrue(facets(rebuilt) == facets(SOURCE), name)


class Corpus(unittest.TestCase):
    def test_eval_gates(self):
        # A missing control, a new stall or an unsafe trajectory cannot be
        # hidden by a high mean. Use real archived input records.
        trials = list(archive("holdout720102"))
        self.assertTrue(score("validation", trials))
        self.assertFalse(score("validation", trials[:-1]))
        row = next(
            r
            for r in trials
            if mode(r) == "pass" and not r["case"]["id"].endswith("-000")
        )
        row["result"]["status"] = "gap_timeout"
        self.assertFalse(score("validation", trials))
        row["result"].update(status="pass", peak_mm=165.01)
        self.assertFalse(score("validation", trials))
        stress = list(archive("fineCAD14"))
        self.assertTrue(score("sensitivity", stress))
        for r in stress:
            r["result"]["status"] = "pass"
        stress[0]["result"]["status"] = "transfer_timeout"
        self.assertFalse(score("sensitivity", stress))

    def test_inputs_and_prior_failures(self):
        p = dict(panels())
        for name, source, n in (
            ("original", "regress4", 366),
            ("validation", "holdout720102", 603),
            ("stress", "round12", 168),
            ("sensitivity", "fineCAD14", 12),
        ):
            g = json.loads((SOURCE / "geometry.json").read_text())
            self.assertEqual(len(p[name]), n)

            def identity(c):
                return c["seed"], c["id"], key(c, [])

            self.assertCountEqual(
                [identity(c) for c, _ in p[name]],
                [identity(r["case"]) for r in archive(source) if r["g"] == g],
            )
        stress = {key(c, []) for c, _ in p["stress"]}
        for source in ("regress1", "regress2", "regress3", "holdout720101"):
            for r in archive(source):
                if mode(r) != "pass":
                    self.assertIn(key(r["case"], []), stress)
