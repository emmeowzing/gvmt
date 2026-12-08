import {defineConfig, devices} from "@playwright/test";
const executablePath=process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE;
const chrome=executablePath?{launchOptions:{executablePath,args:["--no-sandbox"]}}:{channel:"chrome"};
const phone=devices["Pixel 7"];
// Firefox does not support Playwright's Chromium mobile/touch emulation. Test the same phone-sized viewport.
const firefoxPhone={...devices["Desktop Firefox"],viewport:phone.viewport,screen:phone.screen};
export default defineConfig({
  testDir:"./tests",
  testMatch:"*.spec.mjs",
  testIgnore:"**/lineage-rings.spec.mjs",
  timeout:25000,
  workers:2,
  use:{baseURL:"http://127.0.0.1:4173",headless:true},
  webServer:{command:"node scripts/serve-built-pages.mjs",url:"http://127.0.0.1:4173",reuseExistingServer:!process.env.CI},
  projects:[{name:"desktop",use:{...devices["Desktop Chrome"],...chrome}},{name:"mobile",use:{...phone,...chrome}},
    {name:"firefox",use:{...devices["Desktop Firefox"]}},{name:"firefox-phone",use:firefoxPhone}],
});
