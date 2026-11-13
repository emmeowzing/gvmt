# Federal legislation and lifecycle

- [GovInfo BILLSTATUS](https://www.govinfo.gov/bulkdata/BILLSTATUS): bulk source indexed from Congress 108 (2003) through Congress 119. Archives are per Congress and measure type. A snapshot is not proof every introduced measure in earlier centuries is represented.
- [GovInfo developers](https://www.govinfo.gov/developers) and [Library of Congress bill endpoint](https://github.com/LibraryOfCongress/api.congress.gov/blob/main/Documentation/BillEndpoint.md): field definitions and links.
- [Congressional Record](https://www.govinfo.gov/app/collection/crec): selected floor actions independently traced in the pilot. Generic action descriptions are not used to infer an actor.

Dates and Congress/session bins are explicit. A return between chambers or to an earlier stage is a loop in the aggregated stage graph, not a backwards-in-time event. If same-day order is unverified, it is not inferred. The latest Congress is incomplete by definition.

The final normalized capture excludes reserved-number records with no valid measure identifier. Corrected totals: 173,661 measures, 2,281,258 sponsorship records, 933,200 action records, and 152,875 related-measure links. Earlier provisional counts included invalid placeholders.
