import json
import tempfile
import unittest
from pathlib import Path
import numpy as np
from recording import History
from run import ROOT, make, run


class HistoryTest(unittest.TestCase):
    def test_restore(self):
        case = make(
            json.loads((ROOT / "cases.json").read_text()),
            json.loads((ROOT / "ribbon1.json").read_text()),
            "single",
            0,
        )
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            result = run(case, path)
            h = History(path)
            self.assertFalse(h.active[-1].any())
            self.assertTrue(h.active[0].all())
            self.assertAlmostEqual(h.times[-1], result["seconds"])
            for index in (0, 3, 109, 45, len(h.times) - 1, 2):
                data = h.seek(index)
                np.testing.assert_allclose(data.qpos, h.states[index, 1:8])
                np.testing.assert_allclose(data.qvel, h.states[index, 8:14])
            with (path / "model.xml").open("a") as f:
                f.write(" ")
            with self.assertRaises(ValueError):
                History(path)
