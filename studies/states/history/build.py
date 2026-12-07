"""Normalize published state governor records and render their coverage."""

from __future__ import annotations

import argparse
import csv
import re
from collections import defaultdict
from datetime import date, datetime
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
START_YEAR = 1776
AS_OF = date(2026, 12, 7)
CRS = "https://www.everycrsreport.com/files/2026-01-06_R47747_3953c5c92f2090c240242b5d4ddff8c6863ca1cd.html"
KAPLAN = "https://raw.githubusercontent.com/jacobkap/governors/d6f303551e8e5aafea7987d8690e83ac07526192/data/united_states_governors_1775_2020.csv"
KAPLAN_HASH = "09879f3cf26f91ef24310c1939423cc2cf5d71699f49dd9985021b327d34e5fb"
CRS_HASH = "7f6dc976c99b454fdb4bc0cf860d203b65f0ba6ac9584612f6d1dec20a78b59c"
BASE = "https://www.nga.org/governors/"
DAY = r"(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},\s+\d{4}"
STATUS = (
    "not_yet_admitted",
    "original_state_before_ratification_gap",
    "federal_reference_coverage_gap",
    "pre_ratification_archive",
    "archive_one_name",
    "archive_multiple_names",
    "current_profile_interval",
)


def rows(path):
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write(path, fields, records):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)


def clean(text):
    return " ".join(text.split())


def html_text(node):
    return clean(node.text_content())


def read_sources(cache: Path, out: Path):
    from lxml import html

    cap = (cache / "kaplan.csv").read_bytes()
    crs = (cache / "crs.html").read_bytes()
    assert sha256(cap).hexdigest() == KAPLAN_HASH
    assert sha256(crs).hexdigest() == CRS_HASH
    doc = html.fromstring(crs)
    refs = []
    for table in doc.xpath("//table"):
        trs = [[html_text(c) for c in tr.xpath("./th|./td")] for tr in table.xpath(".//tr")]
        if trs and trs[0] == ["Order", "State", "Admission Date"]:
            for idx, name, when in trs[1:]:
                order = int(idx)
                refs.append(
                    {
                        "state": name,
                        "order": order,
                        "reference_date": datetime.strptime(when, "%B %d, %Y").date().isoformat(),
                        "reference_kind": "us_constitution_ratification" if order <= 13 else "union_admission",
                    }
                )
            break
    assert len(refs) == 50 and len({r["state"] for r in refs}) == 50
    assert refs[0]["state"] == "Delaware" and refs[-1]["reference_date"] == "1959-08-21"
    states = {r["state"] for r in refs}
    old_rows = [
        {
            "state": r["state"],
            "year": int(r["year"]),
            "governor": r["governor"],
            "reported_interval": r["time_in_office"],
            "reported_party": r["party"],
        }
        for r in rows(cache / "kaplan.csv")
        if r["state"] in states and START_YEAR <= int(r["year"]) <= 2020
    ]
    old = sorted(set(tuple(r.items()) for r in old_rows), key=lambda r: (r[0][1], r[1][1], r[2][1], r[3][1], r[4][1]))
    old = [dict(r) for r in old]
    current = []
    for ref in refs:
        name = ref["state"]
        slug = name.lower().replace(" ", "-")
        url = f"{BASE}{slug}/"
        rec = {
            "state": name,
            "governor": "",
            "reported_party": "",
            "term_start": "",
            "as_of": AS_OF.isoformat(),
            "source_url": url,
            "source_sha256": "",
            "status": "source_unavailable",
        }
        path = cache / "nga-current" / f"{slug}.html"
        if path.exists():
            blob = path.read_bytes()
            doc = html.fromstring(blob)
            rec["source_sha256"] = sha256(blob).hexdigest()
            parts = doc.xpath('//div[contains(@class,"hero-post__container__right")]')
            if parts:
                part = parts[0]
                titles = part.xpath(".//h1")
                locations = part.xpath(".//h5")
                if titles and locations and html_text(locations[0]) == name:
                    rec["governor"] = re.sub(r"^Gov\.\s+", "", html_text(titles[0]))
                    fields = {}
                    for desc in part.xpath(".//ul/li[label]"):
                        lab = html_text(desc.xpath("./label")[0])
                        fields[lab] = html_text(desc).removeprefix(lab).strip()
                    rec["reported_party"] = fields.get("Party", "")
                    matches = re.findall(rf"({DAY})\s*[-–—]\s*Current\b", fields.get("Terms", ""), flags=re.I)
                    if len(matches) == 1:
                        start = datetime.strptime(matches[0], "%B %d, %Y").date()
                        if start <= AS_OF:
                            rec["term_start"] = start.isoformat()
                            rec["status"] = "verified_current_day"
                        else:
                            rec["status"] = "future_term_not_used"
                    else:
                        rec["status"] = "current_day_not_verified"
        current.append(rec)
    write(out / "state-reference-dates.csv", list(refs[0]), refs)
    write(out / "governor-observations.csv", list(old[0]), old)
    write(out / "nga-current-profiles.csv", list(current[0]), current)
    return refs, old, current


