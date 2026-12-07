"""Create local browser-ready study media from pinned public study artifacts."""

import argparse
import csv
import hashlib
import io
import json
import math
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory

GITHUB = "https://github.com/emmeowzing/gvmt"
HERE = Path(__file__).resolve().parent


def run(*args):
    return subprocess.run(args, check=True, stdout=subprocess.PIPE).stdout


def dump(path, data):
    path.write_text(json.dumps(data, separators=(",", ":"), allow_nan=False) + "\n", encoding="utf-8")


def read_file(repo, ref, path, worktrees=()):
    for root in worktrees:
        file = root / path
        if file.is_file():
            return file.read_bytes()
    try:
        return run("git", "-C", str(repo), "show", f"{ref}:{path}")
    except subprocess.CalledProcessError as exc:
        raise ValueError(f"Missing pinned input {ref}:{path}; fetch the listed revision before export") from exc


def packets(path):
    raw = run(
        "ffprobe",
        "-v",
        "error",
        "-select_streams",
        "v:0",
        "-show_packets",
        "-show_entries",
        "packet=pts_time,duration_time",
        "-of",
        "json",
        str(path),
    )
    return sorted((round(Decimal(p["pts_time"]) * 1000), round(Decimal(p["duration_time"]) * 1000)) for p in json.loads(raw)["packets"])


def metadata(path):
    raw = run("ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", str(path))
    return round(Decimal(json.loads(raw)["format"]["duration"]) * 1000)


def encode_gif(gif, media, poster, src):
    source_packets = packets(gif)
    starts = [start for start, _ in source_packets]
    span = sum(delay for _, delay in source_packets)
    if len(starts) < 2 or starts[0] or span != starts[-1] + source_packets[-1][1]:
        raise ValueError(f"Invalid source timing in {src}")
    scale = "scale=w='min(1440,trunc(iw/2)*2)':h=-2"
    options = ("ffmpeg", "-nostdin", "-v", "error", "-y", "-filter_threads", "1", "-ignore_loop", "1", "-i", str(gif))
    quantum = math.gcd(*(delay for _, delay in source_packets))
    if quantum < 100:
        raise ValueError(f"Study timing requires more than ten decoded frames per second: {src}")
    # CFR at the greatest-common divisor of all source holds guarantees that
    # a held GIF image survives to the exact end of its source interval.
    run(
        *options,
        "-vf",
        scale + f",fps=1000/{quantum}:eof_action=pass,format=yuv420p",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "18",
        "-movflags",
        "+faststart",
        "-an",
        "-threads",
        "2",
        str(media),
    )
    timeline = {start for start, _ in packets(media)}
    if not set(starts) <= timeline or abs(metadata(media) - span) > 10:
        raise ValueError(f"MP4 did not preserve frame starts or final hold: {src} ({span} ms / {metadata(media)} ms)")
    run(*options, "-vf", scale, "-frames:v", "1", "-threads", "1", "-update", "1", str(poster))
    return starts, span


def rows(raw):
    return list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline="")))


