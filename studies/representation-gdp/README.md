# Representation and economic output

[Watch the animated study](representation-gdp.gif) · 29 annual frames, 1997–2025 · half a second per frame, with 5 seconds on the last · [2025 still](representation-gdp-2025.png)
For earlier years, see the separate [1963–1997 archived SIC study](sic-1963-1997/README.md). The overlapping 1997 frames use different classification systems and are not joined.

This is a companion to the [cross-state representation matrix](../representation/README.md). Each frame compares the same four representation metrics against state GDP per resident. The bottom panels put that year in national context without pretending that one annual U.S. GDP number supplies 50 independent observations.

![Representation and GDP, 2025](representation-gdp-2025.png)

Solid dots show the current frame. Faint lines trace each state through consecutive annual observations available by that frame. A gap in GDP or seat coverage breaks the line; trails do not connect across data vintages. Connecting observed points does not estimate values between them. The coverage strip spans 1776 to December 7, 2026 for context; blue marks this study’s available observations and gray does not imply zero output or representation.

Earlier modeled data: [1850–1950 research reconstruction](research-1850-1950/README.md), in separate decadal frames with explicit GDP and seat coverage. It is not spliced into the BEA vintages.

**Latest state release:** [2026 quarterly companion](quarterly/README.md) pairs national and state GDP through Q2; Q3 is national-only as of the cutoff. [1960 stand-alone research proxy](state-income-proxy-1960/README.md) is an explicitly income-driven bridge point, not an official GDP observation. [Early archives and coverage gaps](quarterly/archive-coverage.md) describe earlier inventories that cannot substitute for GDP.

## Reading the charts

- **Four state comparisons.** The horizontal axis is current-dollar state GDP per resident. The vertical axis is the reciprocal of the matrix's resident-base measure, scaled by a million: more seats per resident plots higher. The U.S. Senate panel is the inverse of the *full state* constituent base per senator, not two disjoint districts. Positive correlations mean states with higher output per resident tend to have more representation per resident by this definition. Axes are fixed across time; the vertical axes are log-scaled. Correlations use the original, unlogged values and report Pearson `r`, Spearman `ρ` and sample size. No rank is interpreted as political influence or actual district population.
- **National comparisons.** The title shows BEA national nominal GDP. The lower plots show national **real** GDP growth relative to the preceding year and the U.S. House seat share–GDP share gap. That gap is half the sum of absolute state differences between each state's share of 435 authorized U.S. House seats and its share of GDP **within the 50 states** (percentage points). It's a descriptive divergence, not a normative claim that GDP should determine representation. The source panel separately records each state's nominal GDP as a share of national GDP; BEA's state production and national totals [are not identical](https://www.bea.gov/help/faq/85).
- **Limits.** These are ecological, equal-state-weight associations. Both scatter measures use population as a denominator, which can itself induce association; correlations don't identify a causal relationship or a direct impact on individual voters. GDP records production, not income, state budget, federal spending, or wealth. A state’s GDP can include federal production and value added created there for federal procurement. Grants, subsidies and transfers are not necessarily purchases or outputs; an award is not a dollar-for-dollar addition to GDP. Spending financed by aid may subsequently support measured production. The analysis neither estimates nor attributes any of that effect. [BEA government spending concepts](https://www.bea.gov/help/faq/552) · [GDP by state](https://www.bea.gov/data/gdp/gdp-state).

## Coverage and provenance

- **1997–2025, all present-day states**, with annual state GDP from BEA SAGDP1 line 3, Census population as republished in BEA SAINC1 line 2 and authorized seats. Not a constant-price cross-year comparison of state output levels. Before 1997, BEA published a separate 1963–1997 SIC-based state series aligned to GDI; the 1997–present NAICS series is GDP-aligned. [BEA explicitly identifies the break](https://www.bea.gov/cautionary-note-about-annual-gdp-state-discontinuity), so the two vintages are not spliced into one series. No quarterly/incomplete 2026 figures were used.
- **U.S. seats.** Census apportionment snapshots for 1990, 2000, 2010, and 2020 are applied in the Congresses seated in 1993, 2003, 2013, and 2023. U.S. Senate has two authorized positions per state. The Census source is [historical apportionment](https://www.census.gov/data/tables/time-series/dec/apportionment-data-text.html). Incumbent turnover and vacancies do not change authorized seats.
- **State seats.** Year-end best documented counts from the companion historical study's normalized state chamber observations (NCSL 1960 baseline and changes with Wyoming session corrections, plus the NCSL 2025 snapshot). The state-seat series carries the last source observation forward, not the 2025 count backward. An election year is represented by its year end where no effective day is known; a seat count therefore describes a documented regime rather than an independently verified observation on Dec 31. Nebraska's unicameral chamber is included in the upper-chamber panel; no Nebraska lower chamber is imputed. This does not enumerate officeholders or district boundaries. Refer to the historical study’s source notes for the underlying reconciliation and coverage.
- **National GDP.** BEA [current-dollar GDP, GDPA](https://fred.stlouisfed.org/series/GDPA) and [real GDP, GDPCA](https://fred.stlouisfed.org/series/GDPCA), via FRED, in billions of current dollars and billions of chained 2017 dollars respectively. The separate time-series statistic compares annual real GDP growth with the change in the House seat–GDP share gap over the overlapping 28 changes (1998–2025). This removes the two level trends but does not account for all time-series dependence or establish causality.

## Reproduce

From the repository root, with Python plus NumPy, Matplotlib and Pillow installed:

```sh
python studies/representation-gdp/build.py
```

- [Frozen source panel](source-panel.csv), [state chamber observations](state-chamber-observations.csv), [source links and hashes](sources.json).
- [Plotted state-year values](paired-panel.csv), [per-year correlations and coverage](annual-correlations.csv), [separate national temporal statistic](temporal-statistics.json).
- To update the pinned source panel explicitly, pass `--refresh`; there may be upstream revisions. `--state-seats <path>` accepts a replacement revision of the companion observations table. The GIF verification decodes every frame and checks its duration and pixel content against the corresponding rendered frame.
