# Whole collected directed multigraph

## How do all documented connections flow between node types?

This snapshot includes every edge from the specified collected sources, with no node or edge sampling. It is not a claim that every US government relationship has been collected. The graphic is a **type-aggregated directed graph**, not millions of individually visible vertices. Every edge contributes exactly once to the counts; `aggregate_flows.csv` preserves typed relation counts and compressed partitions preserve individual edges.

## Reproduction and portable paths

From a repository root, use:

```sh
python studies/whole-graph/build.py --root data --out studies/whole-graph
python studies/whole-graph/verify.py --snapshot studies/whole-graph
python studies/whole-graph/render.py --snapshot studies/whole-graph --out studies/whole-graph
```

`build.py` defaults to `--root ./data --out ./studies/whole-graph`; `--snapshot` aliases its input root. `render.py` and `verify.py` default to `--snapshot ./studies/whole-graph` (`--root` is an alias), with output in that snapshot unless `--out` is supplied. All paths are relative to the caller's working directory, never a hardcoded machine path. `render.py` can regenerate only the figure without reading source inputs.

The normalized source layout is `bills/<congress>/` for **every** Congress108–119 (including119), `states/`, and `federal/`. Each bill directory contains `people`, `bills`, `relationships`, `actions`, and `related_bills` CSVs. State inputs are `state_people`, `state_organizations`, `state_relationships`, and `state_roles`. Federal inputs are the existing `judiciary_people_history`, `people_current_default`, `executive_scotus_current`, `people`, `roster-people-official`, `roster-people-executive`, `relationships`, `roster-relationships-office`, and `federal_service_history` exports. All readers accept either `.csv` or `.csv.gz`; plain CSV takes precedence if both exist. No raw downloads are required.

Manifest SHA256s pin actual input bytes; newly built manifests use snapshot-relative input paths. The existing delivered data manifest retains its original staging provenance because portability changes did not rebuild the full snapshot. Gzip files have zero mtime and no embedded filename. Run `python test_portability.py` for a small synthetic mixed gzip/plain fixture that exercises build, full verification and separate-output rendering without changing the real data.

- Federal Congress108–119: all sponsorship/cosponsorship rows, recorded bill→action links, and related-measure links. Withdrawal dates and sponsorship attributes are retained. Bill action IDs are source snapshot ordinals, not immutable event identities. Actions do not imply an actor.
- All50 states: collected committee memberships and public role records, including historical records. Two unresolved person IDs remain explicit stub nodes.
- Collected federal judicial service, current rosters, executive/governor rosters, and documented staff/actor relationships. Staff coverage is partial, not a national staff census.
- Explicit Senate LIS-to-Bioguide matches from the roster are applied. Names alone never merge identities. FJC and Supreme Court source identities may represent the same real person without an established ID join, so node counts are identifiers, not unique humans.
- All source records span history, not a simultaneous present-day network. Related-measure links retain source direction but may describe symmetric semantic relationships. Record occurrence is the multiedge unit; repeated supporting records are not deduplicated into a claim of a unique relationship.
- No vote similarity, ideology, private acquaintance, family relation or inferred endorsement is represented as a directed edge.

`verify.py` independently reads every compressed node and edge, validates endpoint existence and partition hashes, and checks aggregate counts exactly against individual edges. The plot's widths are logarithmic, labels exact counts. Its self-loops indicate same-type edges, not necessarily self-edges between identical individual nodes.

The plot and aggregate table are tracked in the PR. The full edge partitions are local and can be regenerated from the checksummed source snapshot with the scripts in `scripts/`; they are not claimed present on the review branch.
