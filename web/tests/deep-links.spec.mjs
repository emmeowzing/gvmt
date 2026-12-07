import {expect,test} from "@playwright/test";
test("a fresh profile holds plot controls, deep links, and the simplified study layout",async({page},testInfo)=>{
  await page.goto("/#tab=studies&day=2026-12-07&cadence=month");
  await expect(page).toHaveURL(/\/studies\/congresses\/\?day=2026-12-07$/);
  await expect(page.getByRole("link",{name:"Research review"})).toHaveCount(0);
  const picker=page.getByRole("combobox",{name:"Study figure"});
  await picker.selectOption("representation-benchmark");
  await expect(page).toHaveURL(/\/studies\/representation-benchmark\//);
  const metric=page.getByLabel("Choose chamber / metric");
  const choices=await metric.locator("option").allTextContents();
  expect(choices.length).toBeGreaterThan(1);
  await metric.selectOption({label:choices[1]});
  await expect(page).toHaveURL(/option=/);
  const direct=page.url();
  const fresh=await page.context().newPage();
  const response=await fresh.goto(direct);
  expect(response.status()).toBe(200);
  await expect(fresh.getByLabel("Choose chamber / metric").locator("option:checked")).toHaveText(choices[1]);
  await expect(fresh.getByTestId("native-study-plot")).toBeVisible();
  if(testInfo.project.name==="desktop"){
    const widths=await fresh.locator(".studies-library").evaluate(el=>{
      const width=el.getBoundingClientRect().width;
      return [el.querySelector(".study-copy").getBoundingClientRect().width/width,
        el.querySelector(".gallery-panel").getBoundingClientRect().width/width];
    });
    expect(widths[0]).toBeCloseTo(.6,1);
    expect(widths[1]).toBeCloseTo(.8,1);
  }
  await page.goBack();
  await expect(metric.locator("option:checked")).toHaveText(choices[0]);
  await picker.selectOption("enterprises-monthly");
  const prev=page.getByRole("button",{name:"Previous observation"});
  const next=page.getByRole("button",{name:"Next observation"});
  await expect(prev.locator("svg")).toBeVisible();
  await expect(next.locator("svg")).toBeVisible();
  const line=page.getByRole("slider",{name:"Select recorded observation"});
  const x=async loc=>(await loc.boundingBox()).x;
  expect(await x(prev)).toBeLessThan(await x(line));
  expect(await x(line)).toBeLessThan(await x(next));
  await prev.click();
  await expect(page).toHaveURL(/\/studies\/enterprises-monthly\/.*frame=/);
  const frame=await line.getAttribute("aria-valuetext");
  await page.reload();
  await expect(line).toHaveAttribute("aria-valuetext",frame);
});
test("comparison cards have real individual paths, including before loading their Plotly chart",async({page})=>{
  await page.goto("/studies/group-representation/");
  const compare=page.getByRole("region",{name:"All Representation plots"});
  const card=compare.getByRole("article",{name:"Cross-state historical matrix"});
  const link=card.getByRole("link",{name:"Open this plot"});
  await expect(link).toHaveAttribute("href","/studies/state-history/");
  await link.click();
  await expect(page).toHaveURL(/\/studies\/state-history\/$/);
  await expect(page.getByRole("combobox",{name:"Study figure"})).toHaveValue("state-history");
});
