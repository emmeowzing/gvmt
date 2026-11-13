# Oregon regular session, 2007

[Workflow and voting plot](oregon-workflow.svg) · [Roll-call totals](rollcalls.csv.gz) · [Validation](validation.json)

This is the earliest listed session in the official Legislature OData inventory. The count- and hash-verified capture has 2,920 measures, 31,666 actions, 114,296 individual votes across 2,492 roll calls, 91 roster legislators and 11,704 sponsorship records. All votes join to exact action and measure identifiers and an official session roster entry.

The Legislature separately lists [1995–2006 archived bills](https://www.oregonlegislature.gov/bills_laws/Pages/archived-bills.aspx). The Secretary of State lists [interim and regular-session committee holdings](https://sos.oregon.gov/archives/records/Pages/committee-records-inventory.aspx). The 2000–2006 gap is in normalized coverage, not evidence that no records exist. Sessions between this and the 2025 study have not been captured here.

[Exact source hashes](../../../../docs/provenance/oregon-2007R1.json) · [Archive reach and gaps](../../../../docs/provenance/oregon-archive-reach.json)

```sh
python scripts/collect_oregon.py --session 2007R1 --out /tmp/oregon-2007R1
python scripts/analyze_oregon.py --snapshot /tmp/oregon-2007R1 --out /tmp/oregon-2007-study
```
