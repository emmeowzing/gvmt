import React,{lazy,Suspense,useEffect,useMemo,useRef,useState} from "react";
import {buildPlot,framesOf,optionsOf} from "./gallery-plots.mjs";
import {observed,usableLink} from "./model.mjs";
import "./gallery.css";
import {attachPlotPinch} from "./plot-pinch.mjs";

const Network=lazy(()=>import("./Network.jsx"));
const base=import.meta.env.BASE_URL;
const galleryPath=(file)=>base+"gallery/"+file;
const display=(n)=>n==null?"Not reported":typeof n==="number"?new Intl.NumberFormat("en-US",{maximumFractionDigits:6}).format(n):n;
let plotly;
const getPlotly=()=>plotly??=import("plotly.js-cartesian-dist-min").then(m=>m.default);
const fetched=new Map();

function useJSON(path){
  const [state,set]=useState({path:null,body:null,error:false});
  useEffect(()=>{
    if(!path)return;
    let active=true;
    if(!fetched.has(path)){
      const request=fetch(path).then(r=>{
        if(!r.ok)throw new Error("No study data at "+path);
        return r.json();
      });
      fetched.set(path,request);
      request.catch(()=>fetched.delete(path));
    }
    fetched.get(path).then(body=>active&&set({path,body,error:false}))
       .catch(()=>active&&set({path,body:null,error:true}));
    return()=>{active=false;};
  },[path]);
  return path===state.path?state:{body:null,error:false};
}

