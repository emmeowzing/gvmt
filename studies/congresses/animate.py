"""Build a contextual loop from the source plots in INDEX.md order."""

import argparse
import csv
import re
from collections import defaultdict
from datetime import date
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlparse

from matplotlib import font_manager
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
DURATION_MS = 1_000
FINAL_DURATION_MS = 5_000
WIDTH = 1060
PLOT_WIDTH = 990
PLOT_TOP = 158
PLOT_HEIGHT = 660
HEIGHT = 940
AS_OF = date(2026, 12, 7)
US_START = date(1776, 1, 1)
OUTPUT = ROOT / "congresses.gif"

INK = "#142638"
MUTED = "#4d6374"
RULE = "#c9d5df"
ACCENT = "#2E5368"
PANEL = "#FFFFFF"


def term_start(number):
    """Boundary of the congressional term, not a session opening date."""
    year = 1789 + 2 * (number - 1)
    return date(year, 3, 4) if number <= 73 else date(year, 1, 3)


@lru_cache(maxsize=None)
def font(size, bold=False):
    family = font_manager.FontProperties(family="DejaVu Sans", weight="bold" if bold else "normal")
    return ImageFont.truetype(font_manager.findfont(family), size=size)


def date_text(day):
    return f"{day:%b} {day.day}, {day.year}"


def congress_rows():
    index = (ROOT / "INDEX.md").read_text(encoding="utf-8")
    rows = re.findall(r"^\| (\d+) \| \[PNG\]\((congress-\d{3}\.png)\) \|", index, re.M)
    if not rows or any(
        int(number) != i or filename != f"congress-{i:03d}.png"
        for i, (number, filename) in enumerate(rows, 1)
    ):
        raise ValueError("Expected consecutive Congress rows starting with Congress 1")
    return [(int(n), filename) for n, filename in rows]


