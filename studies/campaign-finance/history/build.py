"""Rebuild the FEC coverage chart from manually verified official summary tables."""

import csv
from datetime import date
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

ROOT = Path(__file__).resolve().parent
CHECKPOINT = date(2026, 12, 7)
ARCHIVE = "https://www.fec.gov/resources/news_releases/1982/19820307_CandidateActivity.pdf"
SOURCE_2000 = "https://www.fec.gov/updates/fec-reports-on-congressional-financial-activity-for-2000/"
SOURCE_2014 = "https://www.fec.gov/updates/statistical-summary-of-24-month-campaign-activity-of-the-2013-2014-election-cycle/"
SOURCE_2024 = "https://www.fec.gov/updates/statistical-summary-of-24-month-campaign-activity-of-the-2023-2024-election-cycle/"
SOURCE_2026 = "https://www.fec.gov/updates/statistical-summary-of-18-month-campaign-activity-of-the-2025-2026-election-cycle/"
# Amounts are nominal millions, at the source's published precision.
FULL = [
    (1978, 1909, "199.4", "194.8"),
    (1980, 2288, "248.797654", "238.956042"),
    (1982, 2240, "354.7", "342.4"),
    (1984, 2036, "397.2", "374.1"),
    (1986, 1873, "472.0", "450.9"),
    (1988, 1792, "477.6", "459.0"),
    (1990, 1759, "471.7", "446.3"),
    (1992, 2950, "659.3", "680.2"),
    (1994, 2376, "740.5", "725.2"),
    (1996, 2605, "790.5", "765.3"),
    (1998, 2100, "781.3", "740.4"),
    (2000, 2416, "1047.3", "1005.6"),
    (2002, 1384, "979.3", "951.1"),
    (2004, 1406, "1205.7", "1157.4"),
    (2006, 1482, "1444.2", "1422.9"),
    (2008, 1544, "1417.0", "1383.9"),
    (2010, 2198, "1860.4", "1833.6"),
    (2012, 1949, "1878.8", "1847.2"),
    (2014, 1678, "1669.4", "1615.0"),
    (2016, 1617, "1644.3", "1597.0"),
    (2018, 2491, "2774.0", "2718.3"),
    (2020, 2371, "4005.3", "3765.2"),
    (2022, 2656, "3756.1", "3726.7"),
    (2024, 2152, "3801.5", "3704.2"),
]
INTERIM = [
    (2014, 1607, "1143.4", "766.7"),
    (2016, 1556, "1092.1", "698.9"),
    (2018, 2415, "1699.2", "1132.2"),
    (2020, 2273, "1908.3", "1199.1"),
    (2022, 2585, "2422.8", "1756.7"),
    (2024, 2064, "2463.3", "1834.4"),
    (2026, 2742, "2799.1", "2036.7"),
]


def full_source(year):
    if year == 1978:
        return ARCHIVE + "#page=1"
    if year == 1980:
        return ARCHIVE + "#page=3"
    if year <= 2000:
        return SOURCE_2000
    return SOURCE_2014 if year < 2014 else SOURCE_2024


def write_csv():
    assert [r[0] for r in FULL] == list(range(1978, 2025, 2))
    assert [r[0] for r in INTERIM] == list(range(2014, 2027, 2))
    with (ROOT / "fec-congressional-cycle-totals.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            [
                "scope",
                "cycle_end_year",
                "coverage_start",
                "coverage_end",
                "candidate_count",
                "receipts_nominal_million_usd",
                "disbursements_nominal_million_usd",
                "source_url",
            ]
        )
        w.writerow(["general_election_candidates_only", 1976, "1975-01-01", "1976-12-31", 924, "104.9", "99.0", ARCHIVE + "#page=2"])
        for y, n, r, d in FULL:
            w.writerow(["full_cycle_congressional_candidates", y, f"{y - 1}-01-01", f"{y}-12-31", n, r, d, full_source(y)])
        for y, n, r, d in INTERIM:
            w.writerow(["matched_18_month_congressional_candidates", y, f"{y - 1}-01-01", f"{y}-06-30", n, r, d, SOURCE_2026])


