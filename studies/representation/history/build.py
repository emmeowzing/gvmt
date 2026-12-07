"""Render the historical four-panel representation matrix without network access."""

from __future__ import annotations

import argparse
import csv
import io
import os
import tempfile
from collections import defaultdict
from datetime import date
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "gvmt-representation-history-mpl"))
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import to_rgb
from matplotlib.dates import date2num
from matplotlib.patches import Patch
from PIL import Image

ROOT = Path(__file__).resolve().parent
DURATION_MS = 500
FINAL_DURATION_MS = 5000
GIF_WIDTH = 855
TIMELINE_START = date(1776, 1, 1)
AS_OF = date(2026, 12, 7)
METRICS = (
    ("state_house", "State House / Assembly"),
    ("state_upper", "State Senate / Nebraska unicameral"),
    ("federal_house", "U.S. House"),
    ("federal_senate", "U.S. Senate: entire state per senator"),
)
NOT_ADMITTED, NO_DATA, NOT_APPLICABLE = "#303a49", "#f3d697", "#a7b5c3"
CMAP = matplotlib.colormaps["RdBu_r"]
# Fixed scale and state order in every frame; match the current-study conventions.
LIMIT = 7
FEDERAL_START = date(1789, 3, 4)
NE_UNICAMERAL = date(1937, 1, 5)


def read_events(path, snapshot):
    records = defaultdict(list)
    valid = {"admission", "population", *(key for key, _ in METRICS)}
    seen = set()
    for filename, overlay in ((path, False), (snapshot, True)):
        with filename.open(newline="") as f:
            for r in csv.DictReader(f):
                t, s, k, v = date.fromisoformat(r["date"]), r["state"], r["metric"], int(r["value"])
                assert (t, s, k) not in seen and k in valid and v > 0 and len(s) == 2, r
                assert r["precision"] in {"year", "day"}, r
                seen.add((t, s, k))
                records[t].append((s, k, v, overlay, r["source"], r["precision"]))
    return dict(sorted(records.items()))


def state_order():
    # Joined by the alphabetical order in the parent study data.
    labels = "AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY".split()
    with (ROOT.parent / "state_representation.csv").open(newline="") as f:
        modern = sorted(csv.DictReader(f), key=lambda r: r["state"])
    pop = {label: int(row["population"]) for label, row in zip(labels, modern, strict=True)}
    return sorted(labels, key=lambda label: (-pop[label], label))


def matrix(values, status):
    """Return RGB matrix; non-applicable/unadmitted/unknown are distinct."""
    valid = status == 3
    log = np.zeros(50)
    log[valid] = np.log2(values[valid])
    ratios = log[:, None] - log[None, :]
    out = CMAP(np.clip((ratios + LIMIT) / (2 * LIMIT), 0, 1))[..., :3]
    for idx, color in [(2, NOT_APPLICABLE), (1, NO_DATA), (0, NOT_ADMITTED)]:
        mask = (status[:, None] == idx) | (status[None, :] == idx)
        out[mask] = to_rgb(color)
    return out


def frames(events, order):
    current = defaultdict(dict)
    for when, changes in events.items():
        overlays = {}
        for s, k, v, overlay, _, _ in changes:
            assert s in order, s
            if overlay:
                overlays[s, k] = v
            else:
                current[s][k] = v
        admitted = np.array(["admission" in current[s] for s in order])
        ins = [(s, v) for s, k, v, _, _, _ in changes if k == "admission"]
        actual_dates = any(precision == "day" for _, _, _, _, _, precision in changes)
        reason = []
        if ins:
            reason.append("Statehood / ratification: " + ", ".join(s for s, _ in ins))
        all_kind = {k for _, k, _, _, _, _ in changes}
        if "population" in all_kind:
            reason.append("resident population")
        if "federal_house" in all_kind:
            reason.append("U.S. House allocations")
        if {"state_house", "state_upper"} & all_kind:
            reason.append("state chamber sizes")
        matrices, statuses, coverage = [], [], []
        for key, _ in METRICS:
            values = np.zeros(50)
            status = admitted.astype(np.uint8)
            for i, s in enumerate(order):
                if not admitted[i]:
                    continue
                if s == "NE" and key == "state_house" and when >= NE_UNICAMERAL:
                    status[i] = 2
                    continue
                pop = current[s].get("population")
                seats = overlays.get((s, key), current[s].get(key))
                if key == "federal_senate":
                    # Each senator represents the entire state; use population once.
                    seats = 1 if when >= FEDERAL_START else None
                if pop is not None and seats is not None:
                    values[i] = pop / seats
                    status[i] = 3
            statuses.append(status)
            coverage.append(int((status == 3).sum()))
            matrices.append(matrix(values, status))
        yield when, "; ".join(reason), actual_dates, int(admitted.sum()), matrices, statuses, coverage


