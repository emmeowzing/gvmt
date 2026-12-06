# Sources and coverage

- Federal roll calls: [UCLA Voteview](https://voteview.com/data), historical House and Senate downloads. Cite Lewis, Poole, Rosenthal, Boche, Rudkin and Sonnet, *Voteview: Congressional Roll-Call Votes Database*. Consult the manifest for realized dates, Congresses, and source checksums. Voteview's roll number is not necessarily an official chamber roll-call number.
- Federal bill activity: [GovInfo BILLSTATUS](https://www.govinfo.gov/bulkdata/BILLSTATUS), official XML sponsorship, cosponsorship and recorded actions. A cosponsorship edge points to the bill, not another member. An action is linked to an actor only when identified in the source.
- State roles and committee assignments: [Open States People](https://github.com/openstates/people), pinned public data. A roster entry does not imply a voting record is available.
- Executive and court directory rows: [NGA governors roster](https://www.nga.org/Governors/), [White House](https://www.whitehouse.gov/administration/donald-j-trump/), [Supreme Court](https://www.supremecourt.gov/about/biographies.aspx). Congressional staff are limited to the [Kaine office's public directory](https://www.kaine.senate.gov/services/staff-directory), not comprehensive staff coverage or proof of personal hiring.

A missing row is not evidence that an action or relationship never existed. Territories are labeled separately. State roll calls and additional federal agencies, court relationships, staff and public appointments are not represented unless a specific study says otherwise.

## Reference index

- [Federal officeholders](federal-officeholders.md)
- [Supreme Court direction](supreme-court.md) and [official-opinion ruling pilot](../../studies/court-rulings/README.md) ([source manifest](../../data/court-rulings/manifest.json))
- [Federal roll calls](federal-votes.md)
- [Election outcomes and chamber control](elections.md)
- [Campaign finance study and attribution method](../../studies/campaign-finance/README.md) ([source manifests and reviewed filing evidence](campaign-finance/))
- [Federal measures and actions](federal-bills.md)
- [State coverage](states.md)
- [State executive roles](state-executive.md) and [state court source inventory](state-judiciary.md)

Per-row URLs and machine-readable manifests accompany the normalized datasets. The manifests record exact fetched inputs, timestamps or dates, and checksums where available. Use the README for reference scope and the manifest for reproducibility.

- Oregon 2025R1: [official legislative snapshot source manifest](oregon-2025R1.json), [separate judiciary and executive directory sources](oregon-branch-sources.json), [scope and reproduction](../../studies/states/or/2025R1/README.md).

- [Historical coverage since January 1 2000](../../studies/historical-coverage/README.md)

- Oregon 2003 House: [bounded index-mediated journal evidence](oregon-2003-journal.json) and [adapter scope](../../studies/states/or/2003-journal/README.md). One passage sample and separate corrections; raw PDF unavailable, no complete-session coverage.

- Oregon 2000 judiciary: [official archive index and capture methodology](oregon-court-index-2000.md), [raw response manifest](../../data/states/or/2000-court-index/manifest.json), and [study coverage](../../studies/states/or/2000-court-index/README.md). Indexed records are not individual judicial votes.

- [Lower-court disposition study](../../studies/lower-court-rulings/README.md) and [official opinion PDF pins](../../data/lower-court-rulings/source_manifest.json): five source-checked state and federal appellate decisions, separate from recorded judge positions.
