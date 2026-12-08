import {expect,test} from "@playwright/test";

async function expectInlineControls(page,route){
  await page.goto(route);
  const gallery=page.getByRole("region",{name:"Explore the figures"});
  const controls=gallery.getByRole("group",{name:"Observation playback controls"});
  const group=controls.getByRole("group",{name:"Playback buttons"});
  const buttons=group.getByRole("button");
  await expect(buttons).toHaveCount(3);
  await expect(buttons.nth(0)).toHaveAccessibleName("Play observations");
  await expect(buttons.nth(1)).toHaveAccessibleName("Previous observation");
  await expect(buttons.nth(2)).toHaveAccessibleName("Next observation");
  const plot=gallery.getByTestId("native-study-plot");
  await expect(plot.locator(".main-svg").first()).toBeVisible();
  const [boxes,plotBox,filterBox,pageWidth]=await Promise.all([
    Promise.all((await buttons.all()).map(button=>button.boundingBox())),
    plot.boundingBox(),
    gallery.getByRole("group",{name:"Plot filters"}).boundingBox(),
    page.evaluate(()=>window.innerWidth),
  ]);
  expect(boxes.every(box=>box&&Math.abs(box.y-boxes[0].y)<2&&box.x+box.width<=pageWidth+1)).toBe(true);
  expect(boxes[0].y+boxes[0].height).toBeLessThanOrEqual(plotBox.y);
  expect(filterBox.y+filterBox.height).toBeLessThanOrEqual(plotBox.y);
  const layout=await plot.evaluate(el=>{
    const swatch=document.createElement("span");
    const rgb=value=>{swatch.style.color="";swatch.style.color=value??"";return swatch.style.color;};
    return {paper:rgb(el._fullLayout.paper_bgcolor),grid:rgb(el._fullLayout.xaxis.gridcolor),font:el._fullLayout.font.family};
  });
  expect(layout.paper).toBe("rgb(255, 255, 255)");
  expect(layout.grid).toBe("rgb(238, 229, 246)");
  expect(layout.font).toContain("EB Garamond");
  return gallery;
}

test("Congress playback and its chamber filter stay above the chart in a single control group",async({page})=>{
  const gallery=await expectInlineControls(page,"/studies/congresses/?frame=8&option=Senate");
  const slider=gallery.getByRole("slider");
  await expect(slider).toHaveAttribute("aria-valuetext","8");
  await gallery.getByRole("button",{name:"Next observation"}).press("Enter");
  await expect(slider).toHaveAttribute("aria-valuetext","9");
  await expect(page).toHaveURL(/frame=9/);
  await expect(gallery.getByRole("combobox",{name:"Choose chamber / metric"})).toHaveValue("Senate");
});

test("a GDP chart keeps series and playback settings above its chart",async({page})=>{
  const gallery=await expectInlineControls(page,"/studies/gdp-correlation/");
  const filters=gallery.getByRole("group",{name:"Plot filters"});
  await filters.getByRole("checkbox",{name:"U.S. House seats"}).uncheck();
  await expect(gallery.locator(".gallery-values").getByText("U.S. House seats")).toHaveCount(0);
  await expect(gallery.getByRole("checkbox",{name:"Auto-fit during playback"})).toBeVisible();
});

test("Enterprise navigation only appears in the footer",async({page})=>{
  for(const path of ["/","/sources/","/studies/congresses/?frame=8"]){
    await page.goto(path);
    await expect(page.locator('a[href^="https://enterprise.lavenvale.com"]:not(footer a)')).toHaveCount(0);
    await expect(page.getByRole("contentinfo").getByRole("link",{name:"Enterprise",exact:true}))
      .toHaveAttribute("href","https://enterprise.lavenvale.com/");
  }
});
