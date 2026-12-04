// Real-site screenshots: logs in as the throwaway CI viewer, opens /rig-platform in Arabic and English.
// Always writes whatever it can, plus debug.txt (url, title, page state, html start) so a failure can be read.
const puppeteer = require("puppeteer-core");
const fs = require("fs");
const BASE = process.env.BASE || "http://127.0.0.1:8000";
const OUT = process.env.OUT || "screenshots";
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const debug = [];

(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const browser = await puppeteer.launch({ executablePath: process.env.CHROME || "/usr/bin/google-chrome", args: ["--no-sandbox", "--disable-gpu"], headless: "new" });
  const page = await browser.newPage();
  await page.setViewport({ width: 1280, height: 900 });
  page.on("pageerror", (e) => debug.push("pageerror " + e.message));
  page.on("console", (m) => debug.push("console " + m.type() + " " + m.text()));
  page.on("response", (r) => { if (r.status() >= 400) debug.push("http " + r.status() + " " + r.url()); });
  let failed = null;
  try {
    await page.goto(BASE + "/login", { waitUntil: "networkidle2" });
    const res = await page.evaluate(async (usr, pwd) => {
      const r = await fetch("/api/method/login", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ usr, pwd }) });
      return r.status;
    }, "ci.viewer@test.example.com", "ci-throwaway-1");
    debug.push("login status " + res);
    await page.goto(BASE + "/rig-platform", { waitUntil: "networkidle2" });
    await page.waitForSelector(".nav button", { timeout: 20000 });
    await sleep(800);
    debug.push("lang/dir " + (await page.evaluate(() => document.documentElement.lang + "/" + document.documentElement.dir)));
    debug.push("enabled nav buttons " + (await page.evaluate(() => [...document.querySelectorAll(".nav button")].map((b) => b.textContent + (b.disabled ? "(off)" : "")).join(" | "))));
    await page.screenshot({ path: OUT + "/first-view-ar.png" });
    const shot = async (idx, name) => {
      const ok = await page.evaluate((i) => { const b = document.querySelectorAll(".nav button")[i]; if (!b || b.disabled) return false; b.click(); return true; }, idx);
      if (!ok) { debug.push("skipped " + name + " (button disabled)"); return; }
      await sleep(500);
      await page.screenshot({ path: OUT + "/" + name + ".png" });
    };
    await shot(1, "overview-ar");
    await shot(3, "reports-ar");
    await shot(5, "schedule-ar");
    await shot(6, "decisions-ar");
    await shot(0, "flow-ar");
    await page.evaluate(() => document.querySelector(".lang").click());
    await sleep(500);
    debug.push("after switch " + (await page.evaluate(() => document.documentElement.lang + "/" + document.documentElement.dir)));
    await shot(0, "flow-en");
    await shot(1, "overview-en");
  } catch (e) {
    failed = e;
    debug.push("FAILED " + e.message);
    try { await page.screenshot({ path: OUT + "/debug.png" }); } catch (_) {}
    try {
      debug.push("url " + page.url());
      debug.push("title " + (await page.title()));
      debug.push("html " + (await page.content()).slice(0, 3000));
    } catch (_) {}
  }
  fs.writeFileSync(OUT + "/debug.txt", debug.join("\n") + "\n");
  console.log(debug.join("\n"));
  await browser.close();
  if (failed) process.exit(1);
})();
