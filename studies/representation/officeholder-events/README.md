# Congressional officeholder term boundaries

This companion ledger keeps personnel records separate from the representation matrices. Replacing a representative changes who holds the position but does not change the authorized seat count or the statewide residents-per-seat ratio.

[Download the CSV (gzip)](congressional-term-boundaries.csv.gz) · [Source revision, input hashes and coverage](sources.json)

- 90,067 recorded start/end boundaries, from March 4, 1789 through November 30, 2026, covering 45,300 terms and 12,707 members for the 50 present-day states. House district (0 = at-large) and Senate class are source labels, not persistent district geographies. Bioguide IDs link to the [Congressional Biographical Directory](https://bioguide.congress.gov/).
- `term_*_continuing` marks a same-person, same-source-seat boundary with touching terms. `service_*_lead` marks other boundaries for review, not confirmed turnovers or vacancies. Source dates sometimes default to the beginning or end of a term when the precise date is unknown. Same-day transitions are not assigned times or paired into handovers.
- Source: [unitedstates/congress-legislators](https://github.com/unitedstates/congress-legislators/tree/feb08e19f01fbdb257645874b700e6f5ed24ccec), a CC0 compilation that cites Bioguide and other historical records. Nonstate jurisdictions are outside the 50-state comparison; their source counts are retained in the manifest. Future scheduled ends are not treated as observed exits.
- This is not a comprehensive state or federal officeholder turnover file. The repository's Open States material provides roster observations, not an unbroken dated succession history. The [Klarner state-legislative election returns](https://doi.org/10.7910/DVN/FJOGJB) provide historical contest evidence, but election results do not establish exact service intervals or intervening appointments. Executive and judicial positions are not counted in the four legislative panels.

Rebuild with Python and PyYAML:

```sh
python studies/representation/officeholder-events/build.py
```
