"""Export primary-source numeric records to site-local native study datasets."""

import argparse
import csv
import gzip
import hashlib
import io
import json
import math
import re
import subprocess
from collections import defaultdict
from pathlib import Path

GITHUB = "https://github.com/lavenvale/government"
HERE = Path(__file__).resolve().parent
REP = "studies/representation/"
STATES = "AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY".split()
CHAMBERS = {
    "state_house": "State lower chamber",
    "state_upper": "State upper chamber / Nebraska unicameral",
    "federal_house": "U.S. House",
    "federal_senate": "U.S. Senate (whole state per senator)",
}
BENCHMARK = {
    "state_house": "state_house_residents_per_seat",
    "state_upper": "state_senate_or_unicameral_residents_per_seat",
    "federal_house": "federal_house_residents_per_seat",
    "federal_senate": "federal_senator_constituent_base",
}


def congress_axes(terms):
    """Use one padded view of every archived PC1/PC2 point, for both chambers."""
    bounds = [[math.inf, -math.inf], [math.inf, -math.inf]]
    for term in terms:
        for chamber in term["chambers"].values():
            for point in chamber["points"]:
                for extent, value in zip(bounds, point[2:4], strict=True):
                    if not math.isfinite(value):
                        raise ValueError("Congress archive contains a non-finite coordinate")
                    extent[0] = min(extent[0], value)
                    extent[1] = max(extent[1], value)
    if any(not math.isfinite(v) for extent in bounds for v in extent):
        raise ValueError("Congress archive has no points from which to derive its axes")
    padding = [max(1, (hi - lo) * 0.03) for lo, hi in bounds]
    return {key: [math.floor(lo - pad), math.ceil(hi + pad)] for key, (lo, hi), pad in zip(("x", "y"), bounds, padding, strict=True)}


def dump(path, payload):
    path.write_text(json.dumps(payload, separators=(",", ":"), allow_nan=False) + "\n", encoding="utf-8")


def read(repo, ref, path):
    if not re.fullmatch(r"(?:studies|data|docs)/[a-zA-Z0-9._/-]+", path) or ".." in Path(path).parts:
        raise ValueError(f"Unexpected data path: {path}")
    try:
        return subprocess.run(["git", "-C", str(repo), "show", f"{ref}:{path}"], check=True, stdout=subprocess.PIPE).stdout
    except subprocess.CalledProcessError as exc:
        raise ValueError(f"Fetch the pinned input {ref}:{path} before export") from exc


def rows(raw):
    return list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline="")))


def num(value):
    return float(value) if value not in ("", None, "NA", "nan") else None


def hash_bytes(raw):
    return hashlib.sha256(raw).hexdigest()


def keyed_native(item, raw):
    _, _, _, _, _, _, x_column, columns, *opts = item
    opts = opts[0] if opts else {}
    measured = {}
    for row in rows(raw):
        if not row[x_column].isdigit():
            continue
        term = int(row[x_column])
        for i, rule in enumerate(columns.values()):
            if isinstance(rule, str):
                rule = {"column": rule}
            if not all(row[k] == v for k, v in rule.get("where", {}).items()) or any(
                row[k] in v for k, v in rule.get("whereNot", {}).items()
            ):
                continue
            value = num(row[rule["column"]])
            if value is None:
                continue
            values = measured.setdefault(term, [None] * len(columns))
            if values[i] is not None:
                if opts.get("aggregate") != "sum":
                    raise ValueError(f"Ambiguous duplicate observation for {term}")
                value += values[i]
            values[i] = value
    return {
        "kind": "series",
        "columns": list(columns),
        "axis": opts.get("label", "year"),
        "rows": [[term, *values] for term, values in sorted(measured.items())],
    }


