"""Aggregate official FJC/AO civil case counts. No case-level records."""

import argparse
import csv
import hashlib
import re
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = "https://www.uscourts.gov"
URL = {
    "u.html": "https://www.fjc.gov/history/work-courts/caseloads-civil-cases-us-party-1870-2017",
    "p.html": "https://www.fjc.gov/node/8136",
    "latest.xlsx": BASE + "/sites/default/files/document/stfj_c_630.2026.xlsx",
}
FIELDS = ("series", "year", "period", "filed", "terminated", "pending", "source")
METRICS = ("filed", "terminated", "pending")


def parse(raw):
    import pandas as pd

    output = []
    for key, cohort in (("u.html", "FJC U.S. party"), ("p.html", "FJC private")):
        for y, *values in pd.read_html(raw / key)[0].itertuples(index=False, name=None):
            label = str(y)
            if label.startswith("Jul 1"):
                year, period = 1934, "first-half-1935-statistical-year"
            elif label.startswith("Jan 1"):
                year, period = 1935, "second-half-1935-statistical-year"
            elif re.match(r"^\d{4}(\[\d+\])?$", label):
                year = int(label[:4])
                period = "September 30" if year >= 1992 or year == 1991 and "[" in label else "December 31" if year <= 1872 else "June 30"
            else:
                continue
            nums = [int(re.match(r"[\d,]+", str(x))[0].replace(",", "")) if re.match(r"[\d,]+", str(x)) else None for x in values]
            output.append((cohort, year, period, *nums, URL[key]))
    for year in range(2018, 2026):
        name = f"jb_c_0930.{year}.pdf"
        urls = set(re.findall(r'href="([^"]*/' + re.escape(name) + r')"', (raw / "ao.html").read_text()))
        assert len(urls) == 1, urls
        pdf = subprocess.check_output(["pdftotext", "-layout", raw / name, "-"], text=True)
        total = re.search(r"^\s*Total\s+([^\n]+)", pdf, re.M)[1].split()
        assert len(total) == 9
        output.append(
            ("AO all jurisdiction", year, "September 30", *(int(total[i].replace(",", "")) for i in (1, 4, 7)), BASE + urls.pop())
        )
    table = pd.read_excel(raw / "latest.xlsx", header=None)
    row = table.loc[table[0] == "Total"].iloc[0]
    for year, shift in ((2025, 0), (2026, 1)):
        output.append(("AO all jurisdiction rolling", year, "June 30", *(int(row[i + shift]) for i in (1, 4, 7)), URL["latest.xlsx"]))
    assert len(output) == len(set(x[:3] for x in output))
    assert output[-1][3:6] == (359059, 298351, 479405)
    with (HERE / "civil-caseload.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(FIELDS)
        w.writerows(output)
    with (HERE / "source-receipts.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(("file", "url", "sha256"))
        for name in [*URL, *(f"jb_c_0930.{year}.pdf" for year in range(2018, 2026))]:
            url = URL[name] if name in URL else next(row[-1] for row in output if row[-1].endswith(name))
            w.writerow((name, url, hashlib.sha256((raw / name).read_bytes()).hexdigest()))


def render():
    import matplotlib

    matplotlib.use("Agg")
    import numpy as np
    from matplotlib import pyplot as plt
    from matplotlib.lines import Line2D

    rows = list(csv.DictReader((HERE / "civil-caseload.csv").open()))
    palette = {"filed": "#76508F", "terminated": "#49633F", "pending": "#B45829"}
    cutoff = 2026 + 340 / 365
    fig, axes = plt.subplots(3, 1, figsize=(12, 8), sharex=True, facecolor="#FFFFFF", gridspec_kw={"height_ratios": [1, 1, 1.17]})
    fig.subplots_adjust(top=0.815, bottom=0.12, hspace=0.53)
    fig.suptitle("Federal civil caseloads in the lower courts", x=0.125, ha="left", weight="bold", fontsize=20)
    fig.text(0.125, 0.91, "United States · 1776 through December 7, 2026 · official reports, not case judgments", fontsize=11)
    legend = [Line2D([0], [0], color=c, label=k.title()) for k, c in palette.items()]
    legend.append(Line2D([0], [0], marker="D", linestyle="none", color="#3A2F44", label="June rolling report"))
    fig.legend(handles=legend, ncol=4, loc="upper right", bbox_to_anchor=(0.91, 0.897), frameon=False)
    for ax, series in zip(axes, ("FJC U.S. party", "FJC private", "AO all jurisdiction")):
        ax.set_facecolor("#FFFFFF")
        ax.axvspan(1776, 1789.73, color="#DBD9DE", alpha=0.65, lw=0)
        start = {"FJC U.S. party": 1870, "FJC private": 1873, "AO all jurisdiction": 2018}[series]
        ax.axvspan(1789.73, start, color="#F0ECF3", alpha=0.65, lw=0)
        ax.axvline(1789.73, color="#766482", lw=0.85, ls=":")
        ax.set_title(
            {
                "FJC U.S. party": "Civil cases involving the United States • FJC historical compilation",
                "FJC private": "Private civil cases • FJC historical compilation",
                "AO all jurisdiction": "All civil jurisdictions • AO Table C (separate series)",
            }[series],
            loc="left",
            fontsize=11,
            pad=7,
        )
        ax.grid(axis="y", alpha=0.26)
        ax.spines[["top", "right"]].set_visible(False)
        ax.set_ylabel("Cases (000s)")
        if series.startswith("FJC"):
            for metric, color in palette.items():
                # Split major scope/reporting breaks; missing rows and cells remain unconnected.
                for lo, hi in [(1870, 1872), (1873, 1880), (1881, 1911), (1912, 1934), (1935, 1991), (1992, 2017)]:
                    points = {
                        int(r["year"]): (float(r[metric]) / 1000 if r[metric] else np.nan)
                        for r in rows
                        if r["series"] == series
                        and r["period"] in {"June 30", "December 31", "September 30"}
                        and not (r["period"] == "September 30" and r["year"] == "1991")
                        and lo <= int(r["year"]) <= hi
                    }
                    y = [points.get(k, np.nan) for k in range(lo, hi + 1)]
                    ax.plot(range(lo, hi + 1), y, color=color, lw=1, marker=".", ms=2)
            for y in (1912, 1935, 1992):
                ax.axvline(y, color="#888091", lw=0.5, ls=":")
        else:
            from mpl_toolkits.axes_grid1.inset_locator import inset_axes

            detail = inset_axes(ax, width="52%", height="68%", loc="upper left", borderpad=2.0)
            detail.set_title("Recent reports enlarged • fiscal years and June rolling observations", fontsize=7, loc="left")
            for metric, color in palette.items():
                table = [r for r in rows if r["series"] == series]
                y = [int(r[metric]) / 1000 for r in table]
                x = [int(r["year"]) for r in table]
                ax.plot(x, y, color=color, marker=".", ms=3)
                detail.plot(x, y, color=color, marker=".", ms=4)
                roll = [r for r in rows if r["series"] == series + " rolling"]
                rx = [int(r["year"]) - 0.25 for r in roll]
                ry = [int(r[metric]) / 1000 for r in roll]
                ax.scatter(rx, ry, marker="D", color=color, s=16)
                detail.scatter(rx, ry, marker="D", color=color, s=15)
            detail.set_xlim(2017.6, 2026.05)
            detail.set_xticks([2018, 2020, 2022, 2024, 2026])
            detail.tick_params(labelsize=7)
            detail.spines[["top", "right"]].set_visible(False)
            detail.yaxis.tick_right()
            detail.grid(axis="y", alpha=0.25)
        ax.set(xlim=(1776, cutoff), ylim=(0, None))
    axes[-1].set_xticks([1776, 1800, 1850, 1900, 1950, 2000, 2026])
    fig.text(
        0.125,
        0.052,
        "Gray: before federal district courts (1789). Pale: no comparable data in this series. Lines break at changes in coverage/reporting.",
        fontsize=9,
    )
    fig.text(
        0.125,
        0.027,
        "Latest AO: year ending June 30, 2026. Terminations include procedural closure; they are not merits judgments or a cohort success rate.",
        fontsize=9,
    )
    fig.savefig(HERE / "civil-caseload-history.png", dpi=150, facecolor=fig.get_facecolor(), metadata={"Software": "gvmt"})
    plt.close(fig)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--raw", type=Path, help="Optional directory with FJC HTML and AO PDF/XLSX files")
    args = p.parse_args()
    if args.raw:
        parse(args.raw)
    render()


if __name__ == "__main__":
    main()
