# Official election-study source subset

Validated outcome files: elections.csv, controls.csv, presidency.csv.

- Senate: FEC official election Excel, 2012–2022, six regular-election cohorts. GE winner flags include delayed runoffs; cross-endorsed ballot lines deduplicated. DFL/DNL mapped Democratic; Sanders and King retained Independent, not D. All six cohorts sum to their correct regular denominator. Unexpired elections and Arizona2020 special excluded; no assumed 100-seat election.
- House: official Historian initial-election-results series, 2012–2024. 2018 and2020 have one unresolved/vacant seat apiece; denominator remains435, not434. This is explicitly NOT final seated composition. House table doesn't mean every seat was competitively contested.
- Senate2024 absent: downloaded FEC2024 workbook is candidate list, NOT outcome data. Never infer winners from it.
- controls.csv represents control intervals. majority_seats is party-seat snapshot at interval START, not full caucus strength and not invariant through interval. 2021 has R control Jan3–Jan20; subsequent D48 plus2 caucusing independents and Democratic VP. End dates exclusive. 119th end is scheduled boundary, not a future control prediction.
- Presidency: National Archives2012/2016/2020/2024 actual Electoral College outcomes; 2016 faithless votes retained. Presidency election date and inauguration date separate.
- Election_date in Senate rows is regular-cycle anchor, not certification or runoff date. Use only pre-election features; targets may include runoffs after the anchor date.
- winners.csv is a RAW PARSING DIAGNOSTIC with unresolved House quirks; NOT validated data and NOT suitable for analysis/publication. Use elections.csv only.

Snapshots: source HTML and FEC Excel plus SHA256 manifest. build.py parses FEC; finish.py adds explicitly sourced House/control/presidency records. Re-running build.py alone does not add all validated outputs: run finish.py.

Six/seven election cycles are inadequate for confident forecasting. Restrict to descriptive comparison, sensitivity checks, and honest missing coverage. Any two-test-point rolling diagnostic is not reliable predictive validation.
