import {expect,test} from "@playwright/test";

test("Government header and footer share inner edges without narrowing the full-width chrome",async({page})=>{
  for(const width of [1440,375]){
    await page.setViewportSize({width,height:900});
    for(const route of ["/","/studies/congresses/?frame=8&option=Senate"]){
      const description=`${width}px ${route}`;
      await test.step(description,async()=>{
        await page.goto(route);
        const header=page.getByRole("banner"),footer=page.getByRole("contentinfo");
        await expect(header.getByRole("button",{name:"Government",exact:true}),description).toBeVisible();
        await expect(header.getByRole("button",{name:"Share",exact:true}),description).toBeVisible();
        await expect(footer.getByRole("link",{name:"OpenAPI",exact:true}),description).toBeVisible();
        const [headerInner,footerInner,headerOuter,footerOuter]=await Promise.all([
          header.locator(".lavenvale-header__inner").boundingBox(),
          footer.locator(".lavenvale-footer__inner").boundingBox(),header.boundingBox(),footer.boundingBox(),
        ]);
        expect(Math.abs(headerInner.x-footerInner.x),description+" left gutter").toBeLessThan(1);
        expect(Math.abs(headerInner.x+headerInner.width-footerInner.x-footerInner.width),description+" right gutter").toBeLessThan(1);
        expect(headerInner.x,description+" nonzero gutter").toBeGreaterThan(0);
        for(const box of [headerOuter,footerOuter]){
          expect(Math.abs(box.x),description+" full-width left").toBeLessThan(1);
          expect(Math.abs(box.width-width),description+" full-width background").toBeLessThan(1);
        }
        expect(await page.evaluate(()=>document.documentElement.scrollWidth),description+" horizontal overflow").toBeLessThanOrEqual(width);
        if(route!="/")await expect(page.getByRole("slider")).toHaveAttribute("aria-valuetext","8");
      });
    }
  }
});
