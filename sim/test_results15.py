"""Replay archive invariants for the cleanup revision."""

import copy
import gzip
import json
import tempfile
import unittest
from pathlib import Path

from compare15 import compare, expected, save, validate


class Comparison(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        name, panel = next(expected())
        cls.name = name
        cls.wanted = dict(list(panel.items())[:2])

    def test_archive_order_and_round_trip(self):
        trials = list(self.wanted.values())
        ordered = compare(self.name, self.wanted, reversed(trials))
        self.assertEqual(ordered, trials)
        with tempfile.TemporaryDirectory() as temp:
            save({self.name: ordered}, Path(temp))
            with gzip.open(Path(temp) / f"v15-{self.name}.jsonl.gz") as stream:
                self.assertEqual(list(map(json.loads, stream)), trials)

    def test_missing_or_duplicate_case(self):
        a, b = self.wanted.values()
        for records in ([a], [a, a], [a, b, a]):
            with self.assertRaises(ValueError):
                compare(self.name, self.wanted, records)

    def test_same_pass_count_can_hide_a_regression(self):
        for field in ("snapshot", "parent", "result", "case"):
            trials = copy.deepcopy(list(self.wanted.values()))
            row = trials[0]
            if field == "result":
                row["result"]["max_skew_deg"] += 0.1
            elif field == "case":
                row["case"]["dt"] *= 2
            else:
                row[field] = "changed"
            with self.subTest(field=field), self.assertRaises(ValueError):
                compare(self.name, self.wanted, trials)


class ArchivedResults(unittest.TestCase):
    def test_every_v15_result_matches_v14(self):
        self.assertEqual(sum(map(len, validate().values())), 1149)


if __name__ == "__main__":
    unittest.main()
