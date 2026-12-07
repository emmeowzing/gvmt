import {expect,test} from "@playwright/test";

test("court outcome changes the defendant's marker on the ruling date only",async({page})=>{
  await page.goto("/#tab=enterprises&day=2025-12-04&entity=google&q=google");
  const plot=page.getByTestId("network-plot");
  const marker=(id)=>plot.evaluate((el,key)=>{
    const t=el.data?.find(t=>t.customdata?.includes(key));
    if(!t)return null;
    const i=t.customdata.indexOf(key);
    return {shape:t.marker.symbol[i],color:t.marker.color[i]};
  },id);
  await expect.poll(()=>marker("google")).toMatchObject({shape:"circle"});
  await expect(page.getByRole("region",{name:"Documented antitrust outcomes"})).toHaveCount(0);
  await page.locator("#date").fill("2025-12-05");
  await expect.poll(()=>marker("google")).toEqual({shape:"diamond",color:"#a12c54"});
  const casePanel=page.getByRole("region",{name:"Documented antitrust outcomes"});
  await expect(casePanel).toContainText("District-court judgment");
  await expect(casePanel.getByRole("link",{name:/Google LLC/})).toHaveAttribute("href","https://www.justice.gov/atr/media/1421546/dl");
});
