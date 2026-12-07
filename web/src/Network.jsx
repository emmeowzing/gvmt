import React,{useEffect,useRef,useState} from "react";
import {financial,valuation} from "./model.mjs";
import {RING_METRICS,ringMaximum,ringRadius} from "./rings.mjs";

import PlotIcon from "./PlotIcon.jsx";
import {followNetwork} from "./playback-camera.mjs";
import {attachPlotPinch} from "./plot-pinch.mjs";

let plotly;
function loadPlotly(){return plotly ??= import("plotly.js-basic-dist-min").then(mod=>mod.default);}
function cullLabels(el){
  const labels=[...el.querySelectorAll(".scatterlayer .textpoint text")];
  const canvas=el.getBoundingClientRect(),kept=[];
  const rings=[...el.querySelectorAll(".shapelayer path")].map(path=>path.getBoundingClientRect()).filter(r=>r.width&&r.height);
  for(const label of labels)label.style.visibility="visible";
  for(const label of labels){
    const rect=label.getBoundingClientRect();
    const clipped=rect.left<canvas.left+5||rect.right>canvas.right-5||rect.top<canvas.top+28||rect.bottom>canvas.bottom-4;
    const overlap=[...kept,...rings].some(b=>rect.left<b.right+5&&rect.right>b.left-5&&rect.top<b.bottom+2&&rect.bottom>b.top-2);
    if(clipped||overlap){label.style.visibility="hidden";continue;}
    kept.push(rect);
  }
}
function chartColors(el){
  const css=getComputedStyle(el);
  const token=(name)=>css.getPropertyValue(name).trim();
  return {ink:token("--ink"),muted:token("--muted"),paper:token("--chart-paper"),
    edge:token("--chart-relationships"),selected:token("--chart-selected"),
    ring:Object.fromEntries(RING_METRICS.map(metric=>[metric.id,token("--chart-"+metric.id)]))};
}
const esc=(s)=>s.replace(/[&<>]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;"})[c]);
export default function Network({data,view,day,selected,onSelect,showNames,ringScale="sqrt",onPlotScale,follow=false}){
  const host=useRef(null),select=useRef(onSelect),ready=useRef(null),[error,setError]=useState(null);
  select.current=onSelect;
  const reportScale=useRef(onPlotScale);
  reportScale.current=onPlotScale;
  useEffect(()=>{
    const el=host.current;
    if(!el)return;
    const click=e=>{const id=e.points?.find(point=>point.customdata)?.customdata;if(id)select.current(id);};
    let alive=true;
    const detach=attachPlotPinch(el,()=>ready.current);
    loadPlotly().then(P=>{if(!alive)return;el.addEventListener("gvmt-cleanup",()=>P.purge(el),{once:true});
      return P.newPlot(el,[],{},{responsive:true,displaylogo:false}).then(()=>{if(alive){
        ready.current=P;
        el.on("plotly_click",click);
        el.on("plotly_afterplot",()=>requestAnimationFrame(()=>{
          if(!alive)return;
          cullLabels(el);
          const axis=el._fullLayout?.xaxis;
          const pixelsPerUnit=axis?Math.abs(axis._length/(axis.range[1]-axis.range[0])):0;
          if(Number.isFinite(pixelsPerUnit)&&pixelsPerUnit>0)reportScale.current?.(pixelsPerUnit);
        }));
      }else P.purge(el);});
    }).catch(e=>alive&&setError(e.message));
    return()=>{alive=false;ready.current=null;detach();el.dispatchEvent(new Event("gvmt-cleanup"));};
  },[]);
  useEffect(()=>{
    let alive=true;
    const el=host.current;
    if(!el)return;
    loadPlotly().then(P=>{
      if(!alive)return;
      const color=chartColors(el);
      const focus=new Map(view.nodes.map(v=>[v.id,v]));
      const traces=[],x=[],y=[],arrX=[],arrY=[],arrAngle=[];
      for(const edge of view.edges){
        const a=focus.get(edge.source),b=focus.get(edge.target);
        x.push(a.x,b.x,null);y.push(a.y,b.y,null);
        arrX.push(a.x+(b.x-a.x)*.76);arrY.push(a.y+(b.y-a.y)*.76);
        arrAngle.push(90-180*Math.atan2(b.y-a.y,b.x-a.x)/Math.PI);
      }
      traces.push({type:"scatter",mode:"lines",x,y,hoverinfo:"skip",line:{color:color.edge,width:1}});
      traces.push({type:"scatter",mode:"markers",x:arrX,y:arrY,hoverinfo:"skip",
        marker:{symbol:"triangle-up",size:5,angle:arrAngle,color:color.edge}});
      const shape=[];
      for(const n of view.nodes){
        const f=financial(n,day),p=valuation(n,day);
        const amounts={revenue:f?.revenue,profit:f?.profit,pe:p?.pe_ratio};
        for(const metric of RING_METRICS){
          const value=amounts[metric.id];
          const r=ringRadius(value,ringMaximum(data.scale,metric),metric,ringScale);
          if(r!==null)shape.push({type:"circle",x0:n.x-r,x1:n.x+r,y0:n.y-r,y1:n.y+r,
            line:{color:color.ring[metric.id],width:1,dash:metric.id==="profit"&&+value<0?"dash":"solid"},layer:"below"});
        }
      }
      traces.push({type:"scatter",mode:"markers",x:view.nodes.map(v=>v.x),y:view.nodes.map(v=>v.y),
        text:view.nodes.map(v=>esc(v.name)),customdata:view.nodes.map(v=>v.id),hovertemplate:"%{text}<extra></extra>",
        marker:{size:view.nodes.map(v=>v.id===selected?11:6),color:view.nodes.map(v=>v.id===selected?color.selected:color.ink)}});
      if(showNames){
        const labels=[...view.nodes].sort((a,b)=>Number(b.id===selected)-Number(a.id===selected)
          ||Math.hypot(a.x,a.y)-Math.hypot(b.x,b.y)||a.id.localeCompare(b.id));
        traces.push({type:"scatter",mode:"text",x:labels.map(v=>v.label_x),y:labels.map(v=>v.label_y),
          text:labels.map(v=>esc(v.name)),textposition:labels.map(v=>v.label_x>v.x+.12?"middle right":v.label_x<v.x-.12?"middle left":"middle center"),
          textfont:{family:"EB Garamond, serif",size:13,color:color.ink},hoverinfo:"skip"});
      }
      const xs=data.nodes.map(v=>v.x),ys=data.nodes.map(v=>v.y);
      const xr=[Math.min(...xs)-4,Math.max(...xs)+4],yr=[Math.min(...ys)-3,Math.max(...ys)+3];
      const camera=follow?followNetwork(view.nodes,shape,el._fullLayout,
        matchMedia("(prefers-reduced-motion: reduce)").matches):{};
      return P.react(el,traces,{uirevision:"fixed-lineage-layout",showlegend:false,dragmode:"pan",hovermode:"closest",
        paper_bgcolor:color.paper,plot_bgcolor:color.paper,margin:{l:4,r:4,t:28,b:0},
        xaxis:{visible:false,range:xr,...camera.xaxis},yaxis:{visible:false,range:yr,scaleanchor:"x",scaleratio:1,...camera.yaxis},shapes:shape,
        annotations:view.nodes.length?[]:[{xref:"paper",yref:"paper",x:.5,y:.5,text:"No matching named records at this date",showarrow:false,font:{color:color.muted,size:16}}]},
        {responsive:true,scrollZoom:true,displaylogo:false,modeBarButtonsToRemove:["select2d","lasso2d","zoomIn2d","zoomOut2d","toImage","autoScale2d"]}).then(()=>requestAnimationFrame(()=>{if(alive)cullLabels(el);}));
    }).catch(e=>alive&&setError(e.message));
    return()=>{alive=false;};
  },[data,view,day,selected,showNames,ringScale,follow]);
  function fit(){loadPlotly().then(P=>host.current&&P.relayout(host.current,{"xaxis.autorange":true,"yaxis.autorange":true})).catch(e=>setError(e.message));}
  return <div className="plot-shell">
    <div className="plot-tools"><PlotIcon name="fit" label="Fit graph" onClick={fit}/><span>Drag to pan · Scroll or pinch to zoom</span></div>
    {error&&<p role="status">The plot could not load. Use the enterprise directory to read the same records.</p>}
    <div ref={host} className="plot" data-testid="network-plot" aria-label="Interactive enterprise relationship graph. The directory provides equivalent selection."/>
  </div>;
}
