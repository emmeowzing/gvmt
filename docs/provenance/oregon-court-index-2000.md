# Oregon 2000 published-archive index snapshot

Source authority: Oregon Judicial Department links these State of Oregon Law Library
CONTENTdm collections from https://www.courts.oregon.gov/publications/Pages/default.aspx .
Supreme Court=p17027coll3; Court of Appeals=p17027coll5. Capture is an archive index,
not every case filed or decided, all state courts, or a complete judicial voting dataset.

Run Python standard library collector:
```
python scripts/collect_oregon_court_index.py --output NEW_SNAPSHOT_DIRECTORY --year 2000
python scripts/collect_oregon_court_index.py --output EXISTING_SNAPSHOT_DIRECTORY --year 2000 --offline
python scripts/test_oregon_court_index.py
```
Network capture refuses differing existing raw files. Use a new snapshot directory
for refreshes. Offline mode replays retained responses with no network. `coverage.json` records the network capture; offline replay writes separate
`offline-validation.json` without replacing capture evidence. Neither is independent
proof of court/year completeness. Manifest timestamps use the retained network batch completion time, not filesystem
mtime or archive publication times. Individual response retrieval times were not
captured and remain unknown. Offline replay verifies but never rewrites the manifest. No authentication, uploads or remote state changes.

Endpoint is `/digital/bl/dmwebservices/index.php?q=dmQuery/COLLECTION/dated^2000^all^and/title!dated!type!cita!relispt!judge/dated/100/1/0/0/json`
on https://cdm17027.contentdm.oclc.org . Arguments after search: requested fields,
sort field,maxrecords,start,suppress,docs,format. Pagination starts1, increments by
actual returned records; requires unchanged total and no duplicate collection+pointer.
Every raw JSON response has URL,byte count,SHA256 and page counts in manifest.json.
Read index dates literally: multi-date records and cross-year dates are retained.
The year query is a candidate-match search, followed by parsed date validation.

`record_type` is preserved, including Opinion, Petitions for review and AWOP. Petitions
and affirmances-without-opinion lists can each aggregate multiple cases/dates. Do not
count indexed records as cases or votes. Stable archive key is collection+pointer;
case number,title,author and citation are source attributes, not unique identity keys.
Unknown author metadata can be an empty object; normalized author becomes blank.
No panel-vote inference is performed. Source authors are surnames, not person IDs.
Panel and nonparticipation information must be checked in PDF/OCR and joined through
a dated official Oregon judicial roster, not FJC or name matching alone. Empty author
or no dissent keyword is not evidence of unanimous voting.

## Earlier bounded verification, November 13, 2026

Full metadata/OCR read for Supreme3858(S47021,Mills v Myers,Jan21),3859(S47065,Mills
v Myers,Jan21),3807(S44369,Bockerich,Jan27); Appeals12426(A97632,Anlauf,Jan5),
12435(A98831,Cunningham,Jan5),12424(A96529,Baughman,Jan5). All item metadata reported
no known copyright restrictions. Cunningham's author field says Edmonds but text
identifies Armstrong's partial concurrence/dissent. Bockerich includes explicit
nonparticipation. Two Mills opinions are distinct cases despite shared names/date.

Metadata endpoint: `...?q=dmGetItemInfo/COLLECTION/POINTER/json`.
Human item URL: `https://cdm17027.contentdm.oclc.org/digital/collection/COLLECTION/id/POINTER`.
Two PDFs previously fetched in memory, verified signature/content-type; not retained
in this index-only snapshot:
- https://cdm17027.contentdm.oclc.org/digital/api/collection/p17027coll3/id/3858/download
  72,439 bytes; SHA256 6cae50745e32fc2a8a8dfdead0395c468e4531e291753567e0fd7f6156cf7ef0
- https://cdm17027.contentdm.oclc.org/digital/api/collection/p17027coll5/id/12426/download
  381,883 bytes; SHA256 d9366ab74eddd45cdcdc01abae2449b9a12e08afafd3459bbcee1317de957089

OJD citation policy: https://www.courts.oregon.gov/publications/other/Pages/notice.aspx
Slip opinions may be corrected before final bound publication. Version/provenance
must survive future corrections. This snapshot has not verified every linked PDF,
individual judicial identity, separate opinion, disposition or cited law. CourtListener
and CAP overlap have not been measured; do not infer completeness from their presence.

## Completed capture results

Captured eight pages and 718 unique collection+pointer records. Supreme Court: 128 index matches,
104 opinions and 24 petitions-for-review records. Court of Appeals: 590 index matches, 551 opinions, 27 AWOP lists, and
12 BANC lists. BANC sample 12350 is titled Cases affirmed from the bench, January 28, 2000;
this type remains separate and must not be interpreted as an authored opinion.
Two records contain cross-year dates. Four fixture tests passed; full offline replay
reproduced all counts and independently checked all eight raw SHA-256 hashes. Counts match
the API index totals observed during this capture; this is not verification of every
PDF or evidence that every decision from either court is present in the archive.
