"""Document only the Government site’s built civic pages and normalized read assets."""

import json
import re
from pathlib import Path

CATALOG = "/gallery/index.json"
SPEC = "/openapi.json"
SITEMAP = "/sitemap.xml"
CONGRESS_SUPPLEMENT = re.compile(r"^\d+$")
DATA_REF = re.compile(r"^data/[a-z0-9-]+\.json$")
CIVIC_PATH = re.compile(r"^/(?:sources/|studies/[a-z0-9][a-z0-9-]*/)?$")
TAG_SITE = "Civic pages"
TAG_DATA = "Normalized chart data"


def operation_id(path: str) -> str:
    """Give each deployed read a stable Government-prefixed identity."""
    if path == "/":
        return "government_read_home"
    return "government_read_" + re.sub(r"[^a-z0-9]+", "_", path.strip("/")).strip("_")


def link(name: str, path: str) -> tuple[str, dict]:
    """Return a local OpenAPI response link to another declared read."""
    return name, {"operationId": operation_id(path)}


def read(path: str, summary: str, mime: str, schema: dict, *, note="", tag=TAG_SITE, links=(), **extensions) -> dict:
    """Build a static GET operation without suggesting a server-side query API."""
    found = {"description": "Published static response.", "content": {mime: {"schema": schema}}}
    if links:
        found["links"] = dict(links)
    return {
        "get": {
            "operationId": operation_id(path),
            "summary": summary,
            "description": note or "Read this public built file. No server-side filters or mutations are supported.",
            "tags": [tag],
            "responses": {"200": found, "404": {"description": "This build does not publish the requested path."}},
            **extensions,
        }
    }


def frames_for(spec: dict) -> list[str]:
    """Mirror the shipped gallery model’s observation labels, not calendar guesses."""
    kind, frames = spec["kind"], spec.get("frames", [])
    if kind == "series" and "rows" in spec:
        return [str(row[0]) for row in spec["rows"]]
    if kind in {"flowGraph", "judicialGraph", "flows"} or len(frames) < 2:
        return []
    return [str(frame[0] if isinstance(frame, list) else frame) for frame in frames]


def options_for(spec: dict, index: int) -> list[str]:
    """Return the visible chart choices using the same ordered inputs as the viewer."""
    kind = spec["kind"]
    if kind in {"matrix", "benchmark"}:
        return spec["metrics"]
    if kind == "scatterFrame":
        return list(spec["y"])
    if kind == "congress":
        return ["House", "Senate"]
    if kind == "partyRank":
        return list(dict.fromkeys(row[0] for row in spec["rows"]))
    frames = spec.get("frames", [])
    if spec.get("select") and frames and kind in {"series", "frameBarMulti"}:
        rows = frames[index if kind == "frameBarMulti" else 0][1]
        return sorted({row[4] for row in rows}, key=lambda text: text.encode("utf-16-be"))
    return []


def browser_state(spec: dict, frames: list[str]) -> dict:
    """Describe optional URL arguments that affect JavaScript presentation only."""
    result: dict = {}
    if frames:
        result["frame"] = {"type": "string", "enum": frames, "default": frames[-1], "description": "Exact recorded observation label."}
        result["speed"] = {"type": "string", "enum": ["0.5", "1", "1.5", "2"], "default": "1", "description": "Playback speed multiplier."}
        if all(re.fullmatch(r"\d{4}-\d{2}-\d{2}", frame) for frame in frames):
            result["day"] = {
                "type": "string",
                "format": "date",
                "description": "Select the last observation at or before an ISO date if frame is absent or unrecognized.",
            }
        if spec["kind"] not in {"congress", "matrix"}:
            result["fit"] = {
                "type": "string",
                "enum": ["on", "off"],
                "default": "on",
                "description": "Auto-fit the camera during playback.",
            }
    by_frame = [options_for(spec, index) for index in range(max(1, len(frames)))]
    if any(by_frame):
        if all(options == by_frame[0] for options in by_frame):
            result["option"] = {"type": "string", "enum": by_frame[0], "default": by_frame[0][0]}
        else:
            result["option"] = {
                "type": "string",
                "description": "Values vary by observation. When omitted, the viewer chooses the first available value.",
                "valuesByFrame": {frame: options for frame, options in zip(frames, by_frame, strict=True)},
            }
    if spec["kind"] == "series" and len(spec.get("columns", [])) > 1:
        result["hidden"] = {
            "type": "string",
            "default": "",
            "pattern": r"^(?:\d+(?:,\d+)*)?$",
            "description": "Comma-separated zero-based indices of hidden series, not a data query.",
            "series": dict(enumerate(spec["columns"])),
        }
    return result


