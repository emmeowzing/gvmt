"""Visual data-path invariants for all GDP vintages."""

import runpy
import unittest
from pathlib import Path

trail_segments = runpy.run_path(str(Path(__file__).with_name("build.py")))["trail_segments"]


class TrailTest(unittest.TestCase):
    def test_causal_and_identity_safe(self):
        history = {1997: {"PA": (1, 1), "NY": (5, 5)}, 1998: {"NY": (6, 6), "PA": (2, 2)}, 1999: {"PA": (3, 3), "NY": (7, 7)}}
        self.assertEqual(trail_segments(history, 1997), [])
        self.assertEqual(trail_segments(history, 1998), [((5, 5), (6, 6)), ((1, 1), (2, 2))])

    def test_breaks_on_absence_or_nonfinite_and_nonpositive(self):
        history = {
            1997: {"PA": (1, 1), "NY": (5, 5), "FL": (9, 0)},
            1998: {"NY": (6, float("nan")), "FL": (10, 10)},
            1999: {"PA": (3, 3), "NY": (7, 7), "FL": (11, 11)},
        }
        self.assertEqual(trail_segments(history, 1999), [((10, 10), (11, 11))])

    def test_decadal_only_contiguous_scheduled_snapshots(self):
        history = {1850: {"PA": (1, 1)}, 1860: {"PA": (2, 2)}, 1880: {"PA": (3, 3)}}
        self.assertEqual(trail_segments(history, 1880, step=10), [((1, 1), (2, 2))])
        self.assertEqual(trail_segments(history, 1880), [])


if __name__ == "__main__":
    unittest.main()