def matrices(acquire, mode):
    modern = sorted(rows(acquire("representation", REP + "state_representation.csv")), key=lambda r: r["state"])
    present = dict(zip(STATES, modern, strict=True))
    ordered = sorted(STATES, key=lambda label: (-int(present[label]["population"]), label))
    counts = []
    if mode.get("benchmark"):
        for key, column in BENCHMARK.items():
            counts.append([[2 if state == "NE" and key == "state_house" else 3, num(present[state][column])] for state in ordered])
        return {
            "kind": "matrix",
            "states": ordered,
            "metrics": list(CHAMBERS.values()),
            "frames": [["2025 benchmark", "Contemporary benchmark inputs", counts]],
        }
    history = REP + "history/"
    observed = rows(acquire("representation", history + "observations.csv"))
    normal = rows(acquire("representation", history + "frames.csv"))
    overlays = rows(acquire("representation", history + "snapshot-1902.csv"))
    klarner = mode.get("alternate")
    current = defaultdict(dict)
    events = defaultdict(list)
    for r in observed:
        if not klarner or r["metric"] in {"population", "admission", "federal_house"}:
            events[r["date"]].append(r)
    specials = defaultdict(dict)
    if klarner:
        for r in rows(acquire("representation", history + "klarner-1935-1959/observations.csv")):
            day = r["election_year"] + "-12-31"
            k = "state_house" if r["chamber"] == "lower" else "state_upper"
            specials[day][(r["state"], k)] = int(r["reported_total"])
        report = {r["year"] + "-12-31": r for r in rows(acquire("representation", history + "klarner-1935-1959/frames.csv"))}
    else:
        for r in overlays:
            specials[r["date"]][(r["state"], r["metric"])] = int(r["value"])
        report = {r["date"]: r for r in normal}
    frames = []
    for day in sorted(set(events) | set(report)):
        for r in events[day]:
            current[r["state"]][r["metric"]] = int(r["value"])
        if day not in report:
            continue
        observation = report[day]
        panel = []
        for key in CHAMBERS:
            values = []
            for state in ordered:
                fields = current[state]
                place = 0 if "admission" not in fields else 1
                ratio = None
                if place:
                    if state == "NE" and key == "state_house" and day >= "1937-01-05":
                        place = 2
                    else:
                        pop = fields.get("population")
                        seats = specials[day].get((state, key), fields.get(key))
                        if key == "federal_senate":
                            seats = 1 if day >= "1789-03-04" else None
                        if pop is not None and seats is not None:
                            place = 3
                            ratio = pop / seats
                values.append([place, ratio])
            panel.append(values)
        if not klarner:
            known = [int(observation[key + "_coverage"]) for key in CHAMBERS]
        else:
            known = [
                int(observation[key])
                for key in ("state_lower_coverage", "state_upper_coverage", "federal_house_coverage", "federal_senate_coverage")
            ]
        if [sum(status == 3 for status, _ in values) for values in panel] != known:
            raise ValueError(f"Native denominators disagree with the original chart coverage at {day}")
        label = observation.get("date_display", observation.get("year", day))
        caption = observation.get("event", "Klarner alternate election-year chamber totals, not statutory seats.")
        frames.append([label, caption, panel])
    return {"kind": "matrix", "states": ordered, "metrics": list(CHAMBERS.values()), "frames": frames}


