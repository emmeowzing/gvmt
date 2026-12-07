"""Rebuild the non-interpolated chamber composition plots from historian tables."""

import argparse
import csv
import hashlib
import re
from datetime import date
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

ROOT = Path(__file__).parent
ASOF = date(2026, 12, 7)
URLS = {
    "House": "https://history.house.gov/Institution/Party-Divisions/Party-Divisions/",
    "Senate": "https://www.senate.gov/about/parties-leadership/party-division.shtml",
}
KEYS = "chamber congress term_start term_end first_label first_count second_label second_count other other_detail vacancies listed_total residual source".split()


def term(n):
    y = 1789 + 2 * (n - 1)
    return date(y, 3, 4) if n <= 73 else date(y, 1, 3)


def row(chamber, n, l1, c1, l2, c2, other, detail, vacancies, total):
    residual = total - c1 - c2 - other - (vacancies or 0)
    if min(total, c1, c2, other, residual) < 0:
        raise ValueError((chamber, n, total, c1, c2, other, vacancies, residual))
    return dict(
        zip(
            KEYS,
            (
                chamber,
                n,
                term(n),
                term(n + 1),
                l1,
                c1,
                l2,
                c2,
                other,
                detail,
                vacancies,
                total,
                residual,
                URLS[chamber] + (f"#{n}" if chamber == "Senate" else ""),
            ),
        )
    )


def load_raw(h, s):
    from lxml import html

    def t(x):
        return " ".join(x.text_content().split())

    hdoc = html.parse(str(h))
    sdoc = html.parse(str(s))
    for foot in hdoc.xpath("//table//sup"):
        foot.drop_tree()
    output = []
    head = None
    for tr in hdoc.xpath("//table//tr"):
        th = [t(x) for x in tr.xpath("./th")]
        if th and th[0] == "Congress (Years)":
            head = th
        td = [t(x) for x in tr.xpath("./td")]
        if not td or not (m := re.match(r"^(\d+)(st|nd|rd|th)\s*\(", td[0])):
            continue
        n = int(m.group(1))
        assert head and len(td) == 6
        detail = td[4]
        values = re.findall(r"\((\d+)\)", detail)
        assert detail == "0" or values, (n, detail)
        output.append(row("House", n, head[2], int(td[2]), head[3], int(td[3]), sum(map(int, values)), detail, None, int(td[1])))
    for a in sdoc.xpath("//td/a[@name]"):
        if not a.get("name").isdigit():
            continue
        n = int(a.get("name"))
        tr = a.getparent().getparent()
        parts = []
        for _ in range(3):
            tr = tr.getnext()
            parts.append(t(tr))
        c1, l1 = re.fullmatch(r"Majority Party:\s*(\d+)\s+(.+)", parts[0]).groups()
        c2, l2 = re.fullmatch(r"Minority Party:\s*(\d+)\s+(.+)", parts[1]).groups()
        o, v, total = map(int, re.fullmatch(r"Other:\s*(\d+)\s*\| Vacancies:\s*(\d+)\s*\| Total:\s*(\d+)", parts[2]).groups())
        output.append(row("Senate", n, l1, int(c1), l2, int(c2), o, "See source detail and caucus notes", v, total))
    return output


def plot(rows, path):
    color = {
        "Democrats": "#6a83b9",
        "Republicans": "#b36d79",
        "Historical leading group": "#a594b4",
        "Historical second group": "#ded4e5",
        "Other affiliation": "#789782",
        "Vacancy / unassigned remainder": "#d6d2d9",
    }
    fig, axes = plt.subplots(2, 1, figsize=(15, 7.8), sharex=True)
    left = date(1776, 7, 4)
    first = term(1)
    for ax, ch in zip(axes, URLS):
        ax.axvspan(left, first, fc="#f0edf2", zorder=0)
        ax.axvline(first, color="#736478", lw=0.8, zorder=2)
        for r in [v for v in rows if v["chamber"] == ch]:
            start = date.fromisoformat(str(r["term_start"]))
            end = min(ASOF, date.fromisoformat(str(r["term_end"])))
            pair = {r["first_label"]: int(r["first_count"]), r["second_label"]: int(r["second_count"])}
            if set(pair) == {"Democrats", "Republicans"}:
                groups = [(k, pair[k]) for k in ("Democrats", "Republicans")]
            else:
                groups = list(zip(("Historical leading group", "Historical second group"), sorted(pair.values(), reverse=True)))
            groups += [
                ("Other affiliation", int(r["other"])),
                ("Vacancy / unassigned remainder", int(r["vacancies"] or 0) + int(r["residual"])),
            ]
            bottom = 0
            for label, value in groups:
                height = 100 * value / int(r["listed_total"])
                if height:
                    ax.bar(start, height, width=(end - start).days * 0.93, bottom=bottom, align="edge", color=color[label], lw=0)
                    bottom += height
        ax.set_title(ch, loc="left", fontsize=13, weight="bold")
        ax.set_ylim(0, 100)
        ax.set_yticks([0, 25, 50, 75, 100], ["0%", "25%", "50%", "75%", "100%"])
        ax.grid(axis="y", alpha=0.17)
        ax.set_axisbelow(True)
        for d in ["right", "top"]:
            ax.spines[d].set_visible(False)
    ticks = [1776, 1800, 1825, 1850, 1875, 1900, 1925, 1950, 1975, 2000, 2026]
    axes[1].set_xticks([date(y, 7, 4) if y == 1776 else date(y, 1, 1) if y != 2026 else ASOF for y in ticks], list(map(str, ticks)))
    axes[1].set_xlim(left, ASOF)
    axes[0].text(date(1782, 1, 1), 51, "Before the\nfederal\nCongress", ha="center", va="center", fontsize=8, color="#645971")
    fig.suptitle("U.S. congressional party composition", y=0.978, fontsize=22, weight="bold")
    fig.text(
        0.5, 0.909, "House and Senate historian summaries • 1st–119th Congresses • as checked December 7, 2026", ha="center", fontsize=11
    )
    fig.legend(
        handles=[Patch(color=v, label=k) for k, v in color.items()], loc="lower center", bbox_to_anchor=(0.5, 0.09), ncol=3, frameon=False
    )
    fig.text(
        0.5,
        0.046,
        "Bars summarize terms, not changing daily membership. Historical groups are not mapped onto modern parties.",
        ha="center",
        fontsize=10,
    )
    fig.text(
        0.5,
        0.023,
        "Voting-seat denominator includes any remainder the tables do not allocate. Delegates and resident commissioners are excluded.",
        ha="center",
        fontsize=9,
    )
    fig.subplots_adjust(top=0.865, bottom=0.235, left=0.072, right=0.974, hspace=0.27)
    fig.savefig(path, dpi=145)
    plt.close(fig)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--raw", nargs=2, type=Path, metavar=("HOUSE_HTML", "SENATE_HTML"))
    args = p.parse_args()
    target = ROOT / "congress-composition.csv"
    if args.raw:
        rows = load_raw(*args.raw)
        normalized = []
        for ch, path in zip(URLS, args.raw):
            print(ch, hashlib.sha256(path.read_bytes()).hexdigest())
        normalized = rows
        with target.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=KEYS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(normalized)
    with target.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for ch in URLS:
        assert [int(r["congress"]) for r in rows if r["chamber"] == ch] == list(range(1, 120))
    assert len(rows) == 238
    plot(rows, ROOT / "congress-composition.png")


if __name__ == "__main__":
    main()