def read_events(path, expected):
    groups = defaultdict(list)
    with path.open(newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            n, day = int(row["congress"]), date.fromisoformat(row["date"])
            label, url = row["event"].strip(), row["source_url"].strip()
            source = urlparse(url)
            if not 1 <= n <= expected or not term_start(n) <= day < term_start(n + 1) or day > AS_OF:
                raise ValueError(f"Event outside its term or as-of date: {row}")
            if not label or not source.netloc or source.scheme != "https":
                raise ValueError(f"Missing event label or secure source: {row}")
            groups[n].append((day, label, url))
    for number in range(1, expected + 1):
        if len(groups[number]) != 3 or len({row[1] for row in groups[number]}) != 3:
            raise ValueError(f"Congress {number} requires three distinct sourced events")
        groups[number].sort()
    return groups


def overview_x(day, first, last, left, right):
    return round(left + (day - first).days / (last - first).days * (right - left))


def frame(number, source, events, total):
    img = Image.new("RGB", (WIDTH, HEIGHT), "white")
    draw = ImageDraw.Draw(img)
    draw.rectangle((0, 0, WIDTH, PLOT_TOP - 2), fill=PANEL)
    draw.rectangle((35, 23, 41, 125), fill=ACCENT)
    draw.text((55, 25), "THREE ISSUES OF THE TERM", font=font(18, True), fill=INK)
    for i, (day, label, _) in enumerate(events):
        y = 57 + i * 28
        draw.text((56, y), day.isoformat(), font=font(15, True), fill=ACCENT)
        size = 18
        while draw.textlength(label, font=font(size)) > 835 and size > 13:
            size -= 1
        if draw.textlength(label, font=font(size)) > 835:
            raise ValueError(f"Overwide event for Congress {number}: {label}")
        draw.text((180, y - 2), label, font=font(size), fill=INK)
    draw.line((0, PLOT_TOP - 2, WIDTH, PLOT_TOP - 2), fill=RULE, width=1)

    with Image.open(source) as source_img:
        rgba = source_img.convert("RGBA")
        bg = Image.new("RGBA", rgba.size, "white")
        bg.alpha_composite(rgba)
        bg.thumbnail((PLOT_WIDTH, PLOT_HEIGHT), Image.Resampling.LANCZOS)
        img.paste(bg.convert("RGB"), ((WIDTH - bg.width) // 2, PLOT_TOP + (PLOT_HEIGHT - bg.height) // 2))

    footer = PLOT_TOP + PLOT_HEIGHT
    draw.rectangle((0, footer, WIDTH, HEIGHT), fill=PANEL)
    draw.line((0, footer, WIDTH, footer), fill=RULE, width=1)
    start, end = term_start(number), term_start(number + 1)
    live = end > AS_OF
    span = f"{date_text(start)} to {date_text(end)}" + (" (scheduled end)" if live else "")
    draw.text((36, footer + 17), f"CONGRESSIONAL TERM  ·  {span}", font=font(19, True), fill=INK)
    draw.text((WIDTH - 35, footer + 21), f"{number} / {total}", anchor="ra", font=font(15, True), fill=ACCENT)
    left, right, track_y = 37, WIDTH - 37, footer + 67
    first, last = US_START, AS_OF
    pos = lambda day: overview_x(day, first, last, left, right)
    draw.rounded_rectangle((left, track_y, right, track_y + 6), radius=3, fill=RULE)
    draw.rounded_rectangle((pos(term_start(1)), track_y, right, track_y + 6), radius=3, fill="#9badbf")
    a, b = pos(start), pos(min(end, AS_OF))
    draw.rounded_rectangle((a, track_y - 5, b, track_y + 11), radius=3, fill=ACCENT)
    center = (a + b) // 2
    draw.polygon([(center - 4, track_y - 12), (center + 4, track_y - 12), (center, track_y - 7)], fill=ACCENT)
    ticks = [first, *(date(year, 1, 1) for year in range(1800, last.year - 7, 25)), last]
    for day in ticks:
        x = pos(day)
        draw.line((x, track_y + 9, x, track_y + 13), fill=MUTED, width=1)
        draw.text((x, track_y + 18), str(day.year), anchor="mt", font=font(14), fill=MUTED)
    return img


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--plots", type=Path, default=ROOT, help="Directory of original or refreshed congress-NNN PNGs")
    p.add_argument("--events", type=Path, default=ROOT / "context-events.csv")
    p.add_argument("--frames", type=Path, help="Optional directory for contextual PNGs at GIF dimensions")
    p.add_argument("--preview", type=int, help="Render just this Congress to --frames (requires the full event CSV)")
    p.add_argument("--out", type=Path, default=OUTPUT)
    args = p.parse_args()
    rows = congress_rows()
    groups = read_events(args.events, len(rows))
    if args.frames:
        args.frames.mkdir(parents=True, exist_ok=True)
    if args.preview is not None and (not 1 <= args.preview <= len(rows) or not args.frames):
        p.error("--preview requires a valid Congress and --frames")
    frames = []
    for number, filename in rows:
        if args.preview is not None and number != args.preview:
            continue
        img = frame(number, args.plots / filename, groups[number], len(rows))
        if args.frames:
            img.save(args.frames / f"congress-{number:03d}-context.png")
        frames.append(img.quantize(colors=128, dither=Image.Dither.NONE))
    if args.preview is not None:
        return
    delays = [DURATION_MS] * (len(frames) - 1) + [FINAL_DURATION_MS]
    frames[0].save(args.out, save_all=True, append_images=frames[1:],
                   duration=delays, loop=0, disposal=1)
    with Image.open(args.out) as gif:
        assert gif.n_frames == len(frames) and gif.info["loop"] == 0
        for i, expected in enumerate(frames):
            gif.seek(i)
            assert gif.info["duration"] == delays[i], i
            assert gif.convert("RGB").tobytes() == expected.convert("RGB").tobytes(), i
    print(f"{len(frames)} verified frames; {sum(delays) / 1000:g}-second loop: {args.out}")


if __name__ == "__main__":
    main()
