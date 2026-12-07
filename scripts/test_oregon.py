"""Test the tracked Oregon receipt and verify original snapshot data when present."""

import argparse
import csv
import gzip
import hashlib
import json
import os
from pathlib import Path

from analyze_oregon import stage

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / "data/states/or/2025R1"
PROVENANCE = ROOT / "docs/provenance/oregon-2025R1.json"
VOTE_COUNT = 72_752


def test_stage():
    assert stage("Unrecognized parliamentary action") == "Other/unknown"
    assert stage("Governor signed.") == "Executive"
    assert stage("Chapter 123, 2025 Laws.") == "Law/filed"


def test_tracked_receipt():
    receipt = read_receipt()
    assert receipt["state"] == "Oregon"
    assert receipt["session"] == "2025R1"
    assert receipt["tables"]["MeasureVotes"]["source_count"] == VOTE_COUNT
    for table in receipt["tables"].values():
        assert table["rows"] == table["source_count"] > 0
        assert len(table["sha256"]) == 64
        int(table["sha256"], 16)


def read_receipt():
    return json.loads(PROVENANCE.read_text(encoding="utf-8"))


def require_snapshot():
    expected = [SNAPSHOT / "sources.json", *(SNAPSHOT / f"{name}.csv.gz" for name in read_receipt()["tables"])]
    present = [path for path in expected if path.is_file()]
    if not present and os.environ.get("GVMT_REQUIRE_SOURCE_FIXTURES") != "1":
        import pytest

        pytest.skip("The original Oregon legislative snapshots are an optional external cache")
    missing = [path.name for path in expected if not path.is_file()]
    assert not missing, f"Oregon legislative cache incomplete: {', '.join(missing)}"
    return SNAPSHOT


def verify_hashes_and_counts(snapshot):
    manifest = json.loads((snapshot / "sources.json").read_text(encoding="utf-8"))
    expected_tables = read_receipt()["tables"]
    assert manifest["tables"].keys() == expected_tables.keys()
    for name, reviewed in expected_tables.items():
        path = snapshot / f"{name}.csv.gz"
        assert manifest["tables"][name]["sha256"] == reviewed["sha256"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == reviewed["sha256"]
        with gzip.open(path, "rt", encoding="utf-8", newline="") as stream:
            assert sum(1 for _ in csv.DictReader(stream)) == reviewed["source_count"]


def verify_joins(snapshot):
    def rows(name):
        with gzip.open(snapshot / f"{name}.csv.gz", "rt", encoding="utf-8", newline="") as stream:
            return list(csv.DictReader(stream))

    actions = {row["MeasureHistoryId"]: row for row in rows("MeasureHistoryActions")}
    votes = rows("MeasureVotes")
    seen = set()
    for vote in votes:
        assert vote["MeasureVoteId"] not in seen
        seen.add(vote["MeasureVoteId"])
        action = actions[vote["MeasureHistoryId"]]
        assert all(action[key] == vote[key] for key in ["SessionKey", "MeasurePrefix", "MeasureNumber", "Chamber"])
    assert len(votes) == VOTE_COUNT


def test_hashes_and_counts():
    verify_hashes_and_counts(require_snapshot())


def test_joins():
    verify_joins(require_snapshot())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path, required=True)
    args = parser.parse_args()
    test_stage()
    test_tracked_receipt()
    verify_hashes_and_counts(args.snapshot)
    verify_joins(args.snapshot)
    print("Passed: stage categories, tracked receipt, source hashes/counts and every vote/action join")
