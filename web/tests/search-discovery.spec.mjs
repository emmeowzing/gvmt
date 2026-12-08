import {expect,test} from "@playwright/test";
import {builtInventory} from "./deployed-inventory.mjs";

const origin="https://government.lavenvale.com";
const inventory=builtInventory();

test.describe("published search discovery without JavaScript",()=>{
  test.use({javaScriptEnabled:false});

  test("publishes crawlable civic routes and keeps raw assets and legacy aliases out of sitemap",async({request})=>{
    const robots=await request.get("/robots.txt");
    expect(robots.status()).toBe(200);
    const rules=await robots.text();
    expect(rules).toContain("User-agent: *\nAllow: /");
    expect(rules).toContain("Content-Signal: search=yes, ai-train=no, ai-input=no");
    expect(rules).toContain("User-agent: GPTBot\n");
    expect(rules).toContain("User-agent: Google-Extended\n");
    expect(rules).toMatch(/User-agent: Meta-ExternalFetcher\nDisallow: \//);
    expect(rules).toContain(`Sitemap: ${origin}/sitemap.xml`);
    const sitemap=await request.get("/sitemap.xml");
    expect(sitemap.status()).toBe(200);
    expect(sitemap.headers()["content-type"]).toContain("application/xml");
    const urls=[...(await sitemap.text()).matchAll(/<loc>([^<]+)<\/loc>/g)].map(match=>match[1]).sort();
    const publicPaths=["/",inventory.sources,...inventory.routes.map(({path})=>path),...inventory.groups.map(({path})=>path)];
    expect(urls).toEqual(publicPaths.map(path=>origin+path).sort());
  });

  test("home, a group, a figure and Sources have meaningful static text and canonical links",async({page})=>{
    await page.goto("/");
    await expect(page.getByRole("heading",{name:"Studies and figures",exact:true})).toBeVisible();
    const group=inventory.groups.find(group=>group.members.some(figure=>figure.id==="congresses"));
    const direct=group.members.find(figure=>figure.id==="congresses");
    await page.locator("main").getByRole("link",{name:group.name,exact:true}).click();
    await expect(page).toHaveURL(group.path);
    await expect(page.getByRole("heading",{name:group.name,exact:true})).toBeVisible();
    await page.getByRole("link",{name:direct.title,exact:true}).click();
    await expect(page).toHaveURL(inventory.pathFor(direct.id));
    await expect(page.getByRole("heading",{name:direct.title,exact:true})).toBeVisible();
    await expect(page.getByRole("link",{name:"Original study evidence",exact:true})).toHaveAttribute("href",direct.source);
    await expect(page.locator('link[rel="canonical"]')).toHaveAttribute("href",origin+inventory.pathFor(direct.id));
    await expect(page.locator('meta[property="og:url"]')).toHaveAttribute("content",origin+inventory.pathFor(direct.id));
    await expect(page.locator('meta[name="robots"]')).toHaveAttribute("content","index, follow, noai, noimageai");
    await page.getByRole("link",{name:"Sources",exact:true}).click();
    await expect(page.getByRole("heading",{name:"Sources and boundaries",exact:true})).toBeVisible();
    await expect(page.locator('link[rel="canonical"]')).toHaveAttribute("href",origin+"/sources/");
  });

  test("keeps the alias canonical, legacy redirect pages excluded and unknown URLs a genuine 404",async({page})=>{
    await page.goto("/studies/");
    await expect(page.locator('link[rel="canonical"]')).toHaveAttribute("href",origin+"/");
    await page.goto("/studies/enterprises-annual/");
    await expect(page.locator('meta[name="robots"]')).toHaveAttribute("content",/^noindex,/);
    await expect(page.locator('link[rel="canonical"]')).toHaveCount(0);
    const missing=await page.goto("/studies/not-a-registered-study/");
    expect(missing.status()).toBe(404);
    await expect(page.getByRole("heading",{name:"Page not found",exact:true})).toBeVisible();
    await expect(page.locator('meta[name="robots"]')).toHaveAttribute("content",/^noindex,/);
    await expect(page.locator("script")).toHaveCount(0);
  });
});
