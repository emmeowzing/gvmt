"""Refresh/build the archived SIC study, independently from the current NAICS series."""

import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
from urllib.request import urlopen

import build

ROOT = build.ROOT / "sic-1963-1997"
YEARS = range(1963, 1998)
APPORTIONMENT = {1963: 1960, 1973: 1970, 1983: 1980, 1993: 1990}
SOURCES = {
    "gdp": ("https://apps.bea.gov/regional/zip/SAGDP_SIC.zip", "SAGDP_SIC.zip"),
    "population": ("https://apps.bea.gov/regional/zip/SAINC.zip", "bea-pop.zip"),
    "nominal_gdi": ("https://fred.stlouisfed.org/graph/fredgraph.csv?id=GDIA", "GDIA.csv"),
    "real_gdi": ("https://fred.stlouisfed.org/graph/fredgraph.csv?id=A261RX1A020NBEA", "REALGDIA.csv"),
}


def raw_sources(source_dir):
    data = {}
    for key, (url, filename) in SOURCES.items():
        if source_dir:
            data[key] = (source_dir / filename).read_bytes()
        else:
            with urlopen(url, timeout=90) as response:
                data[key] = response.read()
    return data


def national(raw, column):
    return {
        int(r["observation_date"][:4]): float(r[column])
        for r in csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
        if r[column] not in ("", ".")
    }


def refresh(source_dir):
    snap = sorted(build.read(build.REP / "state_representation.csv"), key=lambda r: r["state"])
    states = {r["state"]: abbr for r, abbr in zip(snap, build.POSTAL)}
    inputs = raw_sources(source_dir)
    gdpf, gdp = build.regional(inputs["gdp"], "SAGDP2S", 1, states)
    popf, pop = build.regional(inputs["population"], "SAINC1", 2, states)
    nominal = national(inputs["nominal_gdi"], "GDIA")
    real = national(inputs["real_gdi"], "A261RX1A020NBEA")
    ap = {
        (int(r["Year"]), r["Name"]): int(r["Number of Representatives"])
        for r in build.read(build.REP / "apportionment.csv")
        if r["Name"] in states and r["Geography Type"] == "State" and r["Number of Representatives"]
    }
    rows = []
    for y in YEARS:
        census = APPORTIONMENT[max(yr for yr in APPORTIONMENT if yr <= y)]
        for state, abbr in states.items():
            rows.append(
                dict(
                    year=y,
                    state=state,
                    postal=abbr,
                    population=int(pop[state][str(y)]),
                    state_gdp_millions=float(gdp[state][str(y)]),
                    us_nominal_gdi_billions=nominal[y],
                    us_real_gdi_2017_billions=real[y],
                    us_real_gdi_yoy_pct=round(100 * (real[y] / real[y - 1] - 1), 8),
                    us_house_seats=ap[census, state],
                    us_house_apportionment_census=census,
                    us_senate_seats=2,
                )
            )
        assert sum(r["us_house_seats"] for r in rows[-50:]) == 435
        assert all(r["state_gdp_millions"] > 0 and r["population"] > 0 for r in rows[-50:])
    assert len(rows) == len(YEARS) * 50 and len({(r["year"], r["state"]) for r in rows}) == len(rows)
    build.write(ROOT / "source-panel.csv", rows)
    manifest = {
        "series": "1963–1997 SIC archived data. Separate from NAICS; do not splice or compute cross-era correlation.",
        "retrieved": "2026-12-07",
        "sources": {k: {"url": SOURCES[k][0], "sha256": hashlib.sha256(v).hexdigest(), "bytes": len(v)} for k, v in inputs.items()},
        "regional_members": {"gdp": gdpf, "population": popf},
        "repository_apportionment_sha256": hashlib.sha256((build.REP / "apportionment.csv").read_bytes()).hexdigest(),
    }
    (ROOT / "sources.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--refresh", action="store_true", help="Fetch source archives and replace frozen source panel")
    p.add_argument("--source-dir", type=Path, help="Use archived downloads from this directory instead of network")
    p.add_argument("--state-seats", type=Path, default=build.ROOT / "state-chamber-observations.csv")
    args = p.parse_args()
    if args.refresh:
        refresh(args.source_dir)
    groups, metrics = build.points(args.state_seats, root=ROOT, legacy=True)
    changes = [r for r in metrics.values() if r["house_share_gap_yoy_pp"] != ""]
    r, n = build.corr([m["us_real_gdi_yoy_pct"] for m in changes], [m["house_share_gap_yoy_pp"] for m in changes])
    result = {
        "national_temporal_pearson_r": r,
        "national_temporal_n_years": n,
        "national_temporal_definition": "Real GDI % growth vs year-to-year pp change in House seat/GDP share gap, SIC only.",
        "state_historical_input_sha256": hashlib.sha256(args.state_seats.read_bytes()).hexdigest(),
    }
    (ROOT / "temporal-statistics.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    build.animate(groups, metrics, root=ROOT, legacy=True)


if __name__ == "__main__":
    main()
