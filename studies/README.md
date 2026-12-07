# Studies

## Animations

The GIF links below point to the current GVMT draft branches, so the animations can be opened before those drafts merge. Each GIF has a distinct source and coverage range; see its study notes before comparing series.

| Animation | Open GIF | Review |
| --- | --- | --- |
| Congress 1–119: recorded voting and historical context | [GIF](https://github.com/emmeowzing/gvmt/blob/shadow/congress-study-animation/studies/congresses/congresses.gif) | [PR #2](https://github.com/emmeowzing/gvmt/pull/2) |
| Cross-state representation: authorized-seat history | [GIF](https://github.com/emmeowzing/gvmt/blob/shadow/historical-cross-state-representation/studies/representation/history/cross_state_history.gif) | [PR #4](https://github.com/emmeowzing/gvmt/pull/4) |
| Cross-state representation: Klarner alternate source, 1935–1959 | [GIF](https://github.com/emmeowzing/gvmt/blob/shadow/historical-cross-state-representation/studies/representation/history/klarner-1935-1959/klarner_chamber_totals.gif) | [PR #4](https://github.com/emmeowzing/gvmt/pull/4) |
| GDP and representation: modeled 1850–1950 | [GIF](https://github.com/emmeowzing/gvmt/blob/shadow/representation-gdp-animation/studies/representation-gdp/research-1850-1950/reconstructed-gdp.gif) | [PR #3](https://github.com/emmeowzing/gvmt/pull/3) |
| GDP and representation: archived BEA SIC 1963–1997 | [GIF](https://github.com/emmeowzing/gvmt/blob/shadow/representation-gdp-animation/studies/representation-gdp/sic-1963-1997/representation-gdp.gif) | [PR #3](https://github.com/emmeowzing/gvmt/pull/3) |
| GDP and representation: BEA NAICS 1997–2025 | [GIF](https://github.com/emmeowzing/gvmt/blob/shadow/representation-gdp-animation/studies/representation-gdp/representation-gdp.gif) | [PR #3](https://github.com/emmeowzing/gvmt/pull/3) |
| GDP and representation: recent 2026 quarters | [GIF](https://github.com/emmeowzing/gvmt/blob/shadow/representation-gdp-animation/studies/representation-gdp/quarterly/representation-gdp-quarterly.gif) | [PR #3](https://github.com/emmeowzing/gvmt/pull/3) |
| U.S. enterprises: annual and event replay, 1776–present | [GIF](https://github.com/emmeowzing/gvmt/blob/shadow/enterprise-lineages/studies/enterprises/enterprises.gif) | [PR #7](https://github.com/emmeowzing/gvmt/pull/7) |
| U.S. enterprises: monthly replay, 1776–present | [GIF](https://github.com/emmeowzing/gvmt/blob/shadow/enterprise-lineages/studies/enterprises/enterprises-monthly.gif) | [PR #7](https://github.com/emmeowzing/gvmt/pull/7) |

[Plot gallery](coverage/PLOTS.md) · [Evidence coverage and source gaps](coverage/README.md)

## All studies

- [Current evidence graph](federal/current_evidence_graph.png): Which documented roles and links are visible for the current cohort?
- [Whole directed graph](whole-graph/README.md): How do all documented connections flow between node types?
- [All-source evidence graph](federal/all_source_evidence_graph.png): How does the available network change when historical roster records are included? This view uses the selected Congress's bill edges, not all historical bill edges at once.
- [Federal roll-call clustering and alignment](federal/rollcall_patterns.png): Which voting patterns cluster together, and how much evidence supports each alignment score?
- [Federal campaign finance](campaign-finance/README.md): Which disclosed contributions can be traced from committees to candidates and compared with later votes?
- [Elections and congressional voting](elections/README.md): How do pre-election voting patterns relate to the next recorded seat outcomes?
- [Congress-by-Congress roll-call patterns](congresses/INDEX.md): How did recorded vote patterns differ within each Congress?
- [Current cross-party sponsorship](federal/current_cross_party_bridges.png): Who shares the most bill sponsorship memberships across party lines in this Congress?
- [Historical roll-call coverage](federal/historical_coverage.png): How does the observed voting record change over time?
- [Career vs. common-Congress alignment](federal/career_alignment.png): How do current members compare across their own careers and the same Congress?
- [Voting relative to party](party-drift/README.md): How do actual votes compare with observed caucus behavior, and how does that gap change?
- [Bill lifecycle](legislative-lifecycle/bill-lifecycle.png): Which stages recur, and where do measures move next?
- [Congress and presidential actions](cross-branch/README.md): What happened to measures introduced by each party?
- [Federal court rulings pilot](court-rulings/README.md): Which justices joined judgments involving three federal statutes?
- [Federal judicial appointments](judicial-appointments/README.md): Which presidents are linked to recorded federal court appointments?
- [Bill sponsorship balance](bill-sponsorship/README.md): How does recorded party support vary across measures?
- [All 50 states](states/README.md): State-by-state public roster and committee membership studies. State bills and voting are not yet covered.
- [Representation by state](representation/README.md): How large is the resident base for federal and state legislators?

The default roster is sourced from current chamber and executive/judicial directories. The separately dated Article III snapshot is available in the data; its freshness does not meet the strict current default. Unlinked nodes indicate missing relationship evidence, not social isolation.

[Sources and coverage](../docs/provenance/README.md)
