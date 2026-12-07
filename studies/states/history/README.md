# State governors in the historical record

![Gubernatorial archive coverage for all 50 states, 1776 to December 7, 2026](state-governors-history.png)

A coverage and officeholder study, not an election-result or party-control chart. Every present-day state has one row for every year 1776 to 2026. The plot leaves missing years visible and distinguishes them from years before state admission. It does not infer who was in office on an unobserved date or imply that governor, legislature, and other office histories have the same coverage.

- [State-year coverage](state-year-coverage.csv): 12,550 state-years. Archived names and the interval of an NGA current profile can coexist on the same row; neither specifies that only one person served during the year. The cutoff for 2026 is December 7, not December 31.
- [Archived governor observations](governor-observations.csv): 12,056 records from Jacob Kaplan's *United States Governors 1775–2020* distribution, filtered to the 50 present-day states and the 1776 framing date, after exact duplicate removal. The original political-party label and text interval are kept as reported. Records have calendar-year precision; dark cells mark more than one recorded name, which can reflect ordinary transition, appointment, overlapping claims, or source issues. In particular, the archive includes 21 present-state entries in 2019 versus 50 in 2020; missing years are not vacancies or changes in office.
- [State reference dates](state-reference-dates.csv): the dates in CRS report R47747 Table 1. For the original 13 states the marker is ratification of the U.S. Constitution, **not** the birth of the state or the beginning of its governor's office. Observations before ratification are separately marked for these states. For non-original states the marker is admission to the Union; any reported pre-admission term names remain in the archival CSV but are not presented as observations for an admitted state in the figure. The archive does not enumerate independent indigenous governments, territorial government history, or legal controversy about succession.
- [NGA current profiles](nga-current-profiles.csv): date-specific profile supplement. Only a source that identifies the state and gives a day-precise start explicitly followed by “Current” qualifies. An available current term extends through the study cutoff; earlier intervals before its source date stay blank unless independently recorded. This is not a complete 2021–2026 succession register. `source_unavailable`, `current_day_not_verified`, and `future_term_not_used` are recorded separately. Profile party labels are not assumed to describe former terms.

## Source and license

[U.S. Congressional Research Service, R47747](https://www.congress.gov/crs-product/R47747), Table 1 ([January 6, 2026 report mirror](https://www.everycrsreport.com/files/2026-01-06_R47747_3953c5c92f2090c240242b5d4ddff8c6863ca1cd.html)). [Jacob Kaplan (2022), United States Governors 1775–2020](https://www.icpsr.umich.edu/sites/icpsr/view/studies/102000/versions/V3); the author attributes the underlying data to the [National Governors Association](https://www.nga.org/governors/former/). [Pinned public source CSV](https://raw.githubusercontent.com/jacobkap/governors/d6f303551e8e5aafea7987d8690e83ac07526192/data/united_states_governors_1775_2020.csv). [NGA current governor directory](https://www.nga.org/governors/); profile URLs and snapshot SHA-256 values are recorded per state.

Contains data from *United States Governors 1775–2020* by Jacob Kaplan, made available under the [Open Database License (ODbL) 1.0](LICENSE-KAPLAN-ODBL.txt). The [filtered archive](governor-observations.csv) and [derived coverage database](state-year-coverage.csv) are made available under the ODbL; these database terms do not relicense the rest of this repository. Only the chart uses the project's EB Garamond font; font licensing is recorded at the font.

## Rebuild

From the repository root using Python, NumPy, and Matplotlib:

```bash
python studies/states/history/build.py
```

The default command uses the committed normalized inputs offline to rebuild the coverage data and plot. To rebuild those input tables also, install lxml and pass `--source-dir <cache>`. The cache contains `crs.html` and `kaplan.csv` from the pinned links above (the script validates SHA-256), and individual historical copies of the NGA profile pages from the recorded URLs as `nga-current/<state-slug>.html` (e.g. `new-york.html`). These pages are live and can change; the committed normalized profile CSV and its source hashes retain the observed evidence without requiring fresh web requests. Use `--font <EBGaramond.ttf>` if the project font is not installed alongside the study.
