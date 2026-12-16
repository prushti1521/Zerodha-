const {test,expect}=require("@playwright/test");
test("analyst portal renders and rejects missing key",async({page})=>{
 await page.goto("http://127.0.0.1:8000/");
 await expect(page.getByRole("heading",{name:"FinSight AI · Analyst portal"})).toBeVisible();
 await page.getByRole("button",{name:"Load metrics"}).click();
 await expect(page.getByRole("status")).toContainText("401");
});

test("authorized analyst loads warehouse metrics and asks a question",async({page})=>{
 await page.goto("http://127.0.0.1:8000/");
 await page.getByLabel("Analytics API key").fill("ci-test-only");
 await page.getByRole("button",{name:"Load metrics"}).click();
 await expect(page.getByRole("status")).toHaveText("Loaded");
 await expect(page.locator("#monthly table")).toBeVisible();
 await page.locator("#question").fill("monthly trend");
 await page.getByRole("button",{name:"Ask",exact:true}).click();
 await expect(page.locator("#answer table")).toBeVisible();
});

test("React analyst dashboard loads warehouse KPIs, tabs, and AI analyst",async({page})=>{
 await page.goto("http://127.0.0.1:3001/analyst");
 await expect(page.getByRole("heading",{name:"FinSight AI Analyst"})).toBeVisible();
 await page.getByRole("button",{name:"Load Warehouse",exact:true}).click();
 await expect(page.getByRole("alert")).toContainText("401");
 await page.getByLabel("API key").fill("ci-test-only");
 await page.getByRole("button",{name:"Load Warehouse",exact:true}).click();
 await expect(page.locator(".fs-kpi-card").first()).toBeVisible();
 await page.getByRole("tab",{name:"AI Analyst"}).click();
 await page.getByLabel("Question").fill("monthly trend");
 await page.getByRole("button",{name:"Ask",exact:true}).click();
 await expect(page.locator(".fs-answer-box")).toContainText("analytics.monthly");
});
