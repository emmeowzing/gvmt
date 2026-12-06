# Historical coverage since January 1, 2000

The minimum target is January 1, 2000 for state and federal analysis, including officials whose terms began earlier but overlap the window. This does not remove older verified data. Coverage is tracked separately for legislative actions, votes, elections, executive officeholders, judicial officeholders and rulings. A court directory is not a history of appointments or decisions.

[Evidence register](evidence.csv) gives each verified source and what it actually covers. Build the full 50-state plus federal matrix, including explicit missing rows:

```sh
python scripts/build_historical_coverage.py --states docs/provenance/state-coverage.csv \
  --evidence studies/historical-coverage/evidence.csv --out /tmp/gvmt-coverage.csv --end 2026
```

A verified session can be one of several in a year. A verified interval can be narrower than the whole year, house, court tier or office population; read its scope. A source probe or directory snapshot is not verified historical data. An absent observation is **not verified**, not a recorded zero. Dates with year-only precision are not turned into inferred dates of office transitions.
