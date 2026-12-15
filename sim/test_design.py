"""End-to-end SolidCraft regression tests. Run with unittest discovery in sim."""

import json, sys, subprocess, tempfile, unittest
from pathlib import Path
import numpy as np
from types import SimpleNamespace
from model import track_split, xml
from run import make, ROOT
import mujoco as mj

repo = ROOT.parent


def evaluate(src):
    return json.loads(subprocess.check_output(["solidcraft-cli", "eval", str(src)]))


class Design(unittest.TestCase):
    def test_matched_trials(self):
        cfg = json.loads((ROOT / "first.json").read_text())
        flats, rounds = [
            json.loads((ROOT / f"ribbon{i}.json").read_text()) for i in (6, 7)
        ]
        for group in "ABC":
            for i in range(61):
                a, b = [make(cfg, cad, group, i) for cad in [flats, rounds]]
                del a["cad"], b["cad"]
                self.assertEqual(a, b)
        for cad in flats, rounds:
            p = SimpleNamespace(**cad["params"])
            self.assertAlmostEqual(track_split(p, True), 331.29, delta=0.02)
            self.assertAlmostEqual(track_split(p, False), 291.63, delta=0.02)
            m = mj.MjModel.from_xml_string(xml(make(cfg, cad, "B", 0)))
            self.assertEqual(
                sum(m.geom(i).name.startswith("seat") for i in range(m.ngeom)),
                48 if cad is rounds else 0,
            )

    def test_designs(self):
        ref = evaluate(repo / "checkpoints/v5/Dispenser.sc")
        for number in (6, 7):
            with self.subTest(revision=number), tempfile.TemporaryDirectory() as tmp:
                d = Path(tmp)

                def run(*args):
                    subprocess.run(args, check=True, cwd=d)

                def solid(src, *args):
                    run(
                        "solidcraft-cli",
                        "run",
                        src,
                        *args,
                        "--results",
                        "--json-out",
                        "results.json",
                    )

                run(
                    sys.executable,
                    repo / "revision6/build.py",
                    *(["--round"] if number == 7 else []),
                )
                self.assertEqual(
                    (d / "Dispenser.json").read_bytes(),
                    (repo / f"revision{number}/Dispenser.json").read_bytes(),
                )
                solid("Dispenser.json", "--save", "Dispenser.sc")
                data = evaluate(d / "Dispenser.sc")
                self.assertFalse(
                    [f for f in data["timeline"] if f["error"] or f["warning"]]
                )
                self.assertLess(len(data["timeline"]), len(ref["timeline"]))
                self.assertEqual(len(data["bodies"]), 15)
                saved = json.loads((ROOT / f"ribbon{number}.json").read_text())
                self.assertEqual(
                    saved["params"],
                    {p["name"]: p["value"] for p in data["params"] if not p["model"]},
                )
                for a, b in zip(data["bodies"], ref["bodies"]):
                    self.assertEqual(a["name"], b["name"])
                    self.assertTrue(a["closed"])
                    for key in ["min", "max"]:
                        np.testing.assert_allclose(
                            a["bbox"][key], b["bbox"][key], atol=1e-6, rtol=0
                        )
                    if number == 7 and a["name"] == "Front":
                        self.assertGreater(a["volume_mm3"], b["volume_mm3"])
                        continue
                    for key in (
                        "volume_mm3",
                        "area_mm2",
                        "center_of_mass",
                        "faces",
                        "edges",
                    ):
                        np.testing.assert_allclose(a[key], b[key], atol=1e-6, rtol=0)
                run(sys.executable, repo / "revision5/check_joint.py")
                (d / "print").mkdir()
                solid(repo / "revision6/export.json", "--in", "Dispenser.sc")
                run(sys.executable, repo / "revision3/check.py")
                solid(repo / "revision6/assembled.json", "--in", "Dispenser.sc")
                run(sys.executable, repo / "revision4/check_webs.py", "--joint")
                run(sys.executable, repo / "revision3/sweep.py", ".")
