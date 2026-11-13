# Bill sponsorship affiliation balance

**This is not a left–right ideology score, bill-content score, vote forecast, or endorsement score.** Positive values mean more recorded Democratic sponsors/cosponsors; negative means more recorded Republican sponsors/cosponsors. Party names do not imply communism or ideological extremes.

For unique people recorded as sponsor or cosponsor of a measure:

- `sponsorship_balance = (D − R)/(D + R)`.
- `bipartisan_support = 2 min(D,R)/(D + R)`.
- Both are blank when D + R = 0. Independent/other and unknown party counts are reported separately, not assigned a sign.
- A lone Republican gives −1 and a lone Democrat +1. This is affiliation composition, **not extremism**; denominators must accompany scores.
- Bipartisan support is a symmetric composition measure derived from the same counts, not independent validation or evidence of how members voted.

Each `congress-N.csv` has one row per measure/cohort: `active` (sponsor plus non-withdrawn cosponsors), `active_original` (active original cosponsors plus sponsor), `ever_recorded` (includes withdrawn support). People are deduplicated within measure/cohort; conflicting source party labels for the same person become Unknown. Original sponsor is counted exactly once even if repeated elsewhere. Original status is a source flag, not inferred from introduction-day equality.

`support-ledger.csv.gz` preserves dates of sponsorship/withdrawal, original-cosponsor flag, relation type, recorded party, source URL, and inclusion/exclusion reason. A sponsor's event date is the bill introduction date where the source supplies no separate sponsorship date. The source party field is retained as recorded; **we cannot guarantee that it reconstructs the person's party at that historical date**. No invented contemporaneous affiliation is used.

Run `python build.py --source PATH/TO/bills --output OUTPUT --start 108 --end 119`. Optional `--as-of YYYY-MM-DD` uses date-inclusive end-of-day status: sponsorship must have occurred by that date and withdrawal must not have occurred by it. Undated/invalid sponsorship dates are excluded from dated active views, not guessed. This reconstructs recorded sponsorship status, not a historical database snapshot; later corrections may be present. Default uses the entire source snapshot and excludes every recorded withdrawn cosponsor. Existing input layout puts 119 at root and historical Congresses in numbered subdirectories.

Coverage is official GovInfo Bill Status archives 108–119 (2003 onward), all valid measure types including resolutions. The 119th remains in progress. `coverage.json` provides per-input SHA256, ledger counts and exclusions. `summary.json` provides population and denominator checks. Different legislative terms and tenure have different opportunities to introduce or cosponsor, so count differences are not personal effectiveness.

No roll-call polarity is included: that requires exact roll-call/bill/event joins and separate treatment of procedural versus final passage votes. Neither a member's sponsorship nor the president's signature is projected onto an ideology scale.
