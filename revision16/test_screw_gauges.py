"""Exercise both actual M2 stop joints, including deliberate fit failures."""

import tempfile
import unittest
from pathlib import Path

import numpy as np

if __package__:
    from . import screw_gauges as gauges
else:
    import screw_gauges as gauges


class StopGauges(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parts = gauges.assembly()

    def test_bearing_parts_from_anonymous_geometry(self):
        parts = {
            key: self.parts[name]
            for key, name in zip(
                "abcd", ("StopRight", "Turnaround", "StopLeft", "Front"), strict=True
            )
        }
        result = gauges.check(parts)
        self.assertEqual(result["M4 head seats"], {"left": "b", "right": "b"})
        self.assertEqual(
            result["M2 (head seat, tapped stop)"],
            {"left": ("d", "c"), "right": ("d", "a")},
        )

    def test_undersize_and_oversize_bores(self):
        for side, sign in gauges.SIDES.items():
            for kind, radius, _, _ in gauges.SEGMENTS:
                owner = "Stop" + side.title() if kind == "pilot" else "Front"
                for delta, error in [(-0.1, "obstruction"), (0.1, "oversized")]:
                    with self.subTest(side=side, kind=kind, delta=delta):
                        rotation = gauges.frame(sign)
                        mesh = (self.parts[owner] - gauges.ORIGIN) @ rotation.T
                        r = np.linalg.norm(mesh[..., 1:], axis=2)
                        weight = np.maximum(0, 1 - abs(r - radius) / 0.4)
                        weight[mesh[..., 0] < 55] = 0
                        mesh[..., 1:] *= (1 + delta * weight / radius)[..., None]
                        changed = self.parts | {owner: mesh @ rotation + gauges.ORIGIN}
                        with self.assertRaisesRegex(
                            ValueError, f"M2 {side} {owner} {kind}: {error}"
                        ):
                            gauges.check_stop(changed, side)

    def test_blind_pilot_even_at_exit(self):
        for side, sign in gauges.SIDES.items():
            owner = "Stop" + side.title()
            rotation = gauges.frame(sign)
            mesh = (self.parts[owner] - gauges.ORIGIN) @ rotation.T
            # Shorten just the bore wall, cap it and fill the outside face.
            # The membrane is thinner than the axial tolerance band.
            bore = abs(np.linalg.norm(mesh[..., 1:], axis=2) - 0.8) < 0.001
            rim = bore & (abs(mesh[..., 0] - 60) < 0.001)
            points = np.unique(mesh[rim], axis=0)
            self.assertGreater(len(points), 8)
            points = points[np.argsort(np.arctan2(points[:, 2], points[:, 1]))]
            mesh[..., 0][rim & bore.all(axis=1)[:, None]] += 0.02
            hub = np.broadcast_to([60, 0, 0], points.shape)
            disk = np.stack([hub, points, np.roll(points, 1, axis=0)], axis=1)
            sealed = np.concatenate([mesh, disk, disk[:, ::-1] + [0.02, 0, 0]])
            changed = self.parts | {owner: sealed @ rotation + gauges.ORIGIN}
            with self.assertRaisesRegex(
                ValueError, f"M2 {side} {owner}: blocked through"
            ):
                gauges.check_stop(changed, side)

    def test_incomplete_head_seat(self):
        for side, sign in gauges.SIDES.items():
            rotation = gauges.frame(sign)
            mesh = (self.parts["Front"] - gauges.ORIGIN) @ rotation.T
            # Recess a patch of the seat away from the identification ray.
            affected = (
                (abs(mesh[..., 0] - gauges.SEAT) < 0.001)
                & (mesh[..., 1] < -1.7)
                & (np.linalg.norm(mesh[..., 1:], axis=2) < 2.3)
            )
            mesh[..., 0][affected] -= 0.15
            changed = self.parts | {"Front": mesh @ rotation + gauges.ORIGIN}
            with self.assertRaisesRegex(ValueError, "unsupported head seat"):
                gauges.check_stop(changed, side)

    def test_missing_stop_or_bearing(self):
        for side in gauges.SIDES:
            for name in ["Front", "Stop" + side.title()]:
                parts = self.parts.copy()
                del parts[name]
                with self.assertRaisesRegex(ValueError, "unique head seat"):
                    gauges.check_stop(parts, side)

    def test_exported_envelopes(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            gauges.export(folder)
            for side, sign in gauges.SIDES.items():
                self.assertTrue((folder / f"M4-{side}.stl").exists())
                t = (
                    gauges.m4.triangles(folder / f"M2-{side}.stl") - gauges.ORIGIN
                ) @ gauges.frame(sign).T
                np.testing.assert_allclose([t[..., 0].min(), t[..., 0].max()], [60, 76])
                _, ids = np.unique(t.reshape(-1, 3), axis=0, return_inverse=True)
                faces = ids.reshape(-1, 3)
                edges = np.stack([faces, np.roll(faces, 1, axis=1)], axis=2).reshape(
                    -1, 2
                )
                self.assertCountEqual(map(tuple, edges), map(tuple, edges[:, ::-1]))
                volume = np.sum(t[:, 0] * np.cross(t[:, 1], t[:, 2])) / 6
                self.assertAlmostEqual(
                    volume / (np.pi * (0.8**2 * 12 + 1.1**2 * 2.2 + 2.25**2 * 1.8)),
                    1,
                    places=3,
                )
