# Federal congressional campaign finance over time

![Historical FEC campaign finance observations](fec-congressional-cycle-history.png)

[Download the 32 source-linked observations](fec-congressional-cycle-totals.csv). This national overview complements the [separate contribution-to-vote pilot](../README.md). Aggregate receipts and disbursements do not identify donor relationships, spending influence, or individual votes.

## What is observed

| Federal period | Evidence retained here |
|---|---|
| 1776–1974 | Archive context only, not a continuous national money series. The [Library of Congress election collections](https://www.loc.gov/classroom-materials/elections/general-election/parties-and-campaigns/) preserve qualitative evidence about campaigns and money; [National Archives House records](https://www.archives.gov/legislative/guide/house/chapter-24.html) document the 1910 political-committee filing law and successor disclosure rules. These are leads for individually sourced archival studies, not reported nationwide annual totals. |
| 1975–1976 | The [FEC opened in 1975](https://www.fec.gov/about/fec-historical-timeline/). The [1976 benchmark](https://www.fec.gov/resources/news_releases/1982/19820307_CandidateActivity.pdf#page=2) totals $104.9 million raised and $99.0 million spent by 924 **general-election candidates**, also covering these candidates' primaries. Losing primary campaigns are missing. The FEC warns that additional adjustments for refunds, rebates and loan repayments make the row noncomparable to later aggregates. |
| 1977–2024 | Twenty-four consecutive complete two-year House-plus-Senate cycle summaries, beginning with the 1978 and 1980 [archived report](https://www.fec.gov/resources/news_releases/1982/19820307_CandidateActivity.pdf), continuing with the [2000 retrospective](https://www.fec.gov/updates/fec-reports-on-congressional-financial-activity-for-2000/), [2014 summary](https://www.fec.gov/updates/statistical-summary-of-24-month-campaign-activity-of-the-2013-2014-election-cycle/) and [2024 summary](https://www.fec.gov/updates/statistical-summary-of-24-month-campaign-activity-of-the-2023-2024-election-cycle/). |
| 2025–June 2026 | The [FEC's current-cycle summary index](https://www.fec.gov/campaign-finance-data/campaign-finance-statistics/) lists the [18-month release](https://www.fec.gov/updates/statistical-summary-of-18-month-campaign-activity-of-the-2025-2026-election-cycle/) as of December 7, 2026; it reports $2,799.1 million raised and $2,036.7 million spent. The lower panel compares that same Jan. 1–June 30 window in every cycle from 2014 to 2026, not full cycles versus partial. It does not imply that no filings exist after June. |

## Comparability

Amounts are nominal USD millions, retaining source precision. Early sources give net reporting figures after removing transfers within the same candidate campaign; later FEC releases report total receipts and disbursements under their contemporary methods. The [FEC's historical formulas](https://www.fec.gov/campaign-finance-data/campaign-finance-statistics/formula-calculations-statistical-tables-election-cycles-1975-through-2010/) describe distinctions. Candidate eligibility, reporting coverage and definitions can change; inflation is not removed. This measures activity by reported House and Senate candidates or authorized committees, not total spending in elections. No party, PAC, outside-spending or presidential amounts are added, which could overlap or represent different universes.

Rebuild with Matplotlib: `python studies/campaign-finance/history/build.py`. The script embeds a checked transcription of the official aggregates and writes both the normalized CSV and the figure offline. No campaign microdata or private donor records are required.