def coverage_data(refs, old, current):
    cap = defaultdict(list)
    for row in old:
        cap[row["state"], int(row["year"])].append(row)
    current = {r["state"]: r for r in current if r["status"] == "verified_current_day"}
    records = []
    for r in refs:
        n = r["state"]
        d = date.fromisoformat(r["reference_date"])
        original = r["reference_kind"] == "us_constitution_ratification"
        profile = current.get(n)
        for y in range(START_YEAR, AS_OF.year + 1):
            y_start = date(y, 1, 1)
            y_end = min(date(y, 12, 31), AS_OF)
            names = {row["governor"] for row in cap[n, y]}
            verified = bool(profile and date.fromisoformat(profile["term_start"]) <= y_end)
            # Source labels stay separate. Neither an observed name nor a profile covering
            # part of a year proves that name was the only officeholder in that year.
            if d > y_end and not original:
                status = STATUS[0]
            elif d > y_end:
                status = STATUS[3] if names else STATUS[1]
            elif names:
                status = STATUS[5] if len(names) > 1 else STATUS[4]
            elif verified:
                status = STATUS[6]
            else:
                status = STATUS[2]
            records.append(
                {
                    "state": n,
                    "year": y,
                    "reference_kind": r["reference_kind"],
                    "reference_date": d.isoformat(),
                    "reference_relation": "before_reference" if d > y_end else "reference_year" if y_start <= d else "after_reference",
                    "coverage_status": status,
                    "archive_distinct_names": len(names) if names else "",
                    "archive_governors": " | ".join(sorted(names)),
                    "nga_current_profile_governor": profile["governor"] if verified else "",
                    "nga_profile_term_start": profile["term_start"] if verified else "",
                }
            )
    assert len(records) == 50 * 251
    assert len({(r["state"], r["year"]) for r in records}) == len(records)
    return records


