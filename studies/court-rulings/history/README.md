# Historical judgments of the U.S. Supreme Court

![Case-mix and vote observations by Court term across the 1776–2026 timeline](case_judgment_matrix.png)

[Annual matrix data](term-judgments.csv) · [Newest reviewed opinions](current-opinions.csv) · [Early source milestones](milestones.csv) · [Source URLs and download hashes](sources.json)

This is the historical, citation-unit counterpart to the separately preserved [three-case justice-position study](../README.md). It uses real records rather than stretching that pilot: **29,270 unique case IDs** from the Supreme Court Database, spanning **August 3, 1791 to June 30, 2026** by decision date. The underlying term labels span 1791–2025. The official Court index supplies **7 separately reviewed opinion rows beyond the latest coded decision date**: five in the final months of October Term 2025 and two in open Term 2026. The publication check is as of **December 7, 2026**.

| Timeline | Evidence and treatment |
|---|---|
| 1776–1790 | Documented in the archival timeline, not assigned Supreme Court outcomes. NARA records Revolutionary War prize cases beginning in 1776. The LoC’s earliest Dallas reports include decisions of Pennsylvania courts, not early U.S. Supreme Court votes. The Continental Congress created the capture appeals court in 1780; the federal Judiciary Act followed in 1789 and the new Supreme Court organized in 1790. |
| Term 1791–1945 | **19,861** disputes, SCDB Legacy 07, citation-organized table. Term 1802 and 1811 have no rows in this release; neither is plotted as a measured zero. The Federal Judicial Center documents the cancellation of the scheduled June 1802 term; that finding is not extrapolated to 1811. |
| Term 1946–2025 | **9,409** disputes, SCDB 2026 Release 01, citation-organized table. Includes decisions issued in calendar 2026, up to June 30. |
| Aug.–Nov. 2026, checked through Dec. 7 | **7** official opinion-index rows read in the actual published PDFs. All seven lead applications were stay grants; the August 24 print separately states that a companion application was denied as moot. These are published opinions on preliminary relief, not merits judgments or a count of all applications and orders. Kept out of the quantitative SCDB cohort to avoid mixing distinct inventories. |

## What the plot measures

- **Volume:** one row per SCDB case ID in the citation-organized editions. Consolidated dockets and multiple issues are not counted separately in this unit. Different SCDB case IDs can still share a reporter citation. This is a defined scholarly population of coded disputes, not all Supreme Court business or all U.S. court decisions.
- **Judgment matrix:** disposition category count divided by all coded case records in the term, on a fixed percentage color scale. An observed category count of zero, a missing disposition code, and a missing term have distinct meanings. “Affirmed” and “reversed” describe treatment of a lower court’s judgment, not whether a policy is good or a named party necessarily won. Exact aggregation rules are in [build.py](build.py).
- **Vote trace:** share of records with clear, populated vote-count fields, positive majority count and recorded minority vote count of zero. That is a description of recorded case counts, not a claim about individual opinions, nonparticipation, or whether every justice agreed with every rationale. No ideology or party inference.
- The date rail starts in 1776, but series are not drawn through undocumented spans or connected across the 1945/1946 edition boundary. All panels use Court term labels, not calendar years. Term 2026 is ongoing and reported separately.
- The study covers the U.S. Supreme Court. The [lower-court study](../../lower-court-rulings/README.md) uses a separate jurisdiction/denominator. Nationwide lower and state-court merits outcomes are not inferred.

## Sources and reproducibility

- [Library of Congress U.S. Reports](https://www.loc.gov/collections/united-states-reports/about-this-collection/), [first recorded SCDB judgment: West v. Barnes](https://www.loc.gov/item/usrep002401/), [National Archives predecessor and Supreme Court records](https://www.archives.gov/research/guide-fed-records/groups/267.html), [Judiciary Act manuscript and transcript](https://www.archives.gov/milestone-documents/federal-judiciary-act), and [Federal Judicial Center on the 1802 change](https://www.fjc.gov/history/legislation/landmark-legislation-judiciary-act-1802).
- Supreme Court Database, [Legacy 07](https://scdb.la.psu.edu/data/scdb-legacy-07/) and [2026 Release 01](https://scdb.la.psu.edu/data/2026-release-01/), case-centered CSVs organized by Supreme Court citation; [disposition codebook](https://scdb.la.psu.edu/online-codebook/disposition-of-case/). Attribution: Harold J. Spaeth and the Supreme Court Database team. The project's own files are **not redistributed**; checksums identify downloaded editions and our CSV contains newly computed aggregate counts. File names, manifests and row counts are verified during ingestion.
- [Official Opinion of the Court indexes: term 2025](https://www.supremecourt.gov/opinions/slipopinion/25) and [term 2026](https://www.supremecourt.gov/opinions/slipopinion/26), distinct from [opinions relating to orders](https://www.supremecourt.gov/opinions/relatingtoorders). Direct PDFs and hashes for the supplemental set are recorded above; no Court PDF is vendored.

From this directory, with NumPy and Matplotlib installed:

```sh
python build.py                                  # render from retained summary
python build.py --raw-dir /tmp/gvmt-scdb --fetch   # verify original releases, recompute summary and plot
python -m unittest -v test_history.py
```
