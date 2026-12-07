"""Build a separate quarterly GDP/representation companion; annual files stay unchanged."""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import os
import tempfile
import zipfile
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "gvmt-gdp-quarterly-mpl"))
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import LineCollection
from matplotlib.ticker import FuncFormatter
from PIL import Image

plt.rcParams.update({"figure.facecolor": "white", "axes.facecolor": "white", "axes.edgecolor": "#344554", "text.color": "#1f2d38"})

ROOT = Path(__file__).resolve().parent
AS_OF = "2026-12-07"
STATE_SOURCE = "SQGDP1__ALL_AREAS_2005_2026.csv"
ANNUAL_SOURCE = "SAGDP1__ALL_AREAS_1997_2025.csv"
QUARTERS = ("2026:Q1", "2026:Q2")
POSTAL = "AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY".split()
METRICS = (
    ("lower", "State lower chamber"),
    ("upper", "State upper / NE unicameral"),
    ("house", "U.S. House"),
    ("senate", "U.S. Senate · full state per senator"),
)
BLUE, GRAY, ORANGE, RED = "#355b82", "#e4e9ee", "#8f6a37", "#586f89"


def contents(path, member):
    with zipfile.ZipFile(path) as z:
        return list(csv.DictReader(io.StringIO(z.read(member).decode("utf-8-sig")), skipinitialspace=True))


