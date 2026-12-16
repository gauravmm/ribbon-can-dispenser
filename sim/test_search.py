import json
import unittest

import mujoco as mj
import numpy as np
from model import xml
from run import ROOT
from search import CONFIG, design, key, sample


class SearchTests(unittest.TestCase):
    def test_common_input_contract(self):
        c = sample(100326, "A", 44)
        self.assertEqual(c["dt"], 0.000125)
        self.assertEqual(c["plan"]["gap_mm"], 5)
        self.assertTrue(c["closed_turnaround"])
        self.assertEqual(len(c["cans"]), 9)
        self.assertTrue(0.58 < c["cans"][7]["yaw_deg"] < 0.6)
        a, b = sample(100326, "A", 0), sample(100325, "A", 0)
        self.assertEqual(key(a, []), key(b, []))
        self.assertNotEqual(key(c, []), key(b, []))
        self.assertEqual(CONFIG["ranges"]["width_delta"], [-0.5, 0.5])

    def test_guide(self):
        g = [2, 351, 13, 0.45, 1.35, 108.5]
        cad = design(g)
        self.assertEqual(cad["params"]["HalfLane"], 72)
        case = sample(100325, "B", 0) | {"cad": cad}
        model = mj.MjModel.from_xml_string(xml(case))
        for i in range(3):
            a = model.geom(f"entry{i}_1").pos
            b = model.geom(f"entry{i}_-1").pos
            np.testing.assert_allclose(a, b * [1, -1, 1])
            self.assertTrue(0.042 <= a[0] <= 0.106)
        self.assertGreater(model.geom("lead_1").size[0], 0.006)
        with self.assertRaises(AssertionError):
            design([3, *g[1:]])

    def test_keyed_pickup(self):
        cad = json.loads((ROOT / "ribbon16.json").read_text())
        self.assertNotIn("KeyGap", cad["params"])
        case = sample(100325, "B", 0) | {"cad": cad}
        model = mj.MjModel.from_xml_string(xml(case))
        for side in (-1, 1):
            lip = model.geom(f"lip_{side}")
            self.assertAlmostEqual(lip.pos[0] - lip.size[0], -0.002)
            self.assertAlmostEqual(lip.pos[0] + lip.size[0], 0.004)
            for feature, x in [("lipRound", 0.00232), ("lipOutside", -0.00032)]:
                edge = model.geom(f"{feature}_{side}")
                self.assertAlmostEqual(edge.pos[0], x)
                self.assertAlmostEqual(edge.pos[2] + edge.size[0], 0.0255)

    def test_locked_model(self):
        for folder in ROOT.parent.glob("revision[0-9]*"):
            if (folder / "geometry.json").exists():
                with self.subTest(revision=folder.name):
                    self.check_snapshot(folder)

    def check_snapshot(self, folder):
        path = ROOT / ("ribbon" + folder.name.removeprefix("revision") + ".json")
        ref = json.loads(path.read_text())
        g = json.loads((folder / "geometry.json").read_text())
        candidate = design(g)
        np.testing.assert_allclose(candidate["positions"], ref["positions"], atol=1e-9)
        for k in range(3):
            case = sample(100326, "B", k)
            self.assertEqual(xml(case | {"cad": candidate}), xml(case | {"cad": ref}))
