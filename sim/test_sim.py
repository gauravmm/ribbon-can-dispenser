import json
import unittest
from types import SimpleNamespace

import mujoco as mj
import numpy as np

from model import lower, upper, xml
from run import ROOT, make, run


class Tests(unittest.TestCase):
    def setUp(self):
        self.cad = json.loads((ROOT / "ribbon1.json").read_text())
        self.cfg = json.loads((ROOT / "cases.json").read_text())

    def case(self, name="single", k=0):
        return make(self.cfg, self.cad, name, k)

    def test_matched_samples(self):
        a = self.case("cycle", 5)
        b = self.case("tall_stop", 5)
        self.assertEqual(a["cans"], b["cans"])
        self.assertEqual(a["rack"] | {"stop_delta": 25}, b["rack"])
        self.assertNotEqual(a["cans"][0], a["cans"][1])
        self.assertEqual(self.case("cycle", 5), a)

    def test_mirror(self):
        m = mj.MjModel.from_xml_string(xml(self.case()))
        for g in ["upper", "lower", "stop", "lip", "heel8", "frontBrace4", "end5"]:
            np.testing.assert_allclose(
                m.geom(g + "_1").pos, m.geom(g + "_-1").pos * [1, -1, 1], atol=1e-8
            )

    def test_closed_turnaround(self):
        cfg = json.loads((ROOT / "first.json").read_text())
        cad = json.loads((ROOT / "ribbon9.json").read_text())
        case = make(cfg, cad, "A", 47)
        original = mj.MjModel.from_xml_string(xml(case))
        closed = mj.MjModel.from_xml_string(xml(case | {"closed_turnaround": True}))
        self.assertEqual(closed.ngeom, original.ngeom + 2)
        for i in range(original.ngeom):
            g = original.geom(i)
            other = closed.geom(g.name)
            for key in ("pos", "size", "quat"):
                np.testing.assert_allclose(getattr(g, key), getattr(other, key))
        rack = case["rack"]
        for side in (-1, 1):
            wall = closed.geom(f"closed_{side}")
            shift = rack["step"] + side * rack["twist"]
            np.testing.assert_allclose(1000 * wall.size, [41.25, 2, 26.5])
            np.testing.assert_allclose(
                1000 * wall.pos,
                [353.25, side * (74 + rack["width_delta"] / 2), 61 + shift],
            )

    def test_track_datums(self):
        p = SimpleNamespace(**self.cad["params"])
        for i, (x, _, z) in enumerate(self.cad["positions"]):
            ref = lower(p, x) if i < 7 else upper(p, x)
            self.assertAlmostEqual(z, ref + 29 / np.cos(np.deg2rad(3)), places=4)

    def test_single(self):
        res = run(self.case())
        self.assertEqual((res["status"], res["served"]), ("pass", 1))

    def test_insertion_collision(self):
        c = self.case("packed")
        c["cans"][1]["diameter"] = 65
        self.assertEqual(run(c)["status"], "invalid_start")

    def test_bad_slope(self):
        c = self.case()
        c["rack"]["pitch_deg"] = 3
        self.assertEqual(run(c)["status"], "timeout_upper")

    def test_turn_regression(self):
        r = run(self.case("cycle", 2))
        self.assertEqual((r["status"], r["served"]), ("timeout_turn", 6))
        self.assertAlmostEqual(r["x"], 374.6, delta=1)


if __name__ == "__main__":
    unittest.main()
