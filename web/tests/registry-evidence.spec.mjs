import {expect,test} from "@playwright/test";
test("state registry shows exact source coverage, dated filings and reviewed ownership",async({page})=>{
  await page.goto("/#tab=enterprises");
  await page.getByRole("button",{name:"Open state registries"}).click();
  const registry=page.getByRole("region",{name:"Registry evidence"});
  await expect(registry.getByText("8,928,300 imported records")).toBeVisible();
  await expect(registry.getByRole("combobox",{name:"Registry state",exact:true}).locator("option")).toHaveCount(50);
  await expect(registry.getByRole("table",{name:"State filing observations"}).getByRole("row")).toHaveCount(48);
  await expect(registry.getByText(/filing lead, not proof of ownership/)).toBeVisible();
  await registry.getByLabel("Filing report").selectOption("domestic-llc");
  await expect(registry.getByText("Page 1 of 62")).toBeVisible();
  await registry.getByRole("button",{name:"Next page"}).click();
  await expect(registry.getByText("Page 2 of 62")).toBeVisible();
  await registry.getByRole("combobox",{name:"Registry state",exact:true}).selectOption("MS");
  await expect(registry.getByText("80 records · Partial: verified one-day report")).toBeVisible();
  await expect(registry.getByRole("table",{name:"State filing observations"}).getByRole("row")).toHaveCount(81);
  await expect(registry.getByText("Registry report formation field · Foreign")).toHaveCount(4);
  await expect(registry.getByText("63 records · Partial: verified filtered workbook")).toBeVisible();
  await registry.getByLabel("Filing report").selectOption("public-capped");
  await expect(registry.getByRole("table",{name:"State filing observations"}).getByRole("row")).toHaveCount(64);
  await registry.getByRole("combobox",{name:"Registry state",exact:true}).selectOption("AK");
  await expect(registry.getByText("No records from this state are included in this release.")).toBeVisible();
  await expect(registry.getByRole("table",{name:"State filing observations"})).toHaveCount(0);
  await registry.getByText("Reviewed ownership claims (8)",{exact:true}).click();
  await expect(registry.getByRole("table",{name:"Reviewed dated corporate ownership"}).getByRole("row")).toHaveCount(9);
});

