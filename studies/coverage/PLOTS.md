# gvmt plot gallery

Every top-level study in the audited baseline has a render linked here. The original study plots retain their own analytical windows; the [coverage map](coverage-map.png) and [source gap register](GAPS.md) distinguish what is currently plotted from historical records ready for validation. A plot that starts in 2024 is not an account of the entire period since 1776. The new historical companions are tracked separately below.

| Study | Preview | More plots / inputs |
|---|---|---|
| Bill sponsorship | [![Bill sponsorship balance](../bill-sponsorship/sponsorship-balance.svg)](../bill-sponsorship/sponsorship-balance.svg) | [Study](../bill-sponsorship/README.md) |
| Campaign finance | [![Committee to candidate flow](../campaign-finance/committee-flow.svg)](../campaign-finance/committee-flow.svg) | [Roll-call timeline](../campaign-finance/rollcall-timeline.svg) · [Study](../campaign-finance/README.md) |
| Congresses | [![First Congress roll calls](../congresses/congress-001.png)](../congresses/congress-001.png) | [All 119 Congress plots](../congresses/INDEX.md) |
| Court rulings | [![Three-case judgments pilot](../court-rulings/case_judgment_matrix.png)](../court-rulings/case_judgment_matrix.png) | [PDF](../court-rulings/case_judgment_matrix.pdf) · [Study](../court-rulings/README.md) |
| Cross-branch legislation | [![Congressional outcomes and presidential actions](../cross-branch/cross-branch-outcomes.svg)](../cross-branch/cross-branch-outcomes.svg) | [Study](../cross-branch/README.md) |
| Elections | [![Election and voting outcomes](../elections/outcomes_descriptive.png)](../elections/outcomes_descriptive.png) | [Diagnostic](../elections/pre_election_diagnostics.png) · [Party composition](../elections/cluster_party_composition.png) |
| Federal | [![Federal current evidence graph](../federal/current_evidence_graph.png)](../federal/current_evidence_graph.png) | [All-source graph](../federal/all_source_evidence_graph.png) · [Roll calls](../federal/rollcall_patterns.png) · [Vote coverage](../federal/historical_coverage.png) · [Career alignment](../federal/career_alignment.png) · [Cross-party bridges](../federal/current_cross_party_bridges.png) · [Relationship semantics](../federal/relationship_semantics.png) |
| Historical coverage evidence ledger | [![State and federal evidence reach](evidence-reach.png)](evidence-reach.png) | [Mixed evidence rows](../historical-coverage/evidence.csv) · [Study](../historical-coverage/README.md) |
| Judicial appointments | [![Article III judicial appointment graph](../judicial-appointments/judicial_appointment_graph.png)](../judicial-appointments/judicial_appointment_graph.png) | [Study](../judicial-appointments/README.md) |
| Legislative lifecycle | [![Legislative lifecycle](../legislative-lifecycle/bill-lifecycle.png)](../legislative-lifecycle/bill-lifecycle.png) | [Stage count CSV](../../docs/provenance/annual_stage_counts.csv) |
| Lower-court rulings | [![Lower-court disposition components pilot](../lower-court-rulings/disposition_components.png)](../lower-court-rulings/disposition_components.png) | [PDF](../lower-court-rulings/disposition_components.pdf) · [Study](../lower-court-rulings/README.md) |
| Party drift | [![Party drift over observed careers](../party-drift/longitudinal_drift.png)](../party-drift/longitudinal_drift.png) | [Party disagreement](../party-drift/party_disagreement.png) · [All ranked members PDF](../party-drift/actual_vs_party_history_all.pdf) |
| Representation | [![Cross-state representation](../representation/cross_state_matrix.png)](../representation/cross_state_matrix.png) | [Population and seats](../representation/population_vs_seats.png) · [Ranked residents per seat](../representation/ranked_residents_per_seat.png) |
| All 50 states | [![State evidence coverage](../federal/state_current_coverage.png)](../federal/state_current_coverage.png) | [Directory and all 50 state committee plots](../states/README.md); [Oregon example](../states/or/committee-membership.svg) |
| Whole graph | [![Whole directed graph](../whole-graph/whole-directed-graph.png)](../whole-graph/whole-directed-graph.png) | [Study](../whole-graph/README.md) |

## Historical updates on separate drafts

These links point to draft deliverables rather than assuming the files are already on the baseline branch: [Congress animation and context](https://github.com/emmeowzing/gvmt/pull/2); [representation and GDP](https://github.com/emmeowzing/gvmt/pull/3); [historical representation](https://github.com/emmeowzing/gvmt/pull/4). The [120th Congress preview](https://github.com/emmeowzing/gvmt/pull/5) is an election-results artifact and deliberately does not depict unobserved roll calls.

Per-state directories and individual Congress images are grouped as their own visual studies above. [Provenance](../../docs/provenance/README.md) and [data](../../data/README.md) are auxiliary inputs, not extra plot-less analytical studies.

The mixed-evidence chart is new here: the existing federal vote-coverage image counts federal roll-call input, not the separate 1,194-row state and federal evidence ledger. Use **python studies/coverage/build-evidence-reach.py** from the repository root to rebuild it (Matplotlib). Neither plot turns collection records into complete historical event counts.