def plot(refs, records, font, output):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    from matplotlib import font_manager
    from matplotlib.colors import BoundaryNorm, ListedColormap
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch

    font_manager.fontManager.addfont(font)
    family = font_manager.FontProperties(fname=font).get_name()
    if "Garamond" not in family:
        raise ValueError("Expected the project Garamond font")
    canvas, ink, muted = "#FFFFFF", "#25172F", "#634079"
    colors = ("#EDE8EF", "#E8D9E7", "#E8D8BB", "#AF94C8", "#76508F", "#392747", "#879B7A")
    plt.rcParams.update(
        {
            "font.family": family,
            "figure.facecolor": canvas,
            "axes.facecolor": canvas,
            "text.color": ink,
            "axes.labelcolor": muted,
            "xtick.color": muted,
            "ytick.color": muted,
        }
    )
    fig = plt.figure(figsize=(13, 13))
    fig.subplots_adjust(top=0.894, bottom=0.12, left=0.18, right=0.985, hspace=0.15)
    gs = fig.add_gridspec(2, 1, height_ratios=[1, 7])
    ax = fig.add_subplot(gs[1])
    summary = fig.add_subplot(gs[0], sharex=ax)
    fig.text(0.025, 0.975, "State governors in the historical record", fontsize=30, va="top")
    fig.text(0.028, 0.922, "1776 to December 7, 2026 | Current states ordered by federal reference date", fontsize=14, color=muted)
    vals = np.asarray([STATUS.index(r["coverage_status"]) for r in records]).reshape((50, 251))
    ax.imshow(
        vals,
        interpolation="nearest",
        aspect="auto",
        extent=(1775.5, 2026.5, 49.5, -0.5),
        cmap=ListedColormap(colors),
        norm=BoundaryNorm(np.arange(-0.5, len(colors) + 0.5), len(colors)),
    )
    for i, row in enumerate(refs):
        d = date.fromisoformat(row["reference_date"])
        x = d.year - 0.5 + (d - date(d.year, 1, 1)).days / ((date(d.year + 1, 1, 1) - date(d.year, 1, 1)).days)
        ax.scatter(x, i, marker="|", color="#25172F", s=41, linewidths=1)
    ax.set_xlim(1775.5, 2026.5)
    ax.set_yticks(range(50), [r["state"] for r in refs], fontsize=10)
    ax.set_xticks([1776, 1800, 1825, 1850, 1875, 1900, 1925, 1950, 1975, 2000, 2026])
    ax.set_xlabel("Calendar year", fontsize=13)
    ax.tick_params(axis="y", length=0)
    for a in (ax, summary):
        for spine in a.spines.values():
            spine.set_visible(False)
    summary.plot(range(1776, 2027), (vals >= 3).sum(axis=0), color="#76508F", lw=1.8)
    summary.set_ylim(0, 53)
    summary.set_yticks([0, 25, 50])
    summary.grid(axis="y", color="#EEE5F6")
    summary.tick_params(labelbottom=False, axis="x", length=0)
    summary.set_title("States with a recorded name or a documented current term overlapping the year", loc="left", fontsize=13)
    labels = [
        "Before admission",
        "Original state, pre-ratification gap",
        "After federal reference, no record",
        "Original state, pre-ratification record",
        "Archive: one recorded name",
        "Archive: multiple recorded names",
        "Known current term overlaps year",
    ]
    points = [Patch(facecolor=c, label=t) for c, t in zip(colors, labels, strict=True)]
    points.append(Line2D([], [], color="#25172F", linestyle="None", marker="|", label="CRS admission / ratification"))
    fig.legend(handles=points, loc="lower center", bbox_to_anchor=(0.54, 0.034), ncol=4, frameon=False, fontsize=10)
    fig.text(
        0.028,
        0.014,
        "A name in a calendar year is not an election result or evidence of a continuous term. Party labels are not encoded.",
        fontsize=10,
        color=muted,
    )
    fig.savefig(output, dpi=145, metadata={"Description": f"Typeface: {family}; 50 state histories; no interpolated terms."})
    plt.close(fig)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source-dir", type=Path, help="Re-normalize a pinned source cache; see README")
    p.add_argument("--output-dir", type=Path, default=HERE)
    p.add_argument("--font", type=Path, default=HERE.parents[1] / "enterprises" / "fonts" / "EBGaramond.ttf")
    args = p.parse_args()
    out = args.output_dir
    out.mkdir(parents=True, exist_ok=True)
    if args.source_dir:
        refs, old, modern = read_sources(args.source_dir, out)
    else:
        refs, old, modern = (rows(HERE / n) for n in ("state-reference-dates.csv", "governor-observations.csv", "nga-current-profiles.csv"))
    cov = coverage_data(refs, old, modern)
    write(out / "state-year-coverage.csv", list(cov[0]), cov)
    plot(refs, cov, args.font, out / "state-governors-history.png")
    print(
        f"{len(refs)} states; {len(old)} archival rows; "
        f"{sum(r['status'] == 'verified_current_day' for r in modern)} current starts; {len(cov)} state-years"
    )


if __name__ == "__main__":
    main()
