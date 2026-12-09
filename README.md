# Government · U.S. civic evidence atlas

Reproducible studies of the public record: who held office, what legislatures and courts recorded, and how representation, campaign finance and enterprises changed over time. The project keeps source records and their limits visible alongside each figure.

[Interactive Government atlas](https://government.lavenvale.com/) · [All studies and animations](studies/README.md) · [Plot gallery](studies/coverage/PLOTS.md) · [Sources and provenance](docs/provenance/README.md) · [Develop and reproduce](docs/development.md)

## Explore the archive

The website is available at `government.lavenvale.com`. The repository links below contain the archived charts, evidence and build instructions. The atlas uses keyboard-accessible search, shareable views and an evidence panel. In **Enterprises**, select a date, switch between year and month, and select a company to see its recorded relationships and available financial observations. In **Studies**, scrub measured series and historical figure replays, or open a static study and its source.

| Study | What it shows |
| --- | --- |
| [U.S. Congress](studies/congresses/INDEX.md) and [federal evidence graphs](studies/whole-graph/README.md) | Recorded roll calls, sponsorships, recorded office roles and dated relationships. The [120th Congress election preview](studies/congresses/120-preview/README.md) is distinct from a seated roster or future votes. |
| [State rosters and committees](studies/states/README.md), [representation](studies/representation/README.md) and [representation versus GDP](studies/representation-gdp/README.md) | Public rosters and state-level representation, plus historical and modern comparison series kept separate where their economic definitions differ. |
| [Legislation](studies/legislative-history/README.md), [elections](studies/elections/README.md) and [campaign finance](studies/campaign-finance/README.md) | Recorded stages, historical institutional counts, reported election outcomes and traceable disclosures; neither vote similarity nor a filing establishes influence. |
| [Supreme Court judgments](studies/court-rulings/history/README.md), [judicial appointments](studies/judicial-appointments/README.md) and [lower courts](studies/lower-court-rulings/README.md) | Judgment evidence, commissions and caseload or disposition studies. A docket entry, a judge's service and a recorded vote are distinct observations. |
| [Enterprise lineages](studies/enterprises/README.md) and [historical securities prices](studies/enterprises/price-history/README.md) | Named business events, reported financials and separate observed populations. An SEC filer, a ticker label and a Census employer firm are not interchangeable. |

[![Audited coverage of U.S. civic evidence](studies/coverage/coverage-map.png)](studies/coverage/README.md)

## Time, coverage and interpretation

The common historical window begins in **1776**. The latest audited atlas in this edition cuts off on **December 7, 2026**; each source has its own last observed date and scope. This is not a live feed, a complete census or a claim that every study begins in 1776. The [coverage inventory and gap register](studies/coverage/README.md) point to the archived evidence and explain where it stops. Unobserved periods, inapplicable categories and measured zeroes are distinct.

A person can be listed without a documented graph relationship. Edges describe recorded public acts and roles, not private ties. Voting alignment is relative to observed caucus behavior, not a measure of personal beliefs; co-voting is a statistical similarity, not evidence of collaboration. Likewise, historical GDP estimates are not automatically comparable to later official series. The enterprise replay separates documented corporate events, firm-count series, date-specific reported financials and available securities observations. A missing price is not a zero, and a quote by itself does not establish a P/E ratio.

## Reproduce and test

For normal source checks, use Python 3.12 and a virtual environment. Standard tests run from tracked fixtures; reviewed original document checks require their separate source cache. See [Development and CI](docs/development.md) for hooks, linting and strict evidence checks.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-ci.txt
python -m pip install -r studies/enterprises/requirements.txt
python -m pytest --cov --cov-report=term
actionlint
```

To rebuild two examples from retained data, from the repository root:

```sh
python studies/coverage/build.py
python studies/enterprises/build.py --no-gif
```

These commands regenerate tracked outputs; use a clean scratch checkout for comparisons. For acquisition, checksums, optional raw archives and full animations, use each [study's reproduction notes](studies/README.md). [Collectors and adapters](scripts/) normalize source-specific inputs. Study builders create figures and receipts from those inputs, and the web exporters package a pinned selection for the browser. The automated [capture and render workflows](data/README.md) are separate from ordinary tests and the public site. Rendering a normalized release requires an approved, accessible snapshot and its exact checksum; it does not silently substitute newly collected data.

### Build the interactive atlas

Use Node.js 24, `ffmpeg`, `ffprobe` and Chromium for browser tests. Exporters build site data and locally served media; do not hand-edit their generated files. The exact cross-study revision manifest and the integrated-evidence fallback are documented in the [website guide](web/README.md).

```sh
revision="$(git rev-parse HEAD)"
python web/scripts/export.py --study studies/enterprises --revision "$revision"
# If using a shallow checkout, fetch missing commit IDs in web/scripts/gallery-sources.json.
python web/scripts/export_gallery.py --repo . --enterprise-ref "$revision"
npm ci --prefix web --ignore-scripts
npm test --prefix web
npm run build --prefix web
npm exec --prefix web -- playwright install chromium --only-shell
npm run test:browser --prefix web
npm run preview --prefix web
```

The desired repository homepage and CI gate are recorded in [repository settings](.github/settings.yml), separately from the GitHub Pages custom-domain configuration. For custom-domain setup, release permissions and HTTPS verification, follow the [Pages instructions](web/README.md#github-pages-and-custom-domain). A readable Git checkout or successful local build does not assert the custom hostname is serving that revision.

## Research frontier and contributions

Good extensions improve evidence, not only axis length. Start with the [archive-by-archive gap guide](studies/coverage/GAPS.md). Early proceedings before the modern Congress, pre-digital state and court records, historical company identity crosswalks, and older or recent price series with incompatible terms are all distinct research lanes. Keep those distinctions. For every proposed source, record the original citation, downloaded revision or checksum where available, observation dates and units, exclusions and known gaps. Add reviewable examples, tests or a parser and a reproducible figure. See the [Kinship parity and priorities review](docs/kinship-parity.md) for the project's technical backlog.

The repository's visibility does not itself grant a blanket license. No root license is declared in this edition; see the individual study and [provenance notes](docs/provenance/README.md) for source reuse and attribution, and the [font license](studies/enterprises/fonts/OFL.txt) for bundled EB Garamond. Raw source collections are not assumed to be redistributable. The project uses public official-role or public corporate records and does not collect private contacts, home addresses or personal relationships. The hosted site requests crawler opt-outs through [robots directives](web/README.md#automated-access); these do not authenticate visitors or prevent scraping of public files.
