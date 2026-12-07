import {expect,test} from "@playwright/test";
test("studies draw from native records, never image or video assets",async({page})=>{
  const seen=[];
  page.on("request",r=>seen.push(r.url()));
  await page.goto("/#tab=studies");
  await expect(page.getByRole("heading",{name:"Explore the figures"})).toBeVisible();
  const gallery=page.getByRole("region",{name:"Explore the figures"});
  const selector=gallery.getByRole("combobox",{name:"Study figure"});
  await expect(selector.locator("option[value=enterprises-monthly]")).toHaveCount(0);
  expect(seen.some(url=>new URL(url).pathname.startsWith("/data/"))).toBe(false);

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
  expect(seen.filter(u=>new URL(u).pathname!=="/lavenvale-organization-mark.png").some(u=>/\.(png|gif|mp4|webm|svg)(\?|$)/.test(u))).toBe(false);
  await expect(page.getByRole("contentinfo").getByRole("navigation",{name:"Lavenvale sites"}).getByRole("link",{name:"Enterprise"})).toHaveAttribute("href","https://enterprise.lavenvale.com/");
});


test("civic sources stay local and corporate bookmarks move to Enterprise",async({page})=>{
  await page.route("https://enterprise.lavenvale.com/**",r=>r.fulfill({body:"Enterprise handoff"}));
  await page.goto("/sources/");
  await expect(page.getByRole("heading",{name:"Sources and boundaries"})).toBeVisible();
  await page.goto("/#tab=enterprises&day=1900-01-01&entity=standard-oil");
  await expect(page).toHaveURL("https://enterprise.lavenvale.com/enterprises/network/?day=1900-01-01&entity=standard-oil");
  await page.goto("/studies/enterprise-firms/?frame=2020");
  await expect(page).toHaveURL("https://enterprise.lavenvale.com/studies/enterprise-firms/?frame=2020");
});

test("playback and study selection use shared sizes",async({page})=>{
  await page.goto("/");
  const gallery=page.locator(".gallery");
  const selector=gallery.locator("select").first();
  const play=gallery.locator(".gallery-controls button").first();
  await expect(selector).toBeVisible();
  await expect(play).toBeVisible();
  const size=await selector.evaluate(el=>getComputedStyle(el).fontSize);
  expect(size).toBe("16px");
  expect(await play.evaluate(el=>getComputedStyle(el).fontSize)).toBe(size);
  const coarse=await page.evaluate(()=>matchMedia("(pointer: coarse), (max-width: 680px)").matches);
  expect((await play.boundingBox()).height).toBeGreaterThanOrEqual(coarse?44:32);
});
