---
name: lavenvale-government
description: Work on Lavenvale Government's civic studies, historical evidence, plots, and civic atlas deployment.
---

# Government

## Scope and evidence

- Keep [Government](https://government.lavenvale.com/) civic-only: Congress, state representation, elections, judicial and legislative history, government finance, and economic comparisons in a civic context. Corporate entities, financial histories, ownership, and antitrust belong in [Enterprise](https://enterprise.lavenvale.com/).
- Use 1776 through the current day as the historical frame. Track actual source coverage separately: before statehood, before an institution existed, unknown, estimated, and observed are distinct. Never fill an unknown with zero or treat an election preview as recorded votes.
- Start at [study methods](studies/README.md) and the [provenance inventory](docs/provenance/README.md). Extend public evidence using original archives, official data and citations to book pages or newspaper issues. Pin input revisions and distinguish alternate methodologies instead of silently combining them. Publish only public official-role records; do not infer private ties from recorded actions.
- Put coverage and inference notes beside the affected plot or table, not in a blanket homepage disclaimer. Keep annual and quarterly series, real and nominal values, and national and state measures distinct. Federal transfers are not themselves GDP.

## Plot and site conventions

- Precompute source-linked data and study figures; prefer native interactive plots on the site rather than embedded GIFs. Keep white backgrounds, Garamond plot typography, a restrained academic palette, stable legends outside the data, and fixed axes and layout across comparable frames. Matrix panels and their cells should be square where applicable.
- Give each study/view and frame a direct link; keep playback and frame changes in the plot without reloading the page. Use shared accessible icon controls, support zoom and keyboard access, and keep plot frames stable. Preserve the one-second Congress frame cadence and five-second last-frame hold for the exported Congress GIF.
- Keep links and figures in the study index; keep a single shared footer and do not duplicate its navigation in the header.

## Verify and release

From the repository root, use the same offline test entry points as [CI](.github/workflows/ci.yml):

```sh
python -m pip install -r requirements-ci.txt
actionlint
python -m compileall -q scripts studies
python -m pytest --cov --cov-report=term
```

For web changes, follow [Government Pages](.github/workflows/government-pages.yml) to export the pinned evidence and generate media prior to running `npm ci --ignore-scripts`, `npm test`, `npm run build`, and `npm run test:browser` in `web/`. Check direct-link reloads, frame changes, accessible controls and representative desktop/mobile layouts. Require applicable checks on the exact approved PR head; verify publish and representative live URLs after an applicable Pages deployment. A docs-only change does not by itself trigger the path-filtered Pages workflow. Do not alter permissions, publish unreviewed source material, or bypass required checks.
