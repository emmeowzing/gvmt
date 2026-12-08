# Government civic atlas

The Government Pages site publishes U.S. civic studies. Corporate datasets and interactive views are published at [Enterprise](https://enterprise.lavenvale.com/); older enterprise bookmarks on Government forward compatible selections there. Historical corporate source files in this repository are retained, but are not exported to Pages.

From the repository root, fetch the pinned commits listed in `web/scripts/gallery-sources.json`, then run:

```sh
python3 web/scripts/export_gallery.py --repo .
(cd web && npm ci && npm test && npm run build)
python3 web/scripts/check_pages.py web/dist
(cd web && npx playwright install --with-deps chrome firefox && npm run test:browser)
```

The Government Pages workflow verifies PRs and publishes on master. The artifact check rejects legacy corporate data and installs static entry points for old enterprise links.

Playwright uses a local static server for `dist/`, with the Pages 404
fallback rather than Vite's 200 fallback. The endpoint inventory is derived
from the final gallery manifest, individual Congress term exports, and the
same route builders used by the app. Desktop and phone-sized Chrome and Firefox
visit every declared plot and group. Chrome uses its Pixel 7 touch profile;
Firefox uses the same phone-sized viewport, not mobile or device emulation.

The Pages artifact also includes a canonical route sitemap and readable
study cards without JavaScript. Ordinary search crawlers are welcome; the
robots directives separately request no AI training or AI use. Legacy
move links and the real 404 stay out of search.

Published static reads are documented at `/openapi.json`. Start at the study
catalog and resolve its normalized inputs relative to `/gallery/`. The
contract's `x-lavenvale-view-state` describes optional browser arguments
such as frame, chamber and playback speed, not server-side queries.
