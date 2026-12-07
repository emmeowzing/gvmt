"""Render a fixed-layout NetworkX transaction graph and dated financial rings."""

from __future__ import annotations

import argparse
from collections import defaultdict
from datetime import date, timedelta
from itertools import combinations
import json
import math
from pathlib import Path
from io import BytesIO

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt, font_manager
from matplotlib.lines import Line2D
from matplotlib.patches import Circle, FancyArrowPatch
from matplotlib.transforms import Bbox
import networkx as nx
from PIL import Image

from model import ComparableTotals, load_companies, load_filings, load_transactions

ROOT = Path(__file__).resolve().parent
AS_OF = date(2026, 12, 7)
US_START = date(1776, 1, 1)
PALETTE = {
    "bg": "#F8F4FC", "ink": "#25172F", "muted": "#634079", "primary": "#76508F",
    "lavender": "#A78BCA", "soft": "#EEE5F6", "sage": "#49633F", "edge": "#879B7A",
}
LABEL_PT = 10.5
RING_MAX = .53
TX_STYLES = {
    "merger": ("-", PALETTE["primary"]), "acquisition": ("-", PALETTE["edge"]),
    "assets": (":", PALETTE["primary"]), "reorganization": ("--", PALETTE["primary"]),
    "spin-off": ("--", PALETTE["edge"]), "predecessor": ("--", PALETTE["primary"]),
    "formation": ("--", PALETTE["primary"]),
}
RINGS = (("P/E · dated price ÷ annual diluted EPS", "primary", "-"),
         ("Revenue · reported USD", "lavender", "-"),
         ("Net income · USD, dashed for a loss", "sage", "-"))


def thesis_font():
    path = ROOT / "fonts/EBGaramond.ttf"
    font_manager.fontManager.addfont(path)
    plt.rcParams.update({"font.family": font_manager.FontProperties(fname=path).get_name(),
                         "text.color": PALETTE["ink"], "axes.unicode_minus": False,
                         "svg.fonttype": "path"})


def raw_data(root):
    companies = {v.company_id: v for v in load_companies(root / "transactions/entities.csv")}
    txs = load_transactions(root / "transactions/events.csv")
    filings = load_filings(root / "financials/observations.csv")
    graph = nx.MultiDiGraph()
    graph.add_nodes_from(sorted(companies))
    for tx in txs:
        if not {tx.source_id, tx.target_id} <= companies.keys() or tx.date > AS_OF:
            raise ValueError(f"Unknown or future transaction {tx}")
        graph.add_edge(tx.source_id, tx.target_id, kind=tx.kind, date=tx.date.isoformat(),
                       source_url=tx.source_url, notes=tx.notes)
    unknown = {f.company_id for f in filings} - companies.keys()
    if unknown:
        raise ValueError(f"Financial observations lack entity records: {sorted(unknown)}")
    return companies, txs, [f for f in filings if f.as_of <= AS_OF], graph


def xy(radius, angle):
    return radius * math.cos(angle), radius * math.sin(angle)


