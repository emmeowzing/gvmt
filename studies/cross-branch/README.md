# Cross-branch studies

[Legislative outcomes](cross-branch-outcomes.svg): What happened to measures introduced by each party, and which outcomes reflect presidential action? This compares recorded outcomes, not presidential ideology.

The Supreme Court adapter supports separately coded conservative/liberal decisions from an authorized [Supreme Court Database snapshot](https://scdb.la.psu.edu/data/2026-release-01/). Court issue direction, presidential action and congressional caucus alignment are distinct quantities. No shared ideology scale is assumed. For comparisons use matched issue areas and dates, leave unknown classifications blank, and retain denominators. No Court empirical result is published here.

The snapshot renderer rebuilds the figure, comparison table and input-hash coverage report from the pinned Bill Status partitions. To reproduce this study alone:

```sh
python scripts/cross_branch_legislation.py --source /path/to/verified/snapshot/bills \
  --output studies/cross-branch --congresses 108-119 --snapshot-date 2026-11-13 --summary-only
```

Omit `--summary-only` for row-level action evidence, per-Congress tables and a PNG. Use the Congress range recorded in the snapshot manifest. [Source provenance](../../docs/provenance/federal-bills.md).
