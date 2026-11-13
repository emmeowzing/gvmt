# Federal judiciary history from 2000

The [Federal Judicial Center service export](https://www.fjc.gov/node/7436) provides 2,454 service records for 2,368 judges that overlap January 1, 2000 or later, using recorded appointment and termination dates. The series retains 1,227 records with appointments before 2000, not just judges appointed afterward. It is Article III-focused and not a census of every federal judicial office. Commission or recess appointment dates are not necessarily oath or first-sitting dates. Senior status does not terminate service, and missing termination is not proof of present activity.

[Normalized service data](../../../data/federal/history-2000/article_iii_service_overlapping_2000.csv.gz) · [source manifest](../../../docs/provenance/judiciary-history-2000.json)

## Opinion coverage is separate

The official First Circuit archive yielded 20 docket index rows and 13 distinct PDF links on one 2000 page. Three PDFs were retrieved and inspected. The archive associates one PDF with a second docket not printed on its cover, so raw index links are not accepted as verified case joins. This is not a complete year, circuit, national corpus, or judge-vote dataset.

[Archive sample](../../../data/federal/history-2000/ca1_2000_archive_sample.csv) · [Validation](../../../data/federal/history-2000/qa.json)

[GovInfo](https://www.govinfo.gov/help/uscourts) covers selected courts, generally from April 2004 with incomplete early holdings. The [Sixth Circuit date archive](https://www.opn.ca6.uscourts.gov/opinions/opiniondate.php) documents published opinions from January 2000, and the [U.S. Reports archive](https://www.supremecourt.gov/opinions/USReports.aspx) provides official Supreme Court texts. Those broader sets have not been normalized here. Appointments, rulings and positions are separate evidence.

To rebuild against the live public sources, use Python and Poppler: `python scripts/build_judiciary_history.py --directory /tmp/gvmt-judiciary --fetch`. Compare input digests against the checked-in manifest before treating refreshed data as the same snapshot.
