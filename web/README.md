# Government civic atlas

React and Vite static frontend for the public civic studies. The interaction model follows [Kinship’s public explorer](https://github.com/emmeowzing/kinship/blob/master/docs/website.md): a searchable directory, lazy Plotly with pan/zoom and fitted views, an evidence sidebar, and shareable location-fragment state. The atlas does not copy family records or use a back-end service. Fonts, graph code and data files are served locally.

## What the interface actually shows

The same figure supports monthly and annual playback from January 1776 to the archive’s explicit latest cutoff. Choose a date, drag or zoom the graph, and select a named company to inspect its links and provenance. The left directory provides keyboard access to the same selection. Plot labels retain a consistent text size; collisions are culled at the current zoom. Every named node remains available through the directory and hover. Dots in the source lanes reflect the number of distinct identifiers observed to date that year. They cannot be added across lanes, or called a complete count of historical companies. Reports, verified historical closes, and transactions retain their original dates. Missing data stays missing.

Source coverage dates are exported from the index and price receipts, not inferred from the current wall clock. To extend the latest available date, update the underlying study receipts, rebuild its GraphML and population, and publish a fresh audited checkout. No automatic filing or price downloads take place in the browser. External links load only on selection; there is no analytics or server-side data collection.


The Studies tab builds charts from local normalized data in lazily loaded Plotly. Move through recorded months, years, or Congress terms; change measurement or chamber; hover plotted values; and consult the cited source. Playback starts only on request and never interpolates unknown history. Animated plots offer 0.5×, 1×, 1.5×, and 2× for advancing frames. The final frame holds for five seconds at any rate; plots without multiple observations do not show playback controls. The older GIFs and stills are optional source links, not rendered media. Views without compatible normalized data are marked source-only rather than substituted with an image.

Sources for the extra native exports: the reviewed Voteview Congress PC coordinates are frozen in `web/scripts/evidence/congress-pca.json.gz`. The exporter checks the published analysis receipt digest; `prepare_native_evidence.py` rebuilds its public coordinates from the exact clustering CSVs and validates all chamber counts and input hashes. The 50 state committee rankings use the study’s exact Open States commit and are checked against every archived state’s committee and edge counts. To refresh either bundle, run `python3 web/scripts/prepare_native_evidence.py --help`; PyYAML is only required for that explicit source refresh, not for routine site builds.


## Checks

From the repository root, with the enterprise studies checked out alongside this web directory:

    python3 web/scripts/export.py --study studies/enterprises --revision "$(git rev-parse HEAD)"
    # Fetch any missing commit IDs listed in web/scripts/gallery-sources.json before export.
    python3 web/scripts/export_gallery.py --repo . --enterprise-ref "$(git rev-parse HEAD)"
    npm ci --prefix web --ignore-scripts
    npm test --prefix web
    npm run build --prefix web
    npm exec --prefix web -- playwright install chromium --only-shell
    npm run test:browser --prefix web

Use `--preview` for a working-tree snapshot whose current files aren't all in the named revision. Output data and fonts are ignored: the exporter builds them into `public/` before bundling. For a local preview, call `npm run preview --prefix web` after the build.

## GitHub Pages and custom domain

The repository workflow is `.github/workflows/government-pages.yml`; publication runs on master after an atlas change, and can also be dispatched manually there. Pull requests only verify. It exports integrated evidence if present, otherwise the exact public research commit in `enterprise-evidence.sha`. This does not merge the enterprise study or unrelated draft proposals. Then:

1. In this repository's **Settings → Pages**, select **GitHub Actions** as the publishing source and set **Custom domain** to `government.lavenvale.com`. GitHub Actions Pages does not configure the domain from the bundled CNAME file; we keep the file as deployment metadata only.
2. Add only one Route 53 record to the public `lavenvale.com` zone: `government.lavenvale.com. 300 IN CNAME emmeowzing.github.io.`. Verify domain ownership for the GitHub account if it is not already verified. Do not touch the zone's other records.
3. Merge the reviewed atlas changes into master to start release automatically, or dispatch the workflow on master to retry. Confirm that the verified artifact is served at the expected hostname and turn on Enforce HTTPS once certificate issuance completes. Check the actual authority and response for both the homepage and `/robots.txt`. A source build alone does not make the domain live.

See [GitHub’s custom-domain instructions](https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/managing-a-custom-domain-for-your-github-pages-site).

## Automated access

`public/robots.txt` asks every cooperating crawler not to fetch anything and declares no search, AI inference input or AI training reuse. HTML also presents a no-index/nofollow/no-snippet meta directive; those directives can only be read by crawlers that fetch the page. `public/_headers` carries equivalent X-Robots-Tag and security headers for hosts supporting that file; **GitHub Pages does not honor custom _headers**. None of these are access controls, and URLs may still appear in an index without a fetched page. Files, assets and the public source repository remain publicly reachable, and browser agents can act through ordinary browser traffic without reliably identifying themselves.

If a hard access boundary is needed, serve the entire site and its data behind authenticated access on a nonpublic origin, with no bypass through a public GitHub Pages deployment. For a public site, [Cloudflare’s AI Search/Agent/Training policies](https://developers.cloudflare.com/bots/additional-configurations/block-ai-bots/) can enforce blocks on traffic they recognize, but neither classifications nor user agent strings provide blanket prevention. Changing hosting, origin visibility, zone configuration, or access is a separate operation.

### Enterprise concentration

The web build precomputes a rotated two-dimensional Gaussian for each metric and date where its evidence or the graph changes. The browser looks up the latest eligible fit and draws a faint backdrop beneath the unchanged graph. Filters do not move this reference; use the date controls to update it. Manual rotation changes the illustration only, and reset restores the fitted angle.

Weights are positive observed USD revenue, positive profit (losses are excluded), or directly sourced market capitalization from that month and known by the selected date. The archive currently has no usable market-cap observations; that option shows missing evidence, never a proxy. At least three non-collinear observations are needed. The count excludes missing or ineligible records. Since the graph already puts the largest revenue-ranked firms near the center, this describes the layout and its recorded financial data, not independent evidence of economic or geographic concentration.


### Antitrust outcomes

A burgundy diamond marks a company on or after a reviewed court outcome.
Select the company to see the case, date, outcome type, and primary source.
Court-approved settlements and district-court judgments are labeled as such;
they are not interchangeable with admissions or appellate decisions. The
curated ledger excludes allegations and does not transfer outcomes to parent,
successor, or acquired companies. Unmarked nodes are not a finding of no
antitrust history.

### Direct view links

The public atlas uses stable plot paths such as
`/studies/state-history/?frame=2026-12-07&option=U.S.%20House`.
A comparison group lives at a `/studies/group-…/` path, and its plot
controls are scoped to each figure ID. The enterprise network and issuer
index have separate paths. The Share control uses the current route and
restores data selections, not a transient mouse position or running playback.
Old `#tab=…` links continue to open the same view and migrate to the new URL.

The build materializes each path as a static page using the study manifest.
This lets GitHub Pages serve a fresh or refreshed deep link directly, without
a catch-all redirect. The custom-domain deployment serves assets at the root.