function NativePlot({model,title,reset}){
  const slot=useRef(null);
  const [error,setError]=useState(false);
  const current=useRef(null);
  useEffect(()=>{
    const el=slot.current;
    let active=true;
    getPlotly().then(p=>{
      if(!active)return;
      current.current=p; 
      return p.react(el,model.traces,{
        margin:{l:57,r:20,t:24,b:57},paper_bgcolor:"#fff",plot_bgcolor:"#fff",
        font:{family:"EB Garamond, Georgia, serif",size:15,color:"#25172f"},
        legend:{orientation:"h",y:-.22},hovermode:"closest",barmode:"group",
        autosize:true,uirevision:reset,...model.layout,
      },{responsive:true,displaylogo:false,scrollZoom:false,
        modeBarButtonsToRemove:["toImage","select2d","lasso2d"]});
    }).catch(()=>active&&setError(true));
    return()=>{active=false;};
  },[model,reset]);
  useEffect(()=>{
    const el=slot.current;
    const detach=attachPlotPinch(el,()=>current.current);
    return()=>{detach();current.current?.purge(el);};
  },[]);
  return <>
    {error&&<p role="status">The graphic could not render. The normalized source remains available.</p>}
    <div ref={slot} className="native-plot" role="img" aria-label={title+" data plot"} data-testid="native-study-plot"/>
  </>;
}
function FigureModel({model,title,reset}){
  if(!model)return <p className="hint" role="status">Loading the archived observation…</p>;
  return <>
    {model.traces.some(t=>t.x?.length||t.y?.length)?<NativePlot model={model} title={title} reset={reset}/>:
      <p className="hint" role="status">No matching measured observations.</p>}
    {model.note&&<p className="hint">{model.note}</p>}
    {model.details&&<p className="hint">{model.details}</p>}
    {model.exact&&<dl className="gallery-values" aria-label="Exact selected values">
      {model.exact.map(([name,value])=><React.Fragment key={name}><dt>{name}</dt><dd>{display(value)}</dd></React.Fragment>)}
    </dl>}
    {model.events?.length>0&&<ul className="gallery-context">
      {model.events.map(event=><li key={event.date+event.event}><time dateTime={event.date}>{event.date}</time>{" "}
        <a href={usableLink(event.source_url)} target="_blank" rel="noopener noreferrer">{event.event}</a></li>)}
    </ul>}
    {model.records?.length>0&&<details className="native-records"><summary>Documented values ({model.records.length})</summary>
      <div className="native-records-table"><table aria-label={"Documented values for "+title}><tbody>
        {model.records.slice(0,100).map((row,i)=><tr key={i}>{row.map((v,j)=><td key={j}>{display(v)}</td>)}</tr>)}
      </tbody></table></div>
      {model.records.length>100&&<p className="hint">The first 100 rows are shown here; see the source file for the full set.</p>}
    </details>}
    {model.upstream&&<p><a href={usableLink(model.upstream)} target="_blank" rel="noopener noreferrer">Pinned committee inputs</a></p>}
  </>;
}
function EnterpriseFrame({day}){
  const {body:archive,error}=useJSON(base+"data/archive.json");
  const [selected,select]=useState("");
  const view=useMemo(()=>archive?observed(archive,day):null,[archive,day]);
  const current=archive?.nodes.find(n=>n.id===selected);
  if(error)return <p role="status">The documented enterprise layer could not load.</p>;
  if(!archive||!view)return <p role="status" className="hint">Loading dated enterprise records…</p>;
  return <><Suspense fallback={<p role="status" className="hint">Loading native Plotly graph…</p>}>
    <Network data={archive} view={view} day={day} selected={selected} onSelect={select} showNames/>
  </Suspense>
  <p className="hint">{view.nodes.length} named nodes with documented records by this frame. The full Enterprises workspace includes an evidence sidebar and separate source-population lanes.</p>
  {current&&<p><strong>{current.name}</strong>{" "}
    {usableLink(current.source_url)&&<a href={usableLink(current.source_url)} target="_blank" rel="noopener noreferrer">Original enterprise evidence</a>}</p>}
  </>;
}
function Controls({frames,index,jump,play,playing}){
  if(frames.length<2)return null;
  const current=frames[index];
  return <>
    <div className="gallery-controls" aria-label="Observation playback controls">
      <button className="action" onClick={play}>{playing?"Pause":"Play observations"}</button>
      <button className="quiet" onClick={()=>jump(index-1)} disabled={index===0}>Previous observation</button>
      <button className="quiet" onClick={()=>jump(index+1)} disabled={index===frames.length-1}>Next observation</button>
      <output className="hint">Observation {index+1} of {frames.length.toLocaleString("en-US")}</output>
    </div>
    <label className="gallery-range"><span>Recorded observation <strong>{current}</strong></span>
      <input type="range" aria-label="Select recorded observation" aria-valuetext={current}
        min={0} max={frames.length-1} step={1} value={index} onChange={event=>jump(Number(event.target.value))}/>
      <span className="hint">Use arrow keys to step through records, or Home and End for the first and last. No interpolation.</span>
    </label>
  </>;
}
function PlotExplorer({spec,figure}){
  const frames=useMemo(()=>framesOf(spec),[spec]);
  const [index,setIndex]=useState(Math.max(0,frames.length-1)),[playing,setPlaying]=useState(false),[option,setOption]=useState("");
  const [disabled,setDisabled]=useState([]);
  const options=optionsOf(spec,index);
  const selected=options.includes(option)?option:options[0];
  const current=frames[index];
  // While playback is running, wait until the pinned term dataset is present before advancing.
  const {body:extra,error}=useJSON(spec.kind==="congress"&&current?galleryPath("data/congress-"+current+".json"):null);
  useEffect(()=>{
    if(!playing||(spec.kind==="congress"&&!extra))return;
    const finish=index>=frames.length-1;
    const delay=finish?5000:spec.kind==="congress"?1000:spec.cadence==="month"?250:500;
    const timer=setTimeout(()=>{if(finish)setPlaying(false);else setIndex(i=>i+1);},delay);
    return()=>clearTimeout(timer);
  },[extra,frames.length,index,playing,spec]);
  const computed=useMemo(()=>spec.kind!=="network"?buildPlot(spec,index,selected,extra,disabled):null,
    [spec,index,selected,extra,disabled]);
  const jump=i=>{setPlaying(false);setIndex(i);};
  const play=()=>{if(!playing&&index===frames.length-1)setIndex(0);setPlaying(!playing);};
  const selectionLabel=spec.kind==="matrix"||spec.kind==="scatterFrame"||spec.kind==="congress"?"Choose chamber / metric":"Series / cohort";
  return <figure className="study-figure">
    <div className="native-selections">
      {options.length>0&&<label className="figure-selection">{selectionLabel}
        <select value={selected} onChange={e=>setOption(e.target.value)}>
          {options.map(value=><option key={value} value={value}>{value}</option>)}
        </select></label>}
      {spec.kind==="series"&&spec.columns?.length>1&&<fieldset className="gallery-series"><legend>Displayed series</legend>
        {spec.columns.map((col,i)=><label key={col}><input type="checkbox" checked={!disabled.includes(i)}
          onChange={()=>setDisabled(v=>v.includes(i)?v.filter(k=>k!==i):[...v,i])}/>{col}</label>)}</fieldset>}
    </div>
    <Controls frames={frames} index={index} jump={jump} play={play} playing={playing}/>
    <div className="plot-screen">
      {error?<p role="status">The selected term could not load.</p>:spec.kind==="network"?
        <EnterpriseFrame day={current??spec.frames[0]}/>:<FigureModel model={computed} title={figure.title} reset={selected}/>}
    </div>
    <figcaption>{figure.caption}</figcaption>
  </figure>;
}
function PlotEntry({figure,onSwitch}){
  const {body,error}=useJSON(figure.data?galleryPath(figure.data):null);
  return <article aria-label={figure.title} className="gallery-panel">
    <p className="eyebrow">{figure.group}</p><h3>{figure.title}</h3>
    {!figure.data?<><p>{figure.caption}</p><p className="hint" role="status">{figure.note}</p>
      {figure.related&&<button onClick={()=>onSwitch(figure.related)}>Open related native observations</button>}</>:
      error?<p role="status">The archived numerical records could not load. No image is substituted.</p>:
      body?<PlotExplorer key={figure.id} spec={body} figure={figure}/>:<p className="hint" role="status">Loading native plot data…</p>}
    <p><a href={usableLink(figure.source)} target="_blank" rel="noopener noreferrer">Original study evidence</a></p>
  </article>;
}
export default function Gallery(){
  const {body:manifest,error}=useJSON(galleryPath("index.json"));
  const [id,setId]=useState(null);
  if(error||(manifest&&manifest.version!==2))return <p className="hint" role="status">The native study register is unavailable. Research source links remain below.</p>;
  if(!manifest)return <p className="hint" role="status">Loading the study register…</p>;
  const figure=manifest.figures.find(record=>record.id===id)||manifest.figures[0];
  const groups=Map.groupBy(manifest.figures,record=>record.group);
  const native=manifest.figures.filter(record=>record.data).length;
  return <section className="gallery" aria-labelledby="figures-heading">
    <h2 id="figures-heading">Explore the figures</h2>
    <p>Explore documented records in the browser. The chart updates from the study’s data, not a saved image or video.</p>
    <label className="figure-selection">Study figure
      <select value={figure.id} onChange={e=>setId(e.target.value)}>
        {[...groups].map(([group,list])=><optgroup key={group} label={group}>
          {list.map(f=><option key={f.id} value={f.id}>{f.title}{!f.data?" (source only)":""}</option>)}</optgroup>)}
      </select>
    </label>
    <p className="gallery-count hint">{native} native views in {groups.size} study groups. Playback starts only when requested.</p>
    <PlotEntry key={figure.id} figure={figure} onSwitch={setId}/>
  </section>;
}