def csv_plot(plot, raw):
    source = [r for r in rows(raw) if all(r[k] == v for k, v in plot.get("where", {}).items())]
    kind = plot["kind"]
    output = {k: v for k, v in plot.items() if k not in {"path", "where"}}
    if kind == "network":
        output["frames"] = [r[plot["column"]] for r in source]
        return output
    if kind == "scatter":
        output["rows"] = [
            [num(r[plot["x"]]), num(r[plot["y"]]), r[plot["label"]], r[plot["group"]]]
            for r in source
            if num(r[plot["x"]]) is not None and num(r[plot["y"]]) is not None
        ]
        return output
    if kind in {"series", "frameBarMulti", "scatterFrame", "bar"}:
        mult = plot.get("group") or plot.get("select")
        raw_categories = {}
        for r in source:
            coords = [num(r[key]) for key in plot["y"].values()]
            if not any(x is not None for x in coords):
                continue
            frame = r[plot["frame"]] if "frame" in plot else ""
            if frame not in raw_categories:
                raw_categories[frame] = []
            axis = r[plot["x"]]
            if kind == "series":
                axis = int(axis)
            elif kind == "scatterFrame":
                axis = num(axis)
                if axis is None:
                    continue
                if plot.get("quarterly"):
                    people = int(r["frozen_population"])
                    axis = axis * 1e6 / people
                    coords = [
                        (1 if column == "senate" else seats) * 1e6 / people if seats is not None else None
                        for column, seats in zip(plot["y"].values(), coords, strict=True)
                    ]
            label = r.get(plot.get("label", ""), "")
            group = r.get(mult, "") if mult else ""
            selection = r.get(plot.get("select", ""), "")
            more = []
            if "first_label" in r:
                more = [r["first_label"], r["second_label"], "Other", "Vacancies"]
            raw_categories[frame].append([axis, coords, label, group, selection, more])
        output["frames"] = [[key, data] for key, data in sorted(raw_categories.items()) if data]
        return output
    if kind == "categoryMatrix":
        output["rows"] = [[r[plot["x"]], r[plot["y"]], r[plot["value"]]] for r in source]
    elif kind == "courtMatrix":
        categories = list(source[0])[7:]
        output.update(columns=categories, rows=[[r["term"], *[num(r[col]) for col in categories]] for r in source])
    elif kind == "coverage":
        output["rows"] = [[r["label"], r["mode"], r["start"], r["end"], r["note"]] for r in source]
    elif kind == "evidence":
        output["rows"] = [[r["year"], r["layer"], r["jurisdiction"], r["status"], r["scope"]] for r in source]
    elif kind == "flowGraph":
        output["rows"] = [[r["source_type"], r["target_type"], r["relation"], int(r["edge_count"])] for r in source]
    elif kind == "flows":
        output["rows"] = [
            [r["committee_id"], r["organization_id"], r["transaction_type"], num(r["amount"])]
            for r in source
            if r["aggregation_status"] == "verified_additive" and r["record_status"] == "active"
        ]
    elif kind == "judicialGraph":
        output["rows"] = [[r["president"], r["court_group"], r["president_party"], int(r["recorded_service_count"])] for r in source]
    elif kind == "disposition":
        output["rows"] = [
            [r["court"], r["case_title"], r["decision_date"], key.removesuffix("_component").capitalize()]
            for r in source
            for key in ("affirmed_component", "reversed_component", "remanded_component")
            if r[key] == "true"
        ]
    elif kind == "partyRank":
        output["rows"] = [
            [
                r["chamber"],
                r["name"],
                num(r["absolute_change"]),
                r["rank"],
                int(r["latest_n_scored"]),
                r["party_code_change_observed"] == "True",
            ]
            for r in source
        ]
    elif kind == "benchmark":
        fields = (
            ("state_house_seats", "state_senate_or_unicameral_seats", "federal_house_seats", "federal_senate_seats")
            if plot["chart"] == "population-seats"
            else tuple(BENCHMARK.values())
        )
        output["rows"] = [[r["state"], int(r["population"]), *[num(r[k]) for k in fields]] for r in source]
        output["metrics"] = list(CHAMBERS.values())
    else:
        raise ValueError(f"Unhandled native plot type: {kind}")
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    parser.add_argument("--out", type=Path, default=HERE.parent / "public/gallery")
    a = parser.parse_args()
    cfg = json.loads((HERE / "gallery-sources.json").read_text())
    refs = cfg["basis"]
    if any(not re.fullmatch(r"[a-f0-9]{40}", ref) for ref in refs.values()):
        raise ValueError("Expected complete Git source IDs")

    def acquire(key, path):
        return read(a.repo, refs[key], path)

    a.out.mkdir(exist_ok=True, parents=True)
    data = a.out / "data"
    data.mkdir(exist_ok=True)
    result = []
    native = {item[0]: item for item in cfg["native"]}
    congress_bundle = json.loads(gzip.decompress((HERE / "evidence/congress-pca.json.gz").read_bytes()))
    committees = json.loads((HERE / "evidence/committee-rankings.json").read_bytes())
    if committees["coverageSha256"] != hash_bytes(acquire("base", "data/states/state_coverage.csv")):
        raise ValueError("Committee rankings do not match the pinned state coverage snapshot")
    for state in sorted(committees["states"]):
        cfg["figures"].append(
            [
                f"committees-{state}",
                "State rosters and committees",
                f"{state.upper()} committee membership",
                "base",
                f"studies/states/{state}/committee-membership.svg",
                "Top eight committees by documented membership links in the pinned Open States directory snapshot. Missing records are not zero.",
            ]
        )
    for item in cfg["figures"] + list(native.values()):
        id_, group, title, key, path, caption, *_ = item
        source = f"{GITHUB}/blob/{refs[key]}/{path}"
        plot = cfg["plots"].get(id_, {})
        spec = None
        note = None
        if id_ in native:
            raw = acquire(key, path)
            spec = keyed_native(item, raw)
        elif id_.startswith("committees-"):
            state = id_.split("-", 1)[1]
            spec = {
                "kind": "committee",
                "rows": committees["states"][state],
                "snapshot": f"https://github.com/openstates/people/tree/{committees['revision']}/data/{state}/committees",
            }
        elif plot:
            chart = plot["kind"]
            if chart == "related":
                note = "The original composite is available as a source reference. The related native view uses selected archived numeric series."
            elif chart == "matrix":
                spec = matrices(acquire, plot)
            elif chart == "congress":
                receipt = acquire(key, plot["path"])
                if congress_bundle["receiptSha256"] != hash_bytes(receipt):
                    raise ValueError("Congress plotted points differ from the published analysis receipt")
                for term in congress_bundle["terms"]:
                    dump(data / f"congress-{term['key']}.json", term)
                spec = {
                    "kind": "congress",
                    "frames": [term["key"] for term in congress_bundle["terms"]],
                    "axes": congress_axes(congress_bundle["terms"]),
                }
            else:
                raw = acquire(key, plot["path"])
                if chart in {"snapshot", "sponsorship", "roster"}:
                    spec = {"kind": chart, "values": json.loads(raw)}
                elif chart == "rollCoverage":
                    terms = json.loads(raw)["plot_manifests"]
                    spec = {
                        "kind": "series",
                        "axis": "Congress",
                        "columns": ["House", "Senate"],
                        "rows": [[t["congress"], t["chambers"]["House"]["rollcalls"], t["chambers"]["Senate"]["rollcalls"]] for t in terms],
                    }
                else:
                    spec = csv_plot(plot, raw)
                spec["inputSha256"] = hash_bytes(raw)
        else:
            note = "No compatible normalized plot data is retained for this exact view. The archived figure is a source link only."
        if spec:
            if not re.fullmatch(r"[a-z0-9-]+", id_):
                raise ValueError(id_)
            dump(data / f"{id_}.json", spec)
        result.append(
            {
                "id": id_,
                "group": group,
                "title": title,
                "caption": caption,
                "source": source,
                "data": "data/" + id_ + ".json" if spec else None,
                "kind": spec["kind"] if spec else "unavailable",
                "note": note,
                "related": plot.get("related"),
            }
        )
    dump(a.out / "index.json", {"version": 2, "figures": result})
    print(f"Exported {sum(bool(x['data']) for x in result)}/{len(result)} native study views; original media is never copied")


if __name__ == "__main__":
    main()
