"""Normalize the FJC relational service export and build the commission history."""

from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import io
import json
import urllib.request
from collections import Counter
from datetime import date, datetime
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.ticker import MaxNLocator

ROOT = Path(__file__).resolve().parent
SOURCE = "https://www.fjc.gov/sites/default/files/history/federal-judicial-service.csv"
START = date(1776, 1, 1)
ACT = date(1789, 9, 24)
NOTICE = date(2026, 10, 23)
ASOF = date(2026, 12, 7)
GROUPS = {
    "U.S. District Court": ("District courts", "#694583"),
    "U.S. Court of Appeals": ("Courts of appeals", "#355d78"),
    "Supreme Court": ("Supreme Court", "#7a5645"),
}
OLD_CIRCUIT = ("Historical circuit courts", "#426454")
SPECIALTY = ("Specialized courts in the FJC export", "#8a696e")
NOT_YET = "#e7e2e9"
UNVERIFIED = "#f3e3c9"
INK = "#261b31"


def parse(raw):
    raw = raw.strip()
    if not raw:
        return None
    for fmt in ("%Y-%m-%d", "%m/%d/%Y"):
        try:
            return datetime.strptime(raw, fmt).date()
        except ValueError:
            pass
    raise ValueError(raw)


def normalize(data):
    rows = []
    seen = set()
    for r in csv.DictReader(io.StringIO(data.decode("utf-8-sig"))):
        key = r["nid"], r["Sequence"]
        if key in seen:
            raise ValueError(f"Duplicate FJC service record: {key}")
        seen.add(key)
        court_type = r["Court Type"]
        if court_type not in GROUPS and court_type != "Other" and not court_type.startswith("U.S. Circuit Court ("):
            raise ValueError(f"Unclassified court type: {court_type}")
        columns = ("Commission Date", "Recess Appointment Date", "Nomination Date", "Confirmation Date")
        commission, recess, nomination, confirmation = [parse(r[k]) for k in columns]
        president = r["Appointing President"]
        if president.startswith("None ("):
            status = "assignment_or_reassignment_not_appointment"
        elif commission and commission <= ASOF:
            status = "commission_observed"
        elif commission:
            status = "future_commission_not_observed"
        elif recess and recess <= ASOF:
            status = "recess_without_commission"
        elif confirmation and confirmation <= ASOF:
            status = "confirmation_without_observed_commission"
        else:
            status = "no_observed_commission"
        rows.append(
            {
                "fjc_node_id": key[0],
                "service_sequence": key[1],
                "judge": r["Judge Name"],
                "court_type": court_type,
                "court": r["Court Name"],
                "seat_id": r["Seat ID"],
                "appointing_president": president,
                "reappointing_president": r["Reappointing President"],
                "nomination_date": nomination,
                "confirmation_date": confirmation,
                "recess_date": recess,
                "commission_date": commission,
                "analytical_status": status,
                "biography_url": f"https://www.fjc.gov/node/{key[0]}",
            }
        )
    return sorted(rows, key=lambda r: (r["commission_date"] or date.max, int(r["fjc_node_id"]), int(r["service_sequence"])))


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def group(r):
    court_type = r["court_type"]
    return GROUPS.get(court_type, SPECIALTY if court_type == "Other" else OLD_CIRCUIT)


def court_days(counted):
    return {(group(r)[0], r["fjc_node_id"], r["commission_date"]) for r in counted}


