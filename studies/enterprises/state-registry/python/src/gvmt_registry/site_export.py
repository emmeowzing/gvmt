"""Build reviewable, versioned registry evidence for the static civic atlas."""

import argparse
import base64
import csv
import gzip
import hashlib
import json
import sqlite3
from collections import Counter, defaultdict
from pathlib import Path

from .api import DATA, STATES, get_adapter
from .models import Record, codec

PAGE_ROWS = 200
PACK_SIZE = 24000


def jsonfile(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")


def db_records(path):
    connection = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
    try:
        for (body,) in connection.execute("SELECT payload FROM registry_record ORDER BY state,source_key,record_key"):
            row = codec.structure(json.loads(body), Record)
            yield {
                key: value
                for key, value in {
                    "state": row.state,
                    "source": row.source_key,
                    "record": row.record_key,
                    "charter": row.registry_identifier,
                    "name": row.legal_name,
                    "filing": row.filing_identifier,
                    "type": row.filing_type or row.entity_type,
                    "date": codec.unstructure(row.effective_on or row.filed_on or row.registry_filed_on),
                    "other_charter": row.other_registry_identifier,
                }.items()
                if value is not None
            }
    finally:
        connection.close()


def freeze(db, folder):
    """Freeze the supplied reviewed snapshot, not a new request to the agency."""
    folder.mkdir(parents=True, exist_ok=True)
    packed = gzip.compress(
        b"".join((json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n").encode() for row in db_records(db)), mtime=0
    )
    parts = []
    for offset in range(0, len(packed), PACK_SIZE):
        name = f"part-{offset // PACK_SIZE:03}.b64"
        (folder / name).write_bytes(base64.b64encode(packed[offset : offset + PACK_SIZE]) + b"\n")
        parts.append(name)
    jsonfile(folder / "manifest.json", {"schema": 1, "sha256": hashlib.sha256(packed).hexdigest(), "parts": parts})


def thaw(folder):
    manifest = json.loads((folder / "manifest.json").read_text())
    if manifest["schema"] != 1 or not manifest["parts"]:
        raise ValueError("Unknown registry site snapshot format.")
    if manifest["parts"] != [f"part-{offset:03}.b64" for offset in range(len(manifest["parts"]))]:
        raise ValueError("Invalid snapshot part names.")
    packed = b"".join(base64.b64decode((folder / key).read_bytes().strip(), validate=True) for key in manifest["parts"])
    if hashlib.sha256(packed).hexdigest() != manifest["sha256"]:
        raise ValueError("Registry snapshot checksum mismatch.")
    rows = (json.loads(row) for row in gzip.decompress(packed).splitlines())
    return list(rows)


def export_site(study, output, snapshot_date):
    receipts = study / "receipts"
    core = json.loads((receipts / "ingestion-summary.json").read_text())
    ohio = json.loads((receipts / "ohio-monthly.json").read_text())
    if sum(r["normalized_rows"] for r in core["sources"]) != core["total_normalized_rows"]:
        raise ValueError("Core receipt counts do not reconcile.")
    rows = thaw(study / "site-snapshot")
    by_source = Counter((r["state"], r["source"]) for r in rows)
    expected = Counter({("OH", r["source"]): r["normalized_rows"] for r in ohio["reports"] if r["normalized_rows"]})
    if expected != by_source or len(rows) != ohio["counts"]["registry_record"]:
        raise ValueError("Ohio rows and source receipts do not reconcile.")
    mississippi_csv = receipts / "MS-2026-12-03.csv"
    mississippi = json.loads(mississippi_csv.with_suffix(".json").read_text())
    if hashlib.sha256(mississippi_csv.read_bytes()).hexdigest() != mississippi["projected_csv_sha256"]:
        raise ValueError("Mississippi projection checksum mismatch.")
    adapter = get_adapter("MS")
    source = adapter.source("reviewed-day")
    with mississippi_csv.open(newline="", encoding="utf-8") as stream:
        projected = list(csv.DictReader(stream))
    if len(projected) != mississippi["official_report_match_count"] or len({r["business_id"] for r in projected}) != len(projected):
        raise ValueError("Mississippi rows and reviewed report count do not reconcile.")
    for raw in projected:
        model = adapter.project(source, raw)
        if model is None:
            raise ValueError("Missing Mississippi business identifier.")
        rows.append(
            {
                "state": model.state,
                "source": model.source_key,
                "record": model.record_key,
                "charter": model.registry_identifier,
                "name": model.legal_name,
                "type": model.entity_type,
                "date": raw["source_formation_date"],
                "date_basis": f"Registry report formation field · {raw['domicile']}",
            }
        )
    seen_ms = {row["business_id"] for row in projected}
    public_sources = []
    public_adapter = adapter.source("public-capped")
    for workbook_csv in sorted(receipts.glob("MS-public-*.csv")):
        receipt = json.loads(workbook_csv.with_suffix(".json").read_text())
        day = receipt["formation_date_filter"]
        if (
            workbook_csv.stem != f"MS-public-{day}"
            or receipt["acquisition"] != "official-public-export"
            or receipt["source"] != public_adapter.key
            or receipt["full_registry"]
            or hashlib.sha256(workbook_csv.read_bytes()).hexdigest() != receipt["site_projection_sha256"]
        ):
            raise ValueError("Unverified Mississippi public report receipt.")
        with workbook_csv.open(newline="", encoding="utf-8") as stream:
            batch = list(csv.DictReader(stream))
        if (
            len(batch) != receipt["normalized_rows"]
            or len(batch) != receipt["publisher_filtered_count"]
            or len({row["business_id"] for row in batch}) != len(batch)
        ):
            raise ValueError("Mississippi public report row count does not reconcile.")
        added = 0
        for raw in batch:
            if raw["reported_formation_on"] != day:
                raise ValueError("Mississippi workbook row outside its date filter.")
            model = adapter.project(public_adapter, raw)
            if model is None:
                raise ValueError("Missing Mississippi business identifier.")
            if model.registry_identifier in seen_ms:
                continue
            seen_ms.add(model.registry_identifier)
            added += 1
            rows.append(
                {
                    "state": model.state,
                    "source": model.source_key,
                    "record": model.record_key,
                    "charter": model.registry_identifier,
                    "name": model.legal_name,
                    "type": model.entity_type,
                    "date": day,
                    "date_basis": f"Registry report formation field · {model.domicile}",
                }
            )
        public_sources.append((day, added))
    colorado = json.loads((receipts / "CO-entities-verified.json").read_text())
    sources = defaultdict(list)
    sources["CO"].append({"key": colorado["source"], "rows": colorado["normalized_rows"], "status": colorado["status"]})
    sources["MS"].append({"key": source.key, "rows": len(projected), "status": "Partial: verified one-day report"})
    if public_sources:
        counts = sum(count for _, count in public_sources)
        sources["MS"].append({"key": public_adapter.key, "rows": counts, "status": "Partial: verified filtered workbook"})
    for item in core["sources"]:
        sources[item["state"]].append(
            {
                "key": item["source"],
                "rows": item["normalized_rows"],
                "status": "Published extract imported" if item["done"] else "Partial import",
            }
        )
    for item in ohio["reports"]:
        sources["OH"].append({"key": item["source"], "rows": item["normalized_rows"], "status": "Monthly report imported"})
    states = []
    for code in STATES:
        configured = DATA["states"][code]
        by_key = {item["key"]: item for item in configured.get("sources", [])}
        official = configured.get("official_source") or configured.get("directory_link")
        for source in sources[code]:
            entry = by_key.get(source["key"], {})
            source.update(citation=entry.get("citation", official), coverage=entry.get("coverage", configured.get("coverage", "")))
        states.append(
            {
                "state": code,
                "name": configured["name"],
                "count": sum(s["rows"] for s in sources[code]),
                "directory": official,
                "sources": sources[code],
                "catalog": [
                    {"title": entry["title"], "access": entry["access"], "link": entry["citation"]}
                    for entry in configured.get("sources", [])
                ],
            }
        )
    pages = {}
    groups = defaultdict(list)
    for row in rows:
        groups[(row["state"], row["source"])].append(row)
    for (state, source), group in groups.items():
        paths = []
        for i in range(0, len(group), PAGE_ROWS):
            file = f"{state.lower()}-{source}-{i // PAGE_ROWS:03}.json"
            jsonfile(output / file, group[i : i + PAGE_ROWS])
            paths.append(file)
        pages[f"{state}:{source}"] = paths
    ledger = json.loads((study.parent / "ownership.json").read_text())
    jsonfile(output / "ownership.json", ledger)
    jsonfile(
        output / "index.json",
        {
            "schema": 1,
            "snapshot_date": snapshot_date,
            "states": states,
            "observed_count": sum(state["count"] for state in states),
            "browsable_count": len(rows),
            "pages": pages,
            "claims": len(ledger["claims"]),
            "limitation": "Counts are filing or registry rows recorded in these extracts, not unique businesses or nationwide totals.",
        },
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    modes = p.add_subparsers(dest="action", required=True)
    a = modes.add_parser("freeze")
    a.add_argument("--database", type=Path, required=True)
    a.add_argument("--snapshot", type=Path, required=True)
    b = modes.add_parser("site")
    b.add_argument("--study", type=Path, required=True)
    b.add_argument("--output", type=Path, required=True)
    b.add_argument("--snapshot-date", required=True)
    opts = p.parse_args()
    if opts.action == "freeze":
        freeze(opts.database, opts.snapshot)
    else:
        export_site(opts.study, opts.output, opts.snapshot_date)


if __name__ == "__main__":
    main()
