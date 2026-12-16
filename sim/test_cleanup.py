"""Rebuild v15 and prove the previous slots are detected."""

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from run import ROOT

repo = ROOT.parent
source = repo / "revision15"
spec = importlib.util.spec_from_file_location(
    "check_cleanup", source / "check_cleanup.py"
)
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


class Cleanup(unittest.TestCase):
    def test_original_slots_and_span_detected(self):
        with tempfile.TemporaryDirectory() as work:
            subprocess.run(
                [
                    "solidcraft-cli",
                    "run",
                    repo / "revision9/assembled.json",
                    "--in",
                    repo / "revision14/Dispenser.sc",
                ],
                cwd=work,
                check=True,
                stdout=subprocess.DEVNULL,
            )
            old = audit.triangles(Path(work) / "Turnaround.stl")
            with self.assertRaisesRegex(AssertionError, "rear slot"):
                audit.rear_skin(old)
            params = json.loads((ROOT / "ribbon14.json").read_text())["params"]
            with self.assertRaisesRegex(AssertionError, "lower span profile"):
                audit.lower_span(old, params)

    def test_no_slots_and_through_joint(self):
        with tempfile.TemporaryDirectory() as work:
            subprocess.run(
                [sys.executable, repo / "revision11/verify.py", "15", work], check=True
            )
            output = Path(work) / "revision15"
            self.assertEqual(
                (output / "Dispenser.json").read_bytes(),
                (source / "Dispenser.json").read_bytes(),
            )
            for name in ("Front", "Turnaround"):
                f = Path("print") / (name + ".stl")
                self.assertTrue(
                    sorted(t.tobytes() for t in audit.triangles(source / f))
                    == sorted(t.tobytes() for t in audit.triangles(output / f))
                )

    def test_v15_release_contents(self):
        import zipfile

        with zipfile.ZipFile(repo / "studies/search/v15.zip") as bundle:
            for name in (
                "Dispenser.sc",
                "Dispenser.json",
                "Assembly.md",
                "geometry.json",
                "print/Front.stl",
                "print/Turnaround.stl",
                "gauges/M4-left.stl",
                "gauges/M4-right.stl",
            ):
                self.assertEqual(bundle.read(name), (source / name).read_bytes(), name)