def build_plot(path, counted):
    colors = [*GROUPS.values(), OLD_CIRCUIT, SPECIALTY]
    fig, axs = plt.subplots(5, 1, figsize=(13.5, 8.8), sharex=True)
    fig.patch.set_facecolor("#FFFFFF")
    fig.subplots_adjust(left=0.103, right=0.955, top=0.82, bottom=0.19, hspace=0.47)
    fig.text(0.103, 0.942, "Presidential commissions to federal judicial seats", fontsize=24, weight="bold", color=INK)
    fig.text(0.103, 0.898, "Federal Judicial Center service records · annual counts · 1776 to December 7, 2026", fontsize=13, color=INK)
    for ax, (label, color) in zip(axs, colors):
        ax.set_facecolor("#FFFFFF")
        ax.axvspan(START, ACT, color=NOT_YET, zorder=0)
        ax.axvspan(NOTICE, ASOF, color=UNVERIFIED, zorder=0)
        ax.axvline(ACT, color="#615968", lw=0.6, zorder=1)
        values = Counter(day.year for g, _, day in court_days(counted) if g == label)
        years = sorted(values)
        day = [date(y, 10, 31) if y == 1789 else date(y, 7, 1) for y in years]
        ax.bar(day, [values[y] for y in years], color=color, width=[68 if y == 1789 else 290 for y in years], zorder=3, clip_on=True)
        ax.set_title(label, fontsize=12, loc="left", color=INK, pad=2)
        ax.yaxis.set_major_locator(MaxNLocator(nbins=3, integer=True))
        ax.grid(axis="y", color="#b9afc2", alpha=0.42, zorder=0)
        ax.set_ylim(bottom=0)
        ax.set_xlim(START, ASOF)
        ax.spines[["right", "top"]].set_visible(False)
        ax.tick_params(axis="both", length=3, labelsize=9)
    ticks = [
        START,
        date(1800, 1, 1),
        date(1825, 1, 1),
        date(1850, 1, 1),
        date(1875, 1, 1),
        date(1900, 1, 1),
        date(1925, 1, 1),
        date(1950, 1, 1),
        date(1975, 1, 1),
        date(2000, 1, 1),
        ASOF,
    ]
    axs[-1].set_xticks(ticks)
    axs[-1].xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    fig.legend(
        handles=[
            Patch(color=NOT_YET, label="Before the Judiciary Act"),
            Patch(color=UNVERIFIED, label="After FJC's stated coverage date; observed entries only"),
        ],
        ncol=2,
        loc="lower center",
        bbox_to_anchor=(0.53, 0.102),
        frameon=False,
        fontsize=10,
    )
    fig.text(
        0.103,
        0.072,
        "One observed judge/commission day per court group; groups are not additive. 2026 is partial; latest observed: Nov. 30.",
        fontsize=9,
        color=INK,
    )
    fig.text(
        0.103,
        0.047,
        "Historic specialized-court records retain FJC classifications; reassignment and recess-only records are not counted.",
        fontsize=9,
        color=INK,
    )
    fig.savefig(path, dpi=150, facecolor=fig.get_facecolor())
    plt.close(fig)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--csv", type=Path, help="Use a local copy of the FJC source CSV")
    mode.add_argument("--fetch", action="store_true", help="Explicitly refresh the rolling FJC CSV")
    p.add_argument("--out", type=Path, default=ROOT)
    a = p.parse_args()
    frozen = a.out / "fjc-service-source.csv.gz"
    a.out.mkdir(exist_ok=True, parents=True)
    if a.fetch:
        with urllib.request.urlopen(SOURCE, timeout=45) as f:
            data = f.read()
    elif a.csv:
        data = a.csv.read_bytes()
    else:
        data = gzip.decompress(frozen.read_bytes())
    if a.fetch or a.csv:
        frozen.write_bytes(gzip.compress(data, mtime=0))
    rows = normalize(data)
    counted = [r for r in rows if r["analytical_status"] == "commission_observed"]
    if not counted or min(r["commission_date"] for r in counted) < ACT or len(rows) < 4000:
        raise ValueError("Invalid export or impossible institutional date")
    write_csv(a.out / "service-events.csv", rows)
    yr = Counter((day.year, g) for g, _, day in court_days(counted))
    # Positive observed records only. Not listing a cell does not certify zero, particularly for 2026.
    write_csv(
        a.out / "annual-commissions.csv",
        [{"year": y, "court_group": group_label, "observed_judge_commission_days": n} for (y, group_label), n in sorted(yr.items())],
    )
    manifest = {
        "source": SOURCE,
        "source_sha256": hashlib.sha256(data).hexdigest(),
        "historical_axis_start": START.isoformat(),
        "as_of": ASOF.isoformat(),
        "publisher_stated_currency": NOTICE.isoformat(),
        "service_rows": len(rows),
        "unique_judges_with_commissions": len({r["fjc_node_id"] for r in counted}),
        "status_counts": dict(sorted(Counter(r["analytical_status"] for r in rows).items())),
        "first_commission": min(r["commission_date"] for r in counted).isoformat(),
        "last_commission": max(r["commission_date"] for r in counted).isoformat(),
        "distinct_judge_commission_days_all_groups": len({(r["fjc_node_id"], r["commission_date"]) for r in counted}),
        "court_group_judge_commission_days": len(court_days(counted)),
        "post_notice_commissions": sum(r["commission_date"] > NOTICE for r in counted),
    }
    (a.out / "sources.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    build_plot(a.out / "judicial-commissions.png", counted)
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