def timeline(fig, source_start, source_end, caption):
    """Fixed calendar context. A colored span is an event window, not continuous coverage."""
    axis = fig.add_axes([0.105, 0.028, 0.79, 0.036])
    axis.set_xlim(date2num(TIMELINE_START), date2num(AS_OF))
    axis.set_ylim(0, 1)
    axis.set_yticks([])
    ticks = [TIMELINE_START, *(date(y, 1, 1) for y in (1825, 1875, 1925, 1975)), AS_OF]
    axis.set_xticks(date2num(ticks), [str(t.year) for t in ticks])
    axis.tick_params(axis="x", length=0, pad=1, labelsize=8, labelcolor="#39485b")
    for spine in axis.spines.values():
        spine.set_visible(False)
    axis.hlines(0.46, *date2num([TIMELINE_START, AS_OF]), color="#c9d0d8", linewidth=4)
    axis.hlines(0.46, *date2num([source_start, source_end]), color="#526f88", linewidth=4)
    (point,) = axis.plot(
        [date2num(source_start)],
        [0.46],
        marker="o",
        color="#142a41",
        markersize=6,
        markeredgecolor="white",
        markeredgewidth=0.9,
        linestyle="none",
        clip_on=False,
        zorder=4,
    )
    fig.text(0.5, 0.070, caption, ha="center", fontsize=9, color="#39485b")
    return point


def presentation_events(events):
    """Add two context dates without introducing or changing an observation."""
    assert TIMELINE_START < FEDERAL_START < AS_OF
    assert min(events) > TIMELINE_START and max(events) < AS_OF
    return {date(1776, 7, 4): [], **events, AS_OF: []}


