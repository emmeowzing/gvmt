import {expect,test} from "@playwright/test";

test("matching matrix dimensions stay square across viewport sizes with labels and scale",async({page})=>{
  await page.goto("/#tab=studies");
  const picker=page.getByRole("combobox",{name:"Study figure"});
  await expect(picker).toHaveValue("congresses");
  for(const figure of ["representation-benchmark","state-history"]){
    await picker.selectOption(figure);
    const plot=page.getByTestId("native-study-plot");
    await expect(plot.locator(".heatmaplayer .hm").first()).toBeAttached();
    await expect(plot.locator(".xtitle")).toHaveText("Column state");
    await expect(plot.locator(".ytitle")).toHaveText("Row state");
    await expect(plot.getByText("log₂ ratio")).toBeAttached();
    await expect.poll(()=>plot.evaluate(el=>{
      const box=el.getBoundingClientRect(), f=el._fullLayout, x=f.xaxis, y=f.yaxis;
      const bars=[...el.querySelectorAll(".cbaxis text,.cbtitle")].map(e=>e.getBoundingClientRect());
      const inside=bars.every(g=>g.right<=box.right+1&&g.left>=box.left-1);
      return {paper:Math.round(Math.abs(box.width-box.height)),
        grid:Math.round(Math.abs(x._length-y._length)),inside,
        categories:[x._categories.length,y._categories.length]};
    })).toEqual({paper:0,grid:0,inside:true,categories:[50,50]});
  }
});

test("study categories compare their plots without mounting every chart",async({page})=>{
  await page.goto("/#tab=studies");
  const picker=page.getByRole("combobox",{name:"Study figure"});
  await picker.selectOption("all:Representation");
  const comparison=page.getByRole("region",{name:"All Representation plots"});
  await expect(comparison.getByRole("article",{name:"Modern benchmark matrix"})).toBeAttached();
  const historic=comparison.getByRole("article",{name:"Cross-state historical matrix"});
  await historic.scrollIntoViewIfNeeded();
  await expect(historic.locator(".heatmaplayer .hm").first()).toBeAttached();
  await picker.selectOption("all:State rosters and committees");
  const larger=page.getByRole("region",{name:"All State rosters and committees plots"});
  await expect(larger.getByRole("article")).toHaveCount(53);
  await expect(larger.getByTestId("native-study-plot").first()).toBeAttached();
  expect(await larger.getByTestId("native-study-plot").count()).toBeLessThan(15);
  const last=larger.locator(".gallery-grid-slot").last();
  await last.scrollIntoViewIfNeeded();
  await expect(last.locator(".main-svg").first()).toBeAttached();
  expect(await larger.getByTestId("native-study-plot").count()).toBeLessThan(15);
  await picker.selectOption("representation-benchmark");
  await expect(larger).toHaveCount(0);
  await expect(page.getByTestId("native-study-plot")).toHaveCount(1);
});

test("a linked study opens the named figure directly",async({page})=>{
  await page.goto("/#tab=studies&figure=state-history");
  await expect(page.getByRole("combobox",{name:"Study figure"})).toHaveValue("state-history");
  await expect(page.getByTestId("native-study-plot")).toHaveAttribute("aria-label","Cross-state historical matrix data plot");
});

test("the archive P/E scale label shows one decimal without changing the reference marks",async({page})=>{
  await page.goto("/#tab=enterprises");
  const guide=page.getByRole("region",{name:"Financial ring guide"});
  await expect(guide.locator(".ring-pe").getByText(/Archive maximum magnitude: [\d,.]+\.\d×\./)).toBeVisible();
  await expect(guide.getByRole("list",{name:"Dated P/E reference sizes"})).toContainText("30×");
});
