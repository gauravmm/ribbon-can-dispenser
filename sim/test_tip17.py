"""Regression checks for the false v17 launch at the divider tip."""

import hashlib
import json
import unittest
from xml.etree import ElementTree

import numpy as np
from model import xml
from run import ROOT
from tip17 import SOURCE, cases, replay


class DividerTip(unittest.TestCase):
    def test_profile(self):
        case = next(cases())
        p = case["cad"]["params"]
        tree = ElementTree.fromstring(xml(case))
        mesh = tree.find(".//mesh[@name='dividerTip']")
        vertices = np.fromstring(mesh.attrib["vertex"], sep=" ").reshape(-1, 3) * 1000
        radius = 0.44 * p["Divider"]
        offset = (p["Divider"] / 2 - radius) / np.cos(p["UpperSlope"])
        # Compare support in every direction against the two tangent arcs.
        angles = np.linspace(0, 2 * np.pi, 2049)
        normals = np.array([np.cos(angles), np.sin(angles)])
        expected = radius + offset * np.abs(normals[1])
        for side in (-1, 1):
            geom = tree.find(f".//geom[@name='dividerTip_{side}']")
            self.assertEqual(geom.get("mesh"), "dividerTip")
            end = vertices[vertices[:, 1] == side * p["RailReach"] / 2]
            support = (end[:, [0, 2]] @ normals).max(axis=0)
            np.testing.assert_allclose(support, expected, atol=0.001, rtol=0)

    def check_pickup(self, result):
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["served"], {"B-116": 1, "C-116": 2}[result["case"]])
        self.assertLessEqual(result["rack_peak_mm"], 165)
        # Guards for this packed settling fixture only. The 0.15 mm drop
        # gives ~0.019 N s of incoming momentum for the 345 g can.
        self.assertLess(result["step_impulse_Ns"], 0.02)
        self.assertLess(result["contact_depth_mm"], 0.1)
        self.assertLess(result["can8_peak_mm"], 153)

    def test_original_step(self):
        inputs = list(cases())
        self.assertCountEqual([c["id"] for c in inputs], ["B-116", "C-116"])
        for case in inputs:
            with self.subTest(case=case["id"]):
                old = replay(case | {"legacy_tip": True})
                self.assertEqual(old["status"], "overheight")
                self.assertGreater(old["step_impulse_Ns"], 0.2)
                self.assertGreater(old["contact_depth_mm"], 9)
                self.check_pickup(replay(case))

    def test_timestep_evidence(self):
        evidence = json.loads((SOURCE / "physics/TipReplay.json").read_text())
        self.assertEqual(evidence["snapshot"], next(cases())["cad"]["sha256"])
        for name, digest in evidence["code"].items():
            self.assertEqual(
                hashlib.sha256((ROOT / name).read_bytes()).hexdigest(), digest
            )
        rows = [row for row in evidence["results"] if not row["legacy"]]
        self.assertCountEqual(
            [(row["case"], row["step_ms"]) for row in rows],
            [(case, 0.125 / k) for case in ("B-116", "C-116") for k in (1, 2, 4, 8)],
        )
        for row in rows:
            self.check_pickup(row)
