import "./lavenvale-footer.css";
import React,{lazy,Suspense,useEffect,useRef,useState} from "react";
import {usableLink} from "./model.mjs";
import {enterpriseDestination} from "./cutover.mjs";
import PlotIcon from "./PlotIcon.jsx";
import {civicState,viewPath} from "./civic-routes.mjs";
import {studies,studyLinks} from "./studies.mjs";

const Gallery=lazy(()=>import("./Gallery.jsx"));
const repo="https://github.com/lavenvale/government";
function Link({url,children}){
  const link=usableLink(url);
  return link?<a href={link} target="_blank" rel="noopener noreferrer">{children}</a>:null;
}
function Library({state,setRoute,plotReset}){
  return <section className="library studies-library" id="main-content"><div className="study-copy"><p className="eyebrow">Civic atlas · United States</p><h1>Studies and figures</h1>
    <p>Explore the documented history of Congress, state representation, the economy, and the courts.</p></div>
    <Suspense fallback={<p className="study-copy hint" role="status">Loading study plots…</p>}><Gallery state={state} setRoute={setRoute} plotReset={plotReset}/></Suspense>
  </section>;
}
function Provenance(){
  return <section className="library" id="main-content"><p className="eyebrow">Evidence register</p><h1>Sources and boundaries</h1>
    <p>The research timeline begins in 1776; gaps in the source record are not zeroes. Each plot links to dated evidence and documents its coverage.</p>
    <div className="study-grid">{studies.map(x=><article className="study" key={x.title}><h2>{x.title}</h2><p>{x.description}</p><div className="links">{studyLinks[x.title]?.map(link=><Link key={link.label} url={link.url}>{link.label}</Link>)}<Link url={x.review}>Research review</Link></div></article>)}</div>
    <p className="hint">This website requests no automated access, indexing or AI reuse. Those signals do not block someone who can reach a public URL.</p>
  </section>;
}
export default function App(){
  const [state,setState]=useState(()=>civicState(location)),[shareStatus,setShareStatus]=useState("");
  const stateRef=useRef(state);
  const initialView=useRef({state,url:location.pathname+location.search+location.hash});
  const [plotReset,setPlotReset]=useState(0);
  const tab=state.tab;
  function setRoute(patch,replace=false){
    const current=stateRef.current;
    const next={...current,...(typeof patch==="function"?patch(current):patch)};
    const url=viewPath(next);
    if(location.pathname+location.search!==url||location.hash)history[replace?"replaceState":"pushState"]({},"",url);
    stateRef.current=next;setState(next);setShareStatus("");
  }
  function resetPlot(){
    const original=initialView.current;
    if(location.pathname+location.search+location.hash!==original.url)history.pushState({},"",original.url);
    stateRef.current=original.state;
    setState(original.state);
    setShareStatus("");
    setPlotReset(version=>version+1);
  }
  async function share(){
    try {
      const url=new URL(viewPath(stateRef.current),location.origin).href;
      if(navigator.share) await navigator.share({title:"Lavenvale Government",url});
      else { await navigator.clipboard.writeText(url);setShareStatus("Link copied"); }
    }catch(error){
      if(error.name!=="AbortError")setShareStatus("Could not share this view");
    }
  }
  useEffect(()=>{
    const restore=()=>{
      if(location.hash==="#main-content")return;
      const destination=enterpriseDestination(location);
      if(destination) location.replace(destination);
      else {const next=civicState(location);stateRef.current=next;setState(next);setShareStatus("");}
    };
    window.addEventListener("hashchange",restore);window.addEventListener("popstate",restore);
    return()=>{window.removeEventListener("hashchange",restore);window.removeEventListener("popstate",restore);};
  },[]);
  return <>
    <a className="skip" href="#main-content">Skip to content</a>
    <header className="lavenvale-header"><div className="lavenvale-header__inner"><div className="brand"><span className="brand-rule" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"><path d="M3 8h18L12 3 3 8Zm2 2v8m5-8v8m4-8v8m5-8v8M3 21h18M4 18h16"/></svg></span><div><p className="eyebrow">Lavenvale research</p>{tab==="studies"?<button type="button" className="wordmark wordmark-reset" title="Reset plot to its starting view" onClick={resetPlot}>Government</button>:<a className="wordmark" href="/">Government</a>}</div></div>
      <nav aria-label="Main views">
        <a href="/" aria-current={tab==="studies"?"page":undefined}>Studies</a>
        <a href="/sources/" aria-current={tab==="sources"?"page":undefined}>Sources</a>
      </nav>
      <div className="header-share"><PlotIcon name="share" label="Share" onClick={share}/>{shareStatus&&<span role="status" className="share-status">{shareStatus}</span>}</div>
    </div></header>
    <main>{tab==="sources"?<Provenance/>:<Library state={state} setRoute={setRoute} plotReset={plotReset}/>}</main>
    <footer className="lavenvale-footer"><div className="lavenvale-footer__inner">
      <div><a className="lavenvale-footer__brand" href="https://lavenvale.com/" aria-label="Lavenvale home"><img src={import.meta.env.BASE_URL+"lavenvale-organization-mark.png"} alt="" width="44" height="44" loading="lazy" decoding="async" />Lavenvale</a><p className="lavenvale-footer__tagline">Independent research and analysis</p></div>
      <div className="lavenvale-footer__properties" role="navigation" aria-label="Lavenvale sites"><strong>Explore Lavenvale</strong><div role="list"><span role="listitem"><a href="https://government.lavenvale.com/" aria-current="page">Government</a></span><span role="listitem"><a href="https://enterprise.lavenvale.com/">Enterprise</a></span><span role="listitem"><a href="https://kinship.lavenvale.com/">Kinship</a></span></div></div>
      <div className="lavenvale-footer__meta"><span>Government · A public-record research atlas</span><Link url={repo}>Government source</Link><a href="/openapi.json">OpenAPI</a><a className="github-footer" href={repo} aria-label="Government on GitHub" target="_blank" rel="noopener noreferrer"><svg aria-hidden="true" viewBox="0 0 98 96" width="23" height="23" fill="currentColor"><path d="M41.4395 69.3848C28.8066 67.8535 19.9062 58.7617 19.9062 46.9902C19.9062 42.2051 21.6289 37.0371 24.5 33.5918C23.2559 30.4336 23.4473 23.7344 24.8828 20.959C28.7109 20.4805 33.8789 22.4902 36.9414 25.2656C40.5781 24.1172 44.4062 23.543 49.0957 23.543C53.7852 23.543 57.6133 24.1172 61.0586 25.1699C64.0254 22.4902 69.2891 20.4805 73.1172 20.959C74.457 23.543 74.6484 30.2422 73.4043 33.4961C76.4668 37.1328 78.0937 42.0137 78.0937 46.9902C78.0937 58.7617 69.1934 67.6621 56.3691 69.2891C59.623 71.3945 61.8242 75.9883 61.8242 81.252L61.8242 91.2051C61.8242 94.0762 64.2168 95.7031 67.0879 94.5547C84.4102 87.9512 98 70.6289 98 49.1914C98 22.1074 75.9883 6.69539e-07 48.9043 4.309e-07C21.8203 1.92261e-07 -1.9479e-07 22.1074 -4.3343e-07 49.1914C-6.20631e-07 70.4375 13.4941 88.0469 31.6777 94.6504C34.2617 95.6074 36.75 93.8848 36.75 91.3008L36.75 83.6445C35.4102 84.2188 33.6875 84.6016 32.1562 84.6016C25.8398 84.6016 22.1074 81.1563 19.4277 74.7441C18.375 72.1602 17.2266 70.6289 15.0254 70.3418C13.877 70.2461 13.4941 69.7676 13.4941 69.1934C13.4941 68.0449 15.4082 67.1836 17.3223 67.1836C20.0977 67.1836 22.4902 68.9063 24.9785 72.4473C26.8926 75.2227 28.9023 76.4668 31.2949 76.4668C33.6875 76.4668 35.2187 75.6055 37.4199 73.4043C39.0469 71.7773 40.291 70.3418 41.4395 69.3848Z"/></svg></a></div>
    </div></footer>
  </>;
}
