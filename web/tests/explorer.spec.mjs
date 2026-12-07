import {expect,test} from "@playwright/test";
import {readFileSync} from "node:fs";
import {populationAt} from "../src/model.mjs";
const archive=JSON.parse(readFileSync(new URL("../public/data/archive.json",import.meta.url)));
const population=JSON.parse(readFileSync(new URL("../public/data/enterprise-population.json",import.meta.url)));
const latestSec=populationAt(population,archive.cutoff,"sec").toLocaleString("en-US");
test("latest, early archive, dated selections, and sources use the deployed entry point",async({page,request})=>{
  const errors=[];page.on("pageerror",e=>errors.push(e.message));
  await page.goto("/#tab=enterprises");
  await expect(page.getByRole("heading",{level:1,name:"Enterprise lineages"})).toBeVisible();
  await expect(page.getByLabel("Timeline position")).toHaveAttribute("min","0");
  await expect(page.locator("#date")).toHaveAttribute("min","1776-01-01");
  await expect(page.locator("#date")).toHaveValue(archive.cutoff);
  await expect(page.getByTestId("count-sec")).toHaveText(latestSec);
  await expect(page.locator(".js-plotly-plot .main-svg").first()).toBeAttached();
  await expect.poll(async()=>await page.evaluate(()=>{
    const rects=[...document.querySelectorAll(".scatterlayer .textpoint text")].filter(e=>getComputedStyle(e).visibility==="visible")
      .map(e=>e.getBoundingClientRect());
    return rects.length>4&&!rects.some((a,i)=>rects.slice(i+1).some(b=>a.left<b.right&&a.right>b.left&&a.top<b.bottom&&a.bottom>b.top));
  })).toBeTruthy();
  const widths=await page.evaluate(()=>[document.documentElement.scrollWidth,window.innerWidth]);
  expect(widths[0]).toBeLessThanOrEqual(widths[1]);
  await expect(page.getByRole("button",{name:"Fit graph"})).toBeVisible();
  await page.getByRole("button",{name:"Fit graph"}).click();
  await page.locator("#date").fill("1901-12-31");
  await expect(page.getByTestId("count-yale")).toHaveText(/^[1-9][\d,]*$/);
  await page.getByRole("searchbox",{name:"Search enterprises"}).fill("Carnegie");
  await page.getByRole("button",{name:/Carnegie Steel/}).click();
  const details=page.getByRole("region",{name:"Enterprise evidence"});
  await expect(details.getByRole("heading",{name:/Carnegie Steel/})).toBeVisible();
  await details.getByRole("button",{name:"Connections"}).click();
  await expect(details.getByRole("link",{name:"Original source"}).first()).toHaveAttribute("href",/^https:\/\//);
  const pageUrl=page.url();
  await page.reload();
  await expect(page.getByRole("searchbox",{name:"Search enterprises"})).toHaveValue("Carnegie");
  expect(page.url()).toBe(pageUrl);
  await page.getByRole("link",{name:"Sources",exact:true}).click();
  await expect(page.getByRole("heading",{name:"Sources and boundaries"})).toBeVisible();
  await page.goBack();
  await expect(page.getByRole("searchbox",{name:"Search enterprises"})).toHaveValue("Carnegie");
  await page.getByRole("link",{name:"Studies",exact:true}).click();
  await expect(page.getByRole("combobox",{name:"Study figure"})).toBeVisible();
  await expect(page.getByRole("link",{name:"Monthly animation"})).toHaveCount(0);
  const robot=await request.get("/robots.txt");
  expect(robot.ok()).toBeTruthy();
  expect(await robot.text()).toContain("Disallow: /");
  expect(await robot.text()).toContain("ai-input=no");
  const spans=await page.evaluate(()=>[document.documentElement.scrollWidth,window.innerWidth]);
  expect(spans[0]).toBeLessThanOrEqual(spans[1]);
  expect(errors).toEqual([]);
});

test("monthly and yearly change the same date-driven graph; calendar gap stays visible",async({page})=>{
  await page.goto("/#tab=enterprises&day=1776-01-01&cadence=month");
  await expect(page.getByTestId("count-yale")).toHaveText("Outside coverage");
  await page.getByRole("button",{name:"Play",exact:true}).click();
  await expect.poll(async()=>await page.locator("#date").inputValue()).not.toBe("1776-01-01");
  await page.getByRole("button",{name:"Pause"}).click();
  await page.locator("#date").fill("1925-12-31");
  await expect(page.getByTestId("count-yale")).toHaveText(/^[1-9][\d,]*$/);
  await page.getByRole("button",{name:"Yearly"}).click();
  await page.getByRole("button",{name:"Play",exact:true}).click();
  await expect(page.getByTestId("count-yale")).toHaveText("Outside coverage");
  await page.getByRole("button",{name:"Pause"}).click();
  await page.getByRole("button",{name:"Latest",exact:true}).click();
  await expect(page.locator("#date")).toHaveValue(archive.cutoff);
  await expect(page.getByTestId("count-sec")).toHaveText(latestSec);
});

test("studies draw from native records, never image or video assets",async({page})=>{
  const seen=[];
  page.on("request",r=>seen.push(r.url()));
  await page.goto("/#tab=studies");
  await expect(page.getByRole("heading",{name:"Explore the figures"})).toBeVisible();
  const gallery=page.getByRole("region",{name:"Explore the figures"});
  const selector=gallery.getByRole("combobox",{name:"Study figure"});
  await expect(selector).toHaveValue("congresses");
  await selector.selectOption("enterprises-annual");
  await expect(gallery.getByTestId("network-plot").locator(".main-svg").first()).toBeAttached();
  await selector.selectOption("enterprises-monthly");
  const slider=gallery.getByRole("slider",{name:"Select recorded observation"});
  await expect(slider).toHaveAttribute("aria-valuetext",archive.cutoff);
  await slider.focus();await slider.press("Home");
  await expect(slider).toHaveAttribute("aria-valuetext","1776-01-31");
  await slider.press("ArrowRight");
  await expect(slider).toHaveAttribute("aria-valuetext","1776-02-29");

  await selector.selectOption("congresses");
  await expect(gallery.getByRole("slider")).toHaveAttribute("aria-valuetext","119");
  await gallery.getByRole("combobox",{name:"Choose chamber / metric"}).selectOption("Senate");
  await expect(gallery.getByRole("img",{name:/Roll calls by Congress data plot/}).locator(".main-svg").first()).toBeAttached();
  await expect(gallery.locator(".gallery-values").getByText("Eligible members")).toBeVisible();

  await selector.selectOption("state-history");
  await expect(gallery.getByRole("img",{name:/Cross-state historical matrix data plot/}).locator(".heatmaplayer")).toBeAttached();
  await gallery.getByRole("slider").focus();
  await gallery.getByRole("slider").press("Home");
  await expect(gallery.getByRole("slider")).toHaveAttribute("aria-valuetext","1776-07-04");
  await expect(gallery.getByText(/Gold: missing records/)).toBeVisible();

  await selector.selectOption("gdp-correlation");
  await expect(gallery.getByRole("img",{name:/Annual correlation observations data plot/}).locator(".main-svg").first()).toBeAttached();
  await gallery.getByRole("checkbox",{name:"U.S. House seats"}).uncheck();
  await expect(gallery.locator(".gallery-values").getByText("U.S. House seats")).toHaveCount(0);

  await selector.selectOption("committees-wy");
  await expect(gallery.getByRole("img",{name:/WY committee membership data plot/}).locator(".barlayer")).toBeAttached();
  await expect(gallery.getByRole("link",{name:"Pinned committee inputs"})).toHaveAttribute("href",/^https:\/\/github\.com\/openstates\//);
  await expect(gallery.getByRole("link",{name:"Original study evidence"})).toHaveAttribute("href",/^https:\/\/github\.com\/lavenvale\/government\/blob\/[0-9a-f]{40}\//);

  await selector.selectOption("federal-current");
  await expect(gallery.getByText(/No compatible normalized plot data/)).toBeVisible();
  await expect(gallery.locator("img,video,canvas")).toHaveCount(0);
  expect(seen.some(u=>/\.(png|gif|mp4|webm|svg)(\?|$)/.test(u))).toBe(false);
});

test("the unqualified homepage leads with civic records; enterprises and legacy links remain reachable",async({page})=>{
  const requested=[];
  page.on("request",request=>requested.push(new URL(request.url()).pathname));
  await page.goto("/");
  await expect(page.getByRole("heading",{level:1,name:"U.S. Government Atlas"})).toBeVisible();
  await expect(page.getByRole("navigation").getByRole("link",{name:"Overview"})).toHaveAttribute("aria-current","page");
  await expect(page.getByRole("heading",{name:/Congress \d+: recorded roll calls/})).toBeVisible();
  await expect(page.getByRole("heading",{name:"Explore civic records"})).toBeVisible();
  await expect(page.getByRole("link",{name:"State representation"})).toHaveAttribute("href","/studies/state-history/");
  await expect(page.getByTestId("network-plot")).toHaveCount(0);
  expect(requested).not.toContain("/data/archive.json");
  expect(requested).not.toContain("/data/enterprise-population.json");
  const widths=await page.evaluate(()=>[document.documentElement.scrollWidth,window.innerWidth]);
  expect(widths[0]).toBeLessThanOrEqual(widths[1]);
  await page.getByRole("navigation").getByRole("link",{name:"Enterprises"}).click();
  await expect(page.getByRole("heading",{level:1,name:"Enterprise lineages"})).toBeVisible();
  expect(page.url()).toContain("/enterprises/network/");
  await page.goBack();
  await expect(page.getByRole("heading",{level:1,name:"U.S. Government Atlas"})).toBeVisible();
  await page.getByRole("link",{name:"State representation"}).click();
  await expect(page.getByRole("heading",{level:1,name:"Studies and figures"})).toBeVisible();
  expect(page.url()).toContain("/studies/state-history/");
  await expect(page.getByRole("combobox",{name:"Study figure"})).toHaveValue("state-history");
  await page.getByRole("banner").getByRole("link",{name:"Government"}).click();
  await expect(page.getByRole("heading",{level:1,name:"U.S. Government Atlas"})).toBeVisible();
});
