"""Plot only report-chain-verified directed campaign finance edges."""
import argparse
import csv
from collections import defaultdict
from decimal import Decimal
from pathlib import Path
import math

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch


def load_edges(path):
    """Aggregate verified, normalized transactions by typed endpoints, not by name."""
    edges = defaultdict(lambda: Decimal(0))
    ids = set()
    with path.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            if row["aggregation_status"] != "verified_report_chain":
                continue
            tx = row["transaction_id"]
            donor, recipient = row["donor_committee_id"], row["committee_id"]
            kind = row["transaction_type"]
            if not all((tx, donor, recipient)) or tx in ids:
                raise ValueError("Verified row has a missing key or repeated transaction")
            if kind != "24K" or donor == recipient:
                raise ValueError("Unsupported verified edge")
            ids.add(tx)
            amount = Decimal(row["amount"])
            if not amount.is_finite() or amount <= 0:
                raise ValueError("Direct contributions require positive finite amounts; record refunds separately")
            edges[donor, recipient] += amount
    return dict(edges)


def plot(edges, output, labels=None):
    if not edges:
        raise ValueError("No report-chain-verified transactions; no money plot rendered")
    labels = labels or {}
    donors = sorted({d for d, _ in edges})
    recipients = sorted({r for _, r in edges})
    # This renderer deliberately supports only explicitly bounded, readable views.
    # It does not silently sample a larger graph.
    if max(len(donors), len(recipients)) > 40:
        raise ValueError("Supply a documented bounded cohort; do not silently sample the graph")
    fig, ax = plt.subplots(figsize=(13, max(4, .34 * max(len(donors), len(recipients)) + 2)))
    fig.suptitle("Verified federal committee contributions", fontsize=17, y=.96)
    fig.text(.5, .85, "Which committees sent disclosed contributions, and how much?",
             ha="center", fontsize=10)
    left = {k: 1 - (i + .5) / len(donors) for i, k in enumerate(donors)}
    right = {k: 1 - (i + .5) / len(recipients) for i, k in enumerate(recipients)}
    def width(amount):
        return .4 + .85 * math.log10(1 + float(amount))
    for (d, r), amount in sorted(edges.items()):
        y1, y2 = left[d], right[r]
        ax.add_patch(FancyArrowPatch((.30, y1), (.70, y2), arrowstyle="-|>",
                                    mutation_scale=12, color="#356a85", alpha=.68,
                                    linewidth=width(amount)))
        if len(edges) <= 12:
            ax.text(.50, y1 * .5 + y2 * .5, f"${amount:,.2f}", va="bottom", ha="center",
                    fontsize=9, bbox={"facecolor": "white", "edgecolor": "none", "alpha": .85})
    for keys, x, align in ((left, .29, "right"), (right, .71, "left")):
        for key, y in keys.items():
            ax.text(x, y, f"{labels[key]}\n{key}" if key in labels else key, va="center", ha=align, fontsize=9)
    ax.text(.29, 1.03, "Contributing committees", ha="right")
    ax.text(.71, 1.03, "Receiving committees", ha="left")
    markers = [Line2D([0], [0], color="#356a85", linewidth=width(v), label=f"${v:,}")
               for v in (1_000, 10_000, 100_000)]
    ax.legend(handles=markers, title="Edge width: logarithmic USD scale", loc="upper center",
              bbox_to_anchor=(.5, -.05), ncol=3, frameon=False)
    ax.set(xlim=(0, 1), ylim=(0, 1.10))
    ax.axis("off")
    fig.text(.5, .012, "Only the verified cohort is shown. A PAC disbursement is not corporate treasury funding.", ha="center", fontsize=8)
    fig.subplots_adjust(top=.73, bottom=.23)
    output.parent.mkdir(parents=True, exist_ok=True)
    matplotlib.rcParams["svg.hashsalt"] = "gvmt-fec-committee-v1"
    fig.savefig(output, metadata={"Date": None} if output.suffix == ".svg" else None)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--transactions", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--committee-labels", type=Path)
    args = parser.parse_args()
    labels = {}
    if args.committee_labels:
        with args.committee_labels.open(newline="", encoding="utf-8") as handle:
            labels = {r["committee_id"]:r["plot_label"].replace("\\n", "\n") for r in csv.DictReader(handle)}
    plot(load_edges(args.transactions), args.out, labels)