def parse_worktrees(items):
    result = {}
    for item in items:
        key, directory = item.split("=", 1)
        result.setdefault(key, []).append(Path(directory))
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo", type=Path, default=Path.cwd())
    p.add_argument("--enterprise-ref", required=True)
    p.add_argument("--out", type=Path, default=HERE.parent / "public/gallery")
    p.add_argument("--worktree", action="append", default=[], help="Local preview override, key=/checkout (repeatable)")
    args = p.parse_args()
    config = json.loads((HERE / "gallery-sources.json").read_text())
    refs = dict(config["basis"], enterprise=args.enterprise_ref)
    if any(not re.fullmatch(r"[a-f0-9]{40}", ref) for ref in refs.values()):
        raise ValueError("Every source must be a complete Git object ID")
    overrides = parse_worktrees(args.worktree)
    args.out.mkdir(parents=True, exist_ok=True)
    media_path = args.out / "media"
    media_path.mkdir(exist_ok=True)

    def acquire(key, path):
        return read_file(args.repo, refs[key], path, overrides.get(key, ()))

    def info(item):
        id_, group, title, key, path, caption, *extra = item
        if not re.fullmatch(r"[a-z0-9-]+", id_) or not path.startswith("studies/") or ".." in Path(path).parts:
            raise ValueError(f"Unexpected media identifier: {id_}")
        return dict(id=id_, group=group, title=title, caption=caption, path=path, source=f"{GITHUB}/blob/{refs[key]}/{path}")

    def produce(item):
        output = info(item)
        id_, _, _, key, path, _, *extra = item
        raw = acquire(key, path)
        output["sourceSha256"] = hashlib.sha256(raw).hexdigest()
        extension = Path(path).suffix
        if extension == ".gif":
            media, poster = media_path / (id_ + ".mp4"), media_path / (id_ + ".png")
            with TemporaryDirectory(prefix="gvmt-gallery-") as temporary:
                gif = Path(temporary) / "input.gif"
                gif.write_bytes(raw)
                starts, span = encode_gif(gif, media, poster, path)
            marks = [row[extra[1]] for row in rows(acquire(key, extra[0]))] if extra else []
            if marks and len(marks) != len(starts):
                raise ValueError(f"Plot and frame-date ledger disagree: {path}")
            output.update(
                kind="animation", media="media/" + media.name, poster="media/" + poster.name, starts=starts, span=span, labels=marks
            )
        elif extension == ".json" and id_ == "election-120":
            snapshot = json.loads(raw)
            if snapshot["roll_calls_observed"] != 0:
                raise ValueError("Expected an election-only preview")
            house, senate = snapshot["house"], snapshot["senate"]
            chambers = [
                {
                    "name": "House",
                    "authorized": house["authorized"],
                    "series": [
                        ["Democratic calls", house["called_democratic"]],
                        ["Republican calls", house["called_republican"]],
                        ["Unresolved", len(house["unresolved"])],
                    ],
                },
                {
                    "name": "Senate",
                    "authorized": senate["authorized"],
                    "series": [
                        ["Reported Democratic", senate["reported_democratic"]],
                        ["Reported Republican", senate["reported_republican"]],
                        ["Independent, Democratic caucus", senate["reported_independent_caucusing_with_democrats"]],
                    ],
                },
            ]
            if any(sum(v for _, v in chamber["series"]) != chamber["authorized"] for chamber in chambers):
                raise ValueError("Election preview does not account for authorized seats")
            output.update(kind="snapshot", chambers=chambers, asOf=snapshot["as_of"])
        elif extension in {".png", ".svg"}:
            name = id_ + extension
            (media_path / name).write_bytes(raw)
            output.update(kind="still", media="media/" + name)
        else:
            raise ValueError(f"Unsupported study figure: {path}")
        return output

    def native(item):
        output = info(item)
        _, _, _, key, path, _, x_column, columns, *opts = item
        opts = opts[0] if opts else {}
        raw = acquire(key, path)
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
                token = row[rule["column"]]
                if not token:
                    continue
                values = measured.setdefault(term, [None] * len(columns))
                value = float(token)
                if values[i] is not None:
                    if opts.get("aggregate") != "sum":
                        raise ValueError(f"Ambiguous duplicate observation for {term} in {path}")
                    value += values[i]
                values[i] = value
        structured = [[term, *values] for term, values in sorted(measured.items())]
        if len(structured) < 2:
            raise ValueError(f"Expected ordered observations in {path}")
        output.update(
            kind="data",
            columns=list(columns),
            observations=structured,
            xLabel=opts.get("label", "year"),
            sourceSha256=hashlib.sha256(raw).hexdigest(),
        )
        return output

    states = "ak al ar az ca co ct de fl ga hi ia id il in ks ky la ma md me mi mn mo ms mt nc nd ne nh nj nm nv ny oh ok or pa ri sc sd tn tx ut va vt wa wi wv wy".split()
    all_figures = config["figures"] + [
        [
            f"committees-{st}",
            "State rosters and committees",
            f"{st.upper()} committee membership",
            "base",
            f"studies/states/{st}/committee-membership.svg",
            "Recorded committee membership at the snapshot date; this source provides no historical animation.",
        ]
        for st in states
    ]
    with ThreadPoolExecutor(max_workers=3) as workers:
        result = list(workers.map(produce, all_figures))
    result += [native(item) for item in config["native"]]
    dump(args.out / "index.json", {"version": 1, "preview": bool(overrides), "figures": result})
    print(
        f"Built {len(result)} scoped figures ({sum(r['kind'] == 'animation' for r in result)} exact-timing animations, "
        f"{sum(r['kind'] == 'data' for r in result)} discrete data explorers)"
    )


if __name__ == "__main__":
    main()
