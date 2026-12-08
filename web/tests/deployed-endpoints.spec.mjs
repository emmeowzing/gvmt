import {expect,test} from "@playwright/test";
import {builtInventory} from "./deployed-inventory.mjs";

const inventory=builtInventory();
const assertType=(response,type,path)=>{
  expect(response.status(),`${path}: expected the matching built asset, not a fallback`).toBe(200);
  expect(response.headers()["content-type"],`${path}: unexpected response type`).toContain(type);
};

test.describe("deployed endpoint inventory",()=>{
  test.describe.configure({mode:"parallel"});
  for(const [i,part] of Array.from({length:6},(_,i)=>inventory.routes.filter((_,j)=>j%6===i)).entries()){
    test(`every manifest plot has a direct route (${i+1}/6)`,async({page})=>{
      test.setTimeout(150000);
      for(const {path,figure} of part)await test.step(path,async()=>{
        const response=await page.goto(path);
        assertType(response,"text/html",path);
        const gallery=page.getByRole("region",{name:"Explore the figures"});
        await expect(gallery.getByRole("combobox",{name:"Study figure"}),path).toHaveValue(figure.id);
        const panel=gallery.getByRole("article",{name:figure.title,exact:true});
        await expect(panel.getByRole("heading",{name:figure.title,exact:true}),path).toBeVisible();
        await expect(panel.getByRole("link",{name:"Original study evidence"}),path).toHaveAttribute("href",figure.source);
        if(figure.data){
          const chart=panel.getByTestId("native-study-plot").locator(".main-svg").first();
          const empty=panel.getByText("No matching measured observations.",{exact:true});
          await expect(chart.or(empty),path+": native chart or explicit empty observation").toBeVisible();
          await expect(panel.getByText(/could not render|could not load/),path).toHaveCount(0);
        }else await expect(panel.getByText(figure.note,{exact:true}),path+": missing source-only rationale").toBeVisible();
      });
    });
  }

  test("manifest and every declared data endpoint return typed records",async({request})=>{
    test.setTimeout(120000);
    const work=[...inventory.endpoints].entries();
    // Keep browser API requests bounded independently of the Playwright worker count.
    await Promise.all(Array.from({length:4},async()=>{
      for(const [, [path,contract]] of work){
        const response=await request.get(path,{headers:{accept:"application/json"}});
        assertType(response,"application/json",path);
        const body=await response.json();
        if(contract.kind==="manifest"){
          expect(body.version,path).toBe(2);
          expect(body.figures.map(figure=>figure.id),path).toEqual([...inventory.byId.keys()]);
        }else if(contract.kind==="term"){
          expect(body.key,path).toBe(contract.key);
          for(const chamber of ["House","Senate"]){
            expect(body.chambers[chamber].meta.eligible,path+" "+chamber).toBe(body.chambers[chamber].points.length);
            expect(body.chambers[chamber].points.length,path+" "+chamber).toBeGreaterThan(0);
            expect(body.chambers[chamber].points.every(point=>Number.isFinite(point[2])&&Number.isFinite(point[3])),path+" coordinates").toBe(true);
          }
        }else expect(body.kind,path).toBe(contract.kind);
        await response.dispose();
      }
    }));
  });

  test("group routes, directory and source routes render their own content",async({page})=>{
    test.setTimeout(90000);
    for(const {path,name,members} of inventory.groups)await test.step(path,async()=>{
      assertType(await page.goto(path),"text/html",path);
      const grid=page.getByRole("region",{name:"All "+name+" plots"});
      await expect(grid).toBeVisible();
      await expect(grid.getByRole("article")).toHaveCount(members.length);
      for(const member of members)await expect(grid.getByRole("heading",{name:member.title,exact:true})).toBeAttached();
    });
    for(const path of ["/","/studies/"]){
      assertType(await page.goto(path),"text/html",path);
      await expect(page.getByRole("heading",{name:"Studies and figures"}),path).toBeVisible();
    }
    assertType(await page.goto(inventory.sources),"text/html",inventory.sources);
    await expect(page.getByRole("heading",{name:"Sources and boundaries"})).toBeVisible();
    await expect(page.getByRole("region",{name:"Explore the figures"})).toHaveCount(0);
  });

  test("canonical and legacy deep links preserve a real Congress frame and chamber",async({page})=>{
    const state={congresses:{frame:"8",option:"Senate",speed:"2"}};
    for(const path of [inventory.pathFor("congresses",state),"/#tab=studies&figure=congresses&frame=8&option=Senate&speed=2"]){
      assertType(await page.goto(path),"text/html",path);
      const article=page.getByRole("article",{name:/Roll calls by Congress/});
      await expect(article.getByRole("slider"),path).toHaveAttribute("aria-valuetext","8");
      await expect(article.getByRole("combobox",{name:"Choose chamber / metric"}),path).toHaveValue("Senate");
      await expect(article.getByText("Eligible members",{exact:true}),path).toBeVisible();
      const chart=article.getByTestId("native-study-plot");
      await expect(chart.locator(".main-svg").first(),path+": plot did not render").toBeVisible();
      const [plot,viewport]=await Promise.all([chart.boundingBox(),page.evaluate(()=>({
        width:window.innerWidth,pageWidth:document.documentElement.scrollWidth,
      }))]);
      expect(plot?.width??0,path+": expected a usable plot width").toBeGreaterThan(200);
      expect(plot?.width??0,path+": plot exceeds viewport").toBeLessThanOrEqual(viewport.width+1);
      expect(viewport.pageWidth,path+": page overflows viewport horizontally").toBeLessThanOrEqual(viewport.width+1);
    }
  });

  test("all declared legacy redirects preserve their real destination",async({page})=>{
    await page.route("https://enterprise.lavenvale.com/**",route=>route.fulfill({status:200,body:"Enterprise redirect observed"}));
    for(const {path,target} of inventory.redirects){
      await test.step(path,async()=>{
        await page.goto(path).catch(error=>{
          if(!/ERR_ABORTED|NS_BINDING_ABORTED/.test(String(error)))throw error;
        });
        await expect(page,`${path}: redirect landed on the wrong property`).toHaveURL(target);
      });
    }
  });

  test("missing routes and JSON have distinct, non-successful responses",async({page,request})=>{
    const pagePath="/studies/not-a-declared-civic-route/";
    const navigation=await page.goto(pagePath);
    expect(navigation.status(),pagePath+": expected real Pages 404, not a 200 SPA fallback").toBe(404);
    expect(navigation.headers()["content-type"]).toContain("text/html");
    const dataPath="/gallery/data/not-a-declared-civic-dataset.json";
    const data=await request.get(dataPath,{headers:{accept:"application/json"}});
    expect(data.status(),dataPath).toBe(404);
    expect(data.headers()["content-type"]).toContain("text/plain");
    expect(await data.text()).toContain(dataPath);
  });
});
