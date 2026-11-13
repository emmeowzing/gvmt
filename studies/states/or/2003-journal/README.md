# Oregon House journal: a bounded 2003 evidence adapter

What can one journal passage establish without inventing a dated roster?

The official [2003 House journal](https://www.oregonlegislature.gov/chief-clerk/Documents/chiefclerk_2003_house_journal.pdf), printed page HJ-115, is accessible as indexed text but the PDF download returned HTTP 403 in this environment. Direct web opening timed out. This is a manually reviewed **index-mediated excerpt**, not raw PDF extraction or visual page verification. The fixture SHA256 authenticates the local reviewed transcription, **not** the unavailable PDF bytes.

For May 6, 2003, evening session, HB 3304 A-Engrossed, the excerpt records passage: 47 yeas, seven named nays, five named excused, one named excused for House business. The adapter retains four aggregate categories and 13 named observations. The 47 yea names are not enumerated and are never inferred by subtracting from a later roster. Source names remain unresolved journal strings. No inferred parties, full names, service dates or ideology scores are added.

Three separate notices permit vote changes on HB 2004, HB 2754 and HB 3315. They are retained as unapplied correction events, not overwritten observations or corrections to HB 3304. Original vote-event linkage is unavailable. Lack of a correction in this excerpt is not proof that the HB 3304 vote never changed elsewhere in the journal.

## Reproduce and validate

From the repository root:

```sh
python scripts/adapt_oregon_journal.py \
  --fixture data/states/or/2003-journal/reviewed-evidence.json \
  --expected-sha256 d1ffa211095f12e6d47d7f5bcf1027dedcce263ffbb5cd7972532660c574e21b \
  --out data/states/or/2003-journal/normalized
python -m unittest discover -s scripts -p test_oregon_journal.py
```

The adapter fails on input-hash mismatch, altered counts, invented named yeas, duplicate journal names, falsely attested PDF hashes, or application of the unrelated correction notices to the selected bill. It is deliberately not a generic journal parser.

[Provenance](../../../../docs/provenance/oregon-2003-journal.json) retains source URLs, download failures, exact fixture hash and evidence limits. Normalized outputs retain source URLs and printed page labels. The historical evidence tracker stays at `source_probe`, explicitly describing the sample rather than claiming `verified_session`.

The [2003–04 Senate journal](https://www.oregonlegislature.gov/secretary-of-senate/Documents/2003_04_final_journal.pdf) and [2002/2004/2006 special-session journal](https://www.oregonlegislature.gov/chief-clerk/Documents/2002_2004_2006_SpecialSessions.pdf) remain discovery pointers only in this tranche. No data were extracted from them. This does not fill Oregon 2000–2006, other states, executives or historical judiciary coverage. No incorporation into the complete voting, clustering or whole-graph study is claimed.
