import {expect,test} from "@playwright/test";

test("civic groups and their plot links work on a fresh load",async({page,request})=>{
  const entry=await request.get("/studies/state-history/?frame=1776-07-04");
  expect(entry.status()).toBe(200);
  await page.goto("/studies/state-history/?frame=1776-07-04&speed=1.5");
  const chart=page.getByRole("img",{name:/Cross-state historical matrix data plot/});
  await expect(chart.locator(".heatmaplayer")).toBeAttached();
  await expect(chart).toHaveClass(/native-plot-square/);
  const bounds=await chart.boundingBox();
  expect(Math.abs(bounds.width-bounds.height)).toBeLessThan(2);
  await expect(page.getByRole("slider",{name:"Select recorded observation"})).toHaveAttribute("aria-valuetext","1776-07-04");
  await expect(page.getByRole("combobox",{name:"Playback speed"})).toHaveValue("1.5");
  await expect(page.getByRole("button",{name:"Next observation"}).locator("svg path")).toHaveAttribute("d","M10 5l7 7-7 7");
  await expect(page.getByRole("button",{name:"Play observations"}).locator("svg path")).toHaveAttribute("d","M8 5l12 7-12 7z");
  await page.getByRole("button",{name:"Next observation"}).click();
  await expect(page).not.toHaveURL(/frame=1776-07-04/);
  const nextBounds=await chart.boundingBox();
  expect(Math.abs(nextBounds.height-bounds.height)).toBeLessThan(1);
  expect(Math.abs(nextBounds.width-bounds.width)).toBeLessThan(1);
  await page.getByRole("combobox",{name:"Study figure"}).selectOption("all:Representation");
  await expect(page).toHaveURL(/\/studies\/group-representation\//);
  await expect(page.getByRole("region",{name:"All Representation plots",exact:true})).toBeVisible();
  await expect(page.locator(".gallery-grid article").first().getByRole("link",{name:"Open this plot"})).toBeVisible();
  await page.reload();
  await expect(page.getByRole("region",{name:"All Representation plots",exact:true})).toBeVisible();
  await page.evaluate(()=>document.body.dataset.studySession="current");
  await page.getByRole("link",{name:"Open this plot"}).first().click();
  await expect(page).not.toHaveURL(/group-representation/);
  await expect(page.locator("body")).toHaveAttribute("data-study-session","current");
  await expect(page.getByRole("button",{name:"Share"}).locator("svg")).toBeAttached();
});

test("Congress frame links update the same plot without a document navigation",async({page})=>{
  await page.goto("/studies/congresses/?frame=5");
  const slider=page.getByRole("slider",{name:"Select recorded observation"});
  await expect(slider).toHaveAttribute("aria-valuetext","5");
  const chart=page.getByTestId("native-study-plot");
  await expect(chart.locator(".main-svg").first()).toBeAttached();
  await chart.evaluate(node=>node.dataset.plotSession="current");
  const requests=[];
  page.on("request",request=>{
    if(request.isNavigationRequest()&&request.frame()===page.mainFrame())requests.push(request.url());
  });
  let release;
  const wait=new Promise(resolve=>{release=resolve;});
  await page.route("**/gallery/data/congress-6.json",async route=>{
    await wait;
    await route.continue();
  });
  try{
    await page.getByRole("button",{name:"Next observation"}).click();
    await expect(page).toHaveURL(/frame=6/);
    await expect(page.locator(".plot-screen")).toHaveAttribute("aria-busy","true");
    await expect(chart).toHaveAttribute("data-plot-session","current");
  }finally{release();}
  await expect(page.locator(".plot-screen")).toHaveAttribute("aria-busy","false");
  await expect(chart).toHaveAttribute("data-plot-session","current");
  await page.goBack();
  await expect(slider).toHaveAttribute("aria-valuetext","5");
  await expect(chart).toHaveAttribute("data-plot-session","current");
  expect(requests).toEqual([]);
});


test("Congress playback and chamber changes keep both axes fixed",async({page})=>{
  await page.goto("/studies/congresses/?frame=8&speed=2");
  const plot=page.getByTestId("native-study-plot");
  await expect(plot.locator(".main-svg").first()).toBeAttached();
  const ranges=()=>plot.evaluate(node=>[node._fullLayout.xaxis.range,node._fullLayout.yaxis.range]);
  const initial=await ranges();
  await expect(page.getByRole("checkbox",{name:"Auto-fit during playback"})).toHaveCount(0);
  await page.getByRole("button",{name:"Play observations"}).click();
  await expect(page).not.toHaveURL(/frame=8(?:&|$)/);
  await page.getByRole("button",{name:"Pause",exact:true}).click();
  await expect.poll(ranges).toEqual(initial);
  await page.getByRole("combobox",{name:"Choose chamber / metric"}).selectOption("Senate");
  await expect.poll(ranges).toEqual(initial);
});

test("the site header has one right-aligned Share action and Enterprise stays in the footer",async({page})=>{
  await page.goto("/");
  const header=page.getByRole("banner");
  const share=header.getByRole("button",{name:"Share",exact:true});
  await expect(share.locator("svg")).toBeVisible();
  await expect(page.getByRole("button",{name:"Share",exact:true})).toHaveCount(1);
  await expect(header.getByRole("link",{name:/Enterprise/})).toHaveCount(0);
  await expect(page.getByRole("contentinfo").getByRole("link",{name:"Enterprise",exact:true})).toHaveAttribute("href","https://enterprise.lavenvale.com/");
  const position=await share.boundingBox();
  const width=await page.evaluate(()=>window.innerWidth);
  expect(width-position.x-position.width).toBeLessThan(width*.12);
  await header.getByRole("link",{name:"Sources",exact:true}).click();
  await expect(header.getByRole("link",{name:"Sources",exact:true})).toHaveAttribute("aria-current","page");
  await expect(share).toBeVisible();
});
