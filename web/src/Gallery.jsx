import React,{useEffect,useRef,useState} from "react";
import {usableLink} from "./model.mjs";
import "./gallery.css";

const url=(file)=>import.meta.env.BASE_URL+"gallery/"+file;
const display=(n)=>n==null?"Not reported":new Intl.NumberFormat("en-US",{maximumFractionDigits:6}).format(n);

function frameAt(starts, ms){
  let left=0,right=starts.length;
  while(left+1<right){const mid=Math.floor((left+right)/2);if(starts[mid]<=ms)left=mid;else right=mid;}
  return left;
}
function FrameSlider({index,count,label,title,onChange}){
  return <label className="gallery-range"><span>{title} <strong>{label}</strong></span>
    <input type="range" aria-label={title} aria-valuetext={label} min={0} max={count-1} step={1}
      value={index} onChange={e=>onChange(Number(e.target.value))}/>
    <span className="hint">Use arrow keys for one step, or Home and End for the first and last.</span>
  </label>;
}
function Animation({figure}){
  const {title,caption,starts,span,labels,media,poster}=figure;
  const video=useRef(null),pending=useRef(null),wantsPlay=useRef(false);
  const [index,setIndex]=useState(0),[loaded,setLoaded]=useState(false),[playing,setPlaying]=useState(false),[error,setError]=useState(false);
  const marked=labels[index],label=marked||"Frame "+(index+1)+" of "+starts.length;
  const seek=(i)=>{
    const next=Math.max(0,Math.min(starts.length-1,i));
    const player=video.current; setIndex(next); wantsPlay.current=false;
    if(!player||player.readyState<1){pending.current=next;setLoaded(true);return;}
    player.pause();
    player.currentTime=(starts[next]+1)/1000;
  };
  const play=()=>{
    const player=video.current;
    if(player&&!player.paused){player.pause();return;}
    wantsPlay.current=true;
    if(!player||player.readyState<1){setLoaded(true);return;}
    if(player.ended)player.currentTime=0;
    player.play().catch(()=>{setPlaying(false);});
  };
  const ready=()=>{
    const player=video.current;if(!player)return;
    if(pending.current!==null){player.currentTime=(starts[pending.current]+1)/1000;pending.current=null;}
    if(wantsPlay.current)player.play().catch(()=>setPlaying(false));
  };
  return <figure className="study-figure">
    <div className="plot-screen">
      {loaded&&!error?<video ref={video} src={url(media)} poster={url(poster)}
        preload="metadata" playsInline muted aria-label={title+" figure playback"}
        onLoadedMetadata={ready} onError={()=>{setError(true);setPlaying(false);}}
        onPlay={()=>setPlaying(true)} onPause={()=>setPlaying(false)}
        onEnded={()=>{setPlaying(false);setIndex(starts.length-1);}}
        onTimeUpdate={()=>setIndex(frameAt(starts,(video.current?.currentTime||0)*1000+.01))}/>
        :<img src={url(poster)} alt={title+": first source frame"} decoding="async"/>}
    </div>
    <figcaption>{caption}</figcaption>
    {error?<p className="hint" role="status">Playback could not load. The first figure and original source remain available.</p>:<>
      <div className="gallery-controls" aria-label={title+" playback controls"}>
        <button className="action" onClick={play}>{playing?"Pause":loaded?"Play":"Play animation"}</button>
        <button className="quiet" onClick={()=>seek(index-1)} disabled={index===0}>Previous frame</button>
        <button className="quiet" onClick={()=>seek(index+1)} disabled={index===starts.length-1}>Next frame</button>
        <button className="quiet" onClick={()=>seek(0)}>Restart</button>
        <span className="hint">{starts.length.toLocaleString("en-US")} recorded frames · {(span/1000).toLocaleString("en-US")} s</span>
      </div>
      <FrameSlider index={index} count={starts.length} label={label} title="Select recorded frame" onChange={seek}/>
      {marked&&<output className="hint">Frame {index+1} of {starts.length.toLocaleString("en-US")}</output>}
    </>}
  </figure>;
}
function DataPlot({figure}){
  const {observations,columns,title,caption,xLabel}=figure;
  const [index,setIndex]=useState(observations.length-1),[series,setSeries]=useState(()=>columns.map(()=>true)),[playing,setPlaying]=useState(false);
  const [hover,setHover]=useState(null);
  useEffect(()=>{
    if(!playing)return;
    if(index>=observations.length-1){setPlaying(false);return;}
    const timeout=setTimeout(()=>setIndex(index+1),500);
    return()=>clearTimeout(timeout);
  },[index,playing,observations.length]);
  const palettes=["var(--chart-pe)","var(--chart-revenue)","var(--chart-profit)"];
  const values=observations.flatMap(r=>r.slice(1)).filter(v=>v!==null);
  const min=Math.min(0,...values),max=Math.max(0,...values);
  const xMin=observations[0][0],xMax=observations.at(-1)[0];
  const x=(year)=>72+(year-xMin)/(xMax-xMin)*642;
  const y=(value)=>266-(value-min)/(max-min||1)*236;
  const row=observations[hover??index],active=observations[index];
  const labels=[0,.25,.5,.75,1].map(n=>min+n*(max-min));
  const years=[...new Set([xMin,Math.floor(xMin+(xMax-xMin)/3),Math.floor(xMin+(xMax-xMin)*2/3),xMax])];
  const selection=(i)=>{setPlaying(false);setHover(null);setIndex(i);};
  const play=()=>{if(!playing&&index===observations.length-1)setIndex(0);setPlaying(!playing);};
  return <figure className="study-figure">
    <fieldset className="gallery-series"><legend>Displayed series</legend>
      {columns.map((col,i)=><label key={col}><input type="checkbox" checked={series[i]}
        onChange={()=>setSeries(series.map((current,j)=>i===j?!current:current))}/>
        <i className="gallery-dot" style={{background:palettes[i]}}/>{col}</label>)}</fieldset>
    <svg className="data-plot" viewBox="0 0 746 309" role="img" aria-label={title+". Exact selected values are available below the figure."}>
      <title>{title}</title>
      {labels.map((v,i)=><g key={i}><line x1="69" x2="718" y1={y(v)} y2={y(v)} stroke="var(--line)"/><text x="64" y={y(v)+5} textAnchor="end">{display(Number(v.toFixed(3)))}</text></g>)}
      {years.map(year=><text x={x(year)} y="292" textAnchor="middle" key={year}>{year}</text>)}
      <line x1={x(active[0])} x2={x(active[0])} y1="22" y2="270" stroke="var(--chart-relationships)" strokeDasharray="4 4"/>
      {observations.map((obs,i)=>obs.slice(1).map((v,j)=>!series[j]||v===null?null:
        <circle key={i+":"+j} cx={x(obs[0])} cy={y(v)}
          r={i===index?6:3.4} fill={i===index?"white":palettes[j]} stroke={palettes[j]}
          strokeWidth={i===index?2.2:1} onMouseEnter={()=>setHover(i)} onMouseLeave={()=>setHover(null)}
          onClick={()=>selection(i)}><title>{obs[0]} · {columns[j]}: {display(v)}</title></circle>))}
    </svg>
    <figcaption>{caption} The axes use recorded {xLabel} and reported values. Markers are individual observations.</figcaption>
    <div className="gallery-controls"><button className="action" onClick={play}>{playing?"Pause":"Play observations"}</button>
      <button className="quiet" disabled={!index} onClick={()=>selection(index-1)}>Previous observation</button>
      <button className="quiet" disabled={index===observations.length-1} onClick={()=>selection(index+1)}>Next observation</button>
    </div>
    <FrameSlider index={index} count={observations.length} label={String(active[0])} title={"Select observed "+xLabel} onChange={selection}/>
    <dl className="gallery-values" aria-label={"Exact values for "+row[0]}><dt>Observed {row[0]}</dt><dd></dd>
      {columns.map((col,i)=>series[i]&&<React.Fragment key={col}><dt>{col}</dt><dd>{display(row[i+1])}</dd></React.Fragment>)}</dl>
  </figure>;
}
function Snapshot({figure}){
  const palettes=["var(--chart-pe)","var(--chart-revenue)","var(--chart-profit)"];
  return <figure className="study-figure"><div className="snapshot-plot" role="group" aria-label="Authorized seats by chamber">
    <p className="hint">Snapshot as of {figure.asOf}</p>
    {figure.chambers.map(chamber=><section key={chamber.name}><h4>{chamber.name} · {chamber.authorized} authorized seats</h4>
      <div className="snapshot-bar" aria-hidden="true">{chamber.series.map(([label,n],i)=>
        <span key={label} style={{width:100*n/chamber.authorized+"%",background:palettes[i]}}/>)}</div>
      <dl className="gallery-values">{chamber.series.map(([label,n],i)=>
        <React.Fragment key={label}><dt><i className="gallery-dot" style={{background:palettes[i]}}/> {label}</dt><dd>{n}</dd></React.Fragment>)}</dl>
    </section>)}
  </div><figcaption>{figure.caption} <span className="hint">Static snapshot.</span></figcaption></figure>;
}
function Still({figure}){
  return <figure className="study-figure"><div className="plot-screen">
    <img src={url(figure.media)} alt={figure.title+": documented study plot"} decoding="async"/>
  </div><figcaption>{figure.caption} <span className="hint">Static figure.</span></figcaption></figure>;
}
export default function Gallery(){
  const [manifest,setManifest]=useState(null),[error,setError]=useState(false),[id,setId]=useState(null);
  useEffect(()=>{
    const controller=new AbortController();
    fetch(url("index.json"),{signal:controller.signal}).then(r=>{
      if(!r.ok)throw new Error("Could not load the study register");
      return r.json();
    }).then(items=>{
      if(items.version!==1||!Array.isArray(items.figures)||!items.figures.length)throw new Error("Invalid study register");
      setManifest(items);
      setId(items.figures[0].id);
    }).catch(err=>{if(err.name!=="AbortError")setError(true);});
    return()=>controller.abort();
  },[]);
  if(error)return <p className="hint" role="status">The local plot bundle is unavailable. The citation links below remain available.</p>;
  if(!manifest)return <p className="hint" role="status">Loading the plot register…</p>;
  const figure=manifest.figures.find(record=>record.id===id)||manifest.figures[0];
  const groups=Map.groupBy(manifest.figures,record=>record.group);
  return <section className="gallery" aria-labelledby="figures-heading">
    <h2 id="figures-heading">Explore the figures</h2>
    <p>Choose a study and move through documented observations, or read its static figure if it is a snapshot.</p>
    <label className="figure-selection">Study figure
      <select value={figure.id} onChange={e=>setId(e.target.value)}>
        {[...groups].map(([group,list])=><optgroup key={group} label={group}>
          {list.map(f=><option key={f.id} value={f.id}>{f.title}</option>)}</optgroup>)}
      </select>
    </label>
    <p className="gallery-count hint">{manifest.figures.length} figures in {groups.size} study groups. Playback starts only when requested.</p>
    <article aria-label={figure.title} className="gallery-panel" key={figure.id}>
      <p className="eyebrow">{figure.group}</p><h3>{figure.title}</h3>
      {figure.kind==="animation"?<Animation figure={figure}/>:figure.kind==="data"?<DataPlot figure={figure}/>:figure.kind==="snapshot"?<Snapshot figure={figure}/>:<Still figure={figure}/>}
      <p><a href={usableLink(figure.source)} target="_blank" rel="noopener noreferrer">Original source and study evidence</a></p>
    </article>
  </section>;
}
