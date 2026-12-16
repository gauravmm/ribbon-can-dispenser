import unittest
from collections import Counter

import numpy as np

if __package__:
    from .square_steps import assembled, detect
else:
    from square_steps import assembled, detect


def solid(profile):
    # Extrude a counterclockwise XY polygon visible from its first vertex.
    lower = np.array([[x, y, 0] for x, y in profile], float)
    upper = lower + [0, 0, 10]
    faces = []
    for i in range(1, len(lower) - 1):
        faces.extend([lower[[0, i + 1, i]], upper[[0, i, i + 1]]])
    for i in range(len(lower)):
        faces.extend(
            [[lower[i - 1], lower[i], upper[i]], [lower[i - 1], upper[i], upper[i - 1]]]
        )
    return np.array(faces)


def shoulder(bevel=0):
    return solid([(4, 0), (4, 1.4), (2 + bevel, 1.4), (2, 1), (0, 1), (0, 0)])


class SquareSteps(unittest.TestCase):
    def test_translated_step_and_strict_limit(self):
        mesh = shoulder() + [8, 13, 5]
        self.assertEqual(detect(mesh, 0.4), [])
        self.assertEqual(
            detect(mesh, 0.401),
            [
                {
                    "x": [10, 10],
                    "y": [14, 14.4],
                    "z": [5, 15],
                    "depth": 0.4,
                    "length": 10,
                }
            ],
        )

    def test_chamfer(self):
        self.assertEqual(detect(shoulder(0.4)), [])

    def test_thin_solid(self):
        self.assertEqual(detect(solid([(0, 0), (4, 0), (4, 0.4), (0, 0.4)])), [])

    def test_missing_triangle(self):
        with self.assertRaises(ValueError):
            detect(shoulder()[1:])

    def test_v15_baseline(self):
        parts = assembled()
        for name, counts in [
            ("Front", {0.4: 3, 0.5: 1, 0.9: 4}),
            ("Turnaround", {0.9: 6}),
        ]:
            rows = detect(parts[name])
            for side in (-1, 1):
                spans = [row for row in rows if side * row["y"][0] > 0]
                self.assertEqual(Counter(row["depth"] for row in spans), counts)
                if name == "Turnaround":
                    self.assertTrue(
                        any(
                            row["x"] == [327.3, 414.0]
                            and row["z"] == [34.5, 69.5]
                            and 106 < row["length"] < 107
                            for row in spans
                        )
                    )
                else:
                    self.assertTrue(
                        any(
                            row["x"] == [128, 128]
                            and row["z"] == [15, 34.5]
                            and row["depth"] == 0.4
                            for row in spans
                        )
                    )


if __name__ == "__main__":
    unittest.main()
