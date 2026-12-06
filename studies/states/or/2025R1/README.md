# Oregon end-to-end state pilot

## Where do all measures advance, and how much recorded floor support accompanies each vote?

This pilot applies the federal study structure to **one complete Oregon regular-session snapshot**, not a sampled selection of bills. The state is chosen because the official legislature exposes stable measure, action and vote identifiers through public OData.

### Verified legislative scope: 2025R1

- 3,466 measures, including resolutions and other non-law-making measure types.
- 27,488 recorded workflow actions.
- 72,752 individual vote records grouped into 1,613 action-linked roll calls.
- 13,122 sponsorship records and 90 session-roster legislators.
- 72,208 vote records join exactly from `VoteName` to official `LegislatorCode`. 544 records (`Rep Neron`:321; `Sen Woods`:223) have no match in this retrieved session roster and remain explicit unresolved identifiers. No fuzzy identity inference or dropped votes.
- Every vote's `MeasureHistoryId` joins to an actual action and consistent measure identifier. Native vote categories stay separate: Excused, Excused for Business and Absent are not Nay.

[The source manifest](../../../../docs/provenance/oregon-2025R1.json) records source URLs, per-response SHA256s, retrieval times, pagination, official `$inlinecount` totals and normalized gzip hashes. The collector uses stable key ordering and bounded 5,000-row pages; empty/HTML responses are failed reads, not completed pages. All normalized input hashes and source-count totals are checked by the analyzer before use. IDs incorporate the configured session, and legislator/committee/unresolved-legislator actors have distinct types.

### Separate branches, different evidence

`Judiciary.csv` contains 212 rows from the Oregon Judicial Department's public Judges directory, spanning Supreme Court, Court of Appeals, circuit courts and Tax Court. These are current directory entries, not independently verified service intervals or a complete municipal/justice-court census. The source's public API is linked from its rendered directory component; only name, role, court, district and ID fields were retrieved. `branch_sources.json` preserves raw hash and provenance.

`Executive.csv` contains three sourced Oregon executive roster entries (governor, attorney general and secretary of state), inherited from the earlier association-roster collections. It is **not** a complete cabinet or agency tree and is not independent state-office confirmation. No judge or executive receives a legislative vote-derived ideology score. No election-date join or PC2 comparison has been reproduced; those require separately verified evidence and methodology.

### Reproduction

[Oregon workflow plot](oregon-workflow.svg) · [Roll call totals](rollcalls.csv.gz) · [Validation](validation.json)

The full normalized snapshot was verified locally. The full tables are not vendored here. Capture fresh tables with the official OData collector; the normalized digests in the checked-in provenance manifest identify the exact analyzed snapshot. If upstream has revised the session, treat a fresh capture as a new snapshot, not an exact reproduction.

```sh
python scripts/collect_oregon.py --session 2025R1 --out /tmp/oregon-2025R1
python scripts/analyze_oregon.py --snapshot /tmp/oregon-2025R1 --out /tmp/oregon-study
python scripts/test_oregon.py --snapshot /tmp/oregon-2025R1
```

The collector fetches only selected public analytical fields, not legislator contact details. `collect_oregon_branches.py` can refresh the judicial source and recreate executive subsets from explicitly supplied sanitized exports. The tests validate the categories, normalized hashes, counts, unique vote IDs and every vote/action/measure/chamber join.

### Figure interpretation

The three panels show all roll calls, distinct measures within conservative **primary action-text categories**, and exact transitions between adjacent unambiguous action timestamps. Compound source text is assigned one priority category; counts do not claim every legal stage separately. Unknown categories are retained. Categories overlap at the measure level. Law/filed combines enacted-law and filed-resolution events, so this is not an enactment rate. Same-time ambiguous categories are not ordered. Projected category loops do not mean chronological cycles. No individual actor is inferred from a bill action.

The directed edge export contains every action and vote edge and every sponsorship with a named source actor; actorless sponsorship records remain in the full input table, not invented graph endpoints. The figure's vote share is Aye/(Aye+Nay), not an ideology estimate. Source session actions may include post-adjournment events.

