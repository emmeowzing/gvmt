"""Plot observed evidence categories, without equating collection and events."""

import csv
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.lines import Line2D

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / "historical-coverage" / "evidence.csv"
START, FINAL = 1776, 2026.93
COLORS = {
    "verified_interval": "#2c7785",
    "current_snapshot": "#bc7849",
    "verified_session": "#28633d",
    "verified_inventory": "#9272ac",
    "verified_sample": "#71438c",
    "selected_cases": "#71438c",
    "source_probe": "#ad6879",
}
STYLES = [
    ("verified_interval", "Interval evidence"),
    ("current_snapshot", "Current snapshot"),
    ("verified_session", "Verified session"),
    ("verified_inventory", "Inventory"),
    ("verified_sample", "Sample / selected cases"),
    ("source_probe", "Source probe"),
]


def main():
    with SOURCE.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    by_mark = defaultdict(set)
    for r in rows:
        year = int(r["year"])
        assert START <= year <= FINAL and r["status"] in COLORS and r["jurisdiction"]
        status = "verified_sample" if r["status"] == "selected_cases" else r["status"]
        by_mark[r["layer"], year, status].add(r["jurisdiction"])
    layers = sorted({r["layer"] for r in rows})
    fig, (overview, detail) = plt.subplots(2, 1, figsize=(12.8, 8.1), dpi=125, gridspec_kw={"height_ratios": [1, 2]})
    fig.subplots_adjust(left=0.23, right=0.95, top=0.81, bottom=0.21, hspace=0.48)
    fig.text(0.075, 0.93, "When does collected evidence begin?", size=24, weight="semibold")
    fig.text(0.075, 0.882, "Mixed state and federal evidence ledger · 1776 to December 7, 2026", size=12, color="#496574")
    for ax, first in [(overview, START), (detail, 1999.4)]:
        ax.set_xlim(first, FINAL)
        ax.set_ylim(-0.6, len(layers) - 0.36)
        ax.invert_yaxis()
        ax.set_yticks(range(len(layers)), [s.replace("_", " ").title() for s in layers], fontsize=8.4)
        ax.tick_params(axis="y", length=0, pad=7)
        ax.tick_params(axis="x", labelsize=8)
        for i, layer in enumerate(layers):
            ax.hlines(i, first, FINAL, color="#e5e7e9", lw=1.4, zorder=0)
        for (layer, year, status), jurisdictions in sorted(by_mark.items()):
            if first <= year <= FINAL:
                dy = 0 if ax == overview else (list(dict(STYLES)).index(status) - 2.5) * 0.103
                ax.scatter(
                    year,
                    layers.index(layer) + dy,
                    s=12 + len(jurisdictions) * 1.9,
                    color=COLORS[status],
                    alpha=0.83,
                    edgecolor="none",
                    zorder=2,
                )
        for spine in ("top", "right", "left"):
            ax.spines[spine].set_visible(False)
        ax.spines["bottom"].set_color("#bbc6cd")
    overview.set_xticks([1776, 1800, 1850, 1900, 1950, 2000, 2026])
    detail.set_xticks([2000, 2005, 2010, 2015, 2020, 2026])
    overview.set_title("Full U.S. timeline", loc="left", fontsize=11, pad=10)
    detail.set_title("Observed years, magnified", loc="left", fontsize=11, pad=10)
    fig.legend(
        handles=[Line2D([], [], marker="o", color=COLORS[k], lw=0, label=label) for k, label in STYLES],
        bbox_to_anchor=(0.575, 0.139),
        loc="center",
        ncol=3,
        fontsize=8.4,
        frameon=False,
    )
    fig.text(
        0.075,
        0.063,
        "Larger markers = more distinct jurisdictions within that year, layer and status. No mark means no entry in this ledger,",
        size=9,
        color="#496574",
    )
    fig.text(
        0.075,
        0.040,
        "not no activity. Recorded intervals and samples have different meanings; this is coverage evidence, not an event census.",
        size=9,
        color="#496574",
    )
    fig.savefig(HERE / "evidence-reach.png", metadata={"Software": "gvmt mixed evidence ledger"})
    plt.close(fig)
    print(f"Read {len(rows)} records; plotted {len(by_mark)} year-layer-status groups")


if __name__ == "__main__":
    main()
