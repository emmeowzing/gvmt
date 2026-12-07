# Congressional party composition, 1776–December 7, 2026

![House and Senate party composition on a continuous shared timeline](congress-composition.png)

The 238 chamber-term records cover all 119 seated Congresses in both chambers. The axis starts at independence in 1776; the pale interval runs to the start of the federal Congress on March 4, 1789. It is not a period of zero seats and does not map the Continental or Confederation Congress onto the constitutional House or Senate. The 119th bar stops at the study cutoff, not at its scheduled January 3, 2027 end.

**What a bar means:** an official historian's summary, as published for the term. It is not a roll-call pattern, a day-by-day roster, proof of a caucus vote, or necessarily the opening election result. The [House table](https://history.house.gov/Institution/Party-Divisions/Party-Divisions/) includes notes on temporary seats and vacancies, and explicitly says the Twentieth Amendment changed when terms began. The [Senate historian](https://www.senate.gov/about/parties-leadership/party-division.shtml) distinguishes overall term summary from detailed session records and notes caucusing, replacements, and party changes. The historian's report for the 119th is House 215 D / 220 R, Senate 45 D / 53 R / 2 Other. Neither is described as a live registry or as the election result for the incoming term. See the separate [120th election-result preview](https://github.com/emmeowzing/gvmt/pull/5) for that distinction.

The [data](congress-composition.csv) preserve the affiliation labels, reported voting-seat denominator, published Other counts, and explicit Senate vacancies. Where the printed counts leave a net gap (for example, four unallocated seats in the Senate 1st summary), the remaining slots are kept separately from explicit vacancies. Nonvoting House delegates and the resident commissioner are not in the denominator. Historical colors identify the two leading listed groups in each term, not continuing coalitions across terms. Modern red and blue are used only when both source labels are Democrats and Republicans; early faction names and exact counts stay in the CSV.

**Reproduce** from this directory with Matplotlib:

```text
python build.py
```

Optional exact source rebuild: save each historian table's original HTML to disk, then run `python build.py --raw house.html senate.html` with lxml installed. HTML from December 7, 2026:

| Source | SHA-256 |
|---|---|
| [House party divisions](https://history.house.gov/Institution/Party-Divisions/Party-Divisions/) | `547e61e85e2d4c08161d1f4ff407356477ca491756e547faa1d51b1ad692226e` |
| [Senate party divisions](https://www.senate.gov/about/parties-leadership/party-division.shtml) | `dcc4dd461e1fb5e11972b8479a113c3db94aee73131bd8d5caefa37b79f2b4f5` |
