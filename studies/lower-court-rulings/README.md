# Lower-court dispositions: a verified pilot

**Question: What did these courts do with the judgments under review?**

![Five verified dispositions](disposition_components.png)

Five official appellate opinions decided in 2000 are coded here: three Oregon Court
of Appeals opinions and two federal First Circuit opinions. This is a purposive
source-verification sample, not a representative estimate or comprehensive 2000–present
corpus. State trial courts, federal district courts, other circuits/states and later
years are not covered by this pilot. The broader archive inventory is not substituted
for verified outcomes.

The matrix records disposition components, not an exclusive win/loss category.
Anlauf reverses Count 3, affirms otherwise and remands for resentencing, so all three
components coexist. Blank-component cells mean not in the coded disposition, not
that the opinion never discusses that action. No ideology, party alignment, or
legislative caucus score is assigned. Each case contributes one row, not one row per
judge, docket alias or opinion page.

## Files and reproduction

- `data/lower-court-rulings/dispositions.csv`: court judgment, exact source sentence,
  decision date, docket, citation, PDF and printed-page pinpoint and SHA256.
- `judge_relationships.csv`: panel membership, opinion authorship and separately
  documented partial concurrence/dissent. These are not interchangeable with votes.
- `source_manifest.json` : exact URLs and SHA-256 hashes. Official PDFs and extracted text are kept locally, not vendored.

From repository root:
```
python scripts/build_lower_court_rulings.py --fetch
python -m unittest discover -s scripts -p 'test_lower_court_rulings.py' -v
```
Requires pdftotext, NumPy and Matplotlib. `--fetch` retrieves missing PDFs only from
explicit official URLs; existing snapshots are reused. Every input must match its reviewed SHA-256 pin. `--root` supports another
checkout. Offline default verifies exact cited disposition text in the designated
PDF page before producing data and plots. No archive-wide crawling is implicit.

## Judge evidence is separate

Fifteen panel-membership rows and five authorship rows are documentary relationships,
not fifteen independently cast votes. One separate-opinion row records Armstrong's
partial concurrence/dissent in Cunningham (printed681-a,PDF3). Even that cannot be
flattened into a single full-case yes/no vote without issue-specific analysis.
No dissent search or absence-of-dissent rule establishes unanimity. No stable person
IDs are assigned from surnames alone: all identity joins remain explicitly unresolved.
A dated official state roster and exact verified federal identity bridge are needed.

## Provenance and limits

Oregon source authority: https://www.courts.oregon.gov/publications/Pages/default.aspx
links the LawLibrary CONTENTdm archive. Source PDFs: collectionp17027coll5,
items12426(Anlauf),12435(Cunningham),12424(Baughman). The archive metadata for these
items reports no known copyright restrictions. OJD warns that slip opinions may be
corrected: https://www.courts.oregon.gov/publications/other/Pages/notice.aspx . These
PDFs contain Oregon Reports page numbering; retain their snapshot hashes and do not
silently replace them with changed versions. Author and panel information was checked
against opening PDF text; no third-party editorial ideology labels are used.

Federal sources are the First Circuit's own PDFs:
https://www.ca1.uscourts.gov/sites/ca1/files/opnfiles/99-1758-01A.pdf
https://www.ca1.uscourts.gov/sites/ca1/files/opnfiles/99-1701-01A.pdf
The first opinion cover identifies99-1758, despite an archive index also linking it
to00-1334. Only the PDF-confirmed docket is coded. Court judgments (including the
Oliveras-Sifre affirmance of dismissal) are not inferred from panel composition.

Next: expand court/year batches with archive-to-PDF reconciliation, explicit outcome
and separate-opinion coding, stable dated judge identities, corrections/versioning,
and per-court coverage denominators. Neither GovInfo's selective coverage from 2004 onward nor
an Oregon record count proves national lower-court completeness since 2000.
