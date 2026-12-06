"""Collect factual year-level former attorney-general terms from NAAG tables."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
from datetime import datetime, timezone
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from subprocess import run
from tempfile import TemporaryDirectory

BASE = "https://www.naag.org/attorneys-general/past-attorneys-general/"


class Tables(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tables = []
        self.table = self.row = self.cell = None

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            self.table = []
        elif self.table is not None and tag == "tr":
            self.row = []
        elif self.row is not None and tag in {"th", "td"}:
            self.cell = []

    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data)

    def handle_endtag(self, tag):
        if tag in {"th", "td"} and self.cell is not None:
            self.row.append(" ".join(" ".join(self.cell).split()))
            self.cell = None
        elif tag == "tr" and self.row is not None:
            self.table.append(self.row)
            self.row = None
        elif tag == "table" and self.table is not None:
            self.tables.append(self.table)
            self.table = None


def collect(state, name, start):
    slug = re.sub("[^a-z]+", "-", name.lower()).strip("-")
    url = BASE + slug + "-former-attorneys-general/"
    m = {"state": state, "source_url": url,
         "checked_at": datetime.now(timezone.utc).isoformat()}
    with TemporaryDirectory() as tmp:
        target = Path(tmp) / "response.html"
        probe = run(["curl", "-sSL", "--max-time", "20", "--output", str(target),
                     "--write-out", "%{http_code}\n%{url_effective}", url],
                    text=True, capture_output=True)
        lines = probe.stdout.splitlines()
        status = int(lines[0]) if lines and lines[0].isdigit() else None
        if probe.returncode or status != 200 or not target.exists():
            m.update(status="not_retrieved", http_status=status, curl_exit=probe.returncode)
            return [], m
        raw = target.read_bytes()
        m.update(http_status=status, final_url=lines[1], sha256=hashlib.sha256(raw).hexdigest())
    parser = Tables()
    parser.feed(raw.decode("utf-8", "replace"))
    tables = [t for t in parser.tables if t and len(t[0]) >= 2
              and "attorney general" in t[0][0].lower() and "term" in t[0][1].lower()]
    if len(tables) != 1:
        m.update(status="no_unique_term_table")
        return [], m
    rows, unresolved = [], 0
    for entry in tables[0][1:]:
        if len(entry) < 2 or not entry[0]:
            continue
        years = re.findall(r"\b(?:18|19|20)\d{2}\b", entry[1])
        if not years:
            unresolved += 1
            continue
        if max(map(int, years)) < start:
            continue
        # Multi-term or annotated source text is retained, not collapsed into one interval.
        match = re.fullmatch(r"(\d{4})(?:\s*[-–—]\s*(\d{4}))?", entry[1])
        rows.append({"state": state, "office": "Attorney General", "name": entry[0],
                     "term_as_listed": entry[1], "first_year": match[1] if match else "",
                     "last_year": (match[2] or match[1]) if match else "",
                     "precision": "year" if match else "unparsed_term_text",
                     "source_url": m["final_url"]})
    m.update(status="partial_former_ag_table", output_rows=len(rows),
             unresolved_no_year_rows=unresolved)
    return rows, m


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--states", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--start", type=int, default=2000)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    with args.states.open(newline="") as f:
        states = [(r["state"], r["state_name"]) for r in csv.DictReader(f)]
    if len(states) != 50 or len({s for s, _ in states}) != 50:
        raise ValueError("Expected 50 distinct states")
    with ThreadPoolExecutor(max_workers=5) as pool:
        results = list(pool.map(lambda p: collect(*p, args.start), sorted(states)))
    out = args.out / "former-attorneys-general.csv"
    with out.open("w", newline="", encoding="utf-8") as f:
        fields = ["state", "office", "name", "term_as_listed", "first_year", "last_year",
                  "precision", "source_url"]
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for rows, _ in results:
            writer.writerows(rows)
    meta = {"start_year": args.start, "jurisdictions": [m for _, m in results],
            "output_sha256": hashlib.sha256(out.read_bytes()).hexdigest(),
            "scope": "Former attorney general term entries as listed, not day-level or complete executive history."}
    (args.out / "sources.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(sum(len(r) for r, _ in results), "rows;", sum(bool(r) for r, _ in results), "states with rows")


if __name__ == "__main__":
    main()
