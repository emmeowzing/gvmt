# Reconstructed state GDP and representation · 1850–1950

[Watch the decadal animation](reconstructed-gdp.gif) · 11 frames · 500 ms each, with 5 seconds on the last · [1850](reconstructed-gdp-1850.png) · [1950](reconstructed-gdp-1950.png)

A separate research vintage, not an extension of official BEA data. [Fulford, Petkov and Schiantarelli (2020), §4](https://doi.org/10.1007/s10887-020-09180-9) estimates local economic output using historical value added in agriculture, manufacturing and services, among other sectors. The authors construct a separate wage-bill allocation for industries with limited measurements. We aggregate the released real GDP estimates from county groups to states. These are modeled output estimates, not reported state GDP or personal income. After 1950, the authors project the county GDP series using local income growth; we deliberately exclude that projection, including 1960.

![1950 frame of research GDP and representation](reconstructed-gdp-1950.png)

Solid dots show the current frame. Faint lines trace each state through consecutive decadal observations available by that frame. A gap in GDP or seat coverage breaks the line; trails do not connect across data vintages. Connecting observed points does not estimate values between them. The coverage strip spans 1776 to December 7, 2026 for context; blue marks this study’s available observations and gray does not imply zero output or representation.

## Chart and coverage

- All 50 modern state labels stay fixed in the coverage strip. The figure treats non-state areas separately until the same admission dates used in the [representation history](../../representation/history/README.md). Fifty-state coverage before Alaska and Hawaii entered the union is not implied.
- State real output equals the sum of each included county group's published `inc_pw_r` (real GDP per worker) times `emp` (workers). GDP per resident divides that total by the **population of those same included groups**, using the authors' `population` measure. Zero/missing GDP, population or employment removes that group. The main view plots only admitted states with at least 95% of the state's source group population covered. Matching numerator/denominator avoids treating a missing group's output as zero; it does not eliminate possible selection bias. The threshold is a study decision, not an estimate of sampling error or total coverage of the historical Census. Real-dollar units are the source vintage, not today's dollars.
- Seat strength remains authorized seats per million full-source-population residents; Senate uses the reciprocal of its full-state resident base since both senators serve the same state. Allocation is the most recent sourced event through Dec. 31 of each labeled year; the historical Census data year is unchanged. This is an annual-resolution join, not verification that both input types reference the same day. U.S. House chamber coverage starts with 25 states plotted in 1850, increasing to 48 in 1950. The model GDP plot sample reaches 48 admitted states in 1920. The 1902 historic state-legislature snapshot is not projected into a different decade. Only a few state chamber sizes overlap these decadal GDP frames, not enough for a correlation: the plots report the available counts and show missing years instead of backfilling. Documented Wyoming sizes (and Nebraska’s unicameral transition) are included where applicable.
- Federal representation panels are shown. A **national GDP curve is not**: combining the usable state estimates would change the geography of that aggregate as states enter and coverage improves, and mixing official national GDP with the modeled vintage on a common scale could mislead. There is no single 1850–2025 level or correlation series. The official studies begin with the separate [1963–1997 BEA SIC release](../sic-1963-1997/README.md).
- Correlations are descriptive, not causal. Both axes use population measures. Federal production and procurement can contribute to output where the work occurs; an aid payment, grant, or transfer is not automatically GDP. [BEA definition](https://www.bea.gov/help/faq/552). This plot does not attribute output to fiscal flows or measure the effects of a change in officeholder.

## Inputs and rebuild

[State aggregates and group coverage](source-panel.csv) · [Sourced representation events](seat-observations.csv) · [Plotted values](paired-panel.csv) · [Per-decade sample size and correlations](decadal-correlations.csv) · [Source hashes and DOI](sources.json).

From the repository root, with Matplotlib, NumPy and Pillow:

```sh
python studies/representation-gdp/research-1850-1950/build.py
```

To reproduce the normalized GDP inputs, also install pandas, download the `Replication.zip` linked on [Scott Fulford's research page](https://sites.google.com/site/sfulford/research), and use:

```sh
python studies/representation-gdp/research-1850-1950/build.py \
  --replication-zip /path/to/Replication.zip \
  --seats studies/representation/history/observations.csv
```

The 2026 Fulford–Schiantarelli working paper [*Still Growing Together?*](https://www.iza.org/publications/dp/19124/still-growing-together-the-spatial-distribution-and-industrial-composition-of-us-county-gdp-since-1870) describes a newer 1870–2018 reconstruction. No openly downloadable replication tables from that project were verified for this analysis. The 2020 study's verified open archive is the basis of this plot. The underlying Stata file is not uploaded here; only state/decade aggregates of output and population are retained.
