# Enterprises and business lineages in the United States

[Animated business graph](enterprises.gif) · [Latest overview](enterprises.png) · [NetworkX GraphML](enterprises.graphml) · [Firm counts by state and nationally](counts/README.md)

This is a **sourced pilot, not a census of mergers or a complete corporate registry**. The timeline starts in 1776 and ends at the December 7, 2026 research cutoff; unobserved years are not zeros. The firm count series and named corporate graph measure different things and must not be summed or joined as if they described the same population.

![U.S. business lineage graph, with Lavenvale colors and Garamond labels](enterprises.png)

## What is covered

| Data | Verified scope |
| --- | --- |
| Employer-firm counts | Census totals for 1978–2023 for all 50 states and DC, plus separately published U.S. totals. An employer operating in several states can appear in several state counts. National is not the sum of state values; nonemployers are not included. |
| Earlier firm counts | Separate Office of Business Economics estimates: national 1929–1963 and 48 states plus DC 1944–1954. Headquarters-based geography and scope differ from BDS; they are not spliced into it. |
| Corporate lineages | 60 named entities and 49 verified relationships, April 1901 through July 2026. Includes some legal predecessors, asset transfers and spin-offs. County/state records may help extend particular lineages, but incorporation, headquarters and operations are not interchangeable. |
| Reported financials | 150 annual SEC-backed observations across 10 issuers, fiscal closes 2007–2026. Public SEC closing-price evidence yields 26 dated P/E points across eight anchor companies. Private-entity or unverified figures remain missing. |

See the [firm-count source notes](counts/README.md), [transaction evidence](transactions/README.md), and [SEC extraction and prices](financials/README.md) for coverage and reproducibility. Early corporation charters, state session laws and [Library of Congress business-history collections](https://guides.loc.gov/business-history) are useful for following specific firms; they do not give a homogeneous, deduplicated roster of every U.S. company. Reporting thresholds, incomplete releases for private deals and historic changes in legal identity limit transaction coverage.

## How to read the graph

- The largest observed annual revenues set the central ranks. Known predecessor and acquisition links branch out to smaller peripheral nodes. Unranked companies are not assumed to be small. Layout and legend positions are fixed across the animation; Garamond labels all use 10.5 pt and are placed after measuring and checking their rectangles.
- Lavender is **revenue**; sage is **net income**, dashed for a loss; deep purple is **P/E**, based on a dated closing price divided by then-disclosed annual diluted earnings per share. These are separate logarithmic radius bands; their areas are not directly comparable. No P/E is drawn with nonpositive or missing EPS. Market quotes are not current prices or continuous coverage. Annual frames show dated P/E points only in the year observed; the overview can show a most recent source-date point within 550 days, documented in the financial table. Reported annual financials are similarly aged out; blanks are not zeros.
- Arrows run from recorded predecessor, asset or acquiree to the documented buyer or successor. A spin-off or reorganization is not automatically a merger, and an entity is not assumed to disappear unless separately verified. The 1901 event is the documented start of combined operations, not the exact closing date of each predecessor. Each edge has its own date and source; entity identities are not overwritten.
- The animation only steps through years with observations or transaction evidence, plus the 1776 context frame and the current cutoff. It is not a real-time playback. Ordinary frames hold for half a second; the final frame holds for five seconds.

## Mergers and arithmetic

`attrs` models and `cattrs` loaders enforce separate entities, dated filings and transaction relationships. `ComparableTotals.__add__` can add standalone revenue and profit only for **non-overlapping entities, identical reporting windows, and the same currency**. Missing amounts propagate as missing. It neither updates reported values nor claims the total is pro forma GAAP; eliminations, partial-year consolidation, purchase accounting and a changed denominator affect actual results. P/E is **never added**. If dated market capitalizations on the same date are available for both companies, the illustrative multiple is total market capitalization ÷ positive combined earnings. [Combination audit](illustrative-combinations.json) records when the underlying pilot data were insufficient rather than inventing totals.

## Rebuild

```sh
pip install -r studies/enterprises/requirements.txt
python studies/enterprises/build.py
python -m unittest discover -s studies/enterprises -p 'test_*.py'
```

Font: open [EB Garamond](https://github.com/google/fonts/tree/4662aa00aa3cbe69de11428b65ead922c2ab9683/ofl/ebgaramond) with its [SIL Open Font License](fonts/OFL.txt). The graph uses the lavender, plum and sage tokens from the Lavenvale palette. The GraphML retains directed multiedges, source URLs and label coordinates for downstream exploration.
