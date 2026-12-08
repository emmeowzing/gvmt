"""Verify and publish civic data, crawlable study pages and distinct Pages fallbacks."""

import html
import json
import re
import sys
import unicodedata
from pathlib import Path
from xml.etree import ElementTree as ET

from public_openapi import write_openapi

root = Path(sys.argv[1])
origin = "https://government.lavenvale.com"
repo = "https://github.com/lavenvale/government"
gallery = json.loads((root / "gallery/index.json").read_text())
template = (root / "index.html").read_text()
for figure in gallery["figures"]:
    assert figure["group"] != "Enterprises", figure
    assert figure["source"].startswith(repo + "/blob/"), figure
    assert "/studies/enterprises/" not in figure["source"], figure
for file in root.rglob("*"):
    if file.is_file():
        name = file.relative_to(root).as_posix()
        assert not name.startswith("data/"), name
        if not name.endswith("/index.html"):
            assert not any(s in name for s in ("enterprise", "registry", "ownership")), name

legacy = {
    "/enterprises/",
    "/enterprises/network/",
    "/enterprises/issuers/",
    "/enterprises/registries/",
    "/enterprise/",
    "/studies/enterprises-annual/",
    "/studies/enterprises-monthly/",
    "/studies/enterprise-firms/",
    "/studies/enterprise-cluster/",
    "/studies/group-enterprises/",
}
sitemap_paths = set()
public_pages: dict[str, tuple[str, str]] = {}


def group_slug(label):
    """Derive the same path as the client route builder."""
    text = unicodedata.normalize("NFKD", label.lower())
    text = "".join(c for c in text if not "\u0300" <= c <= "\u036f")
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-")


def link(url, label):
    """Escape both values before publishing an accessible HTML link."""
    return f'<a href="{html.escape(url, quote=True)}">{html.escape(label)}</a>'


def listing(links):
    """Keep the routes navigable even without the plotting application."""
    return "<ul>" + "".join(f"<li>{link(url, label)}</li>" for url, label in links) + "</ul>"


def page(path, heading, summary, content, *, canonical=None, indexable=True, scripts=True):
    """Write a real Pages entry point with standalone text and canonical metadata."""
    url = origin + (canonical or path) if indexable else ""
    title = html.escape(f"{heading} | Lavenvale Government", quote=True)
    desc = html.escape(summary, quote=True)
    robots = "index, follow" if indexable else "noindex, follow"
    options = [f'<meta name="robots" content="{robots}, noai, noimageai">', f'<meta name="description" content="{desc}">']
    if url:
        options.extend(
            [
                f'<link rel="canonical" href="{url}">',
                '<meta property="og:type" content="website">',
                '<meta property="og:site_name" content="Lavenvale Government">',
                f'<meta property="og:title" content="{title}">',
                f'<meta property="og:description" content="{desc}">',
                f'<meta property="og:url" content="{url}">',
                f'<meta property="og:image" content="{origin}/lavenvale-organization-mark.png">',
                '<meta property="og:image:alt" content="Lavenvale logo">',
                '<meta name="twitter:card" content="summary">',
            ]
        )
    body = (
        f'<main class="library" id="main-content"><p>{link("/", "Government studies")} · {link("/sources/", "Sources")}</p>'
        f"<h1>{html.escape(heading)}</h1><p>{html.escape(summary)}</p>{content}</main>"
        + (f"<footer>{link('/openapi.json', 'OpenAPI')}</footer>" if indexable else "")
    )
    page_text = re.sub(
        r'\s*<(?:meta (?:name="(?:robots|description|twitter:card)"|property="og:[^"]+")|link rel="canonical")[^>]*>', "", template
    )
    page_text = re.sub(r"<title>.*?</title>", lambda _: "<title>" + title + "</title>\n  " + "\n  ".join(options), page_text, flags=re.S)
    page_text = re.sub(r'<div id="root">.*?</div>', lambda _: '<div id="root">' + body + "</div>", page_text, count=1, flags=re.S)
    page_text = re.sub(r"<noscript>.*?</noscript>", "", page_text, flags=re.S)
    if not scripts:
        page_text = re.sub(r"\s*<script\b[^>]*>.*?</script>", "", page_text, flags=re.S)
    target = root / (path[1:] + "index.html" if path.endswith("/") else path[1:])
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(page_text)
    assert f"<h1>{html.escape(heading)}</h1>" in page_text, path
    assert ('name="robots" content="noindex' in page_text) is not indexable, path
    if url:
        assert f'rel="canonical" href="{url}"' in page_text, path
    if indexable and canonical is None:
        sitemap_paths.add(path)
        public_pages[path] = (heading, summary)


figures_by_group = {}
for figure in gallery["figures"]:
    slug = figure["id"]
    assert re.fullmatch(r"[a-z0-9][a-z0-9-]{0,110}", slug), slug
    figures_by_group.setdefault(figure["group"], []).append(figure)

groups = [("/studies/group-" + group_slug(group) + "/", group) for group in figures_by_group]
intro = (
    "Explore documented U.S. civic history, from congressional roll calls and state representation to public finances and court rulings."
)
home_content = "<h2>Study groups</h2>" + listing(groups)
page("/", "Studies and figures", intro, home_content)
page("/studies/", "Studies and figures", intro, home_content, canonical="/")
page(
    "/sources/",
    "Sources and boundaries",
    "Find original evidence for the atlas and the studies it supports. Missing records are not zeroes.",
    "<h2>Original evidence</h2>" + listing([(repo + "/tree/master/studies", "Research and source files")] + groups),
)
for path, group in groups:
    entries = figures_by_group[group]
    page(
        path,
        group,
        f"Explore {len(entries)} documented Government studies and source views in {group}.",
        listing([("/studies/" + entry["id"] + "/", entry["title"]) for entry in entries]),
    )
    for figure in entries:
        note = figure["note"]
        support = f"<p>{html.escape(note)}</p>" if note else ""
        page(
            "/studies/" + figure["id"] + "/",
            figure["title"],
            figure["caption"],
            support + "<h2>Evidence</h2>" + listing([(figure["source"], "Original study evidence"), (path, f"All {group} studies")]),
        )
for path in legacy:
    page(
        path,
        "Archived location",
        "This former Government study address is retained for existing bookmarks.",
        "<p>The interactive atlas forwards compatible selections when JavaScript is available.</p>",
        indexable=False,
    )
page(
    "/404.html",
    "Page not found",
    "This Government address does not exist.",
    "<p>Choose a published study from the list below.</p>" + listing(groups),
    indexable=False,
    scripts=False,
)

ns = "http://www.sitemaps.org/schemas/sitemap/0.9"
ET.register_namespace("", ns)
urlset = ET.Element(f"{{{ns}}}urlset")
for path in sorted(sitemap_paths):
    assert path not in legacy and "?" not in path and "#" not in path and not path.startswith("/gallery/"), path
    item = ET.SubElement(urlset, f"{{{ns}}}url")
    ET.SubElement(item, f"{{{ns}}}loc").text = origin + path
ET.ElementTree(urlset).write(root / "sitemap.xml", encoding="utf-8", xml_declaration=True)
assert len(sitemap_paths) == 2 + len(groups) + len(gallery["figures"]), "Missing or duplicate sitemap routes"
print(f"Verified {len(sitemap_paths)} canonical civic pages, {len(legacy)} legacy routes and the noindex 404")

write_openapi(root, origin, public_pages, gallery["figures"])
