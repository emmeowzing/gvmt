"""Local Voteview studies, per Congress. No network, political ideology inference or publication."""

import os
import tempfile

os.environ.setdefault("MPLCONFIGDIR", os.path.join(tempfile.gettempdir(), "civic-matplotlib-cache"))
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"
import argparse
import csv
import gzip
import hashlib
import json
from collections import defaultdict
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler

HERE = Path(__file__).resolve().parent
DATA = HERE.parent.parent / "data"
OUT = HERE
terms = defaultdict(dict)
current = set()
VOTES = DATA / "votes"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "svg.fonttype": "none"})


def read(p):
    with open(p, newline="") as f:
        return list(csv.DictReader(f))


def load_inputs(data, selected):
    global DATA, VOTES, terms, current
    DATA = Path(data)
    VOTES = DATA / "votes"
    if not (VOTES / "member_terms.csv").exists() and (VOTES / "data/member_terms.csv").exists():
        VOTES = VOTES / "data"  # Original collector workspace layout is also supported.
    terms = defaultdict(dict)
    for r in read(VOTES / "member_terms.csv"):
        if r["chamber"] in ["House", "Senate"]:
            r["party_code"] = str(int(float(r["party_code"]))) if r["party_code"] else ""
            terms[int(r["congress"])][r["person_id"], r["chamber"]] = r
    current = set()
    if 119 in selected:
        for r in read(DATA / "federal/congress_current.csv"):
            chamber = r.get("chamber") or r.get("organization", "").removeprefix("U.S. ")
            if chamber not in ("House", "Senate"):
                raise ValueError(f"Unknown chamber in official roster: {chamber!r}")
            current.add((r["bioguide_id"], chamber))


def fixed_panel_legend(fig, ax, *, columns=1, empty=None):
    """Keep every legend in the same below-axis slot across Congresses.

    Figure-normalized coordinates make the location independent of data and
    text widths. A blank gutter is reserved below each x-axis before drawing.
    """
    handles, labels = ax.get_legend_handles_labels()
    bounds = ax.get_position()
    center = (bounds.x0 + bounds.width / 2, bounds.y0 - 0.083)
    if handles:
        return fig.legend(
            handles,
            labels,
            loc="center",
            bbox_to_anchor=center,
            bbox_transform=fig.transFigure,
            ncols=columns,
            fontsize=8,
            frameon=False,
            columnspacing=1.2,
        )
    if empty:
        return fig.text(*center, empty, ha="center", va="center", fontsize=8)


