"""Normalize observed House/Senate term boundaries from pinned public YAML."""

import argparse
import csv
import gzip
import hashlib
import io
import json
import urllib.request
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

import yaml

OUT = Path(__file__).resolve().parent
REV = "feb08e19f01fbdb257645874b700e6f5ed24ccec"
CUTOFF = "2026-12-07"
STATES = set(
    "AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY".split()
)
FILES = ("legislators-historical.yaml", "legislators-current.yaml")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sources", type=Path, help="Use previously downloaded pinned YAML instead of HTTP.")
    args = parser.parse_args()
    source_manifest = []
    terms = set()
    exclusions = Counter()
    for filename in FILES:
        url = f"https://raw.githubusercontent.com/unitedstates/congress-legislators/{REV}/{filename}"
        raw = (args.sources / filename).read_bytes() if args.sources else urllib.request.urlopen(url, timeout=30).read()
        source_manifest.append({"url": url, "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)})
        for member in yaml.load(raw, Loader=getattr(yaml, "CSafeLoader", yaml.SafeLoader)):
            for term in member["terms"]:
                state = term["state"]
                if state not in STATES:
                    exclusions[state] += 1
                    continue
                kind = term["type"]
                seat = term["district"] if kind == "rep" else term["class"]
                start = date.fromisoformat(str(term["start"])).isoformat()
                end = date.fromisoformat(str(term["end"])).isoformat()
                if end < start:
                    raise ValueError((member["id"]["bioguide"], term))
                terms.add((state, "US House" if kind == "rep" else "US Senate", seat, member["id"]["bioguide"], start, end))
    by_member_seat = defaultdict(list)
    for state, chamber, seat, person, start, end in terms:
        by_member_seat[state, chamber, seat, person].append((start, end))
    events = set()
    for (state, chamber, seat, person), intervals in by_member_seat.items():
        for start, end in intervals:
            if start <= CUTOFF:
                events.add(
                    (
                        start,
                        state,
                        chamber,
                        seat,
                        person,
                        "term_start_continuing" if any(e == start and s < start for s, e in intervals) else "service_start_lead",
                    )
                )
            if end < CUTOFF:
                events.add(
                    (
                        end,
                        state,
                        chamber,
                        seat,
                        person,
                        "term_end_continuing" if any(s == end and e > end for s, e in intervals) else "service_end_lead",
                    )
                )
    header = ("date", "state", "chamber", "district_or_senate_class", "bioguide_id", "event")
    table = io.StringIO(newline="")
    writer = csv.writer(table, lineterminator="\n")
    writer.writerow(header)
    writer.writerows(sorted(events))
    content = table.getvalue().encode("utf-8")
    with (OUT / "congressional-term-boundaries.csv.gz").open("wb") as file:
        with gzip.GzipFile(filename="", mode="wb", fileobj=file, mtime=0) as target:
            target.write(content)
    evidence = {
        "scope": "House and Senate source term boundaries for the 50 present-day states",
        "as_of": CUTOFF,
        "input_commit": REV,
        "inputs": source_manifest,
        "terms": len(terms),
        "members": len({t[3] for t in terms}),
        "states": len({e[1] for e in events}),
        "boundary_rows": len(events),
        "boundary_types": dict(sorted(Counter(e[5] for e in events).items())),
        "first_date": min(e[0] for e in events),
        "last_date": max(e[0] for e in events),
        "excluded_term_labels": dict(sorted(exclusions.items())),
        "csv_sha256": hashlib.sha256(content).hexdigest(),
    }
    (OUT / "sources.json").write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(evidence, indent=2))


if __name__ == "__main__":
    main()
