// Real-site screenshots: logs in as the throwaway CI viewer, opens /rig-platform in Arabic and English.
const puppeteer = require("puppeteer-core");
const fs = require("fs");
const BASE = process.env.BASE || "http://127.0.0.1:8000";
const OUT = process.env.OUT || "screenshots";

(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const browser = await puppeteer.launch({ executablePath: process.env.CHROME || "/usr/bin/google-chrome", args: ["--no-sandbox", "--disable-gpu"], headless: "new" });
  const page = await browser.newPage();
  await page.setViewport({ width: 1280, height: 900 });
  page.on("pageerror", (e) => console.log("pageerror", e.message));
  await page.goto(BASE + "/login", { waitUntil: "networkidle2" });
  const res = await page.evaluate(async (usr, pwd) => {
    const r = await fetch("/api/method/login", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ usr, pwd }) });
    return r.status;
  }, "ci.viewer@test.example.com", "ci-throwaway-1");
  console.log("login status", res);
  if (res !== 200) process.exit(2);
  await page.evaluateOnNewDocument(() => localStorage.removeItem("rig_lang"));
  await page.goto(BASE + "/rig-platform", { waitUntil: "networkidle2" });
  await page.waitForSelector(".kpi", { timeout: 20000 });
  console.log("html lang/dir", await page.evaluate(() => document.documentElement.lang + "/" + document.documentElement.dir));
  await page.screenshot({ path: OUT + "/overview-ar.png" });
  const go = async (idx, name) => { await page.evaluate((i) => document.querySelectorAll(".nav button")[i].click(), idx); await new Promise((r) => setTimeout(r, 400)); await page.screenshot({ path: OUT + "/" + name + ".png" }); };
  await go(3, "reports-ar");
  await go(5, "schedule-ar");
  await go(0, "flow-ar");
  await page.evaluate(() => document.querySelector(".lang").click());
  await new Promise((r) => setTimeout(r, 400));
  console.log("after switch", await page.evaluate(() => document.documentElement.lang + "/" + document.documentElement.dir));
  await go(1, "overview-en");
  await browser.close();
})().catch((e) => { console.error(e); process.exit(1); });
