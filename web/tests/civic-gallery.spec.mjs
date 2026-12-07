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
  await expect(page.getByRole("button",{name:"Share"}).locator("svg")).toBeAttached();
});
