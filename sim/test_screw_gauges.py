"""Full-volume fit and deliberate faults in the assembled v15 joint."""

import tempfile
import unittest
from pathlib import Path

import numpy as np

from revision15 import screw_gauges as gauges


class ScrewGauges(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parts = gauges.assembly()

    def test_both_head_seats_identified_without_names(self):
        renamed = {"A": self.parts["Turnaround"], "B": self.parts["Front"]}
        self.assertEqual(gauges.check(renamed), {"left": "A", "right": "A"})

    def test_extended_depth_can_exit_through_block(self):
        gauges.check(self.parts, depth=8)

    def test_partial_seat_rejected(self):
        center = dict(gauges.centers())["left"]
        mesh = self.parts["Turnaround"] - center
        # Recess just one side, away from the initial seat identification ray.
        affected = (abs(mesh[..., 0]) < 0.01) & (mesh[..., 1] < -3)
        mesh[..., 0][affected] -= 0.2
        with self.assertRaisesRegex(ValueError, "unsupported head seat"):
            gauges.check(self.parts | {"Turnaround": mesh + center})

    def test_clearance_and_pilot_diameters_reversed(self):
        center = dict(gauges.centers())["right"]
        for body, before, after, reason in [
            ("Front", 1.65, 2.25, "pilot: oversized"),
            ("Turnaround", 2.25, 1.65, "(shaft|entry): obstruction"),
        ]:
            mesh = self.parts[body] - center
            r = np.linalg.norm(mesh[..., 1:], axis=2)
            # Keep seam vertices on the inclined plane as the bore changes.
            seam = abs(mesh[..., 0] + 14 + mesh[..., 2] * np.tan(np.pi / 6)) < 0.001
            weight = np.maximum(0, 1 - abs(r - before) / 1.5)
            dz = mesh[..., 2] * weight * (after / before - 1)
            mesh[..., 0][seam] -= dz[seam] * np.tan(np.pi / 6)
            mesh[..., 1:] *= (1 + weight * (after / before - 1))[..., None]
            with self.assertRaisesRegex(ValueError, reason):
                gauges.check(self.parts | {body: mesh + center})

    def test_undersize_and_oversize(self):
        for side, center in gauges.centers():
            for kind, radius, _, _ in gauges.segments(5):
                body = "Front" if kind in ("pilot", "entry") else "Turnaround"
                for delta, error in [(-0.1, "obstruction"), (0.1, "oversized")]:
                    with self.subTest(side=side, kind=kind, delta=delta):
                        # Smoothly deform the local STL around one bore only.
                        mesh = self.parts[body] - center
                        r = np.linalg.norm(mesh[..., 1:], axis=2)
                        weight = np.maximum(0, 1 - abs(r - radius) / 0.5)
                        seam = (
                            abs(mesh[..., 0] + 14 + mesh[..., 2] * np.tan(np.pi / 6))
                            < 0.001
                        )
                        dz = mesh[..., 2] * delta * weight / radius
                        mesh[..., 0][seam] -= dz[seam] * np.tan(np.pi / 6)
                        mesh[..., 1:] *= (1 + delta * weight / radius)[..., None]
                        parts = self.parts | {body: mesh + center}
                        with self.assertRaisesRegex(
                            ValueError, f"{side} {body} {kind}: {error}"
                        ):
                            gauges.check(parts)

    def test_shoulder_perpendicular_to_axis(self):
        for side, center in gauges.centers():
            mesh = self.parts["Front"] - center
            shoulder = (abs(mesh[..., 0] + 16) < 0.001) & (abs(mesh[..., 1]) < 3)
            faces = mesh[shoulder.all(axis=1)]
            self.assertGreater(len(faces), 0)
            normals = np.cross(faces[:, 1] - faces[:, 0], faces[:, 2] - faces[:, 0])
            cosine = normals[:, 0] / np.linalg.norm(normals, axis=1)
            self.assertTrue(np.all(cosine > np.cos(np.deg2rad(0.1))))
            # A tilted shoulder cannot admit the entry gauge on one side
            # and removes the required pilot stock on the other.
            mesh[..., 0][shoulder] += mesh[..., 2][shoulder] * np.tan(np.deg2rad(5))
            with self.assertRaisesRegex(ValueError, f"{side} Front (pilot|entry)"):
                gauges.check(self.parts | {"Front": mesh + center})

    def test_depth_clearance_catches_off_axis_debris(self):
        # A closed octahedron between the conventional horizontal/vertical
        # sample rays, 4 mm past the tip of the right screw.
        center = dict(gauges.centers())["right"]
        signs = np.array(np.meshgrid(*[[-1, 1]] * 3)).reshape(3, -1).T
        debris = np.eye(3)[None] * signs[:, :, None] * 0.1
        reverse = signs.prod(axis=1) < 0
        debris[reverse] = debris[reverse, ::-1]
        debris += center + [-34, 0.9, 0.9]
        parts = self.parts | {"Front": np.concatenate([self.parts["Front"], debris])}
        gauges.check(parts, depth=3)
        with self.assertRaisesRegex(ValueError, "right Front pilot: obstruction"):
            gauges.check(parts, depth=5)

    def test_exported_gauges_are_closed_and_have_expected_volume(self):
        with tempfile.TemporaryDirectory() as work:
            gauges.export(Path(work))
            for side, center in gauges.centers():
                t = gauges.triangles(Path(work) / f"M4-{side}.stl") - center
                _, ids = np.unique(t.reshape(-1, 3), axis=0, return_inverse=True)
                faces = ids.reshape(-1, 3)
                edges = np.stack([faces, np.roll(faces, 1, axis=1)], axis=2).reshape(
                    -1, 2
                )
                self.assertCountEqual(map(tuple, edges), map(tuple, edges[:, ::-1]))
                volume = np.sum(t[:, 0] * np.cross(t[:, 1], t[:, 2])) / 6
                expected = np.pi * (1.65**2 * 19 + 2.25**2 * 16 + 4.5**2 * 3.2)
                self.assertAlmostEqual(volume / expected, 1, places=3)