def plain(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def write(path, rows):
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def snap(src, benchmark):
    specs = {
        "SQGDP.zip": "https://apps.bea.gov/regional/zip/SQGDP.zip",
        "SAGDP.zip": "https://apps.bea.gov/regional/zip/SAGDP.zip",
        "GDP.csv": "https://fred.stlouisfed.org/graph/fredgraph.csv?id=GDP&cosd=2025-01-01",
        "GDPC1.csv": "https://fred.stlouisfed.org/graph/fredgraph.csv?id=GDPC1&cosd=2025-01-01",
    }
    paths = {name: src / name for name in specs}
    q = contents(paths["SQGDP.zip"], STATE_SOURCE)
    a = contents(paths["SAGDP.zip"], ANNUAL_SOURCE)
    assert [k for k in q[0] if k.startswith("2026:")] == list(QUARTERS)
    assert max(k for k in a[0] if k.isdecimal()) == "2025"
    state = {(r["GeoFIPS"].strip()[:2], r["LineCode"].strip()): r for r in q if r["GeoFIPS"] and r["LineCode"]}
    base = sorted(plain(benchmark), key=lambda r: r["state"])
    assert len(base) == 50
    assert sum(int(r["federal_house_seats"]) for r in base) == 435
    actual = [{**r, "us_nominal": float(r["GDP"])} for r in plain(paths["GDP.csv"]) if r["observation_date"] >= "2025-10-01"]
    real = {r["observation_date"]: float(r["GDPC1"]) for r in plain(paths["GDPC1.csv"])}
    nat = []
    for r in actual:
        date = r["observation_date"]
        y, m, _ = date.split("-")
        qi = y + ":Q" + str((int(m) - 1) // 3 + 1)
        source_period = qi in q[0]
        nat.append(
            {
                "quarter": qi,
                "period_start": date,
                "us_gdp_current_billions_saar": r["us_nominal"],
                "us_real_gdp_chained_2017_billions_saar": real[date],
                "regional_us_current_billions_saar": round(float(state["00", "3"][qi]) / 1000, 4) if source_period else "",
                "state_gdp_published_as_of": int(source_period),
            }
        )
    assert [r["quarter"] for r in nat] == ["2025:Q4", *QUARTERS, "2026:Q3"]
    panel = []
    for qi in QUARTERS:
        for postal, r in zip(POSTAL, base, strict=True):
            g = state[r["state_fips"], "3"]
            assert g["GeoName"] == r["state"]
            assert g["Unit"] == "Millions of current dollars"
            rd = state[r["state_fips"], "1"]
            assert rd["Unit"] == "Millions of chained 2017 dollars"
            panel.append(
                {
                    "quarter": qi,
                    "state": r["state"],
                    "postal": postal,
                    "state_gdp_current_millions_saar": float(g[qi]),
                    "state_gdp_chained_2017_millions_saar": float(rd[qi]),
                    "frozen_population_date": r["population_date"],
                    "frozen_population": r["population"],
                    "state_chamber_snapshot": r["state_seat_source_date"],
                    "lower": int(float(r["state_house_seats"])) if r["state_house_seats"] else "",
                    "upper": int(r["state_senate_or_unicameral_seats"]),
                    "house": int(r["federal_house_seats"]),
                    "senate": int(r["federal_senate_seats"]),
                }
            )
    for qi in QUARTERS:
        sample = [r for r in panel if r["quarter"] == qi]
        us_nipa = next(r["us_gdp_current_billions_saar"] for r in nat if r["quarter"] == qi)
        fifty = sum(r["state_gdp_current_millions_saar"] for r in sample)
        for r in sample:
            val = r["state_gdp_current_millions_saar"]
            r["share_of_us_nipa_gdp_pct"] = round(val / (1000 * us_nipa) * 100, 9)
            r["share_of_fifty_state_gdp_pct"] = round(val / fifty * 100, 9)
            r["us_house_seat_share_pct"] = round(r["house"] / 435 * 100, 9)
        assert abs(sum(r["share_of_fifty_state_gdp_pct"] for r in sample) - 100) < 1e-6
    write(ROOT / "state-quarterly.csv", panel)
    write(ROOT / "national-quarterly.csv", nat)
    manifest = {
        "verified_as_of": AS_OF,
        "latest_annual": "2025",
        "latest_state_quarter": "2026:Q2",
        "latest_national_quarter": "2026:Q3",
        "state_release": "2026-09-30",
        "national_latest_release": "2026-11-25",
        "next_state_release_scheduled": "2026-12-23",
        "state_zip_member": STATE_SOURCE,
        "annual_zip_member": ANNUAL_SOURCE,
        "sources": {
            name: {"url": specs[name], "sha256": hashlib.sha256(p.read_bytes()).hexdigest(), "bytes": p.stat().st_size}
            for name, p in paths.items()
        },
        "benchmark": {
            "path": "studies/representation/state_representation.csv",
            "sha256": hashlib.sha256(benchmark.read_bytes()).hexdigest(),
        },
    }
    (ROOT / "sources.json").write_text(json.dumps(manifest, indent=2) + "\n")


def show_coverage(ax):
    ax.set_xlim(1776, 2027)
    ax.set_ylim(-0.4, 1.45)
    for start, end, col in [(1776, 1850, GRAY), (1850, 1950, "#b4c3cf"), (1950, 1963, GRAY), (1963, 1997, "#78999d"), (1997, 2026, BLUE)]:
        ax.barh(0.42, end - start, left=start, height=0.3, color=col, linewidth=0)
    # Tick/marker is symbolic: a half year cannot be resolved clearly on 251-year axes.
    ax.scatter([1960], [0.42], marker="D", color="#6b727b", s=22, zorder=4)
    ax.scatter([2026.5], [0.42], marker="D", color=RED, s=25, zorder=4, clip_on=False)
    ax.set_xticks([1776, 1850, 1950, 1963, 1997, 2026], ["1776", "1850", "1950", "1963", "1997", "2026"])
    ax.set_yticks([])
    ax.tick_params(axis="x", length=0, pad=2, labelsize=8)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.text(1776, 1.22, "Full timeline · whether the project can compare state production", fontsize=10, weight="semibold")
    ax.text(1813, 0.77, "No comparable state GDP", ha="center", fontsize=8)
    ax.text(1900, 0.77, "Decennial research estimates", ha="center", fontsize=8)
    ax.text(1979, 0.77, "BEA SIC", ha="center", fontsize=8)
    ax.text(2012, 0.77, "BEA NAICS", ha="center", fontsize=8)
    ax.text(1945, -0.30, "◆ 1960 separate income proxy", ha="right", color="#52606c", fontsize=8)
    ax.text(2027, -0.30, "◆ 2026 quarterly extension · Q3 state GDP not released", ha="right", color="#52606c", fontsize=8)


def pearson_or_null(a, b):
    if len(a) < 3 or not np.std(a) or not np.std(b):
        return None
    return float(np.corrcoef(a, b)[0, 1])


def render():
    panel = plain(ROOT / "state-quarterly.csv")
    national = plain(ROOT / "national-quarterly.csv")
    assert len(panel) == 100 and len(national) == 4
    assert all({r["postal"] for r in panel if r["quarter"] == q} == set(POSTAL) for q in QUARTERS)
    assert [r["state_gdp_published_as_of"] for r in national] == ["1", "1", "1", "0"]

    def gdp(r):
        return float(r["state_gdp_current_millions_saar"]) * 1e6 / float(r["frozen_population"])

    def rep(r, key):
        s = 1 if key == "senate" else int(r[key])
        return s * 1e6 / float(r["frozen_population"])

    by_quarter = {q: {r["postal"]: r for r in panel if r["quarter"] == q} for q in QUARTERS}
    x_max = max(map(gdp, panel)) * 1.13
    imgs, qa = [], []
    for k, qi in enumerate(QUARTERS):
        current = by_quarter[qi]
        prior = by_quarter[QUARTERS[k - 1]] if k else {}
        rows = list(current.values())
        idx = next(i for i, r in enumerate(national) if r["quarter"] == qi)
        now = national[idx]
        growth = 100 * (
            (float(now["us_real_gdp_chained_2017_billions_saar"]) / float(national[idx - 1]["us_real_gdp_chained_2017_billions_saar"])) ** 4
            - 1
        )
        within = sum(float(r["state_gdp_current_millions_saar"]) for r in rows)
        national_gdp = float(now["us_gdp_current_billions_saar"])
        tv = 0.5 * sum(abs(int(r["house"]) / 435 - float(r["state_gdp_current_millions_saar"]) / within) for r in rows) * 100
        f, axs = plt.subplots(2, 2, figsize=(13, 10.4), dpi=120, facecolor="white")
        f.subplots_adjust(left=0.10, right=0.93, top=0.76, bottom=0.23, wspace=0.32, hspace=0.45)
        f.suptitle(f"{qi.replace(':', ' ')} · Representation and economic output", y=0.974, fontsize=23, weight="semibold")
        f.text(
            0.5,
            0.931,
            f"U.S. GDP ${national_gdp / 1000:.2f}T · {growth:+.1f}% real growth, annualized · House seat–GDP share gap {tv:.2f} pts",
            ha="center",
            fontsize=12,
            color="#2c4251",
        )
        show_coverage(f.add_axes([0.10, 0.805, 0.81, 0.083]))
        for (key, title), ax in zip(METRICS, axs.ravel(), strict=True):
            use = [r for r in rows if r[key]]
            xs = [gdp(r) for r in use]
            ys = [rep(r, key) for r in use]
            covariance = pearson_or_null(np.array(xs), np.array(ys))
            bound = [rep(r, key) for r in panel if r[key]]
            matched = sorted(s for s in current.keys() & prior.keys() if current[s][key] and prior[s][key])
            segments = [((gdp(prior[s]), rep(prior[s], key)), (gdp(current[s]), rep(current[s], key))) for s in matched]
            assert len(segments) == (0 if not k else (49 if key == "lower" else 50))
            assert all(np.isfinite([*a, *b]).all() and min(a[1], b[1]) > 0 for a, b in segments)
            if segments:
                ax.add_collection(
                    LineCollection(segments, colors=BLUE, linewidths=0.75, alpha=0.20, capstyle="round", zorder=2), autolim=False
                )
            ax.scatter(xs, ys, s=26, color=BLUE, alpha=0.82, edgecolors="white", linewidth=0.3, zorder=4)
            ax.set_xlim(0, x_max)
            ax.set_ylim(min(bound) / 1.25, max(bound) * 1.27)
            ax.set_yscale("log")
            ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"${v / 1000:.0f}k"))
            ax.set_xlabel("State GDP per resident, annualized")
            ax.set_ylabel("Representation per million residents" if key != "senate" else "Full-state constituent base, inverse per million")
            ax.set_title(f"{title}  ·  r={covariance:+.3f}, n={len(use)}", loc="left", fontsize=11)
            ax.grid(color="#e8edf0", linewidth=0.8)
            for r in use:
                if r["postal"] in {"CA", "WY", "NY", "TX", "NH", "ND"}:
                    ax.annotate(r["postal"], (gdp(r), rep(r, key)), xytext=(3, 2), textcoords="offset points", fontsize=7, color="#263c4c")
            qa.append(
                {
                    "quarter": qi,
                    "metric": key,
                    "n": len(use),
                    "pearson_r_level": f"{covariance:.8f}",
                    "state_gdp_total_millions_saar": f"{within:.3f}",
                    "us_gdp_billions_saar": national_gdp,
                    "house_seat_gdp_share_gap_pp": f"{tv:.8f}",
                }
            )

        ax = f.add_axes([0.10, 0.092, 0.81, 0.075])
        ax.set_axis_off()
        ax.text(
            0,
            0.98,
            "2026 release coverage · no state GDP is inferred for missing quarters",
            transform=ax.transAxes,
            fontsize=9.5,
            weight="semibold",
        )
        for i, q in enumerate(("Q1", "Q2", "Q3", "Q4")):
            x = 0.25 * i
            color = BLUE if i < 2 else (ORANGE if i == 2 else "#727c84")
            this = "matched state + U.S." if i < 2 else ("U.S. only" if i == 2 else "not published")
            ax.text(
                x, 0.38, f"2026 {q} · {this}", transform=ax.transAxes, fontsize=9.5, color=color, weight="semibold" if q in qi else "normal"
            )
        f.text(0.5, 0.079, "Dots: current quarter. Faint trails connect matched states from Q1 to Q2 only.", ha="center", fontsize=9)
        f.text(
            0.5, 0.058, "Quarterly GDP is seasonally adjusted at annual rates, not calendar-year GDP or spending.", ha="center", fontsize=9
        )
        f.text(
            0.5,
            0.035,
            "Both axes use July 2025 population. State seats: August 2025 snapshot. Comparisons are descriptive, not causal.",
            ha="center",
            fontsize=9,
        )
        buf = io.BytesIO()
        f.savefig(buf, format="png", metadata={"Software": "gvmt GDP quarterly"})
        plt.close(f)
        data = buf.getvalue()
        (ROOT / f"{qi.replace(':', '-')}.png").write_bytes(data)
        with Image.open(buf) as img:
            w = 1010
            size = (w, round(w * img.height / img.width))
            imgs.append(img.convert("RGB").resize(size, Image.Resampling.LANCZOS).quantize(colors=112, dither=Image.Dither.NONE))
    write(ROOT / "quarterly-correlations.csv", qa)
    delays = [500, 5000]
    dest = ROOT / "representation-gdp-quarterly.gif"
    imgs[0].save(dest, save_all=True, append_images=imgs[1:], duration=delays, loop=0, disposal=1)
    with Image.open(dest) as check:
        assert check.n_frames == len(imgs) and check.info["loop"] == 0
        for i, img in enumerate(imgs):
            check.seek(i)
            assert check.info["duration"] == delays[i]
            assert check.convert("RGB").tobytes() == img.convert("RGB").tobytes()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--normalize", type=Path, help="Rebuild frozen CSVs from local BEA and FRED files.")
    p.add_argument("--benchmark", type=Path, default=ROOT.parents[1] / "representation" / "state_representation.csv")
    a = p.parse_args()
    if a.normalize:
        snap(a.normalize, a.benchmark)
    render()


if __name__ == "__main__":
    main()
