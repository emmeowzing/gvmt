"""Plot evidence coverage, not measurements, on the shared U.S. calendar."""

import csv
from datetime import date
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
from matplotlib import dates, ticker
from matplotlib import pyplot as plt
from matplotlib.lines import Line2D

ROOT = Path(__file__).resolve().parent
START = date(1776, 1, 1)
AS_OF = date(2026, 12, 7)
INK = "#293840"
MUTED = "#496574"
POINT = "#86529c"
EVIDENCE = "#2e7786"
NO_EVIDENCE = "#dddfe3"
NO_APPLICABLE = "#a8abb4"


def rows(name):
    with (ROOT / name).open(newline="", encoding="utf-8") as f:
        items = list(csv.DictReader(f))
    if not items or any(None in row or None in row.values() for row in items):
        raise ValueError(f"Invalid table: {name}")
    return items


def when(value):
    return date(int(value), 1, 1) if len(value) == 4 else date.fromisoformat(value)


def main():
    inventory = rows("inventory.csv")
    archives = rows("archives.csv")
    ids = {r["source_id"] for r in archives}
    assert len(ids) == len(archives)
    assert all(r["official_url"].startswith("https://") for r in archives)
    assert len({r["id"] for r in inventory}) == len(inventory)
    assert all(set(r["source_ids"].split(";")) <= ids for r in inventory)

    fig, ax = plt.subplots(figsize=(16.0, 10.8), dpi=120)
    fig.subplots_adjust(left=0.295, right=0.95, top=0.84, bottom=0.14)
    fig.text(0.07, 0.941, "U.S. study coverage", fontsize=28, weight="semibold", color=INK)
    fig.text(0.071, 0.900, "1776 to December 7, 2026 · What the audited repository can already show", fontsize=14, color=MUTED)
    ax.set_axisbelow(True)
    for i, r in enumerate(inventory):
        first = when(r["institution_start"]) if r["institution_start"] else START
        if first > START:
            ax.hlines(i, START, first, linewidth=5, color=NO_APPLICABLE)
        ax.hlines(i, first, AS_OF, linewidth=5, color=NO_EVIDENCE)
        items = [when(s) for s in r["start"].split(";")]
        assert all(first <= event <= AS_OF for event in items), r
        if r["mode"] == "series":
            end = when(r["end"])
            assert len(items) == 1 and first <= items[0] < end <= AS_OF, r
            ax.hlines(i, items[0], end, linewidth=5, color=EVIDENCE)
        else:
            assert r["mode"] in {"snapshot", "samples"}, r
            ax.scatter(
                items,
                [i] * len(items),
                marker="D" if r["mode"] == "snapshot" else "o",
                edgecolor="white",
                linewidth=0.45,
                s=31,
                color=POINT,
                zorder=3,
                clip_on=False,
            )
    ax.set_yticks(range(len(inventory)), [r["label"] for r in inventory], fontsize=10)
    ax.invert_yaxis()
    ax.tick_params(axis="y", length=0, pad=10, labelcolor=INK)
    ax.tick_params(axis="x", length=3, colors=MUTED, labelsize=9)
    ax.set_xlim(START, AS_OF)
    ticks = [START, *[date(y, 1, 1) for y in range(1800, 2026, 25)], AS_OF]
    ax.xaxis.set_major_locator(ticker.FixedLocator(dates.date2num(ticks)))
    ax.xaxis.set_major_formatter(dates.DateFormatter("%Y"))
    # Show the required right edge without overlapping the nearby 2025 label.
    ticks = [d for d in ticks if d.year != 2025]
    ax.xaxis.set_major_locator(ticker.FixedLocator(dates.date2num(ticks)))
    ax.grid(axis="x", color="#eef1f2")
    for spine in ("top", "left", "right"):
        ax.spines[spine].set_visible(False)
    ax.spines["bottom"].set_color(NO_EVIDENCE)
    legend = [
        Line2D([], [], color=EVIDENCE, lw=5, label="Covered source interval"),
        Line2D([], [], color=POINT, marker="o", lw=0, label="Dated observation or sample"),
        Line2D([], [], color=NO_EVIDENCE, lw=5, label="Not covered in this study"),
        Line2D([], [], color=NO_APPLICABLE, lw=5, label="Institution not yet applicable"),
    ]
    fig.legend(handles=legend, loc="center", bbox_to_anchor=(0.625, 0.081), ncol=4, frameon=False, fontsize=9.5)
    fig.text(
        0.07,
        0.03,
        "Intervals show input reach, not completeness. The final cutoff is the audit date, not a claim of live data.",
        fontsize=10,
        color=MUTED,
    )
    fig.savefig(ROOT / "coverage-map.png", metadata={"Software": "gvmt evidence coverage"})
    plt.close(fig)
    print(f"Validated {len(inventory)} study views and {len(archives)} source references")


if __name__ == "__main__":
    main()
