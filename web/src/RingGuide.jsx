import React from "react";
import {RING_METRICS,ringLabel,ringMaximum,ringRadius} from "./rings.mjs";

const DISPLAY_SCALE=21/.53;
function RingExample({value,cap,metric}){
  const r=ringRadius(value,cap,metric)*DISPLAY_SCALE;
  return <li>
    <svg viewBox="0 0 46 45" aria-hidden="true">
      <circle cx="23" cy="22.5" r={r} fill="none" stroke="currentColor"
        strokeWidth="1.7" strokeDasharray={metric.id==="profit"&&value<0?"3.5 2.5":undefined}/>
    </svg>
    <span>{ringLabel(value,metric)}</span>
  </li>;
}
export default function RingGuide({scale}){
  return <section className="ring-guide" aria-label="Log-scale financial ring guide">
    <div className="ring-guide-head"><h3>Financial ring sizes</h3><p className="hint">Log-scaled radius · fixed across dates</p></div>
    <div className="ring-guide-grid">
      {RING_METRICS.map(metric=>{
        const cap=ringMaximum(scale,metric);
        const examples=metric.examples.filter(n=>n<cap);
        if(examples.length<2&&cap>0)examples.push(cap/2);
        const unique=[...new Set(examples)].sort((a,b)=>a-b);
        const valid=Number.isFinite(cap)&&cap>0;
        return <div key={metric.id} className={"ring-guide-row ring-"+metric.id}>
          <h4>{metric.title} <span>· {metric.band} ring</span></h4>
          {valid?<><ul aria-label={metric.title+" reference sizes"}>{unique.map(value=>
            <RingExample key={value} value={value} cap={cap} metric={metric}/>)}</ul>
            <p className="hint">Archive maximum magnitude: {ringLabel(cap,metric)}.</p></>:
            <p className="hint">No archive scale is available.</p>}
        </div>;
      })}
    </div>
    <p className="ring-guide-note hint"><span className="loss-mark" aria-hidden="true"/>Dashed net income means a loss; the radius uses its magnitude. A reported dollar zero uses the minimum radius. No ring means no usable observation.</p>
    <p className="ring-guide-note hint">Compare sizes within each metric, not between metrics. At a given zoom, the same value always gives the same radius.</p>
  </section>;
}
