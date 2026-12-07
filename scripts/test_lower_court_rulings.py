"""Check tracked disposition metadata and, when supplied, its reviewed source cache."""

import csv
import hashlib
import json
import os
import unittest
from pathlib import Path

from build_lower_court_rulings import CASES

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/lower-court-rulings"


def read(name):
    with (DATA / name).open(encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


class LowerCourt(unittest.TestCase):
    def test_no_vote_inference(self):
        dispositions = read("dispositions.csv")
        self.assertEqual(len(dispositions), 5)
        self.assertTrue(all(row["policy_direction"] == "unknown" and row["judge_vote_count"] == "unknown" for row in dispositions))
        people = read("judge_relationships.csv")
        self.assertEqual(len([row for row in people if row["relationship"] == "panel_member"]), 15)
        self.assertTrue(all(not row["person_id"] for row in people))

    def test_mixed_disposition(self):
        row = read("dispositions.csv")[0]
        self.assertTrue(all(row[key] == "true" for key in ["affirmed_component", "reversed_component", "remanded_component"]))

    def test_source_dates_and_noninventory(self):
        rows = read("dispositions.csv")
        self.assertTrue(all(row["decision_date"] >= "2000-01-01" for row in rows))
        self.assertEqual(len({row["case_id"] for row in rows}), 5)

    def test_tracked_manifest_matches_reviewed_cases(self):
        manifest = json.loads((DATA / "source_manifest.json").read_text(encoding="utf-8"))
        self.assertEqual({(Path(row["file"]).name, row["source_url"]) for row in manifest}, {(case["file"], case["url"]) for case in CASES})
        for row in manifest:
            self.assertRegex(row["sha256"], r"^[0-9a-f]{64}$")
            self.assertGreater(row["bytes"], 0)


class LowerCourtSourceEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = json.loads((DATA / "source_manifest.json").read_text(encoding="utf-8"))
        pdfs = [ROOT / row["file"] for row in cls.manifest]
        expected = [*pdfs, *(path.with_suffix(".txt") for path in pdfs)]
        present = [path for path in expected if path.is_file()]
        if not present and os.environ.get("GVMT_REQUIRE_SOURCE_FIXTURES") != "1":
            raise unittest.SkipTest("Reviewed lower-court PDFs/text are an optional external cache")
        if len(present) != len(expected):
            missing = ", ".join(path.name for path in expected if not path.is_file())
            raise AssertionError(f"Lower-court evidence cache incomplete: {missing}")

    def test_disposition_pinpoints(self):
        for case in CASES:
            with self.subTest(case=case["case_id"]):
                path = (DATA / "sources" / case["file"]).with_suffix(".txt")
                page = path.read_text(encoding="utf-8").split("\f")[case["page"] - 1]
                self.assertIn(" ".join(case["quote"].split()), " ".join(page.split()))

    def test_hashes(self):
        for row in self.manifest:
            path = ROOT / row["file"]
            with self.subTest(source=path.name):
                self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), row["sha256"])

    def test_partial_dissent(self):
        page = (DATA / "sources/oregon-12435.txt").read_text(encoding="utf-8").split("\f")[2]
        self.assertIn("concurring in part and dissenting in part", " ".join(page.split()))


if __name__ == "__main__":
    unittest.main()
