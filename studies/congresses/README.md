# Per-Congress voting studies

[Watch Congresses 1–119 (GIF)](congresses.gif), in chronological order at 1 second per frame, with a 5-second hold on the final frame. Each frame keeps the original roll-call plots, highlights the term on a common 1776–December 7, 2026 timeline, and adds three dated historical issues or events. Use the [original PNGs and coverage index](INDEX.md) for full-size plot labels. [Example contextual frame: 73rd Congress](context-example.png).

The dates in the footer are **congressional term boundaries**, not the dates of the first and last meetings or a claim that Congress was continuously in session. The March 4 convention applies through the start of the 73rd Congress; the Twentieth Amendment moved the end of that term and later boundaries to January 3. The 119th term’s future scheduled end is labeled but clipped at the December 7, 2026 as-of marker. The muted 1776–1789 lead-in is historical context and does not present Continental Congress records as federal roll calls. Sources: [Senate history of the congressional calendar](https://www.senate.gov/about/origins-foundations/senate-and-constitution/first-monday-december.htm), [actual session dates](https://www.senate.gov/legislative/DatesofSessionsofCongress.htm), [Twentieth Amendment and transition](https://constitution.congress.gov/static/files/GPO-CONAN-2024-SUPP.pdf#page=348).

The [three-event source table](context-events.csv) is an editorial selection of major legislation, national developments, and foreign or security issues; it is not a ranked history or a causal explanation of vote clusters. A date can mark enactment, a vote, an institutional milestone, or a national event relevant to the term. Events need not coincide with a plotted roll call. No election-only result is depicted as voting activity for the 120th Congress.

Rebuild with Python, Pillow, and Matplotlib (for its bundled DejaVu Sans font):

```sh
python studies/congresses/animate.py
python studies/congresses/animate.py --frames /tmp/congress-context-frames
```

The second command also writes the individually readable, non-animated contextual PNGs. The upstream plot builder now reserves fixed legend slots outside each panel. The retained historical PNGs still have their original legends: regenerating those exact panels requires the earlier ballot snapshot, which is not currently available from the repository or releases. The animation does not mask or move baked-in pixels. The builder checks that each Congress has three distinct events dated within its term, then decodes the full GIF and verifies each duration and rendered frame.

Each `congress-NNN.png` is an independently fitted four-panel study: House and Senate standardized-ballot K-means, with actual ballot-count distributions and eligibility thresholds. The question subtitle is smaller than the title; axes use Matplotlib MathText. PNGs are 1320×880 and verified by complete Pillow decoding before their manifest is written.

Congress 119 uses the current official congressional roster; earlier Congresses use all recorded legislative members in that Congress. These are recorded membership cohorts, not claims that historical people are still living/current. Exact Bioguide crosswalks consolidate source aliases, retaining ICPSR when no Bioguide exists. Contradictory canonical votes stop the run rather than being silently overwritten. Party codes are normalized from numeric strings, including decimal representations, but party codes do not influence these clusters.

Only cast codes 1 and 6 are actual Yea/Nay. Missing, paired, announced, nonmember, and other votes are not fabricated No votes. Eligibility requires at least 20 actual ballots and 50% of all available roll calls in the chamber/Congress, including procedural votes. This may exclude late entrants and departing members. All displayed cohort members remain in the coverage histogram. Mean imputation is applied per roll call; columns are standardized and invariant columns dropped. K-means uses k≤3, random state 42, and 10 initializations. PCA is display only. If too few eligible members or dimensions exist, the figure states that explicitly.

Clusters are local to the chamber and Congress. Cluster numbers, colors and PCA signs cannot be compared as stable political categories between plots. No contemporary Democratic/Republican polarity is projected onto historical parties. A cluster is not a claim about personal belief, ideology, influence or endorsement. Sensitivity to k, missingness, standardization and changing agendas remains untested.

Reproduce from local source files:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python build.py --data ../../data --out .
# Or only selected Congresses:
python build.py --data ../../data --out . --congress 1 118 119
python verify.py --out . --data ../../data
```

Input partition SHA256, output image SHA256, dimensions/byte counts and cohort counts are captured in per-Congress JSON. Cluster assignments have stable person IDs and names in CSV. Source: Voteview normalized partitions supplied by the collection workflow; see central project provenance. No network access or publication is performed by this script.

Defaults are relative to the script location in `studies/congresses/`, not the shell working directory. `--data` expects `votes/member_terms.csv`, `votes/votes-by-congress/`, and (for Congress 119) `federal/congress_current.csv`. The original collector layout `votes/data/` is also accepted. `verify.py --congress` writes separately named selected indexes, leaving the full indexes intact. All INDEX.md image links and the methods link are relative within this directory.

Repository layout: the generator and verifier are in `scripts/`. Pass `--data` pointing to the unpacked snapshot root and `--out studies/congresses` explicitly.
