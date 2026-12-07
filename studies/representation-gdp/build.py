"""Build the annual representation/GDP study (Python 3.10+, NumPy, Pillow, Matplotlib)."""

import argparse
import csv
import hashlib
import io
import json
import os
import tempfile
from datetime import date
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile

os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "gvmt-gdp-mpl"))
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import LineCollection
from matplotlib.ticker import FuncFormatter
from PIL import Image

ROOT = Path(__file__).resolve().parent
REP = ROOT.parent / "representation"
YEARS = range(1997, 2026)
APPORTIONMENT = {1993: 1990, 2003: 2000, 2013: 2010, 2023: 2020}
SOURCES = {
    "gdp": "https://apps.bea.gov/regional/zip/SAGDP.zip",
    "population": "https://apps.bea.gov/regional/zip/SAINC.zip",
    "national_nominal": "https://fred.stlouisfed.org/graph/fredgraph.csv?id=GDPA",
    "national_real": "https://fred.stlouisfed.org/graph/fredgraph.csv?id=GDPCA",
}
LOCAL_SOURCE = {"gdp": "SAGDP.zip", "population": "bea-pop.zip", "national_nominal": "GDPA.csv", "national_real": "GDPCA.csv"}
COLS = (
    ("state_house_seats", "State House / Assembly", "#3e7076"),
    ("state_senate_or_unicameral_seats", "State Senate / NE unicameral", "#3e7076"),
    ("us_house_seats", "U.S. House", "#355b82"),
    ("us_senate_constituent_base", "U.S. Senate · full state per senator", "#355b82"),
)
POSTAL = "AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY".split()


