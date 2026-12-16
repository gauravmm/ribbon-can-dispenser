"""Check measured can lengths and the clearance budget of the widened frame."""

import json
import unittest

from fit17 import cases
from search import ROOT


class MeasuredCans(unittest.TestCase):
    def test_fit(self):
        p = json.loads((ROOT / "ribbon17.json").read_text())["params"]
        self.assertEqual(
            (p["CanLength"], p["LengthTolerance"], p["CanDia"]), (146.2, 0.5, 58)
        )
        lane = 2 * p["HalfLane"]
        self.assertAlmostEqual(lane, 150.7)
        self.assertAlmostEqual(lane + 2 * p["SideWall"], 158.7)
        self.assertAlmostEqual(lane - 2 * p["EntryInset"] - 0.5 - 146.7, 0.4)
        for key, datum in (("PinY", 69.35), ("StopY", 69.35), ("BoltY", 43.35)):
            self.assertAlmostEqual(p[key], datum)

    def test_trials(self):
        records = json.loads((ROOT.parent / "revision17/Fit.json").read_text())
        self.assertEqual(len(records), 87)
        self.assertEqual(len({r["case"]["id"] for r in records}), 87)
        for case, record in zip(cases(), records, strict=True):
            self.assertEqual(record["snapshot"], case.pop("cad")["sha256"])
            self.assertEqual(case, record["case"])
            self.assertTrue(
                all(145.7 <= can["length"] <= 146.7 for can in case["cans"])
            )
            self.assertLessEqual(record["result"]["peak_mm"], 165)
            self.assertEqual(record["result"]["status"], "pass", case["id"])


class ReplayInputs(unittest.TestCase):
    def test_resizing_preserves_every_other_input(self):
        from accept import panels as historical
        from campaign17 import panels, resized

        current = dict(panels())
        for name, originals in historical():
            for (case, parent), (old, source) in zip(
                current[name], originals, strict=True
            ):
                self.assertEqual(parent, source)
                self.assertEqual({c["length"] for c in case["cans"]}, {146.2})
                self.assertEqual(resized(case, 140), old)

    def test_stress_probes_match_three_distinct_cases(self):
        from limits17 import WATCH, probes

        trials = probes()
        self.assertEqual(len(trials), 15)
        for key in WATCH:
            points = {
                (case["cans"][0]["length"], case["dt"])
                for case, parent in trials
                if parent == key
            }
            self.assertEqual(
                points,
                {
                    (length, dt)
                    for length in (145.7, 146.2, 146.7)
                    for dt in (0.000125, 0.0000625)
                }
                - {(146.2, 0.000125)},
            )

    def test_diagnostic_only_uses_retired_seeds(self):
        from replay17 import known

        cases = dict(known())
        self.assertNotIn("fresh", cases)
        self.assertFalse(
            any(
                c["seed"].startswith("720105:")
                for panel in cases.values()
                for c, _ in panel
            )
        )
        self.assertEqual(len(cases["mixed"]), 603)
        for case, _ in cases["mixed"]:
            lengths = {can["length"] for can in case["cans"]}
            self.assertTrue(case["seed"].startswith("720104:"))
            self.assertTrue(all(145.7 <= length <= 146.7 for length in lengths))
            if case["id"].endswith("-000"):
                self.assertEqual(lengths, {146.2})
            else:
                self.assertGreater(len(lengths), 1)