def render(events, order, out, frame_dir=None):
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10})
    fig, axs = plt.subplots(2, 2, figsize=(14, 12), dpi=104, facecolor="white")
    fig.subplots_adjust(top=0.855, bottom=0.201, left=0.073, right=0.919, hspace=0.195, wspace=0.16)
    fig.suptitle("Cross-state representation ratios", y=0.974, fontsize=24, weight="semibold")
    date_line = fig.text(0.5, 0.925, "", ha="center", fontsize=15, weight="semibold")
    event_line = fig.text(0.5, 0.897, "", ha="center", color="#39536b")
    images = []
    for ax, (_, title) in zip(axs.flat, METRICS, strict=True):
        ax.set_title(title, fontsize=13, loc="left", pad=8)
        ax.set_xticks(range(50), order, rotation=90, fontsize=5.7)
        ax.set_yticks(range(50), order, fontsize=5.7)
        ax.tick_params(length=1, width=0.4, pad=2)
        images.append(ax.imshow(np.zeros((50, 50, 3)), interpolation="nearest"))
    cax = fig.add_axes([0.915, 0.21, 0.015, 0.555])
    sm = plt.cm.ScalarMappable(norm=matplotlib.colors.Normalize(-LIMIT, LIMIT), cmap=CMAP)
    bar = fig.colorbar(sm, cax=cax, ticks=[-7, -4, -1, 0, 1, 4, 7])
    bar.set_label("log₂(row ÷ column) · +1 is twice the resident base")
    fig.legend(
        handles=[
            Patch(facecolor=col, label=label)
            for col, label in [
                (NOT_ADMITTED, "Not yet admitted"),
                (NO_DATA, "Admitted · missing source data"),
                (NOT_APPLICABLE, "Chamber does not exist"),
            ]
        ],
        loc="lower center",
        bbox_to_anchor=(0.5, 0.148),
        ncol=3,
        frameon=False,
    )
    fig.text(
        0.5,
        0.132,
        "All 50 modern states stay in the same order (2025 resident population). Latest observed population is held between observations.",
        ha="center",
        fontsize=9,
    )
    fig.text(
        0.5,
        0.109,
        "State and U.S. House: population ÷ authorized seats. U.S. Senate: whole state per senator. No estimates for missing seats.",
        ha="center",
        fontsize=9,
    )
    first_ratio = next(r[0] for r in frames(events, order) if any(r[6]))
    start, end = min(events), max(events)
    point = timeline(
        fig, start, end, f"Source events {start.year}–{end.year} · first ratios {first_ratio.year} · coverage is not continuous"
    )
    saved = []
    last_observed_image = None
    if frame_dir:
        frame_dir.mkdir(parents=True, exist_ok=True)
    with (out / "frames.csv").open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(
            (
                "date",
                "date_display",
                "event",
                "states_admitted",
                "state_house_coverage",
                "state_upper_coverage",
                "federal_house_coverage",
                "federal_senate_coverage",
                "frame_kind",
            )
        )
        for day, reason, actual_day, count, data, statuses, coverage in frames(presentation_events(events), order):
            kind = "source_event" if day in events else "calendar_context"
            label = day.isoformat() if actual_day or kind == "calendar_context" else str(day.year)
            if day == AS_OF:
                reason = f"Calendar endpoint only · shows the latest source snapshot ({end.isoformat()})"
            elif kind == "calendar_context":
                reason = "Before modern state ratifications and usable seat or population records in this study"
            date_line.set_text(f"{label}  |  {count} of 50 states admitted")
            event_line.set_text(reason)
            point.set_xdata([date2num(day)])
            for ax, image, cell, status in zip(axs.flat, images, data, statuses, strict=True):
                image.set_data(cell)
                for tick, s in zip(ax.get_xticklabels(), status, strict=True):
                    tick.set_color("#161b22" if s else "#687485")
                for tick, s in zip(ax.get_yticklabels(), status, strict=True):
                    tick.set_color("#161b22" if s else "#687485")
            stream = io.BytesIO()
            fig.savefig(stream, format="png", metadata={"Software": "gvmt representation history"})
            file = stream.getvalue()
            if day == end:
                last_observed_image = file
            if frame_dir:
                (frame_dir / f"{day}.png").write_bytes(file)
            with Image.open(stream) as source:
                height = round(GIF_WIDTH * source.height / source.width)
                small = source.convert("RGB").resize((GIF_WIDTH, height), Image.Resampling.LANCZOS)
                saved.append(small.quantize(colors=96, dither=Image.Dither.NONE))
            writer.writerow((day, label, reason, count, *coverage, kind))
    plt.close(fig)
    assert last_observed_image is not None
    (out / "latest.png").write_bytes(last_observed_image)
    gif = out / "cross_state_history.gif"
    delays = [DURATION_MS] * (len(saved) - 1) + [FINAL_DURATION_MS]
    saved[0].save(gif, save_all=True, append_images=saved[1:], duration=delays, loop=0, disposal=1)
    with Image.open(gif) as decoded:
        assert decoded.n_frames == len(saved) and decoded.info["loop"] == 0
        for i, expected in enumerate(saved):
            decoded.seek(i)
            assert decoded.info["duration"] == delays[i]
            assert decoded.convert("RGB").tobytes() == expected.convert("RGB").tobytes(), i
    return gif


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", default=ROOT, type=Path)
    p.add_argument("--frames", type=Path, help="Also save one full-size PNG per event date")
    args = p.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    result = render(read_events(ROOT / "observations.csv", ROOT / "snapshot-1902.csv"), state_order(), args.out, args.frames)
    print(result)


if __name__ == "__main__":
    main()