def write_openapi(root: Path, origin: str, pages: dict[str, tuple[str, str]], figures: list[dict]) -> None:
    """Generate the discoverable read contract beside the Pages sitemap."""
    paths: dict[str, dict] = {}
    for path, (title, summary) in sorted(pages.items()):
        if not CIVIC_PATH.fullmatch(path) or not (root / (path[1:] + "index.html")).is_file():
            raise ValueError(f"Undeclared civic page: {path}")
        paths[path] = read(path, title, "text/html", {"type": "string"}, note=summary, links=(link("catalog", CATALOG),))

    inventory: dict[str, dict] = {}
    by_group: dict[str, list[str]] = {}
    for figure in figures:
        figure_id, href = figure["id"], figure["data"]
        page = f"/studies/{figure_id}/"
        by_group.setdefault(figure["group"], []).append(page)
        if page not in paths:
            raise ValueError(f"Catalog figure has no canonical page: {figure_id}")
        inventory[figure_id] = {"page": page, "kind": figure["kind"], "data": "/gallery/" + href if href else None}
        if not href:
            continue
        if not DATA_REF.fullmatch(href):
            raise ValueError(f"Undeclared normalized figure path: {href}")
        asset = "/gallery/" + href
        spec = json.loads((root / asset[1:]).read_text())
        if spec["kind"] != figure["kind"]:
            raise ValueError(f"Catalog kind and asset disagree: {asset}")
        frames = frames_for(spec)
        params = browser_state(spec, frames)
        page_get = paths[page]["get"]
        page_get["responses"]["200"]["links"].update([link("normalizedChartInput", asset)])
        if params:
            page_get["description"] += " URL arguments are client-side display state only; the HTTP response is the same static HTML."
            page_get["x-lavenvale-view-state"] = params

        schema = {"type": "object", "required": ["kind"], "properties": {"kind": {"const": spec["kind"]}}}
        paths[asset] = read(
            asset,
            f"Normalized chart input: {figure['title']}",
            "application/json",
            schema,
            tag=TAG_DATA,
            links=(link("plot", page), link("catalog", CATALOG)),
        )

        if spec["kind"] == "congress":
            terms = {}
            for frame in frames:
                if not CONGRESS_SUPPLEMENT.fullmatch(frame):
                    raise ValueError(f"Invalid Congress label: {frame}")
                term = f"/gallery/data/congress-{frame}.json"
                data = json.loads((root / term[1:]).read_text())
                if str(data["key"]) != frame:
                    raise ValueError(f"Congress term ID does not match its path: {term}")
                terms[frame] = term
                term_schema = {
                    "type": "object",
                    "required": ["key", "chambers"],
                    "properties": {"key": {"const": data["key"]}, "chambers": {"type": "object", "required": ["House", "Senate"]}},
                }
                paths[term] = read(
                    term,
                    f"Normalized chart coordinates for Congress {frame}",
                    "application/json",
                    term_schema,
                    tag=TAG_DATA,
                    links=(link("plot", page), link("plotMetadata", asset)),
                )
            inventory[figure_id]["frameInputs"] = terms
            page_get["x-lavenvale-frame-inputs"] = terms

    for path, (name, _) in pages.items():
        if path.startswith("/studies/group-"):
            paths[path]["get"]["x-lavenvale-related-pages"] = by_group.get(name, [])
            paths[path]["get"]["x-lavenvale-view-state"] = {
                "layout": "Read each figure operation for its optional presentation arguments. Prefix them with p.<figure-id>.",
                "example": "p.congresses.frame=8",
            }

    paths[CATALOG] = read(
        CATALOG,
        "Government study catalog",
        "application/json",
        {"$ref": "#/components/schemas/FigureCatalog"},
        tag=TAG_DATA,
        links=(link("home", "/"), link("machineContract", SPEC)),
        note="Read figures[].id and figures[].data. Resolve a non-null data path relative to /gallery/. Null means a source-only study.",
    )
    paths[SITEMAP] = read(SITEMAP, "Canonical Government page sitemap", "application/xml", {"type": "string"}, links=(link("home", "/"),))
    paths[SPEC] = read(SPEC, "Government OpenAPI contract", "application/json", {"type": "object"}, links=(link("catalog", CATALOG),))
    ids = {item["get"]["operationId"] for item in paths.values()}
    if len(ids) != len(paths):
        raise ValueError("Duplicate Government operation IDs")
    for item in paths.values():
        for jump in item["get"]["responses"]["200"].get("links", {}).values():
            if jump["operationId"] not in ids:
                raise ValueError(f"OpenAPI link has no local target: {jump}")

    catalog_schema = {
        "type": "object",
        "required": ["version", "figures"],
        "properties": {
            "version": {"const": 2},
            "figures": {
                "type": "array",
                "items": {
                    "type": "object",
                    "required": ["id", "title", "kind", "data"],
                    "properties": {
                        "id": {"type": "string"},
                        "title": {"type": "string"},
                        "kind": {"type": "string"},
                        "data": {"type": ["string", "null"], "description": "Path relative to /gallery/, or no plotted asset."},
                    },
                },
            },
        },
    }
    doc = {
        "openapi": "3.1.0",
        "info": {
            "title": "Lavenvale Government public reads",
            "version": "1.0.0",
            "description": "Canonical civic pages and normalized chart inputs actually published by GitHub Pages. "
            "All operations are static reads. No bulk raw records, database access, private data, or server-side query/filter API.",
        },
        "servers": [{"url": origin}],
        "tags": [{"name": TAG_SITE}, {"name": TAG_DATA}],
        "paths": dict(sorted(paths.items())),
        "components": {"schemas": {"FigureCatalog": catalog_schema}},
        "x-lavenvale-traversal": {"catalog": CATALOG, "figuresPointer": "/figures", "dataBase": "/gallery/", "figures": inventory},
    }
    (root / SPEC[1:]).write_text(json.dumps(doc, separators=(",", ":"), ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Verified {len(paths)} declared Government OpenAPI GET routes")
