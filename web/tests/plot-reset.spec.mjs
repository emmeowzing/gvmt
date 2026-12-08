import {expect,test} from "@playwright/test";

test("Government wordmark resets the deep-linked plot and stops playback without reloading",async({page})=>{
  const initial="/studies/congresses/?frame=8&option=Senate&speed=2";
  await page.goto(initial);
  const gallery=page.getByRole("region",{name:"Explore the figures"});
  const slider=gallery.getByRole("slider");
  const chamber=gallery.getByRole("combobox",{name:"Choose chamber / metric"});
  const title=page.getByRole("banner").getByRole("button",{name:"Government",exact:true});
  const plot=gallery.getByTestId("native-study-plot");
  await expect(plot.locator(".main-svg").first()).toBeAttached();
  await expect(slider).toHaveAttribute("aria-valuetext","8");
  await expect(chamber).toHaveValue("Senate");
  const xRange=()=>plot.evaluate(node=>node._fullLayout?.xaxis.range);
  const initialRange=await xRange();
  const zoom=plot.locator('[data-title="Zoom in"]');
  await zoom.evaluate(node=>node.click());
  await expect.poll(xRange).not.toEqual(initialRange);
  await page.evaluate(()=>{window.plotResetSentinel=true;});
  await title.click();
  await expect.poll(xRange).toEqual(initialRange);

  await gallery.getByRole("button",{name:"Next observation"}).click();
  await chamber.selectOption("House");
  await gallery.getByRole("button",{name:"Play observations"}).click();
  await expect(gallery.getByRole("button",{name:"Pause"})).toBeVisible();
  await title.focus();
  await title.press("Enter");
  await expect(page).toHaveURL(initial);
  await expect(slider).toHaveAttribute("aria-valuetext","8");
  await expect(chamber).toHaveValue("Senate");
  await expect(gallery.getByRole("button",{name:"Play observations"})).toBeVisible();
  expect(await page.evaluate(()=>window.plotResetSentinel)).toBe(true);
});

test("reset restores the figure after switching and Sources keeps a home link",async({page})=>{
  await page.goto("/studies/congresses/?frame=8");
  const selector=page.getByRole("combobox",{name:"Study figure"});
  await selector.selectOption("state-history");
  await expect(selector).toHaveValue("state-history");
  await page.getByRole("banner").getByRole("button",{name:"Government",exact:true}).click();
  await expect(selector).toHaveValue("congresses");
  await expect(page.getByRole("slider")).toHaveAttribute("aria-valuetext","8");
  await page.goto("/sources/");
  const home=page.getByRole("banner").getByRole("link",{name:"Government",exact:true});
  await expect(home).toHaveAttribute("href","/");
  await home.click();
  await expect(page).toHaveURL("/");
});
