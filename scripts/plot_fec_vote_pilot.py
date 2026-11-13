"""Plot a single verified donor event and the official's later recorded ballots."""
from collections import Counter
import argparse
import csv
from datetime import date
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--transactions", type=Path, required=True)
parser.add_argument("--votes", type=Path, required=True)
parser.add_argument("--out", type=Path, required=True)
args = parser.parse_args()


def read(path):
    with path.open(newline="", encoding="utf-8") as source:
        return list(csv.DictReader(source))


tx, = read(args.transactions)
votes = read(args.votes)
paid, filed = (date.fromisoformat(tx[k]) for k in ("transaction_date", "report_received_date"))
assert votes and tx["aggregation_status"] == "verified_report_chain"
assert all(r["knowledge_mode"] == "public" and r["candidate_ids"] == tx["candidate_id"]
           and max(paid, filed) < date.fromisoformat(r["vote_date"]) for r in votes)
fig, ax = plt.subplots(figsize=(13, 4.3))
fig.suptitle("One disclosed contribution and subsequent House votes", fontsize=17, y=.97)
fig.text(.5, .86, "Which February 2023 roll calls followed the recorded disbursement and filing?",
         ha="center", fontsize=10)
for level, (label, color) in enumerate((("Nay", "#ac6b30"), ("Yea", "#2e748e"))):
    group = [r for r in votes if r["choice"] == label]
    totals = Counter(r["vote_date"] for r in group)
    seen = Counter()
    for row in group:
        day = row["vote_date"]
        offset = min(.11, .30 / totals[day]) * (seen[day] - (totals[day] - 1) / 2)
        seen[day] += 1
        ax.scatter(date.fromisoformat(day), level + offset, c=color, s=30, alpha=.8)
    ax.text(.995, level, f"{label}: {len(group)}", va="center", ha="right",
            color=color, transform=ax.get_yaxis_transform())
for event, label in [(paid, "Disbursed"), (filed, "FEC received")]:
    ax.axvline(event, ls="--", color="#7b7c7b", lw=1.1)
    ax.annotate(label, (event, 1.16), xytext=(4, 0), textcoords="offset points", fontsize=9)
ax.set_ylim(-.35, 1.4)
ax.set_xlim(date(2023, 1, 23), date(2023, 3, 5))
ax.set_yticks([0, 1], ["Nay", "Yea"])
ax.xaxis.set_major_locator(mdates.WeekdayLocator(byweekday=mdates.MO))
ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))
ax.grid(axis="x", alpha=.18)
fig.text(.5, .06, "Kevin McCarthy · one PAC transaction · no control group or causal inference. "
         "Ballots on the same day are jittered vertically for legibility.", ha="center", fontsize=8)
fig.subplots_adjust(top=.76, bottom=.19, left=.08, right=.98)
matplotlib.rcParams["svg.hashsalt"] = "gvmt-fec-vote-pilot-v1"
fig.savefig(args.out, metadata={"Date": None})
