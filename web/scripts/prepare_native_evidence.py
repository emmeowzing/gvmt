"""Build minimal public plot coordinates from frozen Congress and state research inputs.

Inputs are the reviewed December 7 PC outputs and Open States people source
tarball, not screenshots or digitized figures.
"""

import argparse
import csv
import gzip
import hashlib
import json
import re
import tarfile
from collections import Counter, defaultdict
from pathlib import Path

OPENSTATES_PIN = "bcdda400007b22d92cc889ca946d44a4c9811a28"
RESEARCH_PIN = "9cd7800638d4b51597f8093aaa44746825ace117"
OUT = Path(__file__).resolve().parent / "evidence"


def read_csv(path):
    with path.open(newline="", encoding="utf-8-sig") as stream:
        return list(csv.DictReader(stream))


def write(path, data, *, compress=False):
    raw = (json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False) + "\n").encode()
    path.write_bytes(gzip.compress(raw, mtime=0) if compress else raw)


def congress(points, receipt_path, context_path):
    receipt = json.loads(receipt_path.read_text())
    events = defaultdict(list)
    for row in read_csv(context_path):
        events[int(row["congress"])].append(row)
    terms = []
    for detail in receipt["plot_manifests"]:
        term = detail["congress"]
        rendered = json.loads((points / f"congress-{term:03d}.json").read_text())
        if rendered["input_sha256"] != detail["input_sha256"] or rendered["chambers"] != detail["chambers"]:
            raise ValueError(f"PC output metadata disagrees with the reviewed manifest: {term}")
        chambers = {}
        for chamber, report in detail["chambers"].items():
            csv_path = points / f"congress-{term:03d}-{chamber.lower()}-clusters.csv"
            members = read_csv(csv_path) if csv_path.is_file() else []
            if len(members) != report["eligible"] or len({r["person_id"] for r in members}) != len(members):
                raise ValueError(f"PC eligibility or identity mismatch: {term} {chamber}")
            chambers[chamber] = {
                "points": [[r["name"], int(r["cluster"]), float(r["pc1"]), float(r["pc2"])] for r in members],
                "csvSha256": hashlib.sha256(csv_path.read_bytes()).hexdigest() if members else None,
                "meta": report,
            }
        terms.append({"key": str(term), "chambers": chambers, "events": events[term], "inputSha256": detail["input_sha256"]})
    if [int(term["key"]) for term in terms] != list(range(1, 120)):
        raise ValueError("Unexpected Congress term sequence")
    return {"revision": RESEARCH_PIN, "receiptSha256": hashlib.sha256(receipt_path.read_bytes()).hexdigest(), "terms": terms}


def state_committees(tar_path, coverage_path):
    import yaml

    coverage = {r["state"]: r for r in read_csv(coverage_path)}
    people = defaultdict(list)
    statuses = Counter()
    paths = set()
    with tarfile.open(tar_path, mode="r:gz") as archive:
        for item in archive:
            match = re.fullmatch(rf"people-{OPENSTATES_PIN}/data/([a-z]{{2}})/committees/[^/]+\.yml", item.name)
            if not match:
                continue
            state = match[1]
            if not item.isfile() or item.name in paths:
                raise ValueError(f"Unexpected committee archive entry: {item.name}")
            paths.add(item.name)
            if state not in coverage:
                continue
            stream = archive.extractfile(item)
            if stream is None:
                raise ValueError(f"Unreadable committee archive entry: {item.name}")
            doc = yaml.safe_load(stream)
            count = sum(bool(member.get("person_id")) for member in doc.get("members", []))
            people[state].append([count, doc["name"] + " (" + (doc.get("chamber") or "unspecified") + ")"])
            statuses[state] += count
    for state, row in coverage.items():
        if len(people[state]) != int(row["committees"]) or statuses[state] != int(row["committee_edges"]):
            raise ValueError(f"Open States committee snapshot differs from archived coverage: {state}")
    return {
        "revision": OPENSTATES_PIN,
        "archiveSha256": hashlib.sha256(tar_path.read_bytes()).hexdigest(),
        "coverageSha256": hashlib.sha256(coverage_path.read_bytes()).hexdigest(),
        "states": {
            code: [[name, count] for count, name in sorted(values, reverse=True)[:8] if count] for code, values in sorted(people.items())
        },
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--congress-points", type=Path, required=True)
    p.add_argument("--congress-receipt", type=Path, required=True)
    p.add_argument("--congress-context", type=Path, required=True)
    p.add_argument("--state-tar", type=Path, required=True)
    p.add_argument("--state-coverage", type=Path, required=True)
    args = p.parse_args()
    OUT.mkdir(exist_ok=True)
    write(OUT / "congress-pca.json.gz", congress(args.congress_points, args.congress_receipt, args.congress_context), compress=True)
    write(OUT / "committee-rankings.json", state_committees(args.state_tar, args.state_coverage))


if __name__ == "__main__":
    main()
