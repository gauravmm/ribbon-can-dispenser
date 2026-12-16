"""Geometry and paired-input checks without running the solver."""

import json
import unittest

import mujoco as mj
import numpy as np

from model import xml
from run import ROOT, make


class Combined(unittest.TestCase):
    def test_matched_inputs(self):
        cfg = json.loads((ROOT / "first.json").read_text())
        old, new = [
            json.loads((ROOT / f).read_text()) for f in ("ribbon1.json", "ribbon2.json")
        ]
        for scenario in "ABC":
            for k in range(61):
                a, b = (make(cfg, cad, scenario, k) for cad in (old, new))
                del a["cad"], b["cad"]
                self.assertEqual(a, b)

    def test_guide_and_key(self):
        c = make(
            json.loads((ROOT / "first.json").read_text()),
            json.loads((ROOT / "ribbon2.json").read_text()),
            "B",
            9,
        )
        m = mj.MjModel.from_xml_string(xml(c))
        for side in (-1, 1):
            geom = m.geom(f"stopRound_{side}")
            self.assertAlmostEqual((geom.pos[2] + geom.size[0]) * 1000, 117.85)
            seam = m.geom(f"seam7_-1_{side}")
            np.testing.assert_allclose(
                abs(seam.pos[1]) * 1000, 74.45 + c["rack"]["width_delta"] / 2
            )