def read(path):
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write(path, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def get_bytes(path, key):
    if path:
        return (path / LOCAL_SOURCE[key]).read_bytes()
    with urlopen(SOURCES[key], timeout=90) as response:
        return response.read()


def regional(data, table, line, states):
    with ZipFile(io.BytesIO(data)) as z:
        files = [n for n in z.namelist() if n.startswith(f"{table}__ALL_AREAS_")]
        if len(files) != 1:
            raise ValueError(f"Expected one BEA table for {table}, got {files}")
        name = files[0]
        rows = csv.DictReader(io.StringIO(z.read(name).decode("utf-8-sig")))
        result = {
            r["GeoName"].strip().rstrip("*").strip(): r
            for r in rows
            if r["LineCode"] == str(line) and r["GeoName"].strip().rstrip("*").strip() in states
        }
    assert set(result) == set(states), (table, set(states) - set(result))
    return name, result


def refresh(source_dir):
    snapshot = sorted(read(REP / "state_representation.csv"), key=lambda r: r["state"])
    states = {s["state"]: abbr for s, abbr in zip(snapshot, POSTAL)}

    def sha(b):
        return hashlib.sha256(b).hexdigest()

    sources = {k: get_bytes(source_dir, k) for k in SOURCES}
    gdp_file, gdp = regional(sources["gdp"], "SAGDP1", 3, states)
    pop_file, pop = regional(sources["population"], "SAINC1", 2, states)
    national = {}
    for key, series in [("national_nominal", "GDPA"), ("national_real", "GDPCA")]:
        national[key] = {
            int(r["observation_date"][:4]): float(r[series])
            for r in csv.DictReader(io.StringIO(sources[key].decode("utf-8-sig")))
            if r[series] not in ("", ".")
        }
    apportionment = {
        (int(r["Year"]), r["Name"]): int(r["Number of Representatives"])
        for r in read(REP / "apportionment.csv")
        if r["Name"] in states and r["Geography Type"] == "State" and r["Number of Representatives"]
    }
    rows = []
    for y in YEARS:
        census = APPORTIONMENT[max(yr for yr in APPORTIONMENT if yr <= y)]
        for snap in snapshot:
            state = snap["state"]
            rows.append(
                dict(
                    year=y,
                    state=state,
                    postal=states[state],
                    population=int(pop[state][str(y)]),
                    state_gdp_millions=round(float(gdp[state][str(y)]), 3),
                    us_nominal_gdp_billions=national["national_nominal"][y],
                    us_real_gdp_2017_billions=national["national_real"][y],
                    us_real_gdp_yoy_pct=round(100 * (national["national_real"][y] / national["national_real"][y - 1] - 1), 8),
                    us_house_seats=apportionment[census, state],
                    us_house_apportionment_census=census,
                    us_senate_seats=2,
                    state_house_seats_2025=snap["state_house_seats"],
                    state_senate_or_unicameral_seats_2025=snap["state_senate_or_unicameral_seats"],
                )
            )
        assert sum(r["us_house_seats"] for r in rows[-50:]) == 435
    assert len(rows) == 1450 and len({(r["year"], r["state"]) for r in rows}) == len(rows)
    write(ROOT / "source-panel.csv", rows)
    manifest = {
        "method": "Normalize only total GDP, Census resident population as republished by BEA, authorized seats, and annual U.S. GDP.",
        "retrieved": "2026-12-07",
        "range": [1997, 2025],
        "sources": {k: {"url": SOURCES[k], "sha256": sha(v), "bytes": len(v)} for k, v in sources.items()},
        "regional_members": {"gdp": gdp_file, "population": pop_file},
        "repository_sources": {
            str(p.relative_to(ROOT.parent.parent)): sha(p.read_bytes())
            for p in (REP / "apportionment.csv", REP / "state_representation.csv")
        },
        "warning": "Refreshing may obtain revised series. Existing source-panel.csv is the frozen input to rebuild published results.",
    }
    (ROOT / "sources.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


def number(v):
    return float(v) if v and v not in ("(NA)", "(D)") else np.nan


def corr(x, y):
    x, y = np.asarray(x), np.asarray(y)
    mask = np.isfinite(x) & np.isfinite(y)
    x, y = x[mask], y[mask]
    if len(x) < 3 or np.ptp(x) == 0 or np.ptp(y) == 0:
        return np.nan, len(x)
    return float(np.corrcoef(x, y)[0, 1]), len(x)


def fmt(v, d=3):
    return f"{v:.{d}f}" if np.isfinite(v) else ""


def rank(values):
    _, inverse, counts = np.unique(values, return_inverse=True, return_counts=True)
    return (np.cumsum(counts) - (counts - 1) / 2)[inverse]


def rank_corr(x, y):
    x, y = np.asarray(x), np.asarray(y)
    m = np.isfinite(x) & np.isfinite(y)
    return corr(rank(x[m]), rank(y[m]))[0]


def points(history, root=ROOT, legacy=False):
    national_nominal_key = "us_nominal_gdi_billions" if legacy else "us_nominal_gdp_billions"
    national_growth_key = "us_real_gdi_yoy_pct" if legacy else "us_real_gdp_yoy_pct"
    national_share_key = "share_nominal_us_gdi_pct" if legacy else "share_nominal_us_gdp_pct"
    h = read(history) if history else []
    metrics = {
        "state_house": "state_house_seats",
        "state_upper": "state_senate_or_unicameral_seats",
        "state_house_seats": "state_house_seats",
        "state_senate_or_unicameral_seats": "state_senate_or_unicameral_seats",
    }
    hist = {}
    for r in h:
        key = (r["state"], metrics.get(r["metric"]))
        if key[1]:
            v = number(r["value"])
            hist.setdefault(key, []).append((r["date"], v if v > 0 else np.nan, r["source"]))
    for entries in hist.values():
        entries.sort()
    groups = {}
    metrics = {}
    panel = []
    for r in read(root / "source-panel.csv"):
        y = int(r["year"])
        pop, g = float(r["population"]), float(r["state_gdp_millions"])
        nominal = float(r[national_nominal_key])
        stat = {
            "gdp_per_resident_k": g * 1000 / pop,
            "share_nominal_us_gdp_pct": 0.1 * g / nominal,
            "postal": r["postal"],
            "state": r["state"],
        }
        panelrow = dict(
            r, gdp_per_resident_k=fmt(stat["gdp_per_resident_k"], 6), **{national_share_key: fmt(stat["share_nominal_us_gdp_pct"], 6)}
        )
        for key, _, _ in COLS:
            marker_date, provenance = "", ""
            if key.startswith("state"):
                if y == 2025:
                    value = number(r[key + "_2025"])
                    marker_date, provenance = "2025-08-29", "NCSL state seats snapshot retained in representation study"
                else:
                    matches = [x for x in hist.get((r["postal"], key), []) if x[0] <= f"{y}-12-31"]
                    marker_date, value, provenance = matches[-1] if matches else ("", np.nan, "")
                if key == "state_house_seats" and r["state"] == "Nebraska":
                    value = np.nan
            elif key == "us_house_seats":
                value = number(r[key])
            else:
                # Match the existing matrix's full-state per senator benchmark.
                value = 1
            stat[key] = value * 1e6 / pop
            panelrow[key + "_seats_per_million_equiv"] = fmt(stat[key], 6)
            if key.startswith("state"):
                panelrow[key + "_observation_date"] = marker_date if np.isfinite(value) else ""
                panelrow[key + "_source"] = provenance if np.isfinite(value) else ""
        panel.append(panelrow)
        groups.setdefault(y, []).append(stat)
        metrics[y] = {"year": y, national_nominal_key: nominal, national_growth_key: float(r[national_growth_key])}
    for y, grp in groups.items():
        assert len(grp) == 50
        economics = np.array([r["share_nominal_us_gdp_pct"] for r in grp])
        economics /= economics.sum()
        x = [p["gdp_per_resident_k"] for p in grp]
        for key, _, _ in COLS:
            vals = np.array([p[key] for p in grp])
            pearson, n = corr(x, vals)
            metrics[y][key + "_pearson_r"] = fmt(pearson, 6)
            metrics[y][key + "_spearman_rho"] = fmt(rank_corr(x, vals), 6)
            metrics[y][key + "_n"] = n
        house = [int(r["us_house_seats"]) for r in panel if int(r["year"]) == y]
        dist = 50 * np.abs(np.array(house) / 435 - economics).sum()
        metrics[y]["house_seat_gdp_share_gap_pp"] = dist
        metrics[y]["house_share_gap_yoy_pp"] = "" if y == min(groups) else dist - metrics[y - 1]["house_seat_gdp_share_gap_pp"]
    write(root / "paired-panel.csv", panel)
    write(root / "annual-correlations.csv", list(metrics.values()))
    return groups, metrics


def trail_segments(history, through, step=1):
    """Connect a state's adjacent valid observations through the current frame.

    Missing coordinates or missing expected observation dates break trails. The
    caller provides only one data vintage at a time.
    """
    observed = sorted(year for year in history if year <= through)
    segments = []
    for left, right in zip(observed, observed[1:]):
        if right - left != step:
            continue
        a, b = history[left], history[right]
        for state in sorted(a.keys() & b.keys()):
            start, end = a[state], b[state]
            if np.isfinite((*start, *end)).all() and min(start[1], end[1]) > 0:
                segments.append((start, end))
    return segments


def add_trails(ax, history, through, color, step=1):
    segments = trail_segments(history, through, step)
    if segments:
        ax.add_collection(
            LineCollection(
                segments,
                colors=color,
                linewidths=0.64,
                alpha=0.18,
                zorder=2,
                capstyle="round",
            ),
            autolim=False,
        )


def coverage_strip(ax, observation_years, current, discrete=False):
    """Show study coverage inside the fixed national context, not a data axis."""
    today = date(2026, 12, 7)
    cutoff = today.year + (today - date(today.year, 1, 1)).days / 365
    ax.clear()
    ax.set_axis_off()
    ax.set(xlim=(1776, cutoff), ylim=(0, 1))
    ax.plot([1776, cutoff], [0.72, 0.72], color="#cbd3d9", lw=2, solid_capstyle="round", clip_on=False, zorder=1)
    if discrete:
        ax.scatter(observation_years, [0.72] * len(observation_years), s=10, color="#3e7076", zorder=2, linewidths=0)
    else:
        ax.plot([min(observation_years), max(observation_years)], [0.72, 0.72], color="#3e7076", lw=3, solid_capstyle="round", zorder=2)
    ax.scatter([current], [0.72], color="#22485d", edgecolor="#ffffff", linewidth=0.6, s=25, zorder=3)
    ax.text(1776, 0.04, "1776", fontsize=7.5, ha="left", va="bottom", color="#43505c")
    ax.text(cutoff, 0.04, "Dec 7, 2026", fontsize=7.5, ha="right", va="bottom", color="#43505c")
    ax.text(
        (1776 + cutoff) / 2,
        0.04,
        "U.S. context · blue: this vintage · gray: outside its coverage",
        fontsize=7.5,
        ha="center",
        va="bottom",
        color="#43505c",
    )


def animate(groups, metrics, root=ROOT, legacy=False):
    national_kind = "GDI" if legacy else "GDP"
    national_nominal_key = f"us_nominal_{national_kind.lower()}_billions"
    national_growth_key = f"us_real_{national_kind.lower()}_yoy_pct"
    plt.rcParams.update(
        {
            "font.size": 9,
            "font.family": "DejaVu Sans",
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "axes.edgecolor": "#344554",
            "text.color": "#1f2d38",
            "axes.spines.right": False,
            "axes.spines.top": False,
        }
    )
    years = list(groups)
    histories = {
        key: {year: {row["state"]: (row["gdp_per_resident_k"], row[key]) for row in rows} for year, rows in groups.items()}
        for key, _, _ in COLS
    }
    xl = (0, 1.07 * max(p["gdp_per_resident_k"] for rows in groups.values() for p in rows))
    yl = {}
    for key, _, _ in COLS:
        vals = [p[key] for rows in groups.values() for p in rows if np.isfinite(p[key])]
        yl[key] = (min(vals) / 1.22, max(vals) * 1.22) if vals else (0.1, 10000)
    fig = plt.figure(figsize=(11.4, 8.6), dpi=100, facecolor="#ffffff")
    gs = fig.add_gridspec(3, 2, height_ratios=(3, 3, 1.7), hspace=0.82, wspace=0.23, left=0.089, right=0.955, top=0.855, bottom=0.188)
    ax_list = [fig.add_subplot(gs[i, j]) for i in range(2) for j in range(2)]
    bars = fig.add_subplot(gs[2, 0])
    gap = fig.add_subplot(gs[2, 1])
    title = fig.text(0.088, 0.956, "", fontsize=23, weight="bold", color="#1d2836")
    desc = fig.text(0.088, 0.919, "", fontsize=10, color="#303d49")
    fig.text(
        0.088,
        0.109,
        "Dots: current year. Faint trails: each state through this year, with breaks where data are missing.",
        fontsize=8.5,
        color="#293643",
    )
    fig.text(
        0.088,
        0.084,
        "Representation is a seat-density measure, not political power. Both scatter axes use population; correlations are descriptive, not causal.",
        fontsize=8.5,
        color="#293643",
    )
    fig.text(
        0.088,
        0.059,
        "Federal production and purchases can contribute where output is produced. Aid, grants or incentives are not automatic GDP additions;",
        fontsize=8.5,
        color="#293643",
    )
    fig.text(
        0.088,
        0.038,
        "later spending or investment can support production. The plots do not attribute GDP to federal dollars. Sources: BEA, Census, NCSL.",
        fontsize=8.5,
        color="#293643",
    )
    strip = fig.add_axes([0.088, 0.133, 0.866, 0.031])
    frames = []
    for y in years:
        coverage_strip(strip, years, y)
        title.set_text(f"Representation and economic output  ·  {y}" + ("  ·  SIC" if legacy else ""))
        desc.set_text(
            f"U.S. nominal {national_kind}: ${metrics[y][national_nominal_key] / 1000:,.2f}T   |   "
            + (
                "Archived state GDP series; do not splice into NAICS."
                if legacy
                else "All 50 states in scope; missing chamber history is not zero."
            )
        )
        for ax, (key, label, color) in zip(ax_list, COLS):
            ax.clear()
            x = np.array([p["gdp_per_resident_k"] for p in groups[y]])
            v = np.array([p[key] for p in groups[y]])
            ok = np.isfinite(v)
            ax.set_title(label, loc="left", fontsize=11, weight="bold")
            ax.set_xlim(xl)
            ax.set_ylim(yl[key])
            ax.set_yscale("log")
            ax.yaxis.set_major_formatter(FuncFormatter(lambda val, _: f"{val:g}"))
            ax.set_xlabel("State GDP per resident  ·  current $ thousands")
            ax.set_ylabel(
                "Seats per 1M people\n(log scale)" if not key.endswith("constituent_base") else "1M / full state population\n(log scale)"
            )
            ax.grid(color="#e8edf0", zorder=0)
            add_trails(ax, histories[key], y, color)
            if ok.any():
                ax.scatter(x[ok], v[ok], color=color, alpha=0.78, s=16, linewidths=0, zorder=4)
                r = metrics[y][key + "_pearson_r"]
                rho = metrics[y][key + "_spearman_rho"]
                ax.text(
                    0.02,
                    0.97,
                    f"r {float(r):+.2f}  ·  ρ {float(rho):+.2f}  ·  n={ok.sum()}/50"
                    if r and rho
                    else f"n={ok.sum()}/50; correlation undefined",
                    transform=ax.transAxes,
                    va="top",
                    fontsize=8,
                    bbox={"facecolor": "white", "edgecolor": "none", "alpha": 0.9},
                )
            else:
                ax.text(
                    0.5,
                    0.54,
                    "No sourced seat coverage for this year",
                    ha="center",
                    va="center",
                    transform=ax.transAxes,
                    color="#5b6874",
                    fontsize=9.5,
                )
        available = [i for i in years if i <= y]
        bars.clear()
        gap.clear()
        bars.axhline(0, color="#a8afb3", linewidth=0.6, zorder=0)
        bars.bar(
            available,
            [metrics[i][national_growth_key] for i in available],
            color=["#c9d2d9" if i != y else "#3e7076" for i in available],
            width=0.8,
        )
        bars.set(
            xlim=(years[0] - 0.6, years[-1] + 0.6),
            ylim=(-4, 9) if legacy else (-4, 7),
            title=f"National real {national_kind} growth  ·  % year over year",
        )
        d = [metrics[i]["house_seat_gdp_share_gap_pp"] for i in years]
        gap.plot(available, [metrics[i]["house_seat_gdp_share_gap_pp"] for i in available], color="#355b82")
        gap.scatter(y, metrics[y]["house_seat_gdp_share_gap_pp"], color="#355b82", s=20)
        gap.set(
            xlim=(years[0] - 0.6, years[-1] + 0.6), ylim=(min(d) - 0.8, max(d) + 0.8), title="U.S. House vs. state GDP share gap  ·  pp"
        )
        for a in (bars, gap):
            a.set_xticks([1963, 1975, 1985, 1997] if legacy else [1997, 2005, 2015, 2025])
            a.grid(axis="y", alpha=0.17)
        fig.canvas.draw()
        frame = Image.fromarray(np.asarray(fig.canvas.buffer_rgba())).convert("RGB")
        if y == years[-1]:
            frame.save(root / f"representation-gdp-{y}.png", optimize=True)
        frames.append(frame.quantize(colors=128, dither=Image.Dither.NONE))
    plt.close(fig)
    dest = root / "representation-gdp.gif"
    frames[0].save(dest, save_all=True, append_images=frames[1:], duration=[500] * (len(frames) - 1) + [5000], loop=0, disposal=1)
    with Image.open(dest) as gif:
        assert gif.n_frames == len(years) and gif.info["loop"] == 0
        for i, expected in enumerate(frames):
            gif.seek(i)
            assert gif.info["duration"] == (5000 if i == len(frames) - 1 else 500)
            assert gif.convert("RGB").tobytes() == expected.convert("RGB").tobytes()
    print(f"Verified {len(years)} frames at 500 ms, with the last held for 5 seconds (infinite loop).")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true", help="Refresh/revise pinned BEA/FRED source panel")
    parser.add_argument("--source-dir", type=Path, help="Read downloaded archives/CSVs with pinned filenames")
    parser.add_argument(
        "--state-seats", type=Path, default=ROOT / "state-chamber-observations.csv", help="Historical state chamber observations"
    )
    args = parser.parse_args()
    if args.refresh:
        refresh(args.source_dir)
    groups, metrics = points(args.state_seats)
    changes = [m for m in metrics.values() if m["house_share_gap_yoy_pp"] != ""]
    r, n = corr([m["us_real_gdp_yoy_pct"] for m in changes], [m["house_share_gap_yoy_pp"] for m in changes])
    analysis = {
        "national_temporal_pearson_r": r,
        "national_temporal_n_years": n,
        "national_temporal_definition": "Real GDP annual % growth vs year-to-year percentage-point change in House seat/GDP share gap.",
        "state_historical_input_sha256": hashlib.sha256(args.state_seats.read_bytes()).hexdigest() if args.state_seats else None,
    }
    (ROOT / "temporal-statistics.json").write_text(json.dumps(analysis, indent=2) + "\n", encoding="utf-8")
    animate(groups, metrics)


if __name__ == "__main__":
    main()
