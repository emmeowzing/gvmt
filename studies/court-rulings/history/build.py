"""Rebuild a citation-unit SCOTUS judgment matrix from frozen summary or pinned SCDB ZIPs."""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import urllib.request
import zipfile
from collections import Counter, defaultdict
from datetime import date, datetime
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LogNorm
from matplotlib.patches import Patch

HERE = Path(__file__).resolve().parent
GROUPS = [
    "Affirmed (incl. modified)",
    "Reversed",
    "Reversed and remanded",
    "Vacated or vacated/remanded",
    "Mixed affirm/reverse or vacate",
    "Stay, petition or motion granted",
    "Petition denied or appeal dismissed",
    "Certification or no disposition",
    "No disposition code supplied",
]
CODE_TO_GROUP = {
    "2": 0,
    "3": 1,
    "4": 2,
    "5": 3,
    "8": 3,
    "6": 4,
    "7": 4,
    "1": 5,
    "9": 6,
    "10": 7,
    "11": 7,
    "": 8,
}
START, END = 1776, 2026
CUTOFF = date(2026, 12, 7)
SOURCES = json.loads((HERE / "sources.json").read_text())["sources"]


def raw_archive(vintage, cache, fetch):
    entry = SOURCES[vintage]
    path = cache / f"{vintage}.zip"
    if not path.exists() and fetch:
        cache.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(entry["url"], timeout=45) as response:
            path.write_bytes(response.read())
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != entry["sha256"]:
        raise ValueError(f"Hash mismatch: {path}")
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        members = [n for n in archive.namelist() if n.endswith("_caseCentered_Citation.csv")]
        if len(members) != 1:
            raise ValueError(f"Unexpected archive members: {members}")
        # Numeric/code/header fields are ASCII in both editions; names aren't used.
        with archive.open(members[0]) as stream:
            yield from csv.DictReader(io.TextIOWrapper(stream, encoding="latin1"))


def summarize(cache, fetch):
    dispositions = defaultdict(Counter)
    votes = defaultdict(Counter)
    seen = set()
    actual_dates = defaultdict(list)
    for vintage, first, last in (("legacy", 1791, 1945), ("modern", 1946, 2025)):
        for record in raw_archive(vintage, cache, fetch):
            term = int(record["term"])
            case = record["caseId"]
            if case in seen or not first <= term <= last:
                raise ValueError(f"Duplicate or out-of-vintage record: {case}, {term}")
            seen.add(case)
            decided = datetime.strptime(record["dateDecision"], "%m/%d/%Y").date()
            if decided > CUTOFF:
                raise ValueError(f"Future decision: {case}")
            actual_dates[term].append(decided)
            dispositions[term][CODE_TO_GROUP[record["caseDisposition"]]] += 1
            if record["voteUnclear"] == "0" and record["majVotes"] and record["minVotes"]:
                maj, minority = int(record["majVotes"]), int(record["minVotes"])
                if maj > 0 and minority >= 0:
                    votes[term]["coded_votes"] += 1
                    if minority == 0:
                        votes[term]["no_coded_minority"] += 1
    for term in range(START, END + 1):
        available = term in dispositions
        counts = [dispositions[term][i] for i in range(len(GROUPS))] if available else [""] * len(GROUPS)
        if available:
            status = "legacy" if term < 1946 else "modern"
        elif term < 1791:
            status = "pre-scdb"
        elif term == END:
            status = "partial-official-index-only"
        else:
            status = "no-source-rows"
        yield [
            term,
            status,
            sum(counts) if available else "",
            min(actual_dates[term]).isoformat() if available else "",
            max(actual_dates[term]).isoformat() if available else "",
            votes[term]["coded_votes"] if available else "",
            votes[term]["no_coded_minority"] if available else "",
            *counts,
        ]


HEADER = [
    "term",
    "coverage",
    "case_records",
    "first_decision_date",
    "last_decision_date",
    "clear_vote_count",
    "zero_minority_count",
    *GROUPS,
]