def figure():
    ink, purple, sage, pale = "#28223B", "#7050A0", "#48735B", "#E8E2F0"
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "text.color": ink, "axes.labelcolor": ink})
    fig = plt.figure(figsize=(12.2, 8.5), facecolor="#FFFFFF", layout=None)
    grid = fig.add_gridspec(3, 1, height_ratios=[0.65, 2.4, 1.55], left=0.09, right=0.96, top=0.75, bottom=0.105, hspace=0.55)
    rail = fig.add_subplot(grid[0])
    main = fig.add_subplot(grid[1])
    inset = fig.add_subplot(grid[2])
    fig.text(0.09, 0.94, "Federal congressional campaign finances", fontsize=27, weight="bold")
    fig.text(
        0.09, 0.900, "Official FEC candidate-committee totals · nominal millions of U.S. dollars · checked December 7, 2026", fontsize=12
    )

    def span(left, right, y, color, lw=8):
        rail.plot([left, right], [y, y], color=color, lw=lw, solid_capstyle="butt")

    rail.set(xlim=(1776, 2030), ylim=(0, 1))
    span(1776, 2026.94, 0.48, pale)
    span(1977, 2025, 0.48, purple)
    rail.scatter([1976, 2026.49], [0.48, 0.48], c=[ink, sage], s=36, zorder=4)
    rail.annotate(
        "1910 disclosure law", (1910, 0.48), (1910, 0.78), ha="center", fontsize=9, arrowprops={"arrowstyle": "-", "color": "#777"}
    )
    rail.annotate(
        "1976 narrower benchmark¹", (1976, 0.48), (1997, 0.76), ha="right", fontsize=9, arrowprops={"arrowstyle": "-", "color": "#777"}
    )
    rail.set_xticks([1776, 1850, 1900, 1950, 2026])
    rail.set_yticks([])
    rail.set_title("Archive context  ·  gray span has no comparable nationwide FEC series", loc="left", fontsize=12, pad=10)
    for s in rail.spines.values():
        s.set_visible(False)
    rail.tick_params(axis="x", length=0)
    for ax in (main, inset):
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", alpha=0.18)
        ax.set_ylabel("Nominal USD millions")
    y, n, r, d = zip(*FULL)
    main.plot(y, list(map(float, r)), color=purple, marker="o", ms=3)
    main.plot(y, list(map(float, d)), color=sage, marker="o", ms=3)
    main.scatter([1976, 1976], [104.9, 99.0], facecolors="none", edgecolors=[purple, sage], s=40, zorder=3)
    main.set_xticks([1976, 1980, 1990, 2000, 2010, 2020, 2024, 2026])
    main.set_xlim(1974.6, 2027.2)
    main.set_title("Completed two-year cycles  ·  1976 shown separately as a narrower source", loc="left", fontsize=12)
    years, n, r, d = zip(*INTERIM)
    inset.plot(years, list(map(float, r)), color=purple, marker="o", ms=4)
    inset.plot(years, list(map(float, d)), color=sage, marker="o", ms=4)
    inset.set(xlim=(2013.4, 2026.6), xticks=years)
    inset.set_title("Like-for-like comparison  ·  first 18 months only (through June 30 of each election year)", loc="left", fontsize=12)
    for ax in (main, inset):
        ax.set_ylim(bottom=0)
    fig.legend(
        handles=[
            Line2D([0], [0], color=purple, label="Candidate receipts"),
            Line2D([0], [0], color=sage, label="Candidate disbursements"),
            Line2D([0], [0], marker="o", ls="", mfc="none", color=ink, label="1976: general-election candidates only"),
            Patch(color=pale, label="No comparable observed series"),
        ],
        loc="upper left",
        bbox_to_anchor=(0.08, 0.875),
        ncol=4,
        frameon=False,
        fontsize=9,
    )
    fig.text(
        0.09,
        0.052,
        "¹ 1976 is not directly comparable: fewer candidates and additional netting. Sources, filing rules and candidate populations change over time.",
        fontsize=9,
    )
    fig.text(
        0.09,
        0.030,
        "Not inflation-adjusted. Outside spending, presidential, party and PAC totals are not added. Full 2026 totals are not yet available.",
        fontsize=9,
    )
    fig.savefig(ROOT / "fec-congressional-cycle-history.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    write_csv()
    figure()
