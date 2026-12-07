"""Rebuild source-resolved public legislative archives and U.S. Senate veto counts."""

import argparse
import csv
import hashlib
import re
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import date
from html.parser import HTMLParser
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

HERE = Path(__file__).resolve().parent
AS_OF = date(2026, 12, 7)
VETO = "https://www.senate.gov/legislative/vetoes/vetoCounts.htm"
USLM = "https://www.govinfo.gov/bulkdata/STATUTE/{v}/STATUTE-{v}.xml"
SITEMAP = "https://www.govinfo.gov/sitemap/PLAW_{v}_sitemap.xml"
NS = {"u": "http://schemas.gpo.gov/xml/uslm", "dc": "http://purl.org/dc/elements/1.1/"}
PLOT_START, PLOT_END = 1776, 2026 + 340 / 365


class Table(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows = []
        self.row = None
        self.cell = None
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.row = []
        elif tag in ("td", "th") and self.row is not None:
            self.cell = []
        elif tag == "sup":
            self.skip += 1

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self.cell is not None:
            self.row.append(" ".join("".join(self.cell).split()))
            self.cell = None
        elif tag == "tr" and self.row is not None:
            self.rows.append(self.row)
            self.row = None
        elif tag == "sup" and self.skip:
            self.skip -= 1

    def handle_data(self, data):
        if self.cell is not None and not self.skip:
            self.cell.append(data)


def vetoes(path):
    table = Table()
    table.feed(path.read_text())
    parsed = []
    totals = None
    for row in table.rows:
        if len(row) != 6:
            continue
        if row[0] == "Total":
            totals = tuple(map(int, row[2:]))
            continue
        match = re.fullmatch(r"(.+?)\s*\((\d{4})(?:-(\d{2,4}))?\)", row[0])
        if not match:
            raise ValueError(row)
        name, start, end = match.groups()
        end = end or start
        if len(end) == 2:
            end = start[:2] + end
        regular, pocket, total, overrides = (int(x or 0) for x in row[2:])
        assert regular + pocket == total and 0 <= overrides <= regular
        parsed.append((name, int(start), int(end), row[1], regular, pocket, total, overrides, VETO))
    assert totals == tuple(sum(row[k] for row in parsed) for k in (4, 5, 6, 7))
    assert min(row[1] for row in parsed) == 1789
    return parsed[::-1]


def statutory_inputs(cache, versions):
    coverage = []
    for v in versions:
        path = cache / "volumes" / f"{v}.xml"
        if not path.exists():
            coverage.append((v, "", "not_retrieved", "", USLM.format(v=v)))
            continue
        seen = set()
        for _, elem in ET.iterparse(path, events=["end"]):
            if elem.tag != "{" + NS["u"] + "}pLaw":
                continue
            meta = elem.find("u:meta", NS)
            if meta is None:
                elem.clear()
                continue
            congress = meta.findtext("u:congress", "", NS)
            typ = meta.findtext("u:publicPrivate", "", NS)
            # In volume 19 the tag copied chapter number 135 into the Congress
            # field; the printed date and volume are from the 44th Congress.
            if (v, congress, meta.findtext("u:citableAs", "", NS), meta.findtext("dc:date", "", NS)) == (
                19,
                "135",
                "19 Stat. 59",
                "1876-06-20",
            ):
                congress = "44"
            if not congress.isdigit() or typ not in ("public", "private"):
                elem.clear()
                continue
            if not 1 <= int(congress) <= 118:
                raise ValueError(f"Unexpected Congress {congress} in volume {v}")
            key = (
                int(congress),
                typ,
                meta.findtext("u:citableAs", "", NS),
                meta.findtext("u:docNumber", "", NS),
                meta.findtext("dc:title", "", NS),
            )
            seen.add(key)
            elem.clear()
        counts = Counter((c, t) for c, t, *_ in seen)
        coverage.extend((v, c, t, n, USLM.format(v=v)) for (c, t), n in sorted(counts.items()))
        if not counts:
            coverage.append((v, "", "", "0", USLM.format(v=v)))
    return coverage


def write(path, header, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def slip_inputs(cache):
    package_ids = set()
    for path in sorted((cache / "slip").glob("*.xml")):
        for node in ET.parse(path).iter():
            if node.tag.endswith("}loc") and node.text:
                g = re.search(r"/details/(PLAW-(\d+)(publ|pvtl)-?\d+)$", node.text)
                if g:
                    package_ids.add((g[1], int(g[2]), g[3]))
    return sorted(package_ids, key=lambda x: (x[1], x[2], int(re.search(r"(\d+)$", x[0])[1])))


def congress_start(c):
    year = 1789 + 2 * (c - 1)
    return year + (62 / 365 if c <= 73 else 2 / 365)


def render(out):
    with (out / "vetoes.csv").open() as f:
        veto = list(csv.DictReader(f))
    with (out / "statutes-xml-counts.csv").open() as f:
        stat = list(csv.DictReader(f))
    with (out / "slip-laws.csv").open() as f:
        sl = list(csv.DictReader(f))
    bg, ink, purple, sage, red = "#FFFFFF", "#25172F", "#76508F", "#49633F", "#86546F"
    fig, (a, b) = plt.subplots(2, 1, figsize=(14, 7.8), sharex=True, gridspec_kw={"hspace": 0.49}, facecolor=bg)
    fig.subplots_adjust(left=0.08, right=0.96, bottom=0.14, top=0.81)
    fig.text(0.08, 0.947, "U.S. legislative records · 1776 to December 7, 2026", weight="bold", fontsize=24, color=ink)
    fig.text(
        0.08,
        0.892,
        "Federal veto actions and published legislative documents, with different denominators kept separate",
        fontsize=13,
        color=ink,
    )
    xpos = []
    n = Counter(int(r["first_year"]) for r in veto)
    k = Counter()
    for r in veto:
        y = int(r["first_year"])
        k[y] += 1
        xpos.append(y + (k[y] - 0.5) / n[y])
    regular = [int(r["regular"]) for r in veto]
    pocket = [int(r["pocket"]) for r in veto]
    a.bar(xpos, regular, width=0.9, color=purple)
    a.bar(xpos, pocket, bottom=regular, width=0.9, color=sage)
    a.scatter(xpos, [int(r["overrides"]) for r in veto], s=14, c=red, zorder=4)
    a.set_title("Presidential vetoes and overrides by administration start year", loc="left", fontsize=13, color=ink, pad=12)
    a.set_ylabel("Actions reported by Senate", color=ink)
    keys = [
        Line2D([0], [0], color=purple, lw=4, label="Regular veto"),
        Line2D([0], [0], color=sage, lw=4, label="Pocket veto"),
        Line2D([0], [0], marker="o", ls="", color=red, label="Overrides (subset)"),
    ]
    a.legend(handles=keys, bbox_to_anchor=(0, -0.11), loc="upper left", ncol=3, frameon=False)
    counts = Counter()
    for r in stat:
        if r["congress"]:
            counts[int(r["congress"])] += int(r["records"])
    modern = Counter(int(r["congress"]) for r in sl)
    b.scatter([congress_start(c) for c in counts], list(counts.values()), color=purple, s=15)
    b.scatter([congress_start(c) for c in modern], list(modern.values()), color=sage, s=18, marker="D")
    b.set_title("Cataloged enactment records by Congress start year", loc="left", fontsize=13, color=ink, pad=12)
    b.set_ylabel("Indexed legislative records", color=ink)
    b.legend(
        handles=[
            Line2D([0], [0], marker="o", ls="", color=purple, label="GovInfo Statutes USLM records, public + private"),
            Line2D([0], [0], marker="D", ls="", color=sage, label="GovInfo slip-law packages, public + private"),
        ],
        bbox_to_anchor=(0, -0.18),
        loc="upper left",
        ncol=2,
        frameon=False,
    )
    for p in (a, b):
        p.set_xlim(PLOT_START, PLOT_END)
        p.set_facecolor(bg)
        p.spines[["right", "top"]].set_visible(False)
        p.axvspan(1776, 1789.17, color="#DDD3E8", alpha=0.6, lw=0)
        p.grid(axis="y", alpha=0.2)
        p.tick_params(colors=ink)
    b.set_xticks([1776, 1789, 1820, 1850, 1880, 1910, 1940, 1970, 2000, 2026])
    fig.text(
        0.08,
        0.035,
        "Shaded: Continental/Confederation records, not federal enactments. Documents ≠ all introduced bills. Missing archive years ≠ zero.",
        fontsize=10,
        color=ink,
    )
    fig.savefig(out / "legislative-evidence.png", dpi=145, facecolor=bg)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path, help="Frozen inputs: veto.html, volumes/N.xml and slip/YYYY.xml")
    parser.add_argument("--out", type=Path, default=HERE)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    if args.source_dir:
        p = args.source_dir
        v = vetoes(p / "veto.html")
        write(
            args.out / "vetoes.csv",
            ["president", "first_year", "last_year_in_source", "congresses_in_source", "regular", "pocket", "total", "overrides", "source"],
            v,
        )
        # Some editions are treaties/indexes/retrospective compilations. Report the local parsed inventory.
        files = sorted((p / "volumes").glob("*.xml"), key=lambda v: int(v.stem))
        spec = [int(p.stem) for p in files]
        write(
            args.out / "statutes-xml-counts.csv", ["volume", "congress", "classification", "records", "source"], statutory_inputs(p, spec)
        )
        s = slip_inputs(p)
        write(
            args.out / "slip-laws.csv",
            ["package_id", "congress", "classification_code", "source"],
            [(i, c, t, f"https://www.govinfo.gov/app/details/{i}") for i, c, t in s],
        )
        receipts = []
        for f in [p / "veto.html", *files, *sorted((p / "slip").glob("*.xml"))]:
            url = VETO if f.name == "veto.html" else (USLM if f.parent.name == "volumes" else SITEMAP).format(v=f.stem)
            receipts.append((f.relative_to(p), f.stat().st_size, hashlib.file_digest(f.open("rb"), "sha256").hexdigest(), url))
        write(args.out / "source-receipts.csv", ["input", "bytes", "sha256", "source"], receipts)
    render(args.out)


if __name__ == "__main__":
    main()
