import {expect,test} from "@playwright/test";
import {builtInventory} from "./deployed-inventory.mjs";
import {framesOf,optionsOf} from "../src/gallery-plots.mjs";

const origin="https://government.lavenvale.com";
const inventory=builtInventory();
const requestPath=(path)=>new URL(path,origin).pathname;

test("publishes an allowlisted static OpenAPI with real local GET operations and links",async({request})=>{
  const response=await request.get("/openapi.json");
  expect(response.status()).toBe(200);
  expect(response.headers()["content-type"]).toContain("application/json");
  const spec=await response.json();
  expect(spec.openapi).toBe("3.1.0");
  expect(spec.servers).toEqual([{url:origin}]);
  const approved=new Set(["/","/sources/","/openapi.json","/sitemap.xml",...inventory.endpoints.keys(),
    ...inventory.groups.map(({path})=>path),...inventory.routes.map(({path})=>path)]);
  expect(Object.keys(spec.paths).sort()).toEqual([...approved].sort());
  const ids=new Set();
  const links=[];
  for(const [path,item] of Object.entries(spec.paths)){
    expect(path).toBe(requestPath(path));
    expect(path).not.toMatch(/private|\/assets\/|\/data\/.*\/(?:raw|original)\/|enterprises\/|[?#{}]/);
    expect(Object.keys(item),path).toEqual(["get"]);
    const get=item.get;
    expect(get.operationId,path).toMatch(/^government_read_[a-z0-9_]+$/);
    expect(ids.has(get.operationId),path).toBe(false);
    ids.add(get.operationId);
    expect(get.parameters,path+": no server-side filtering is offered").toBeUndefined();
    expect(get.responses["200"].description,path).toContain("static");
    expect(get.responses["404"]?.description,path).toBeTruthy();
    for(const jump of Object.values(get.responses["200"].links??{}))links.push(jump.operationId);
  }
  for(const id of links)expect(ids.has(id),id).toBe(true);
  const refs=JSON.stringify(spec).matchAll(/"\$ref":"([^"]+)"/g);
  for(const [,ref] of refs){
    expect(ref).toMatch(/^#\/components\/schemas\//);
    expect(spec.components.schemas[ref.split("/").at(-1)]).toBeDefined();
  }
});

test("traverses catalog → plotted data → one Congress term and reads the exact browser controls",async({request})=>{
  const contract=(await (await request.get("/openapi.json")).json());
  const traversal=contract["x-lavenvale-traversal"];
  expect(traversal.figuresPointer).toBe("/figures");
  const catalog=await (await request.get(traversal.catalog)).json();
  const record=catalog.figures.find(figure=>figure.id==="congresses");
  const entry=traversal.figures[record.id];
  const input=new URL(traversal.dataBase+record.data,origin);
  expect(entry.data).toBe(input.pathname);
  const normalized=(await (await request.get(entry.data)).json());
  expect(normalized.kind).toBe(record.kind);
  const view=contract.paths[entry.page].get;
  const controls=view["x-lavenvale-view-state"];
  expect(view.description).toContain("client-side display state only");
  expect(view.responses["200"].links.normalizedChartInput.operationId).toBe(contract.paths[entry.data].get.operationId);
  expect(controls.frame.enum).toEqual(framesOf(normalized).map(String));
  expect(controls.frame.default).toBe(String(framesOf(normalized).at(-1)));
  expect(controls.option.enum).toEqual(optionsOf(normalized,0));
  expect(controls.option.default).toBe("House");
  expect(controls.speed).toMatchObject({default:"1",enum:["0.5","1","1.5","2"]});
  expect(controls.fit).toBeUndefined();
  const termHref=entry.frameInputs["8"];
  expect(termHref).toBe(view["x-lavenvale-frame-inputs"]["8"]);
  const term=await (await request.get(termHref)).json();
  expect(term.key).toBe("8");
  expect(contract.paths[termHref].get.responses["200"].content["application/json"].schema.properties.key.const).toBe(term.key);
  expect(term.chambers.Senate.points.length).toBeGreaterThan(0);
  expect(contract.paths[termHref].get.responses["200"].links.plotMetadata.operationId).toBe(contract.paths[entry.data].get.operationId);
  for(const figure of catalog.figures.filter(figure=>!figure.data))
    expect(traversal.figures[figure.id].data).toBeNull();
});

test("OpenAPI is linked in the Government footer",async({page})=>{
  await page.goto("/");
  const footer=page.getByRole("contentinfo");
  await expect(footer.getByRole("link",{name:"OpenAPI",exact:true})).toHaveAttribute("href","/openapi.json");
});
