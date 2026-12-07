"""A single point-in-time 1960 research proxy; do not splice with GDP series."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import tempfile
import zipfile
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "gvmt-gdp-1960-mpl"))
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import FuncFormatter

plt.rcParams.update({"figure.facecolor": "white", "axes.facecolor": "white", "axes.edgecolor": "#344554", "text.color": "#1f2d38"})

ROOT = Path(__file__).resolve().parent
YEAR = 1960
DAY = "1960-12-31"
ZIP_SHA = "28e0bf2bb05a6a55c56bd34217c5dc3e2a89c56bc8cfbb992996e19010c6a62e"
MEMBER = "Replication/AV_GDP_panel.dta"
MEMBER_SHA = "b56b60a52f2117615c820ccaac3b44352db08a6e3c9bf8af7c029dbc8e79de7f"
POSTAL = "AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY".split()
METHODS = (
    ("state_house", "State lower chamber"),
    ("state_upper", "State upper / NE unicameral"),
    ("federal_house", "U.S. House"),
    ("federal_senate", "U.S. Senate · full state per senator"),
)


def read(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def normalize(archive, seats, benchmark):
    from io import BytesIO

    import pandas as pd

    assert hashlib.sha256(archive.read_bytes()).hexdigest() == ZIP_SHA
    with zipfile.ZipFile(archive) as z:
        data = z.read(MEMBER)
    assert hashlib.sha256(data).hexdigest() == MEMBER_SHA
    sample = pd.read_stata(BytesIO(data), columns=["year", "state", "countygroup", "inc_pw_r", "emp", "population"])
    sample = sample[sample.year.eq(YEAR)].copy()
    assert len(sample) == 1155
    assert not sample.duplicated(["state", "countygroup"]).any()
    seat = {}
    for r in sorted(read(seats), key=lambda r: r["date"]):
        if r["date"] <= DAY:
            seat[r["state"], r["metric"]] = int(r["value"])
    census = sorted(read(benchmark), key=lambda r: r["state"])
    assert len(census) == 50
    rows = []
    for s, recent in zip(POSTAL, census, strict=True):
        selected = sample[sample.state.eq(int(recent["state_fips"]))]
        good = selected[selected.inc_pw_r.gt(0) & selected.emp.gt(0) & selected.population.gt(0)]
        full_pop = float(selected.population.fillna(0).sum())
        pop = float(good.population.sum())
        fraction = pop / full_pop if full_pop else None
        output = float((good.inc_pw_r.astype("float64") * good.emp.astype("float64")).sum())
        rows.append(
            {
                "year": YEAR,
                "state": recent["state"],
                "postal": s,
                "source_group_population": round(full_pop, 4) if full_pop else "",
                "covered_group_population": round(pop, 4) if pop else "",
                "groups_total": len(selected),
                "groups_used": len(good),
                "population_coverage_pct": round(100 * fraction, 10) if fraction is not None else "",
                "proxy_income_projected_output_1996_usd": round(output, 2) if pop else "",
                "proxy_per_covered_resident_1996_usd": round(output / pop, 6) if pop else "",
                "at_least_95_pct_covered": int(fraction is not None and fraction >= 0.95),
                **{m: (2 if m == "federal_senate" else seat.get((s, m), "")) for m, _ in METHODS},
            }
        )
    path = ROOT / "source-panel.csv"
    with path.open("w", newline="") as out:
        w = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    m = {
        "replication": "https://drive.google.com/file/d/1hVtPex3hVQWjWD_RzQW8Xk0zMV-7QmYK/view",
        "doi": "https://doi.org/10.1007/s10887-020-09180-9",
        "zip_sha256": ZIP_SHA,
        "member": MEMBER,
        "member_sha256": MEMBER_SHA,
        "indicator": "inc_pw_r × emp; authors' income-projected GDP after 1950",
        "seat_sha256": hashlib.sha256(seats.read_bytes()).hexdigest(),
        "benchmark_sha256": hashlib.sha256(benchmark.read_bytes()).hexdigest(),
        "year": YEAR,
        "not_official_gdp": True,
        "source_panel_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
    }
    (ROOT / "sources.json").write_text(json.dumps(m, indent=2) + "\n")


def render():
    source = read(ROOT / "source-panel.csv")
    assert len(source) == 50
    f, axs = plt.subplots(2, 2, figsize=(13, 10.4), dpi=120, facecolor="white")
    f.subplots_adjust(left=0.10, right=0.93, top=0.75, bottom=0.17, wspace=0.30, hspace=0.47)
    f.suptitle("1960 · GDP proxy projected from household income", fontsize=22, weight="semibold", y=0.975)
    f.text(
        0.5, 0.924, "One research comparison. Not reported GDP and not part of the BEA series.", ha="center", fontsize=12, color="#52606c"
    )
    ax = f.add_axes([0.10, 0.805, 0.81, 0.083])
    ax.set_xlim(1776, 2027)
    ax.set_ylim(-0.25, 1.5)
    for a, b, color in (
        (1776, 1850, "#e4e9ee"),
        (1850, 1950, "#b4c3cf"),
        (1950, 1963, "#e4e9ee"),
        (1963, 1997, "#78999d"),
        (1997, 2026, "#355b82"),
    ):
        ax.barh(0.36, b - a, left=a, height=0.27, color=color)
    ax.scatter(1960, 0.36, marker="D", s=72, color="#586f89", zorder=3)
    ax.text(1776, 1.24, "Full timeline · metric coverage by era", fontsize=10, weight="semibold")
    ax.text(1813, 0.75, "No comparable state GDP", ha="center", fontsize=8)
    ax.text(1900, 0.75, "Decennial research estimates", ha="center", fontsize=8)
    ax.text(1979, 0.75, "BEA SIC", ha="center", fontsize=8)
    ax.text(2012, 0.75, "BEA NAICS", ha="center", fontsize=8)
    ax.text(1960, -0.18, "◆ 1960 proxy shown here", ha="center", fontsize=8, color="#52606c")
    ax.set_xticks([1776, 1850, 1950, 1963, 1997, 2026], ["1776", "1850", "1950", "1963", "1997", "2026"])
    ax.set_yticks([])
    ax.tick_params(axis="x", length=0, pad=2, labelsize=8)
    for spine in ax.spines.values():
        spine.set_visible(False)

    limits = [float(r["proxy_per_covered_resident_1996_usd"]) for r in source if r["at_least_95_pct_covered"] == "1"]
    stats = []
    for (m, title), ax in zip(METHODS, axs.ravel(), strict=True):
        rows = [r for r in source if r["at_least_95_pct_covered"] == "1" and r[m]]
        x = [float(r["proxy_per_covered_resident_1996_usd"]) for r in rows]
        y = [(1.0 if m == "federal_senate" else float(r[m])) * 1e6 / float(r["source_group_population"]) for r in rows]
        corr = float(np.corrcoef(x, y)[0, 1])
        stats.append({"metric": m, "states_with_both_inputs": len(rows), "pearson_r": round(corr, 8)})
        ax.scatter(x, y, s=29, alpha=0.76, color="#355b82", edgecolors="white", linewidth=0.3)
        ax.set_yscale("log")
        ax.set_xlim(min(limits) * 0.91, max(limits) * 1.09)
        ax.set_xlabel("Income-projected GDP per covered resident (1996 $)", fontsize=10)
        ax.set_ylabel("Representation per million residents", fontsize=10)
        ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: f"${x / 1000:.0f}k"))
        ax.set_title(f"{title} · r={corr:+.3f}, n={len(rows)}", loc="left", fontsize=11)
        ax.grid(color="#e8edf0", linewidth=0.8)
        for r, xi, yi in zip(rows, x, y, strict=True):
            if r["postal"] in {"CA", "WY", "NY", "NH", "NE"}:
                ax.annotate(r["postal"], (xi, yi), xytext=(3, 2), textcoords="offset points", fontsize=7)
    f.text(
        0.5,
        0.103,
        "State projection uses the released county group's modeled output per worker × employment. No backfill of absent states.",
        ha="center",
        fontsize=9,
    )
    f.text(
        0.5,
        0.079,
        "See source-panel.csv for which states have enough county-group records to compare. Correlations are descriptive, not causal.",
        ha="center",
        fontsize=9,
    )
    f.savefig(ROOT / "income-projected-1960.png", metadata={"Software": "gvmt 1960 income proxy"})
    plt.close(f)
    (ROOT / "correlations.json").write_text(json.dumps(stats, indent=2) + "\n")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive", type=Path)
    p.add_argument("--seats", type=Path, default=ROOT.parents[1] / "representation" / "history" / "observations.csv")
    p.add_argument("--benchmark", type=Path, default=ROOT.parents[1] / "representation" / "state_representation.csv")
    a = p.parse_args()
    if a.archive:
        normalize(a.archive, a.seats, a.benchmark)
    render()


if __name__ == "__main__":
    main()
