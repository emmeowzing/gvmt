"""Verify the civic-only artifact and install the GitHub Pages SPA fallback."""

import json
import re
import shutil
import sys
import unicodedata
from pathlib import Path

root = Path(sys.argv[1])
gallery = json.loads((root / "gallery/index.json").read_text())
for figure in gallery["figures"]:
    assert figure["group"] != "Enterprises", figure
    assert "/studies/enterprises/" not in figure["source"], figure
for file in root.rglob("*"):
    if file.is_file():
        name = file.relative_to(root).as_posix()
        assert not name.startswith("data/"), name
        assert not any(s in name for s in ("enterprise", "registry", "ownership")), name
routes = {
    "sources",
    "studies",
    "enterprises",
    "enterprises/network",
    "enterprises/issuers",
    "enterprises/registries",
    "enterprise",
    "studies/enterprises-annual",
    "studies/enterprises-monthly",
    "studies/enterprise-firms",
    "studies/enterprise-cluster",
    "studies/group-enterprises",
}
for figure in gallery["figures"]:
    slug = figure["id"]
    assert re.fullmatch(r"[a-z0-9][a-z0-9-]{0,110}", slug), slug
    group = unicodedata.normalize("NFKD", figure["group"].lower())
    group = "".join(c for c in group if not "\u0300" <= c <= "\u036f")
    group = re.sub(r"[^a-z0-9]+", "-", group).strip("-")
    if group:
        routes.add(f"studies/group-{group}")
    routes.add(f"studies/{slug}")
for route in sorted(routes):
    target = root / route / "index.html"
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(root / "index.html", target)
shutil.copyfile(root / "index.html", root / "404.html")
