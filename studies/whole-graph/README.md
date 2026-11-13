# Whole collected directed multigraph

## How do all documented connections flow between node types?

This snapshot includes every edge from the specified collected sources, with no node or edge sampling. It is not a claim that every US government relationship has been collected. The graphic is a **type-aggregated directed graph**, not millions of individually visible vertices. Every edge contributes exactly once to the counts; `aggregate_flows.csv` preserves typed relation counts and compressed partitions preserve individual edges.

Run `build.py`, then `verify.py`; `render.py` can regenerate only the chart. Source input paths are local staging paths; change ROOT or transfer the matching input layout when reproducing elsewhere. Manifest SHA256s pin all actual input bytes. Gzip files have zero mtime and no embedded filename.

- Federal Congress108–119: all sponsorship/cosponsorship rows, recorded bill→action links, and related-measure links. Withdrawal dates and sponsorship attributes are retained. Bill action IDs are source snapshot ordinals, not immutable event identities. Actions do not imply an actor.
- All50 states: collected committee memberships and public role records, including historical records. Two unresolved person IDs remain explicit stub nodes.
- Collected federal judicial service, current rosters, executive/governor rosters, and documented staff/actor relationships. Staff coverage is partial, not a national staff census.
- Explicit Senate LIS-to-Bioguide matches from the roster are applied. Names alone never merge identities. FJC and Supreme Court source identities may represent the same real person without an established ID join, so node counts are identifiers, not unique humans.
- All source records span history, not a simultaneous present-day network. Related-measure links retain source direction but may describe symmetric semantic relationships. Record occurrence is the multiedge unit; repeated supporting records are not deduplicated into a claim of a unique relationship.
- No vote similarity, ideology, private acquaintance, family relation or inferred endorsement is represented as a directed edge.

`verify.py` independently reads every compressed node and edge, validates endpoint existence and partition hashes, and checks aggregate counts exactly against individual edges. The plot's widths are logarithmic, labels exact counts. Its self-loops indicate same-type edges, not necessarily self-edges between identical individual nodes.
