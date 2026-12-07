# Representation and economic output · preliminary 2026 quarters

[Two-frame GIF](representation-gdp-quarterly.gif) · [2026 Q1](2026-Q1.png) · [2026 Q2](2026-Q2.png) · [state data](state-quarterly.csv) · [national data and release coverage](national-quarterly.csv) · [correlations](quarterly-correlations.csv) · [source hashes](sources.json)

**Checked December 7, 2026.** The latest complete annual state GDP period is **2025**. The [BEA state release](https://www.bea.gov/data/gdp/gdp-state) and its official bulk table end at **2026 Q2**, published September 30. The [November 25 U.S. release](https://www.bea.gov/news/2026/gdp-second-estimate-and-corporate-profits-3rd-quarter-2026/) extends national, but not state, GDP to **2026 Q3**. The next state release was scheduled for **December 23, 2026**; no state-peer comparison is made for Q3 or Q4.

| 2026 period | State GDP | U.S. GDP, current-dollar annual rate | U.S. real growth, annualized from previous quarter |
|---|---|---:|---:|
| Q1 | All 50 states | $31.906 trillion | +2.5% |
| Q2 | All 50 states | $32.563 trillion | +2.2% |
| Q3 | Not released by cutoff | $33.056 trillion | +4.3% |
| Q4 | Not released by cutoff | — | — |

## Measurement and comparability

- State GDP is BEA SQGDP1 line 3, millions of current dollars, **seasonally adjusted at annual rates** (SAAR). Line 1 real GDP is retained separately in chained 2017 dollars. National GDP is the BEA NIPA series [GDP](https://fred.stlouisfed.org/series/GDP) and [GDPC1](https://fred.stlouisfed.org/series/GDPC1) via FRED, in billions of current and chained 2017 dollars, respectively. Annualized levels are rates, not economic output totaled across this calendar quarter. Do not add four SAAR levels or insert these points into the annual animation as a calendar year.
- The scatterplots use the same July 1, 2025 Census population for both quarterly frames; this is not a quarterly population estimate. [The Census Bureau scheduled its 2026 state estimate for December 17](https://www.census.gov/newsroom/tip-sheets/2026/tp26-24.html). State chambers use the Aug. 29, 2025 NCSL benchmark, not a newly verified 2026 legislature inventory. The U.S. House uses 2020 apportionment effective in 2023; the Senate measure uses the whole state as the constituent base of each senator.
- The House seat–GDP share gap is measured **within the 50 states** and excludes DC, territories and unallocated production. The data also preserve each state's value as a share of national NIPA GDP and the BEA regional table's separate U.S. aggregate. Those denominators are not interchangeable. The [BEA methodology](https://www.bea.gov/system/files/methodologies/BEA-GDP-by-State-Concepts-and-Methodology.pdf#page=42) explains why quarterly state sums may differ from national GDP. No chained-dollar state totals are added together.
- All cross-state associations shown are unweighted Pearson correlations in levels. State GDP per resident and seats per resident share a population denominator, which may induce association. This is not a causal estimate, a measure of state budgets or aid payments, or an estimate of the effects of federal spending.
- The permanent coverage strip shows 1776 to the latest released data and [why early records do not yield a comparable state GDP series](archive-coverage.md). Gap status stays outside the data panels. Solid dots show the current quarter; faint segments connect the same state from Q1 to Q2 where both values exist. No trajectory extends to Q3 or Q4, and the shared population and seat denominators mean these quarterly movements come from GDP, not seat changes. The Q1 frame shows for 500 ms; the latest Q2 frame holds for 5 seconds and the GIF loops.

## Reproduce

With Python, NumPy, Matplotlib and Pillow installed:

```sh
python studies/representation-gdp/quarterly/build.py
```

To normalize again before rendering, download the exact files named in [sources.json](sources.json), verify their hashes, and pass `--normalize /path/to/downloads`. Later upstream releases can revise historical estimates; do not overwrite the pinned as-of snapshot with a newer vintage without reviewing date and unit changes.