def save_summary(path, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(HEADER)
        writer.writerows(rows)


def render(data, path):
    rows = list(csv.DictReader(data.open(encoding="utf-8", newline="")))
    if [int(r["term"]) for r in rows] != list(range(START, END + 1)):
        raise ValueError("Timeline must contain all 1776–2026 term slots")
    years = np.arange(START, END + 1)
    count = np.array([int(r["case_records"]) if r["case_records"] else np.nan for r in rows])
    n = np.array([int(r["clear_vote_count"]) if r["clear_vote_count"] else np.nan for r in rows])
    unanimous = np.array([int(r["zero_minority_count"]) if r["zero_minority_count"] else np.nan for r in rows])
    values = np.array([[int(r[g]) if r[g] != "" else np.nan for r in rows] for g in GROUPS])
    assert np.array_equal(np.nansum(values, axis=0)[~np.isnan(count)], count[~np.isnan(count)])
    np.testing.assert_equal(np.isnan(count), np.all(np.isnan(values), axis=0))
    shares = 100 * values / count
    asof = CUTOFF.year + (CUTOFF - date(CUTOFF.year, 1, 1)).days / 365.0
    colors = dict(bg="#FFFFFF", ink="#203640", axis="#708589", pre="#e5eae8", modern="#216e7a", legacy="#756487", partial="#edc885")
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "text.color": colors["ink"],
            "axes.labelcolor": colors["ink"],
            "axes.edgecolor": colors["axis"],
            "xtick.color": colors["ink"],
            "ytick.color": colors["ink"],
            "figure.facecolor": colors["bg"],
            "axes.facecolor": "white",
        }
    )
    fig = plt.figure(figsize=(16, 10), layout=None)
    gs = fig.add_gridspec(
        3,
        2,
        width_ratios=[1, 0.017],
        height_ratios=[1, 2.45, 0.85],
        left=0.208,
        right=0.948,
        top=0.838,
        bottom=0.234,
        hspace=0.29,
        wspace=0.028,
    )
    top = fig.add_subplot(gs[0, 0])
    mat = fig.add_subplot(gs[1, 0], sharex=top)
    vote = fig.add_subplot(gs[2, 0], sharex=top)
    cax = fig.add_subplot(gs[1, 1])
    for ax in (top, mat, vote):
        ax.axvspan(1776, 1790.5, color=colors["pre"], zorder=0)
        ax.axvspan(2025.5, asof, color=colors["partial"], alpha=0.65, zorder=0)
        ax.axvline(1945.5, color=colors["axis"], lw=0.6, ls="--", zorder=4)
        ax.set_xlim(START, asof)
        ax.spines[["top", "right"]].set_visible(False)
    for source, col in (("legacy", colors["legacy"]), ("modern", colors["modern"])):
        series = np.where([r["coverage"] == source for r in rows], count, np.nan)
        top.plot(years, series, color=col, lw=1.45, label=source)
    top.set_ylabel("SCDB case records")
    top.grid(axis="y", alpha=0.15)
    top.set_title("Case volume per reported term", loc="left", fontsize=12, weight="bold")
    top.tick_params(labelbottom=False)
    cm = plt.colormaps["YlGnBu"].copy()
    cm.set_bad(alpha=0)
    # Mask zeros algebraically for LogNorm; a separate thin coverage band at top
    # and the CSV distinguish zero category counts from missing source terms.
    for i, r in enumerate(rows):
        if r["case_records"]:
            mat.axvspan(years[i] - 0.5, years[i] + 0.5, color="#f1f6ed", zorder=0.05, linewidth=0)
    mesh = mat.imshow(
        np.ma.masked_invalid(np.where(shares > 0, shares, np.nan)),
        aspect="auto",
        interpolation="nearest",
        cmap=cm,
        zorder=1,
        norm=LogNorm(vmin=0.1, vmax=100),
        extent=(1775.5, 2026.5, 8.5, -0.5),
    )
    mat.set_yticks(np.arange(len(GROUPS)), GROUPS, fontsize=8.5)
    mat.set_title("Judgment/disposition shares within each term", loc="left", fontsize=12, weight="bold")
    mat.tick_params(labelbottom=False)
    c = fig.colorbar(mesh, cax=cax, ticks=[0.1, 1, 10, 100])
    c.ax.set_yticklabels(["0.1%", "1%", "10%", "100%"])
    c.ax.tick_params(labelsize=8)
    c.set_label("Share · log scale", fontsize=9)
    vv = 100 * np.divide(unanimous, n, out=np.full_like(n, np.nan), where=n > 0)
    for source, col in (("legacy", colors["legacy"]), ("modern", colors["modern"])):
        vote.plot(years, np.where([r["coverage"] == source for r in rows], vv, np.nan), color=col, lw=1.2)
    vote.set_ylim(-4, 104)
    vote.set_yticks([0, 50, 100], ["0%", "50%", "100%"])
    vote.grid(axis="y", alpha=0.15)
    vote.set_title(
        "Reported vote split: share of clearly coded cases with zero recorded minority votes", loc="left", fontsize=11, weight="bold"
    )
    vote.set_xticks([1776, 1800, 1825, 1850, 1875, 1900, 1925, 1950, 1975, 2000, 2026])
    vote.set_xlabel("SCDB term label · not decision calendar year")
    total = int(np.nansum(count))
    fig.text(0.056, 0.954, "U.S. Supreme Court judgments across the nation’s timeline", fontsize=23, weight="bold")
    fig.text(0.057, 0.913, f"1776 – Dec 7, 2026  |  {total:,} citation-organized disputes in the two SCDB releases", fontsize=12)
    fig.legend(
        handles=[
            Patch(color=colors[k], label=label)
            for k, label in (
                ("pre", "Pre-SCDB record period"),
                ("legacy", "Legacy release, 1791–1945"),
                ("modern", "Modern release, 1946–2025"),
                ("partial", "Current term: separate file"),
            )
        ],
        loc="upper left",
        bbox_to_anchor=(0.052, 0.894),
        ncol=4,
        frameon=False,
        fontsize=10,
    )
    fig.text(
        0.057,
        0.141,
        "1776–1790: predecessor/state archives and formation of the federal Court, not SCDB cases. "
        "Legacy terms 1802 and 1811 have no source rows.",
        fontsize=9.5,
    )
    fig.text(
        0.057,
        0.107,
        "2026 publication check: 5 further entries in term 2025 and 2 in open term 2026 (not pooled). "
        "Official opinions only, not all orders.",
        fontsize=9.5,
    )
    fig.text(
        0.057,
        0.073,
        "Blank term = no observations in this release. Pale green cell = observed term, zero cases in the category. "
        "Missing vote counts and unclear votes excluded from the vote denominator.",
        fontsize=9.5,
    )
    fig.text(
        0.057,
        0.041,
        "Decision sources: SCDB Legacy 07, SCDB 2026 Release 01, Court term 2026 index and slip opinions; "
        "earliest context: Library of Congress and National Archives.",
        fontsize=9.5,
    )
    fig.savefig(path, dpi=155, facecolor=colors["bg"])
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-dir", type=Path)
    parser.add_argument("--fetch", action="store_true", help="With --raw-dir, get missing SCDB ZIPs and verify SHA-256.")
    parser.add_argument("--output", type=Path, default=HERE)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    if args.raw_dir is not None:
        path = args.output / "term-judgments.csv"
        save_summary(path, summarize(args.raw_dir, args.fetch))
    else:
        path = HERE / "term-judgments.csv"
    render(path, args.output / "case_judgment_matrix.png")


if __name__ == "__main__":
    main()
