# Alternate chamber-total comparison, 1935–1959

[25-frame GIF](klarner_chamber_totals.gif) · [1959 full-size frame](latest.png) · [frame coverage](frames.csv) · [source coverage, including missing years](source-coverage.csv) · [normalized input](observations.csv)

This companion to the [authorized-seat study](../README.md) asks what the state-chamber panels look like using the annual chamber totals reported in Carl Klarner's [Harvard Dataverse study](https://doi.org/10.7910/DVN/DRSACA) (CC0 1.0). The federal panels use unchanged observations from the original study. All four panels keep its fixed 50-state order, log₂ color scale and missing-data legend. The frames compare calendar years, not the precise dates on which a legislature took office. State totals appear only for the observed election year, only for states already admitted to the Union by year-end, and only in this alternate animation. No state totals are filled across missing years or written back to the authorized-seat data.

The fixed calendar strip runs from 1776 through December 7, 2026 for orientation. Only the 1935–1959 overlay interval is highlighted. The moving marker shows the election year depicted; muted years do not imply zero seats, and no frame depicts current Klarner data.

## Source coverage and interpretation

The title of the [chamber file](https://dataverse.harvard.edu/api/access/datafile/3243686?format=tab) starts in 1777 and the actual file includes placeholders from 1776, but all chamber totals are blank through 1934. There are 24,100 rows and 7,924 populated `totinsess` values across the whole file. Source coverage distinguishes 1973.5 (a separate election-year marker in the source) rather than folding it into 1973. The overlay uses 2,235 usable source rows across 25 election years. Not every reported count makes a ratio: Census population may still be unavailable by that year, particularly for newly admitted states.

The author's [replication code](https://dataverse.harvard.edu/api/access/datafile/3243691) renames `totinsess` to `totalseats` and uses the column as the denominator for the share of seats up for election. It doesn't reconstruct it by adding party totals in the published code, but the released fields don't distinguish statutory authorization from filled seats, specify vacancy treatment, or give an effective day. Timing or source conventions can matter. For example:

- Ohio's 1960 counts in Klarner are 38 upper and 139 lower, matching the 177 combined total in NCSL's historical baseline; this is a lead, not a substitution in the main study.
- Klarner lists 60 Wyoming House seats for 1995, while the [Wyoming Legislative Service Office's session history](https://wyoleg.gov/docs/HistoricalDatabaseStatehoodInformation.pdf) reports 64 in the legislature that convened in January 1995. The source-year label alone cannot resolve such disagreements.

The original chamber file has SHA-256 `6493e441072836598b9a21caf6aa4ef7e3eecd983356b2b28ba300043335d393`. Chamber code 8 is upper/unicameral and 9 is lower; the publisher's [state code file](https://dataverse.harvard.edu/api/access/datafile/3243685?format=tab) supplies abbreviations. No unobserved chamber count is shown as zero.

## Rebuild

From the repository root, with Matplotlib, NumPy and Pillow installed:

```sh
python studies/representation/history/klarner-1935-1959/build.py
```

The renderer checks decoded pixels, chronological sequence and timing: 500 ms per frame, with the final frame held for 5 seconds before looping. Both studies use the same preserved source population and federal allocation history.
