# Representation and economic output · archived SIC series

[Watch the 1963–1997 animation](representation-gdp.gif) · 35 annual frames · 500 ms each, with 5 seconds on the last · [1997 still](representation-gdp-1997.png) · [1997–2025 NAICS study](../README.md)

This extends **observed** annual state GDP back to 1963 without stitching together incompatible GDP definitions. The original [BEA bulk archive](https://apps.bea.gov/regional/zip/SAGDP_SIC.zip) contains `SAGDP2S__ALL_AREAS_1963_1997.csv`; line 1 is "All industry total," in millions of current dollars. [BEA's estimation methodology](https://www.bea.gov/sites/default/files/methodologies/0417_GDP_by_State_Methodology.pdf) identifies **1963** as the first year of its state GDP series. Earlier state-level reconstructions may exist as academic estimates, but are not observations in this source; this study does not extrapolate to statehood. The companion [representation history](../../representation/history/README.md) reaches earlier where seats and population are independently documented.

![The 1997 SIC observation](representation-gdp-1997.png)

Solid dots show the current frame. Faint lines trace each state through consecutive annual observations available by that frame. A gap in GDP or seat coverage breaks the line; trails do not connect across data vintages. Connecting observed points does not estimate values between them. The coverage strip spans 1776 to December 7, 2026 for context; blue marks this study’s available observations and gray does not imply zero output or representation.

## Distinct conventions

- **1963–1997 SIC** is the archived, income-aligned state series. Its national comparison is BEA's **Gross Domestic Income** ([nominal GDIA](https://fred.stlouisfed.org/series/GDIA), [real GDI A261RX1A020NBEA](https://fred.stlouisfed.org/series/A261RX1A020NBEA)), not national GDP. GDP and GDI conceptually measure the same production from opposite sides, but their source data differ. The state share shown in the House mismatch normalizes the 50-state SIC aggregate within the 50 states; it is not calculated using national GDI. A separate CSV field records each state's share of national GDI.
- **1997–2025 NAICS** is the current, GDP-aligned state series, paired with national GDP. Both studies display their own 1997 value; they are not combined even in that shared year. [BEA discontinuity note](https://www.bea.gov/cautionary-note-about-annual-gdp-state-discontinuity). The window, x-axis range, and correlation estimates are separate from the modern study.
- **Representation.** The four charts use identical definitions to the [companion study](../README.md); 50 states remain in scope. Federal House seats follow Census 1960, 1970, 1980 and 1990 allocations as applied in 1963, 1973, 1983 and 1993; federal Senate remains at two authorized positions per state, with full-state constituency per senator. The latest observed state-chamber counts are carried forward; 1960 source omissions and Nebraska's structural absence of a lower chamber are not zeros. Each frame reports the sample size used in each correlation.
- **Limits.** State GDP per resident and representation per resident share a denominator, and GDP is not a measure of political influence. Federal production and purchases can contribute where production occurs, but grants, transfers and incentives are not automatically dollar-for-dollar GDP; subsequent production can contribute. [BEA government expenditures concepts](https://www.bea.gov/help/faq/552). No federal spending effects are inferred.

## Reproduce and inspect

```sh
python studies/representation-gdp/build_sic.py
```

The renderer verifies exact decoded RGB frames, order and 500-ms timing. [Source panel](source-panel.csv) · [Plotted values](paired-panel.csv) · [Yearly correlations](annual-correlations.csv) · [Source snapshot hashes](sources.json) · [Separate national 1964–1997 time-series correlation](temporal-statistics.json). To fetch/revalidate original sources, run with `--refresh`; national series and population releases can be revised. State chamber inputs are pinned in the [parent study](../state-chamber-observations.csv).
