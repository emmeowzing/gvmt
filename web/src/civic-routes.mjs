export const DEFAULT_FIGURE = "congresses";
const slug=/^[a-z0-9][a-z0-9-]{0,110}$/;
const plotKeys=["frame","option","hidden","fit","speed"];
const clean=(value)=>typeof value==="string"?value.slice(0,200):"";
export function groupPath(group){
  return "group-"+group.toLowerCase().normalize("NFKD").replace(/[\u0300-\u036f]/g,"").replace(/[^a-z0-9]+/g,"-").replace(/^-|-$/g,"");
}
export function figurePath(value){
  if(value?.startsWith("all:"))value=groupPath(value.slice(4));
  return slug.test(value??"")?value:DEFAULT_FIGURE;
}
export function civicState({pathname="/",search="",hash=""}){
  const path=pathname.split("/").filter(Boolean);
  const legacy=new URLSearchParams(hash.replace(/^#/,""));
  const query=path.length?new URLSearchParams(search):legacy;
  const tab=(path[0]??legacy.get("tab"))==="sources"?"sources":"studies";
  const figure=figurePath(path[1]??query.get("figure"));
  const state={tab,figure,plots:{}};
  if(/^\d{4}-\d{2}-\d{2}$/.test(query.get("day")??""))state.day=query.get("day");
  if(figure.startsWith("group-")){
    for(const [key,value] of query){
      const parts=/^p\.([a-z0-9][a-z0-9-]{0,110})\.([a-z]+)$/.exec(key);
      if(parts&&plotKeys.includes(parts[2]))(state.plots[parts[1]]??={})[parts[2]]=clean(value);
    }
  }else state.plots[figure]=Object.fromEntries(plotKeys.filter(key=>query.has(key)).map(key=>[key,clean(query.get(key))]));
  return state;
}
export function viewPath(state){
  const q=new URLSearchParams();
  const set=(key,value)=>{if(value!==undefined&&value!==null&&value!=="")q.set(key,String(value));};
  if(state.tab==="studies"){
    const id=figurePath(state.figure);
    set("day",state.day);
    if(id.startsWith("group-")){
      for(const plot of Object.keys(state.plots??{}).sort()){
        if(!slug.test(plot))continue;
        for(const key of plotKeys)set("p."+plot+"."+key,state.plots[plot]?.[key]);
      }
    }else for(const key of plotKeys)set(key,state.plots?.[id]?.[key]);
    return "/studies/"+id+"/"+(q.size?"?"+q.toString():"");
  }
  return state.tab==="sources"?"/sources/":"/";
}
export const playbackRate=(value)=>[.5,1,1.5,2].includes(Number(value))?Number(value):1;
export function recordedFrame(frames,view,day){
  const exact=frames.findIndex(value=>String(value)===view?.frame);
  if(exact!==-1)return exact;
  if(/^\d{4}-\d{2}-\d{2}$/.test(day??"")&&frames.every(value=>/^\d{4}-\d{2}-\d{2}$/.test(String(value)))){
    const next=frames.findIndex(value=>value>day);
    return next===-1?Math.max(0,frames.length-1):Math.max(0,next-1);
  }
  return Math.max(0,frames.length-1);
}
