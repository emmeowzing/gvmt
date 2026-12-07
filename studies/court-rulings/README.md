# Federal Court rulings pilot: 3 Supreme Court cases, 2024

**[Historical Supreme Court judgments, 1776–December 7, 2026](history/README.md)**: a much broader historical matrix of coded disputes, with recent official opinions shown separately. The three-case justice-position pilot below is retained because it measures a different thing.

This is a real, bounded, hand-reviewed primary-source pilot, not whole-history federal-court coverage or automated ideology classification. No district/circuit court vote datasets collected.

## Reproduce

From the repository root, render the [judgment matrix](case_judgment_matrix.png) ([PDF](case_judgment_matrix.pdf)) offline from the versioned [normalized dataset](../../data/court-rulings):

```sh
python scripts/plot_court_rulings.py
python -m unittest discover -s scripts -p test_court_rulings.py
```

To re-derive the CSVs from primary sources, install Poppler `pdftotext`, then run:

```sh
python scripts/build_court_rulings.py --directory /tmp/gvmt-court-rulings --fetch
```

The collector only accepts bytes matching the source manifest, including for offline rebuilds from existing source files. If the Court revises an opinion or docket, re-review the updated source before changing its pin. The cases are curated and the script checks source-page anchors; it is not an automatic legal classifier.

## Coverage and modeling
- Loper Bright v Raimondo, 22-451, June 28 2024: 6 majority,2 dissent, Jackson nonparticipating. Companion Relentless22-1219 NOT counted separately. Jackson's companion-case dissent must not be assigned to Loper Bright.
- CFPB v CFSA,22-448, May 16 2024:7 majority,2 dissent; funding statute survives this Appropriations Clause challenge.
- Garland v Cargill,22-976, June 14 2024:6 majority,3 dissent; statute interpreted against agency reading, NOT statute struck down or constitutional gun-rights holding.
- Three explicit case→statutory-provision links;27 justice-case records,26 participating positions;15 graph nodes,30 typed edges.
- Judgment positions and separate concurrence authorship are distinct fields. Majority membership does not imply approval of every possible policy. No appointing party, ideology score, or political endorsement inferred.
- Decision dates map to the 118th Congress, not to Congress that originally enacted law. Historical 2023 US Code snapshots identify provisions; this is not an assertion of their current 2026 text or that every source amendment has been traced to a bill.
- `cases.csv` preserves case disposition separately from holding summary. Affirmed/reversed describe lower court judgments, not automatically agency victory/defeat.
- `edges.csv` is graph-ready; source PDF page is physical1-based PDF page. Syllabus roster checked against public Court docket. Syllabus itself is not part of the Court opinion; holding references also point to opinion text where provided.

## Sources, copyright and provenance
Only official Court opinions, Court docket pages and GovInfo statute editions. Official URLs and SHA256 hashes are in the [source manifest](../../data/court-rulings/manifest.json), checked November 13, 2026. The primary-source bytes are retained in the local research workspace and are not vendored in the repository. Court policy reviewed: https://www.supremecourt.gov/policies/web_policies_and_notices.aspx . It warns external content has separate rights; we did NOT copy third-party briefs or cited commercial material. Official opinions and statutes are U.S. government legal works; 17 USC105 supplies the federal-work public-domain basis (in the United States), with legal government-edicts doctrine additionally applicable. This is not a blanket license for every attachment on a government site. No SCDB bulk data, commercial database, or unknown third-party redistribution terms used.

Court PDFs are official slip-opinion versions with revision notices. Hashes establish exactly what was read; future final U.S.Reports revisions may differ.

## Limitations
Purposefully selectedthree cases demonstrate law/agency-review joins and both6–3/7–2 coalitions; NOT a representative sample or evidence of ideological shift. Need a larger, documented sampling frame and issue-level legal coding before aggregate estimates. No causal inference about Congress, presidents, donors, staff or justices. Nonparticipation excluded from voting denominators; no judicial misconduct inference.

For lower courts, see the separate [Oregon and federal appellate disposition study](../lower-court-rulings/README.md).
