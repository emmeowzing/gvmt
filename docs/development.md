# Development and CI

The source CI follows the quality/test split in [Kinship's CI](https://github.com/emmeowzing/kinship/blob/4ba48e1a3c36df6ad332ef7bb09ebbee57289618/.github/workflows/ci.yml):
shared local hooks, a read-only workflow, test coverage, and a stable **CI gate** check.
gvmt retains Python 3.12 and its existing pip workflow. The capture and render
workflows are separate, unchanged data jobs; ordinary tests do not need an upstream API or a snapshot release.

## Local setup

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-ci.txt
# Once present, install the optional enterprise study requirements too.
if test -f studies/enterprises/requirements.txt; then
  python -m pip install -r studies/enterprises/requirements.txt
fi
pre-commit install --hook-type pre-commit --hook-type pre-push
```

- **Quality:** `ruff check PATH`, `ruff format --check PATH`, and `actionlint`.
  Git hooks run Ruff against changed Python files with the same rule families and
  140-character line setting as Kinship. CI checks changes against the pull
  request base or the previous default-branch push. Whole-tree Python syntax and
  GitHub workflow checks still run on every CI invocation. Limiting Ruff to changed
  files avoids an unrelated reformat of existing study code; when editing a
  legacy file, bring that file up to the new checks.
- **Tests:** `python -m pytest --cov --cov-report=term` exercises checked-in
  research contracts and prints branch coverage. The pre-push hook runs the
  same test discovery without requiring a coverage threshold.
- **Source evidence:** the lower-court tests always check tracked metadata.
  Three pinpoint/hash tests require the optional reviewed PDF and extracted
  text cache. A wholly absent cache is reported as skipped; a partial cache
  fails rather than silently skipping missing evidence. In a checkout with
  the hash-pinned source cache at `data/lower-court-rulings/sources/`, run
  `GVMT_REQUIRE_SOURCE_FIXTURES=1 python -m pytest scripts/test_lower_court_rulings.py`
  to make all source evidence checks mandatory. The existing
  `python scripts/build_lower_court_rulings.py --fetch` command retrieves and
  SHA-256-validates the five PDFs before extracting text via Poppler; it also
  rebuilds tracked study outputs, so use a separate scratch checkout if you
  only want the cache.
  The two Oregon 2025R1 raw-table checks similarly distinguish absent and partial
  caches; the tracked receipt is always checked. To verify an exact original
  snapshot from the path where you unpacked it, run
  `python scripts/test_oregon.py --snapshot PATH_TO_2025R1`. It compares files
  against the repository's recorded checksums, not just a local manifest.
- **Data reproduction:** keep the tagged acquisition and snapshot-based render
  workflow independent. Their source evidence and manifests are not simulated
  to make this CI gate pass.

After the first successful GitHub run, an administrator can require **CI gate**
on the default branch, as Kinship does. This source change does not enable
branch protection or turn on publishing, scheduled jobs, or new GitHub permissions.