def make_layout(graph, scores):
    """Rank observed revenue in the core; spread neighbors in radial families."""
    undirected = nx.Graph(graph)
    ranked = sorted((i for i in graph if scores.get(i, 0) > 0), key=lambda i: (-scores[i], i))
    anchors = ranked[:8]
    for component in sorted(nx.connected_components(undirected), key=lambda c: min(c)):
        if not set(anchors) & component:
            anchors.append(min(component, key=lambda n: (-undirected.degree[n], n)))
    if not anchors:
        raise ValueError("No graph anchors")
    n = len(anchors)
    angular_order = [i for i in range(n)]
    # Opposite sectors get consecutive revenue ranks; expansion doesn't spiral all big issuers onto one side.
    angular_order = angular_order[::2] + list(reversed(angular_order[1::2]))
    step = 2 * math.pi / n
    theta = {anchors[rank]: math.pi / 2 + step * index for index, rank in enumerate(angular_order)}
    pos, groups = {}, defaultdict(list)
    walks = {a: nx.single_source_shortest_path_length(undirected, a) for a in anchors}
    for node in sorted(graph):
        if node in theta:
            continue
        candidates = [(walks[a][node], i, a) for i, a in enumerate(anchors) if node in walks[a]]
        distance, _, anchor = min(candidates)
        groups[anchor].append((distance, node))
    for rank, anchor in enumerate(anchors):
        radius = 1.15 + 0.44 * rank if rank < 8 else 5.35
        while any(math.dist(xy(radius, theta[anchor]), prior) < 1.14 for other, prior in pos.items() if other in theta):
            radius += .16
        pos[anchor] = xy(radius, theta[anchor])
        members = sorted(groups[anchor], key=lambda item: (item[0], -undirected.degree[item[1]], item[1]))
        for offset, (depth, node) in enumerate(members):
            layer, column = divmod(offset, 3)
            slot = [0, -0.29, .29][column] * step
            radius = (5.7 + 1.62 * layer + .18 * column + .26 * (depth - 1)) if rank < 8 else 7.5 + 1.4 * layer + .18 * column
            pos[node] = xy(radius, theta[anchor] + slot)
    return pos, set(anchors)


def asof_metrics(filings, day, overview=False):
    fiscal, quotes = {}, {}
    for row in filings:
        if row.as_of > day:
            continue
        if row.revenue is not None or row.profit is not None:
            old = fiscal.get(row.company_id)
            if old is None or (row.period_end, row.as_of) > (old.period_end, old.as_of):
                fiscal[row.company_id] = row
        if row.pe_ratio is None or row.market_date is None or row.pe_ratio <= 0:
            continue
        if not overview and row.market_date.year != day.year:
            continue
        old = quotes.get(row.company_id)
        if old is None or row.market_date > old.market_date:
            quotes[row.company_id] = row
    # Old fiscal data aren't carried forward indefinitely into later economic eras.
    fiscal = {k: v for k, v in fiscal.items() if (day - v.period_end).days <= 550}
    if overview:
        quotes = {k: v for k, v in quotes.items() if (day - v.market_date).days <= 550}
    return fiscal, quotes


def place_labels(fig, ax, positions, companies):
    """Measure rendered rectangles once; retain only provably disjoint placements."""
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    fig_space = ax.get_window_extent(renderer).expanded(.975, .975)
    trans = ax.transData
    occupied = []
    for name, (x, y) in positions.items():
        r = RING_MAX
        corners = trans.transform([(x-r, y-r), (x+r, y+r)])
        occupied.append(Bbox(corners).expanded(1.05, 1.05))
    label_at = {}
    all_nodes = sorted(positions, key=lambda n: (math.hypot(*positions[n]), n))
    for name in all_nodes:
        x, y = positions[name]
        label = companies[name].name
        artist = ax.text(x, y, label, fontsize=LABEL_PT, ha="center", va="center")
        best = None
        # Prefer text below the dot, then to its flanks, then outward around it.
        dirs = [-math.pi/2, math.pi/2, 0, math.pi, -math.pi/4, -3*math.pi/4, math.pi/4, 3*math.pi/4]
        for stretch in (.74, .94, 1.22, 1.60, 2.08, 2.65, 3.2):
            for angle in dirs:
                dx, dy = xy(stretch, angle)
                horizontal = "center" if abs(dx) < .02 else ("left" if dx > 0 else "right")
                artist.set_ha(horizontal)
                artist.set_position((x+dx, y+dy))
                actual = artist.get_window_extent(renderer)
                box = Bbox.from_extents(actual.x0-5, actual.y0-3, actual.x1+5, actual.y1+3)
                if all(fig_space.contains(*point) for point in box.get_points()) and not any(
                    box.overlaps(old) for old in occupied
                ):
                    best = (x+dx, y+dy, horizontal, stretch > 1.1, box)
                    break
            if best:
                break
        artist.remove()
        if best is None:
            raise ValueError(f"No collision-free position at fixed font size for {label}; enlarge figure")
        occupied.append(best[-1])
        label_at[name] = best[:4]
    boxes = occupied[len(positions):]
    if any(a.overlaps(b) for a,b in combinations(boxes, 2)):
        raise AssertionError("Label rectangles must not overlap")
    return label_at


