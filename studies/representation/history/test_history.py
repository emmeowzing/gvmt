import csv
import runpy
import unittest
from datetime import date
from pathlib import Path

import numpy as np

BUILD = runpy.run_path(str(Path(__file__).with_name("build.py")))
AS_OF = BUILD["AS_OF"]
ROOT = BUILD["ROOT"]
frames = BUILD["frames"]
presentation_events = BUILD["presentation_events"]
read_events = BUILD["read_events"]
state_order = BUILD["state_order"]


class HistoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.events = read_events(ROOT / "observations.csv", ROOT / "snapshot-1902.csv")
        cls.order = state_order()
        cls.results = {r[0]: r for r in frames(cls.events, cls.order)}

    def test_calendar_endpoints_are_context_only(self):
        displayed = {r[0]: r for r in frames(presentation_events(self.events), self.order)}
        before = displayed[date(1776, 7, 4)]
        self.assertEqual(before[3], 0)
        self.assertEqual(before[6], [0, 0, 0, 0])
        self.assertNotIn(AS_OF, self.events)
        latest = self.results[max(self.events)]
        endpoint = displayed[AS_OF]
        self.assertEqual(endpoint[6], latest[6])
        for a, b in zip(endpoint[4], latest[4], strict=True):
            np.testing.assert_array_equal(a, b)

    def test_fixed_axes_and_exact_admission_transition(self):
        self.assertEqual(len(set(self.order)), 50)
        self.assertEqual(self.order[0], "CA")
        self.assertEqual(self.results[date(1787, 12, 7)][3], 1)
        hawaii = self.order.index("HI")
        self.assertEqual(self.results[date(1959, 1, 3)][5][2][hawaii], 0)
        self.assertEqual(self.results[date(1959, 8, 21)][5][2][hawaii], 1)
        self.assertEqual(self.results[date(1960, 4, 1)][5][2][hawaii], 3)

    def test_scoped_1902_snapshot_and_no_future_population(self):
        self.assertEqual(self.results[date(1902, 12, 31)][6][:2], [45, 45])
        self.assertLess(self.results[date(1903, 1, 13)][6][0], 5)
        self.assertEqual(self.results[date(1789, 3, 4)][6], [0, 0, 0, 0])

    def test_nebraska_unicameral_and_ohio_baseline_gap(self):
        ne = self.order.index("NE")
        oh = self.order.index("OH")
        statuses = self.results[date(1937, 1, 5)][5]
        self.assertEqual(statuses[0][ne], 2)
        self.assertEqual(statuses[1][ne], 3)
        self.assertEqual(self.results[date(1960, 1, 1)][5][0][oh], 1)
        self.assertEqual(self.results[date(1962, 12, 31)][5][0][oh], 3)

    def test_final_values_match_original_study(self):
        states = "AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY".split()
        with (ROOT.parent / "state_representation.csv").open(newline="") as f:
            modern = dict(zip(states, sorted(csv.DictReader(f), key=lambda r: r["state"]), strict=True))
        observed = {}
        for changes in self.events.values():
            observed.update({(s, k): v for s, k, v, overlay, _, _ in changes if not overlay})
        fields = {
            "population": "population",
            "state_house": "state_house_seats",
            "state_upper": "state_senate_or_unicameral_seats",
            "federal_house": "federal_house_seats",
        }
        for s, r in modern.items():
            for k, field in fields.items():
                if r[field]:
                    self.assertEqual(observed[s, k], int(float(r[field])), (s, k))
                else:
                    self.assertNotIn((s, k), observed)
        self.assertEqual(self.results[date(2025, 8, 29)][6], [49, 50, 50, 50])


if __name__ == "__main__":
    unittest.main()
