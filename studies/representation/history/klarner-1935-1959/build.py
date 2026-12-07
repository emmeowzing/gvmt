"""Render the separate, non-statutory Klarner chamber-total comparison."""

import csv
import io
import sys
from datetime import date
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
# Resolve the parent study's shared renderer before importing it.
import matplotlib  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from build import (  # noqa: E402
    CMAP,
    DURATION_MS,
    FINAL_DURATION_MS,
    LIMIT,
    NO_DATA,
    NOT_ADMITTED,
    NOT_APPLICABLE,
    frames,
    read_events,
    state_order,
    timeline,
)
from matplotlib.dates import date2num  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402


def main():
    dates = {date(y, 12, 31) for y in range(1935, 1960)}
    official = read_events(ROOT.parent / "observations.csv", ROOT.parent / "snapshot-1902.csv")
    years = {
        day: [r for r in rows if r[1] in {"admission", "population", "federal_house"}]
        for day, rows in official.items()
        if day <= max(dates)
    }
    for day in dates:
        years.setdefault(day, [])
    with (ROOT / "observations.csv").open(newline="") as f:
        for r in csv.DictReader(f):
            day = date(int(r["election_year"]), 12, 31)
            metric = {"upper": "state_upper", "lower": "state_house"}[r["chamber"]]
            years[day].append((r["state"], metric, int(r["reported_total"]), True, "KLARNER", "year"))

    order = state_order()
    f, axes = plt.subplots(2, 2, figsize=(14, 12), dpi=104)
    f.subplots_adjust(top=0.85, bottom=0.201, left=0.073, right=0.919, hspace=0.195, wspace=0.16)
    f.suptitle("Cross-state representation · Klarner alternate series", y=0.975, fontsize=22, weight="semibold")
    date_line = f.text(0.5, 0.929, "", ha="center", fontsize=16, weight="semibold")
    f.text(0.5, 0.899, "Klarner election-year chamber totals are not verified statutory seat counts.", ha="center", color="#39536b")
    images = []
    for ax, title in zip(
        axes.flat,
        (
            "State lower house · Klarner",
            "State upper / unicameral · Klarner",
            "U.S. House · historical allocations",
            "U.S. Senate · entire state per senator",
        ),
        strict=True,
    ):
        ax.set_title(title, fontsize=13, loc="left", pad=8)
        ax.set_xticks(range(50), order, rotation=90, fontsize=5.7)
        ax.set_yticks(range(50), order, fontsize=5.7)
        ax.tick_params(length=1, width=0.4, pad=2)
        images.append(ax.imshow(np.zeros((50, 50, 3)), interpolation="nearest"))
    cax = f.add_axes([0.915, 0.22, 0.015, 0.535])
    bar = f.colorbar(
        plt.cm.ScalarMappable(norm=matplotlib.colors.Normalize(-LIMIT, LIMIT), cmap=CMAP), cax=cax, ticks=[-7, -4, -1, 0, 1, 4, 7]
    )
    bar.set_label("log₂(row ÷ column) · +1 is twice the resident base")
    f.legend(
        handles=[
            Patch(facecolor=col, label=label)
            for col, label in [
                (NOT_ADMITTED, "Not yet admitted"),
                (NO_DATA, "Admitted · no usable ratio"),
                (NOT_APPLICABLE, "Chamber does not exist"),
            ]
        ],
        loc="lower center",
        bbox_to_anchor=(0.5, 0.148),
        ncol=3,
        frameon=False,
    )
    f.text(
        0.5,
        0.132,
        "All 50 present-day states stay in the same order. State totals are used only in their observed election year.",
        ha="center",
        fontsize=9,
    )
    f.text(
        0.5,
        0.109,
        "Amounts compare population per reported state or allocated federal House seat; U.S. Senate uses statewide population.",
        ha="center",
        fontsize=9,
    )

    point = timeline(f, min(dates), max(dates), "Klarner overlay: 1935–1959 election years only · outside the overlay is muted")
    saved = []
    with (ROOT / "frames.csv").open("w", newline="") as store:
        writer = csv.writer(store, lineterminator="\n")
        writer.writerow(
            ("year", "states_admitted", "state_lower_coverage", "state_upper_coverage", "federal_house_coverage", "federal_senate_coverage")
        )
        for day, _, _, count, data, _, coverage in frames(dict(sorted(years.items())), order):
            if day not in dates:
                continue
            date_line.set_text(f"{day.year} election year  |  {count} of 50 states admitted")
            point.set_xdata([date2num(day)])
            for image, mat in zip(images, data, strict=True):
                image.set_data(mat)
            stream = io.BytesIO()
            f.savefig(stream, format="png")
            img = stream.getvalue()
            with Image.open(stream) as png:
                width = 880
                size = (width, round(width * png.height / png.width))
                saved.append(png.convert("RGB").resize(size, Image.Resampling.LANCZOS).quantize(colors=96, dither=Image.Dither.NONE))
            writer.writerow((day.year, count, *coverage))
    plt.close(f)
    (ROOT / "latest.png").write_bytes(img)
    gif = ROOT / "klarner_chamber_totals.gif"
    delays = [DURATION_MS] * (len(saved) - 1) + [FINAL_DURATION_MS]
    saved[0].save(gif, save_all=True, append_images=saved[1:], duration=delays, loop=0, disposal=1)
    with Image.open(gif) as a:
        assert a.n_frames == len(saved) == 25 and a.info["loop"] == 0
        for i, expected in enumerate(saved):
            a.seek(i)
            assert a.info["duration"] == delays[i]
            assert a.convert("RGB").tobytes() == expected.convert("RGB").tobytes()
    print(gif)


if __name__ == "__main__":
    main()