def fit_scale(value, unit, top):
    if value is None:
        return None
    return min(1., math.log1p(abs(float(value))/unit) / math.log1p(top/unit))


def draw_ring(ax, pos, value, unit, upper, bounds, color, *, signed=False):
    q = fit_scale(value, unit, upper)
    if q is None:
        return
    low, high = bounds
    # Offsetting independent ring bands preserves the metric identity by radius.
    radius = low + q * (high - low)
    ax.add_patch(Circle(pos, radius, fill=False, color=color, linewidth=1.18,
                        linestyle="--" if signed and value < 0 else "-", zorder=5))


def plot_bounds(pos):
    x, y = zip(*pos.values())
    return (min(x)-4.25, max(x)+4.25), (min(y)-2.9, max(y)+2.9)


def make_figure(pos, companies, anchors):
    size = max(1., math.sqrt(len(pos)/62))
    fig = plt.figure(figsize=(20*size, 15*size), facecolor=PALETTE["bg"], dpi=110)
    ax = fig.add_axes([.033, .172, .934, .721], facecolor=PALETTE["bg"], aspect="equal")
    xlim, ylim = plot_bounds(pos)
    ax.set(xlim=xlim, ylim=ylim)
    ax.set_axis_off()
    for increase in (1.,1.12,1.29,1.46):
        fig.set_size_inches(20*size*increase,15*size*increase)
        try:
            labels = place_labels(fig, ax, pos, companies)
            return fig, ax, labels
        except ValueError as exc:
            failure = exc
    raise failure


