"""Exercise the mesh detector without reading named CAD features."""

import unittest
from pathlib import Path

import numpy as np

if __package__:
    from .close_faces import detect, triangles
else:
    from close_faces import detect, triangles

ROOT = Path(__file__).resolve().parents[1]


def prism(profile, cap):
    base = np.array([[x, y, 0] for x, y in profile], float)
    top = base + [0, 0, 3]
    faces = []
    for tri in cap:
        faces.extend([base[tri[::-1]], top[tri]])
    for i in range(len(base)):
        faces.extend(
            [[base[i - 1], base[i], top[i]], [base[i - 1], top[i], top[i - 1]]]
        )
    return np.array(faces)


def fork():
    # U-shaped section with two 2 x 3 mm internal faces separated by 0.5 mm.
    return prism(
        [(0, 0), (4.5, 0), (4.5, 4), (2.5, 4), (2.5, 2), (2, 2), (2, 4), (0, 4)],
        [[0, 1, 4], [0, 4, 5], [1, 2, 3], [1, 3, 4], [0, 5, 6], [0, 6, 7]],
    )


class Gaps(unittest.TestCase):
    def test_rotated_gap_and_thresholds(self):
        rotation = np.array([[0.8, 0.6, 0], [-0.6, 0.8, 0], [0, 0, 1]])
        mesh = fork() @ rotation + [8, 4, 1]
        self.assertEqual(detect(mesh, limit=0.5), [])
        self.assertEqual(detect(mesh, min_area=6.01), [])
        (gap,) = detect(mesh, limit=0.501, min_area=5.99)
        self.assertEqual((gap["width"], gap["area"]), (0.5, 6))

    def test_thin_wall_and_separate_parts(self):
        wall = prism([(0, 0), (0.4, 0), (0.4, 4), (0, 4)], [[0, 1, 2], [0, 2, 3]])
        self.assertEqual(detect(wall), [])
        self.assertEqual(detect(np.vstack([wall, wall + [0.9, 0, 0]])), [])
        # A third solid fully occupying the sightline occludes the fork.
        self.assertEqual(detect(np.vstack([fork(), wall + [2.05, 2, 0]])), [])

    def test_open_mesh_is_rejected(self):
        with self.assertRaises(ValueError):
            detect(fork()[:-1])

    def test_v15_witness(self):
        front = triangles(ROOT / "revision15/print/Front.stl")
        gaps = detect(front)
        self.assertEqual([g["width"] for g in gaps], [0.4, 0.4, 0.9, 0.9])
        np.testing.assert_allclose(
            [g["area"] for g in gaps], [40.76, 40.76, 31.773, 31.773], atol=0.01
        )

    def test_v16_prints(self):
        for part in ("Front", "Turnaround", "StopLeft", "StopRight"):
            with self.subTest(part=part):
                self.assertEqual(
                    detect(triangles(ROOT / f"revision16/print/{part}.stl")), []
                )


if __name__ == "__main__":
    unittest.main()
