"""Produce an evidence-only jurisdiction × layer × year coverage inventory."""
import argparse
import csv
from pathlib import Path

LAYERS = ("legislative_actions", "legislative_votes", "executive_officeholders",
          "judicial_officeholders", "judicial_rulings", "elections")
STATUSES = {"source_probe", "current_snapshot", "verified_session", "selected_cases",
            "verified_year", "verified_interval", "blocked_source", "verified_sample", "verified_inventory"}


def build(states, evidence, output, start, end):
    if start > end:
        raise ValueError("start is after end")
    with states.open(newline="") as handle:
        jurisdictions = {r["state"].upper() for r in csv.DictReader(handle)}
    if len(jurisdictions) != 50:
        raise ValueError("Expected exactly 50 state jurisdictions")
    jurisdictions.add("US")
    items = {}
    with evidence.open(newline="") as handle:
        for row in csv.DictReader(handle):
            j, layer, year = row["jurisdiction"], row["layer"], int(row["year"])
            if j not in jurisdictions or layer not in LAYERS or row["status"] not in STATUSES:
                raise ValueError(f"Invalid evidence classification: {j} {layer} {year}")
            key = j, layer, year
            if key in items or not row["source"] or not row["scope"]:
                raise ValueError(f"Duplicate or incomplete evidence: {key}")
            items[key] = row
    with output.open("w", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(("jurisdiction", "layer", "year", "status", "source", "scope"))
        for j in sorted(jurisdictions):
            for layer in LAYERS:
                for year in range(start, end + 1):
                    row = items.get((j, layer, year))
                    suffix = (row["status"], row["source"], row["scope"]) if row else (
                        "not_verified", "", "No verified coverage recorded; not zero.")
                    writer.writerow((j, layer, year, *suffix))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--states", type=Path, required=True)
    p.add_argument("--evidence", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--start", type=int, default=2000)
    p.add_argument("--end", type=int, required=True)
    a = p.parse_args()
    build(a.states, a.evidence, a.out, a.start, a.end)
