import assert from "node:assert/strict";
import {readdirSync,readFileSync} from "node:fs";
import {DEFAULT_FIGURE,groupPath,viewPath} from "../src/civic-routes.mjs";
import {enterpriseDestination,enterpriseStudyIds,enterpriseWorkspaces} from "../src/cutover.mjs";
import {framesOf} from "../src/gallery-plots.mjs";

const dist=new URL("../dist/",import.meta.url);
const read=(path)=>JSON.parse(readFileSync(new URL(path,dist)));
const pathFor=(figure,plots={})=>viewPath({tab:"studies",figure,plots});
const docPath=(url)=>new URL(url,"https://example.invalid").pathname;
const built=(url)=>{
  const base=docPath(url).replace(/^\//,"");
  const file=new URL(base+"index.html",dist);
  assert.match(readFileSync(file,"utf8"),/<div id="root">/,url+": missing built HTML shell");
};

export function builtInventory(){
  const {version,figures}=read("gallery/index.json");
  assert.equal(version,2,"/gallery/index.json: unsupported manifest version");
  const byId=new Map(figures.map(figure=>[figure.id,figure]));
  assert.equal(byId.size,figures.length,"/gallery/index.json: duplicate figure identifiers");
  assert.ok(byId.has(DEFAULT_FIGURE),`Default figure ${DEFAULT_FIGURE} missing from built manifest`);
  const endpoints=new Map([["/gallery/index.json",{kind:"manifest"}]]);
  const routes=figures.map(figure=>({path:pathFor(figure.id),figure}));
  for(const figure of figures){
    if(!figure.data){assert.ok(figure.kind==="unavailable"&&figure.note,figure.id+": source-only reason is missing");continue;}
    assert.match(figure.data,/^data\/[a-z0-9-]+\.json$/,figure.id+": invalid build data path");
    assert.ok(!endpoints.has("/gallery/"+figure.data),figure.id+": duplicate endpoint");
    const spec=read("gallery/"+figure.data);
    assert.equal(spec.kind,figure.kind,figure.id+": model is not its declared kind");
    endpoints.set("/gallery/"+figure.data,{kind:figure.kind});
    if(spec.kind==="congress"){
      for(const key of framesOf(spec)){
        assert.match(String(key),/^\d+$/,figure.id+": invalid Congress term");
        const path=`/gallery/data/congress-${key}.json`;
        assert.ok(!endpoints.has(path),path+": duplicate Congress term");
        endpoints.set(path,{kind:"term",key});
      }
    }
  }
  const groups=[...Map.groupBy(figures,figure=>figure.group)].map(([name,members])=>({name,members,path:pathFor(groupPath(name))}));
  const sources=viewPath({tab:"sources"});
  const redirects=[
    "/enterprise/","/enterprises/",...enterpriseWorkspaces.map(name=>`/enterprises/${name}/`),
    ...enterpriseStudyIds.map(id=>`/studies/${id}/`),
  ].map(path=>({path,target:enterpriseDestination({pathname:path,search:"",hash:""})}));
  for(const {path} of [...routes,...groups,...redirects,{path:sources},{path:"/"},{path:"/studies/"}])built(path);
  assert.match(readFileSync(new URL("404.html",dist),"utf8"),/<div id="root">/,"Missing Pages 404 fallback");
  const files=readdirSync(new URL("gallery/data/",dist)).filter(name=>name.endsWith(".json")).sort();
  assert.deepEqual(files,[...endpoints.keys()].filter(path=>path.startsWith("/gallery/data/"))
    .map(path=>path.replace("/gallery/data/","")).sort(),"Built data directory differs from manifest + Congress term inventory");
  return {endpoints,routes,groups,sources,redirects,byId,pathFor};
}
