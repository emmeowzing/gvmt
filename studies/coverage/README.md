# U.S. evidence coverage, 1776–December 7, 2026

[Gap-by-gap source guide](GAPS.md) · [83-row source register](gap-register.csv) · [Plot gallery for every study](PLOTS.md). These document what can be checked next, not proof every lead is already ingested.

![Coverage bars and dated evidence for 20 gvmt study views](coverage-map.png)

This is an evidence map of the audited baseline ([master commit b0139f8](https://github.com/emmeowzing/gvmt/tree/b0139f88ebb02e0c42cd2a198c3499c77cf11d53)), not a new estimate of earlier years or a claim all underlying studies are extended. Extensions developed separately should be added after their own sources and renderers are verified. The right edge represents the research cutoff, not the date of a latest source observation. An interval means a named input covers that span at its stated granularity, **not** that every person, measure, vote, or case is present. Event markers identify snapshots or small samples. Year-only dates use January 1 solely to locate the year on this plot. The current roster and graphs using it retain their November 13, 2026 snapshot date.

[Study intervals, dates, evidence paths, and missingness](inventory.csv) · [Source register and what each archive can support](archives.csv)

## How to extend the records, not just the axis

- **1776–1789:** Use the [Library of Congress Continental Congress collection](https://www.loc.gov/collections/century-of-lawmaking/articles-and-essays/continental-congress/) for proceedings and enactments. Preserve their institution, original record identifier and terminology. They were not modern House or Senate activity, and should show on a distinct track.
- **Congress from 1789:** The Library of Congress [Journals of Congress](https://www.loc.gov/collections/century-of-lawmaking/articles-and-essays/journals-of-congress/) and its [Century of Lawmaking collection](https://www.loc.gov/collections/century-of-lawmaking/about-this-collection/) provide official journals, reports, debates and more before the modern datasets. Use [Statutes at Large](https://www.govinfo.gov/help/statute) for enactments and the [Serial Set](https://guides.loc.gov/congressional-history/digital-collections) for reports. Existing federal bill work uses Congresses 108–119. To extend this, keep introduced bills, recorded proceedings, sponsor records and enacted statutes separate. A statutory collection cannot supply the full denominator of introduced measures. Check paper volume/page against the scan rather than trusting OCR punctuation or signatures.
- **Elections and campaign finance:** Early compiled returns are indexed in the [Library of Congress congressional election guide](https://guides.loc.gov/election-statistics/congressional-elections); [House Clerk historical statistics](https://history.house.gov/Institution/Election-Statistics/) begin in 1920. Retain original district and term boundaries and mark multi-seat contests and runoffs. [FEC bulk files](https://www.fec.gov/data/browse-data/?tab=bulk-data) document the modern disclosure regime, not an estimate for periods with different or absent reporting rules.
- **Courts:** Start federal service with the [FJC Article III directory](https://www.fjc.gov/history/judges), Supreme Court published judgments with the [Library of Congress United States Reports](https://www.loc.gov/collections/united-states-reports/), and recent decisions with [official slip opinions](https://www.supremecourt.gov/opinions/opinions.aspx). Differentiate early state-court records found in reporters from federal judgments. Earlier lower-court research is court by court: [NARA Record Group 21](https://www.archives.gov/research/guide-fed-records/groups/021.html) inventories custody while [GovInfo court opinions](https://www.govinfo.gov/help/uscourts) cover participating courts and cannot supply a complete historic denominator. A docket, an authored opinion, a majority vote and appointment service each answer different questions.
- **State branches, seats and relationships:** Use [CRS admission dates](https://www.congress.gov/crs_external_products/R/PDF/R47747/R47747.15.pdf) and [state archives](https://www.archives.gov/research/alic/reference/state-archives.html) for boundary-aware enrollment and primary journals. Record old legislative roles/chamber sizes separately from today's organization of a state. Verify identifiers before joining source records, and record collection success or source blockage state by state rather than assuming that modern roster headers apply throughout history.

## Shared plot rules

Set the U.S. calendar to 1776 through the actual as-of date. A fixed context strip counts for modern or non-temporal plots where stretching the analytical axis would harm legibility. Samples must remain discrete; visibly distinguish **not applicable**, **unobserved**, and **observed zero**. Do not draw lines over gaps or combine methodological vintages without a supported bridge. Timelines, legends and scales should stay in the same layout position frame to frame; put legends outside data when possible. For a history trail, use only earlier points for the same entity and measure, place it below current marks, and break it on gaps. For each new source, retain exact dates and precision, citation/page, retrieval date, validation and any exclusion. Search scans and books before deciding a period is unavailable; record which source and segment were checked.

## Reproduce

Run **python studies/coverage/build.py** from the repository root with Matplotlib installed. The generator validates identifiers, parseable dates and source references before rendering offline. Re-run with updated inventory and an explicit cutoff when primary evidence is added.

## Sourced historical backfills added for this review

- [Legislation and vetoes](../legislative-history/README.md)
- [Article III judicial commissions](../judicial-appointments/history/README.md)
- [Governors](../states/history/README.md)
- [FEC cycle totals and current partial cycle](../campaign-finance/history/README.md)
- [Official congressional composition](../elections/history/README.md)
- [Lower federal district civil caseloads](../lower-court-rulings/history/README.md)

These are distinct measured series and do not erase uncovered periods in the retained study inventory.
