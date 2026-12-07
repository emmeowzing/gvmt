"""Build a separate monthly snapshot view when quarterly source coverage exists."""
import argparse
import calendar
import csv
from datetime import date
from io import BytesIO
from pathlib import Path

from PIL import Image
import matplotlib.pyplot as plt

from build import AS_OF, ROOT, asof_metrics, draw, integrations, make_figure, make_layout, raw_data, thesis_font, valuation_inputs, ttm_asof


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,default=ROOT)
    p.add_argument("--start-year",type=int,default=2023)
    args=p.parse_args()
    if not 1776<=args.start_year<=AS_OF.year:
        p.error("--start-year must be within the U.S. timeline")
    args.out.mkdir(parents=True,exist_ok=True)
    thesis_font()
    companies,txs,filings,graph,history=raw_data(ROOT)
    counts,factories,registry=integrations(ROOT)
    valuation=valuation_inputs(ROOT)
    if not valuation:
        raise ValueError("Monthly rendering requires the normalized valuation inputs")
    valuation["month_end"]=True
    scales={name:max([1.,*(abs(float(value)) for f in filings if (value:=getattr(f,name)) is not None)])
            for name in ("profit","revenue","pe_ratio")}
    scales["pe_ratio"]=max([1.,*(float(q.pe_ratio) for pool in valuation["quotes"].values() for q in pool.values())])
    current,_=asof_metrics(filings,AS_OF,overview=True)
    positions,anchors=make_layout(graph,{node:float(f.revenue or 0) for node,f in current.items()})
    fig,ax,labels=make_figure(positions,companies,anchors,{f.company_id for f in filings})
    dates=[min(date(y,m,calendar.monthrange(y,m)[1]),AS_OF)
           for y in range(args.start_year,AS_OF.year+1) for m in range(1,13)
           if date(y,m,1)<=AS_OF]
    images=[]
    rows=[]
    for day in dates:
        out=BytesIO()
        draw(day,out,fig,ax,positions,labels,companies,txs,filings,anchors,(counts,factories,registry,valuation),
             scales,history,overview=day==AS_OF,raster_dpi=64)
        with Image.open(out) as image:
            rgb=image.convert("RGB")
            rgb.thumbnail((1320,990),Image.Resampling.LANCZOS)
            images.append(rgb.quantize(colors=128,dither=Image.Dither.NONE))
        quotes=ttm_asof(valuation,day,day==AS_OF)
        rows.append([day.isoformat(),len(quotes),";".join(f"{k}:{v.market_date}" for k,v in sorted(quotes.items()))])
    output=args.out/"enterprises-monthly.gif"
    durations=[250]*(len(images)-1)+[5000]
    images[0].save(output,save_all=True,append_images=images[1:],duration=durations,loop=0,disposal=1)
    with Image.open(output) as gif:
        assert gif.n_frames==len(dates) and gif.info["loop"]==0
        for i,expected in enumerate(images):
            gif.seek(i)
            assert gif.info["duration"]==durations[i]
            assert gif.convert("RGB").tobytes()==expected.convert("RGB").tobytes()
    with (args.out/"monthly-coverage.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.writer(f,lineterminator="\n")
        w.writerow(["frame_date","valid_same_month_ttm_snapshot_quotes","company_and_price_date"])
        w.writerows(rows)
    plt.close(fig)
    print(f"{len(dates)} verified monthly frames at 250 ms, final 5000 ms: {output}")


if __name__=="__main__":
    main()