def build(c):
    raw = terms[c]
    canon = {key: "bioguide:" + r["bioguide_id"] if r["bioguide_id"] else key[0] for key, r in raw.items()}
    groups = defaultdict(list)
    path = VOTES / f"votes-by-congress/congress-{c:03}.csv.gz"
    with gzip.open(path, "rt", newline="") as f:
        for r in csv.DictReader(f):
            key = (r["person_id"], r["chamber"])
            if key in raw:
                groups[r["chamber"]].append((canon[key], r, raw[key]))
    fig, axes = plt.subplots(2, 2, figsize=(12, 8))
    fig.suptitle(f"Congress {c} | recorded voting patterns" + (" | current roster" if c == 119 else ""), fontsize=17, y=0.98)
    fig.text(
        0.5, 0.935, "Which members vote similarly, and how much recorded ballot evidence supports the comparison?", ha="center", fontsize=10
    )
    fig.subplots_adjust(left=0.08, right=0.97, bottom=0.22, top=0.84, hspace=0.78, wspace=0.28)
    result = {"congress": c, "input_sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "chambers": {}}
    for ci, ch in enumerate(["House", "Senate"]):
        rows = groups[ch]
        ids = sorted({p for p, r, t in rows if c != 119 or (t["bioguide_id"], ch) in current})
        events = sorted({r["event_id"] for p, r, t in rows})
        ip = {p: i for i, p in enumerate(ids)}
        ep = {e: i for i, e in enumerate(events)}
        X = np.full((len(ids), len(events)), np.nan)
        names = {}
        conflicts = 0
        for p, r, t in rows:
            names[p] = t["name"]
            if p not in ip or r["cast_code"] not in ["1", "6"]:
                continue
            i, j = ip[p], ep[r["event_id"]]
            v = 1 if r["cast_code"] == "1" else -1
            if np.isfinite(X[i, j]) and X[i, j] != v:
                conflicts += 1
                raise ValueError("Conflicting canonical ballots")
            X[i, j] = v
        observed = np.isfinite(X).sum(axis=1)
        keep = (observed >= 20) & (observed >= 0.5 * len(events))
        Z = X[keep]
        kept = np.array(ids)[keep]
        ax = axes[ci, 0]
        ncluster = 0
        if len(kept) >= 4:
            Z = Z[:, np.any(np.isfinite(Z), axis=0)]
            means = np.nanmean(Z, axis=0)
            Z = StandardScaler().fit_transform(np.where(np.isfinite(Z), Z, means))
            Z = Z[:, Z.std(axis=0) > 1e-9]
            if Z.shape[1] >= 2:
                ncluster = min(3, len(np.unique(Z, axis=0)))
                labels = KMeans(n_clusters=ncluster, random_state=42, n_init=10).fit_predict(Z)
                pca = PCA(n_components=2, svd_solver="full")
                Y = pca.fit_transform(Z)
                for k in range(ncluster):
                    m = labels == k
                    ax.scatter(Y[m, 0], Y[m, 1], s=14, alpha=0.75, label=f"C{k + 1}: {m.sum()}")
                ax.set_xlabel(f"$\\mathrm{{PC}}_1$ ({pca.explained_variance_ratio_[0]:.1%} variance)")
                ax.set_ylabel(f"$\\mathrm{{PC}}_2$ ({pca.explained_variance_ratio_[1]:.1%})")
                with open(OUT / f"congress-{c:03}-{ch.lower()}-clusters.csv", "w", newline="") as f:
                    w = csv.writer(f)
                    w.writerow(["person_id", "name", "cluster", "pc1", "pc2"])
                    w.writerows((p, names[p], int(k) + 1, float(y[0]), float(y[1])) for p, k, y in zip(kept, labels, Y))
        if not ncluster:
            ax.text(
                0.5,
                0.5,
                "Insufficient eligible members or variable ballots\nfor a two-dimensional cluster view",
                ha="center",
                va="center",
                transform=ax.transAxes,
                fontsize=9,
            )
        ax.set_title(f"{ch}: exploratory K-means", fontsize=11)
        ax.grid(alpha=0.15)
        fixed_panel_legend(fig, ax, columns=3, empty="No clusters estimated")
        ax = axes[ci, 1]
        ax.hist(observed, bins=min(20, max(1, len(set(observed)))), color="#447f95", edgecolor="white")
        ax.axvline(max(20, 0.5 * len(events)), color="#a43c38", linestyle="--", label="Eligibility threshold")
        ax.set_title(f"{ch}: {len(ids)} members / {len(events)} roll calls", fontsize=11)
        ax.set_xlabel(r"Actual Yea/Nay ballots per member, $n_i$")
        ax.set_ylabel(r"Members, $N$")
        ax.grid(axis="y", alpha=0.15)
        fixed_panel_legend(fig, ax)
        result["chambers"][ch] = {
            "members": len(ids),
            "rollcalls": len(events),
            "eligible": int(keep.sum()),
            "clusters": ncluster,
            "canonical_conflicts": conflicts,
            "date_min": min((r["date"] for p, r, t in rows), default=None),
            "date_max": max((r["date"] for p, r, t in rows), default=None),
        }
    fig.text(
        0.5,
        0.035,
        "Actual Yea/Nay only; missing or paired votes are not No. Eligibility: ≥20 ballots and ≥50% of chamber roll calls.\nColumn-mean imputation, standardized votes, k≤3, seed 42. PCA is display only; chambers fitted separately.\nCluster colors have no party meaning. No modern left/right scale is imposed on historical parties.",
        ha="center",
        fontsize=8,
        linespacing=1.5,
    )
    dest = OUT / f"congress-{c:03}.png"
    temp = OUT / f"congress-{c:03}.pending.png"
    fig.savefig(temp, dpi=110)
    plt.close(fig)
    with Image.open(temp) as im:
        im.load()
        assert im.size == (1320, 880)
    temp.replace(dest)
    result["png_sha256"] = hashlib.sha256(dest.read_bytes()).hexdigest()
    result["png_bytes"] = dest.stat().st_size
    result["image_dimensions"] = [1320, 880]
    (OUT / f"congress-{c:03}.json").write_text(json.dumps(result, indent=2) + "\n")
    print(c, result["png_bytes"], flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data", type=Path, default=DATA, help="Data root containing votes/ and federal/ (default: repository data/)")
    p.add_argument("--out", type=Path, default=OUT, help="Output directory (default: script directory)")
    p.add_argument("--congress", type=int, nargs="+", help="Selected Congress numbers, default all 1–119")
    a = p.parse_args()
    selected = a.congress or [119] + list(range(1, 119))
    if any(c < 1 or c > 119 for c in selected):
        p.error("Congress must be in 1–119")
    OUT = a.out
    OUT.mkdir(parents=True, exist_ok=True)
    load_inputs(a.data, selected)
    for c in selected:
        build(c)
