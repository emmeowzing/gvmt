import csv
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent


class HistoricalCoverage(unittest.TestCase):
    def test_legacy_modern_and_missing(self):
        with (HERE / "term-judgments.csv").open() as src:
            rows = list(csv.DictReader(src))
        self.assertEqual([int(r["term"]) for r in rows], list(range(1776, 2027)))
        for group, expected in (("legacy", 19861), ("modern", 9409)):
            self.assertEqual(sum(int(r["case_records"]) for r in rows if r["coverage"] == group), expected)
        by_term = {int(r["term"]): r for r in rows}
        for y in (1776, 1789, 1790, 1802, 1811, 2026):
            self.assertEqual(by_term[y]["case_records"], "")
        self.assertEqual(by_term[1791]["first_decision_date"], "1791-08-03")
        self.assertEqual(by_term[2025]["last_decision_date"], "2026-06-30")
        for r in rows:
            if r["case_records"]:
                self.assertEqual(sum(int(v) for v in list(r.values())[7:]), int(r["case_records"]))
                self.assertLessEqual(int(r["zero_minority_count"]), int(r["clear_vote_count"]))
                self.assertLessEqual(int(r["clear_vote_count"]), int(r["case_records"]))

    def test_latest_opinions_separate_and_dated(self):
        with (HERE / "current-opinions.csv").open() as src:
            rows = list(csv.DictReader(src))
        self.assertEqual(len(rows), 7)
        self.assertEqual(len({r["docket"] for r in rows}), 7)
        self.assertEqual(len([r for r in rows if r["term"] == "2026"]), 2)
        self.assertTrue(all("2026-06-30" < r["decision_date"] <= "2026-12-07" for r in rows))
        self.assertTrue(all(r["opinion_url"].startswith("https://www.supremecourt.gov/opinions/") for r in rows))
