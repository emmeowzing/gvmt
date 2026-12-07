"""Rebuild the decadal, modeled GDP companion without modifying the BEA studies."""

import argparse
import hashlib
import io
import json
import sys
from pathlib import Path
from zipfile import ZipFile

# Reuse the checked GDP study's sources and correlation helpers.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import build as gdp
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent
YEARS = list(range(1850, 1951, 10))
MIN_POP_COVERAGE = 0.95
PAPER = "https://doi.org/10.1007/s10887-020-09180-9"
REPLICATION = "https://drive.google.com/file/d/1hVtPex3hVQWjWD_RzQW8Xk0zMV-7QmYK/view?usp=sharing"
MEMBER = "Replication/AV_GDP_panel.dta"
PANEL_META = {
    "state_house": ("State House / Assembly", "#3e7076"),
    "state_upper": ("State Senate / NE unicameral", "#3e7076"),
    "federal_house": ("U.S. House", "#355b82"),
    "federal_senate": ("U.S. Senate · full state per senator", "#355b82"),
}


def file_hash(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def refresh(archive, seat_source):
    # Pandas is only required for the original Stata extraction.
    import pandas as pd

    with ZipFile(archive) as f:
        raw = f.read(MEMBER)
    df = pd.read_stata(
        io.BytesIO(raw), columns=["year", "state", "countygroup", "population", "emp", "inc_pw_r"], convert_categoricals=False
    )
    df = df[df["year"].isin(YEARS) & df["state"].notna() & df["countygroup"].notna()].copy()
    assert not df.duplicated(["year", "countygroup"]).any()
    assert (df["countygroup"] // 100 == df["state"]).all()
    good = (df["population"] > 0) & (df["emp"] > 0) & np.isfinite(df["inc_pw_r"]) & (df["inc_pw_r"] > 0)
    df["covered_population"] = df["population"].where(good, 0)
    df["real_value_added"] = (df["emp"].astype(float) * df["inc_pw_r"].astype(float)).where(good)
    rows = []
    states = sorted(gdp.read(gdp.REP / "state_representation.csv"), key=lambda r: r["state"])
    for state, postal in zip(states, gdp.POSTAL):
        sf = int(state["state_fips"])
        for y in YEARS:
            k = df[(df["year"] == y) & (df["state"] == sf)]
            rows.append(
                dict(
                    year=y,
                    state=state["state"],
                    postal=postal,
                    source_group_population=round(float(k["population"].sum()), 6),
                    covered_group_population=round(float(k["covered_population"].sum()), 6),
                    modeled_real_gdp=gdp.fmt(k["real_value_added"].sum(min_count=1), 6),
                    eligible_groups=int(k["real_value_added"].notna().sum()),
                    groups_with_positive_population=int((k["population"] > 0).sum()),
                )
            )
    gdp.write(ROOT / "source-panel.csv", sorted(rows, key=lambda r: (r["year"], r["state"])))
    seats = [
        r
        for r in gdp.read(seat_source)
        if r["date"][:4] <= "1950" and r["metric"] in ["admission", "state_house", "state_upper", "federal_house"]
    ]
    assert len({r["state"] for r in seats if r["metric"] == "admission"}) == 48
    # Retain the two later admission dates, even though their rows are out of scope for representation.
    seats += [r for r in gdp.read(seat_source) if r["date"][:4] > "1950" and r["metric"] == "admission"]
    gdp.write(ROOT / "seat-observations.csv", seats)
    manifest = {
        "paper_doi": PAPER,
        "author_replication_index": "https://sites.google.com/site/sfulford/research",
        "replication_zip_url": REPLICATION,
        "replication_zip_sha256": file_hash(archive),
        "stata_member": MEMBER,
        "stata_member_sha256": hashlib.sha256(raw).hexdigest(),
        "historical_representation_source_csv_sha256": file_hash(seat_source),
        "frozen_source_panel_sha256": file_hash(ROOT / "source-panel.csv"),
        "frozen_seats_sha256": file_hash(ROOT / "seat-observations.csv"),
        "downloaded": "2026-12-07",
        "not_an_official_GDP_vintage": True,
    }
    (ROOT / "sources.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


def build_panel():
    rows = gdp.read(ROOT / "source-panel.csv")
    seats = {}
    for r in gdp.read(ROOT / "seat-observations.csv"):
        seats.setdefault((r["postal"] if "postal" in r else r["state"], r["metric"]), []).append(r)
    panel, stats = {}, {}
    for r in rows:
        y, code = int(r["year"]), r["postal"]
        asof = f"{y}-12-31"
        admission = seats[code, "admission"][0]["date"]
        admitted = admission <= asof
        pop = float(r["source_group_population"])
        matched = float(r["covered_group_population"])
        coverage = matched / pop if pop else np.nan
        output = gdp.number(r["modeled_real_gdp"])
        used = admitted and coverage >= MIN_POP_COVERAGE and np.isfinite(output)
        economic = output / matched / 1000 if used else np.nan
        item = dict(
            r,
            asof=asof,
            admission=admission,
            admitted=str(admitted).lower(),
            population_coverage=gdp.fmt(coverage, 8),
            gdp_per_covered_resident_k=gdp.fmt(economic, 8),
            status="not_admitted" if not admitted else ("plotted_economy" if used else "insufficient_economic_coverage"),
        )
        for key in PANEL_META:
            obs = [v for v in seats.get((code, key), []) if v["date"] <= asof]
            hit = max(obs, key=lambda v: v["date"]) if obs else None
            if key == "federal_senate":
                hit = {"date": max(admission, "1789-03-04"), "value": 1, "source": "two seats, whole state per senator"}
            count = float(hit["value"]) if hit and hit["value"] else np.nan
            if key == "state_house" and code == "NE" and y >= 1940:
                count = np.nan
            if not admitted:
                count = np.nan
            item[key + "_authorized_effective"] = gdp.fmt(count, 0)
            item[key + "_last_record"] = hit["date"] if np.isfinite(count) else ""
            item[key + "_equivalent_per_million"] = gdp.fmt(1e6 * count / pop if used and pop > 0 else np.nan, 8)
        panel.setdefault(y, []).append(item)
    for y, group in panel.items():
        assert len(group) == 50 and len({r["postal"] for r in group}) == 50
        x = [gdp.number(r["gdp_per_covered_resident_k"]) for r in group]
        m = dict(
            year=y,
            admitted_states=sum(r["admitted"] == "true" for r in group),
            eligible_gdp_states=sum(r["status"] == "plotted_economy" for r in group),
        )
        for key in PANEL_META:
            z = [gdp.number(r[key + "_equivalent_per_million"]) for r in group]
            corr, n = gdp.corr(x, z)
            m.update({key + "_n": n, key + "_pearson_r": gdp.fmt(corr, 6), key + "_spearman_rho": gdp.fmt(gdp.rank_corr(x, z), 6)})
        stats[y] = m
    gdp.write(ROOT / "paired-panel.csv", [r for group in panel.values() for r in group])
    gdp.write(ROOT / "decadal-correlations.csv", list(stats.values()))
    return panel, stats


def render(panel, stats):
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "axes.spines.top": False,
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "axes.edgecolor": "#344554",
            "text.color": "#1f2d38",
            "axes.spines.right": False,
            "font.size": 9,
        }
    )
    fig = plt.figure(figsize=(11.4, 8.6), dpi=100, facecolor="#ffffff")
    gs = fig.add_gridspec(3, 2, height_ratios=(3, 3, 1.2), hspace=0.68, wspace=0.28, left=0.09, right=0.96, top=0.858, bottom=0.175)
    axes = [fig.add_subplot(gs[i, j]) for i in range(2) for j in range(2)]
    strip = fig.add_subplot(gs[2, :])
    title = fig.text(0.09, 0.947, "", fontsize=22, weight="bold", color="#1d2836")
    subtitle = fig.text(0.09, 0.914, "", fontsize=10, color="#334155")
    fig.text(
        0.09,
        0.113,
        "Dots: current decade. Faint trails: each state through this decade, with breaks where data are missing.",
        fontsize=8.5,
        color="#334155",
    )
    fig.text(
        0.09,
        0.088,
        "Modeled value added, not BEA observations. Population-weighted GDP across covered county groups; seat rates use full source population.",
        fontsize=8.5,
        color="#334155",
    )
    fig.text(
        0.09,
        0.063,
        "Federal output or procurement can count where made; aid, transfers and grants are not automatic GDP. No direct attribution.",
        fontsize=8.5,
        color="#334155",
    )
    fig.text(
        0.09,
        0.038,
        "Source: Fulford, Petkov & Schiantarelli (2020), §4 and replication files; authorized seats and admissions per representation history.",
        fontsize=8.5,
        color="#334155",
    )
    xmax = 1.08 * max(
        gdp.number(r["gdp_per_covered_resident_k"]) for group in panel.values() for r in group if r["gdp_per_covered_resident_k"]
    )
    histories = {
        key: {
            year: {
                row["state"]: (gdp.number(row["gdp_per_covered_resident_k"]), gdp.number(row[key + "_equivalent_per_million"]))
                for row in rows
            }
            for year, rows in panel.items()
        }
        for key in PANEL_META
    }
    bounds = {}
    for key in PANEL_META:
        v = [gdp.number(r[key + "_equivalent_per_million"]) for a in panel.values() for r in a if r[key + "_equivalent_per_million"]]
        bounds[key] = (min(v) / 1.3, max(v) * 1.3) if v else (1, 1000)
    colors = {"not_admitted": "#626c75", "plotted_economy": "#3e7076", "insufficient_economic_coverage": "#8f6a37"}
    timeline = fig.add_axes([0.09, 0.137, 0.87, 0.031])
    frames = []
    for y in YEARS:
        gdp.coverage_strip(timeline, YEARS, y, discrete=True)
        title.set_text(f"Representation and reconstructed GDP  ·  {y}")
        subtitle.set_text(
            f"Research estimates, decadal observations only  |  {stats[y]['eligible_gdp_states']} states with usable GDP  |  no splice into BEA"
        )
        group = panel[y]
        x = np.array([gdp.number(r["gdp_per_covered_resident_k"]) for r in group])
        for ax, (key, (label, col)) in zip(axes, PANEL_META.items()):
            ax.clear()
            z = np.array([gdp.number(r[key + "_equivalent_per_million"]) for r in group])
            mask = np.isfinite(x) & np.isfinite(z)
            ax.set_title(label, loc="left", weight="bold")
            ax.set_xlim(0, xmax)
            ax.set_ylim(bounds[key])
            ax.set_yscale("log")
            ax.set_xlabel("Reconstructed real GDP per resident · thousands")
            ax.set_ylabel("Seats per 1M people\n(log scale)" if key != "federal_senate" else "1M / full state pop.\n(log scale)")
            ax.grid(color="#e8edf0", linewidth=0.8)
            gdp.add_trails(ax, histories[key], y, col, step=10)
            ax.scatter(x[mask], z[mask], color=col, s=20, zorder=4, alpha=0.8)
            v = stats[y][key + "_pearson_r"]
            rho = stats[y][key + "_spearman_rho"]
            label = f"r {float(v):+.2f} · ρ {float(rho):+.2f} · n={mask.sum()}" if v else f"n={mask.sum()} · correlation not available"
            ax.text(
                0.021,
                0.965,
                label,
                transform=ax.transAxes,
                va="top",
                fontsize=8,
                bbox={"facecolor": "white", "edgecolor": "none", "alpha": 0.87},
            )
            if not mask.any():
                ax.text(0.5, 0.52, "No matched chamber-seat records", color="#536170", transform=ax.transAxes, ha="center")
        strip.clear()
        strip.set_axis_off()
        strip.set_xlim(0, 25)
        strip.set_ylim(-0.3, 2.7)
        strip.text(0, 2.38, "Fixed set of 50 states:   ", fontsize=9, color="#334155", weight="bold")
        for xp, col, label in [(5.5, "#3e7076", "usable GDP"), (10, "#8f6a37", "economic gap"), (15, "#626c75", "not yet a state")]:
            strip.text(xp, 2.38, label, fontsize=9, color=col, weight="bold")
        for i, row in enumerate(group):
            pos, line = i % 25 + 0.34, 1.15 - (i // 25)
            strip.text(pos, line, row["postal"], fontsize=8, weight="bold", ha="center", color=colors[row["status"]])
        fig.canvas.draw()
        rgba = np.asarray(fig.canvas.buffer_rgba())
        frame = Image.fromarray(rgba).convert("RGB")
        if y in (1850, 1950):
            frame.save(ROOT / f"reconstructed-gdp-{y}.png", optimize=True)
        frames.append(frame.quantize(colors=128, dither=Image.Dither.NONE))
    plt.close(fig)
    path = ROOT / "reconstructed-gdp.gif"
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=[500] * (len(frames) - 1) + [5000], loop=0, disposal=1)
    with Image.open(path) as gif:
        assert gif.n_frames == 11 and gif.info["loop"] == 0
        for i, exp in enumerate(frames):
            gif.seek(i)
            assert gif.info["duration"] == (5000 if i == len(frames) - 1 else 500)
            assert gif.convert("RGB").tobytes() == exp.convert("RGB").tobytes()
    print("Verified 11 reconstructed decadal frames at 500 ms, with the last held for 5 seconds.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--replication-zip", type=Path)
    p.add_argument("--seats", type=Path)
    args = p.parse_args()
    if args.replication_zip or args.seats:
        if not (args.replication_zip and args.seats):
            p.error("source refresh requires both --replication-zip and --seats")
        refresh(args.replication_zip, args.seats)
    render(*build_panel())


if __name__ == "__main__":
    main()
