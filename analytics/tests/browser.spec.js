const {test,expect}=require("@playwright/test");
test("analyst portal renders and rejects missing key",async({page})=>{
 await page.goto("http://127.0.0.1:8000/");
 await expect(page.getByRole("heading",{name:"FinSight AI · Analyst portal"})).toBeVisible();
 await page.getByRole("button",{name:"Load metrics"}).click();
 await expect(page.getByRole("status")).toContainText("401");
});
