# Federal campaign finance and roll-call votes

**Research question:** Which disclosed organizations funded which federal candidates through which committees, and how do documented pre-vote funding patterns compare with those officials' recorded votes?

## What each link means

| Link | Source and interpretation |
| --- | --- |
| Committee → candidate committee | [FEC committee-to-candidate contributions](https://www.fec.gov/campaign-finance-data/contributions-committees-candidates-file-description/). Count a direct contribution only once after resolving duplicate filings and memo entries. Keep candidate ID and receiving committee ID separately. |
| Committee → committee | [FEC transactions between committees](https://www.fec.gov/campaign-finance-data/transactions-between-committees-file-description/). Store separate receipt, disbursement, refund and transfer classes. Do not count both sides of the same transaction, or net unrelated transactions solely by amount and date. |
| Organization ↔ committee | [FEC committee master](https://www.fec.gov/campaign-finance-data/committee-master-file-description/) connected-organization field. This is a reported affiliation, not a dollar flow, evidence of treasury funding or proof of corporate ownership. |
| Candidate ↔ committee | [FEC candidate–committee linkage](https://www.fec.gov/campaign-finance-data/candidate-committee-linkage-file-description/). Respect committee designation and election/cycle validity; no implication that a candidate personally received a committee's receipts. |
| Legal entity → parent | Only when exact entity identifiers and dated ownership evidence support it. [GLEIF relationship records](https://www.gleif.org/en/lei-data/access-and-use-lei-data/level-2-data-who-owns-whom) and [SEC filings](https://www.sec.gov/edgar/search/) can support some joins. Coverage is not a census of U.S. LLC ownership. A shared address, employer field, similar name, PAC affiliation or industry code is not a parent relationship. |

Plot disclosed money flows as directed edges labeled with dollar totals, using a documented monotonic scale for line widths. Use distinct line styles for affiliations, endorsements and organizational ownership with no dollars imputed. Keep direct contributions, transfers, independent expenditures and refunds separate. Never add each hop in a path as though it were fresh money or assign a committee's downstream spending to upstream donors without documented attribution. Do not treat a filing without an observed edge as proof of zero support.

## Vote-level comparison

- Join on documented candidate and legislative person identifiers. Preserve ambiguous identities and uncertain date boundaries as unmatched.
- For a vote dated (t), count transactions dated strictly before (t) within the stated window. Same-day money is not assumed to precede a vote. Keep refunds as dated transactions; do not backdate them. Pin the FEC snapshot so later corrections to earlier filings are visible.
- Compare yes/no groups within each chamber's roll call and caucus; report scored and unscored members, affirmative and negative counts, and separate abstentions, absences and other vote codes. Use total observed exposure or organization-specific exposure, not party label as a substitute for funding.
- Test whether results persist across lookback windows and after stratifying for party and other measurable differences. Treat repeated votes on the same measure and repeated observations of the same members as dependent. Report small denominators and avoid inference about individual motives, quid pro quo or causal effects.
- If a bill-specific exposure is added, publish its sector or issue crosswalk and compare that result with the non-issue-matched baseline.

## Reproduction

The [first verified flow](committee-flow.svg) is the Ardent Legacy Holdings LLC Federal PAC's $2,500 disbursement to Kevin McCarthy for Congress, dated January 26, 2023 and received by the FEC on January 31. The donor is the registered PAC, not the corporation named in its title. The [filing evidence](../../docs/provenance/campaign-finance/verified-event.json) records the single-file amendment chain and reconciles the exact Schedule B and bulk transaction identifiers.

Render only an explicitly verified, bounded committee cohort:

```sh
python scripts/plot_campaign_finance.py \
  --transactions data/campaign-finance/verified-contributions.csv \
  --committee-labels data/campaign-finance/pilot-committee-labels.csv \
  --out studies/campaign-finance/committee-flow.svg
```

The renderer rejects an empty verified cohort and will not silently trim a larger graph. It plots positive direct contributions only; refunds need their own signed accounting layer.

## Coverage boundaries

Initial source work targets the full **2023–24 federal election cycle** as a bounded first tranche. It does not establish all-cycle coverage, undisclosed money or every beneficial owner. Individuals' contact data is excluded. Donor employer strings do not establish that employers donated. A candidate committee's reported receipts are not always linkable to a given upstream donor or donor entity.


The [2023–24 bulk scan](../../docs/provenance/campaign-finance/2024-bulk-coverage.json) retained 616,161 candidate-directed committee records for review, not 616,161 verified additive transactions. Memo entries and repeated transaction identifiers are not additive by default. No cycle-wide sum is reported. [Source URLs and hashes](../../docs/provenance/campaign-finance/2024-bulk-sources.json). The [FEC's use guidance](https://www.fec.gov/updates/using-information-obtained-from-fec-reports/) distinguishes individual contributor data from registered committee names; this study does not publish individual donor records or contact information.

To reproduce bulk staging and the bounded filing audit with current upstream data:

```sh
python scripts/collect_fec_committee_contributions.py --out /tmp/gvmt-fec
python scripts/collect_fec_pilot_filings.py --out /tmp/gvmt-fec
python scripts/verify_fec_pilot_event.py --out /tmp/gvmt-fec
```

Compare upstream hashes against the reviewed manifests before treating a refreshed pull as the same snapshot. The collection omits addresses, employers, treasurers and free-text memo fields.

## First verified vote join

[Roll-call timeline](rollcall-timeline.svg) · [Each observed ballot](vote_exposures.csv) · [Coverage and limitations](audit.json)

A documented exact identifier bridge links FEC candidate H6CA22125, Bioguide M001165 and Voteview ICPSR 20703. FEC source evidence links the recipient committee to this candidate for this transaction, not for an invented historical interval. The February 2023 window contains 17 actual Kevin McCarthy House ballots (13 yea, 4 nay) after both the transaction and the FEC filing dates. There is one contribution, not 17 contributions. Every ballot shares the same observed exposure, so this join does not estimate a relationship between funding and votes or provide a control group. Other members are not treated as zero-funded.

```sh
python scripts/reproduce_fec_vote_pilot.py --finance data/campaign-finance \
  --votes /path/to/verified/snapshot/votes --out /tmp/gvmt-fec-votes
python scripts/plot_fec_vote_pilot.py --transactions data/campaign-finance/verified-contributions.csv \
  --votes /tmp/gvmt-fec-votes/vote_exposures.csv --out studies/campaign-finance/rollcall-timeline.svg
```

The first tranche does not cover corporate and LLC treasury gifts to independent-expenditure committees, or prove ownership of connected organizations. Those are distinct layers requiring separately verified Schedule A and corporate records.
