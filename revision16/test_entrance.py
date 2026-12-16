"""Mismatch controls for the upper guide and the continuous sill variant."""

import json
import subprocess
import tempfile
import unittest
from pathlib import Path

if __package__:
    from .check_front import flush_sill, guide, triangles
else:
    from check_front import flush_sill, guide, triangles

HERE = Path(__file__).resolve().parent


class Entrance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = json.loads((HERE.parent / "sim/ribbon16.json").read_text())["params"]
        # Use the committed solid so a clean checkout exercises the real geometry.
        with tempfile.TemporaryDirectory() as work:
            subprocess.run(
                [
                    "solidcraft-cli",
                    "run",
                    HERE / "assembled.json",
                    "--in",
                    HERE / "Dispenser.sc",
                    "--quiet",
                ],
                cwd=work,
                check=True,
            )
            cls.parts = {
                n: triangles(Path(work) / (n + ".stl")) for n in ("Front", "Turnaround")
            }

    def test_bevel_profile(self):
        front = self.parts["Front"]
        guide(front, self.p)
        for name, value, message in [
            ("EntryCrest", 99, "loading guide"),
            ("EntryRise", 0.8, "loading guide"),
            ("EntryInset", 1.4, "entrance bevel"),
        ]:
            with (
                self.subTest(name=name),
                self.assertRaisesRegex(AssertionError, message),
            ):
                guide(front, self.p | {name: value})

    def test_old_sill_is_not_flush(self):
        with self.assertRaisesRegex(AssertionError, "flush upper sill"):
            flush_sill(self.parts, self.p)


if __name__ == "__main__":
    unittest.main()