def draw(day, out, fig, ax, layout, labels, companies, txs, filings, anchors, *, overview=False):
    pos = layout
    ax.clear()
    xlim, ylim = plot_bounds(pos)
    ax.set(xlim=xlim, ylim=ylim, aspect="equal")
    ax.set_axis_off()
    fiscal, quotes = asof_metrics(filings, day, overview)
    subset = [tx for tx in txs if tx.date <= day]
    active = set(fiscal) | set(quotes) | {i for tx in subset for i in (tx.source_id,tx.target_id)}
    for tx in subset:
        style, hue = TX_STYLES.get(tx.kind, ("--", PALETTE["muted"]))
        rg = sum(tx.source_id.encode() + tx.target_id.encode()) % 3 - 1
        tx_xy, rx_xy = pos[tx.source_id], pos[tx.target_id]
        ax.add_patch(FancyArrowPatch(tx_xy,rx_xy,arrowstyle="-|>", mutation_scale=8,
                                    connectionstyle=f"arc3,rad={rg * .05}", shrinkA=6, shrinkB=9,
                                    lw=.8, color=hue, linestyle=style, alpha=.53, zorder=2))
    for name in sorted(active):
        s, q = fiscal.get(name), quotes.get(name)
        p = pos[name]
        draw_ring(ax,p,s.profit if s else None,1e9,125e9,(.15,.24),PALETTE["sage"],signed=True)
        draw_ring(ax,p,s.revenue if s else None,1e9,700e9,(.26,.37),PALETTE["lavender"])
        draw_ring(ax,p,q.pe_ratio if q else None,1.,90.,(.40,RING_MAX),PALETTE["primary"])
        ax.add_patch(Circle(p,.08 if name in anchors else .048,facecolor=PALETTE["ink"],edgecolor="none",zorder=6))
        x,y,ha,leader = labels[name]
        if leader:
            ax.plot((p[0],x),(p[1],y),lw=.45,alpha=.52,color=PALETTE["muted"],zorder=3)
        ax.text(x,y,companies[name].name,fontsize=LABEL_PT,ha=ha,va="center",zorder=8,
                bbox={"facecolor":PALETTE["bg"],"edgecolor":"none","pad":.6,"alpha":.96})
    added = []
    if not active:
        ax.text(.5,.48,"No transaction or financial observations in this study yet",transform=ax.transAxes,ha="center",fontsize=21,color=PALETTE["muted"])
    def text(*args, **kwargs):
        added.append(fig.text(*args, **kwargs))
    text(.06,.95,"U.S. enterprise lineages",fontsize=32,weight="bold")
    text(.06,.921,"Selected documented transactions · largest observed revenue toward the center",fontsize=16,color=PALETTE["muted"])
    text(.94,.949,str(day.year) if not overview else day.isoformat(),fontsize=27,ha="right",weight="bold")
    text(.94,.921,f"{len(active)} entities  ·  {len(subset)} relationships",fontsize=14,ha="right",color=PALETTE["muted"])
    added.append(fig.legend(handles=[Line2D([0],[0],color=PALETTE[color],ls=style,lw=2.4,label=label)
                           for label,color,style in RINGS],
                           bbox_to_anchor=(.5,.146),loc="center",ncol=3,frameon=False,fontsize=12))
    edge_labels = [("Acquisition", "acquisition"), ("Merger", "merger"),
                   ("Formation, reorganization or spin-off", "reorganization"), ("Selected assets", "assets")]
    added.append(fig.legend(handles=[Line2D([0],[0],color=TX_STYLES[k][1],ls=TX_STYLES[k][0],lw=1.6,label=l)
                           for l,k in edge_labels],
                           bbox_to_anchor=(.5,.117),loc="center",ncol=4,frameon=False,fontsize=11))
    q_text = f"{len(quotes)} dated P/E observations" if quotes else "No verified market close with then-available annual EPS"
    text(.5,.087,f"{q_text}  ·  {len(fiscal)} current-in-window annual filings  ·  Missing values leave their rings absent",
         ha="center",fontsize=13,color=PALETTE["muted"])
    text(.5,.063,"Edges point from predecessor or asset to the recorded successor. Independent ring scales are logarithmic.",
         ha="center",fontsize=11,color=PALETTE["muted"])
    left, right, y0 = .12,.88,.039
    def timeline_x(when):
        return left + (right-left)*(when-US_START).days/(AS_OF-US_START).days
    def timeline_line(x0, x1, hue, width):
        artist = Line2D([x0,x1],[y0,y0],transform=fig.transFigure,color=hue,lw=width)
        fig.add_artist(artist)
        added.append(artist)
    timeline_line(left,right,PALETTE["soft"],3)
    if subset:
        timeline_line(timeline_x(txs[0].date),timeline_x(day),PALETTE["lavender"],3)
    active_x = timeline_x(day)
    artist = Line2D([active_x],[y0],transform=fig.transFigure,marker="o",color=PALETTE["primary"],ms=5)
    fig.add_artist(artist)
    added.append(artist)
    text(left,.014,"1776",ha="center",fontsize=10,color=PALETTE["muted"])
    text(right,.014,f"As of {AS_OF.isoformat()}",ha="center",fontsize=10,color=PALETTE["muted"])
    text(.5,.014,f"First included relationship: {txs[0].date.year}  ·  Pale span means no observations in this sample",
         ha="center",fontsize=10,color=PALETTE["muted"])
    fig.savefig(out,dpi=fig.dpi,facecolor=PALETTE["bg"],format="png")
    for item in added:
        item.remove()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data", type=Path, default=ROOT)
    p.add_argument("--out",type=Path,default=ROOT)
    p.add_argument("--no-gif",action="store_true",help="Only write overview and the graph")
    args=p.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    thesis_font()
    companies, txs, filings, graph = raw_data(args.data)
    current, _ = asof_metrics(filings, AS_OF, overview=True)
    # Rank known active issuers by latest comparable reported revenue; no estimates for private firms.
    scores = {node: float(filing.revenue or 0) for node,filing in current.items()}
    pos, anchors = make_layout(graph, scores)
    fig, ax, labels = make_figure(pos, companies, anchors)
    for name,(x,y) in pos.items():
        person=companies[name]
        graph.nodes[name].update(name=person.name,state=person.state,state_basis=person.state_basis,
                                 source_url=person.source_url,x=x,y=y,label_x=labels[name][0],label_y=labels[name][1])
    nx.write_graphml(graph,args.out / "enterprises.graphml")
    draw(AS_OF,args.out/"enterprises.png",fig,ax,pos,labels,companies,txs,filings,anchors,overview=True)
    years = sorted({tx.date.year for tx in txs}|{f.as_of.year for f in filings}|{US_START.year,AS_OF.year})
    if not args.no_gif:
        images=[]
        for year in years:
            day=min(AS_OF,date(year,12,31))
            out=BytesIO()
            draw(day,out,fig,ax,pos,labels,companies,txs,filings,anchors)
            with Image.open(out) as im:
                image=im.convert("RGB")
                image.thumbnail((1390,1043),Image.Resampling.LANCZOS)
                images.append(image.quantize(colors=128,dither=Image.Dither.NONE))
        delays=[500]*(len(images)-1)+[5000]
        gif=args.out/"enterprises.gif"
        images[0].save(gif,save_all=True,append_images=images[1:],duration=delays,loop=0,disposal=1)
        with Image.open(gif) as im:
            assert im.n_frames == len(images) and im.info["loop"] == 0
            for i, expected in enumerate(images):
                im.seek(i)
                assert im.info["duration"] == delays[i]
                assert im.convert("RGB").tobytes() == expected.convert("RGB").tobytes()
    combinations_audit=[]
    for tx in (v for v in txs if v.kind in {"merger", "acquisition"}):
        annual,_=asof_metrics(filings,tx.date-timedelta(days=1))
        a,b=annual.get(tx.source_id),annual.get(tx.target_id)
        if not a or not b:
            combinations_audit.append({"date":tx.date.isoformat(),"from":tx.source_id,"to":tx.target_id,
                                       "status":"not computed; standalone financials missing"})
            continue
        try:
            total=ComparableTotals.from_filing(a)+ComparableTotals.from_filing(b)
        except ValueError as exc:
            combinations_audit.append({"date":tx.date.isoformat(),"from":tx.source_id,"to":tx.target_id,"status":str(exc)})
            continue
        combinations_audit.append({
            "date":tx.date.isoformat(),"from":tx.source_id,"to":tx.target_id,
            "status":"illustrative sum of pre-deal standalone reports; not actual post-close results",
            "period_end":total.period_end.isoformat(),"currency":total.currency,
            "revenue":str(total.revenue) if total.revenue is not None else None,
            "profit":str(total.profit) if total.profit is not None else None,
            "pe_ratio":str(total.pe_ratio) if total.pe_ratio is not None else None,
        })
    (args.out/"illustrative-combinations.json").write_text(json.dumps(combinations_audit,indent=2)+'\n')
    f,pes=asof_metrics(filings,AS_OF,overview=True)
    (args.out/"graph-audit.json").write_text(json.dumps({
        "as_of":AS_OF.isoformat(),"entities":len(companies),"transactions":len(txs),
        "first_dated_transaction":txs[0].date.isoformat(),"last_dated_transaction":txs[-1].date.isoformat(),
        "fixed_node_label_size_pt":LABEL_PT,"label_overlaps":0,"financial_count_as_of":len(f),
        "market_count_in_550_day_window":len(pes),"frame_years":years,
    },indent=2)+'\n')
    plt.close(fig)


if __name__ == "__main__":
    main()
