# Government civic atlas

The Government Pages site publishes U.S. civic studies. Corporate datasets and interactive views are published at [Enterprise](https://enterprise.lavenvale.com/); older enterprise bookmarks on Government forward compatible selections there. Historical corporate source files in this repository are retained, but are not exported to Pages.

From the repository root, fetch the pinned commits listed in `web/scripts/gallery-sources.json`, then run:

```sh
python3 web/scripts/export_gallery.py --repo .
(cd web && npm ci && npm test && npm run build)
python3 web/scripts/check_pages.py web/dist
(cd web && npm run test:browser)
```

The Government Pages workflow verifies PRs and publishes on master. The artifact check rejects legacy corporate data and installs static entry points for old enterprise links.
