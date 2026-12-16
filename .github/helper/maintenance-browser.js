/* Browser + HTTP + real site. Uses disposable users, stock and vouchers from the CI fixture. */
const assert = require("node:assert/strict");
const puppeteer = require("puppeteer-core");
const BASE = process.env.BASE || "http://127.0.0.1:8000";
const OUT = process.env.OUT || "screenshots";
const password = "ci-throwaway-1";

async function actor(browser, user, lang) {
  const context = await browser.createBrowserContext();
  const page = await context.newPage();
  await page.setViewport({ width: 1280, height: 900 });
  page.on("pageerror", (err) => console.error(err));
  page.on("response", async (res) => {
    if (!res.ok() && res.url().includes("rig_platform.maintenance."))
      console.error("Maintenance HTTP " + res.status() + " " + res.url() + " " + (await res.text()).slice(0, 1000));
  });
  page.on("dialog", (dialog) => dialog.accept());
  await page.goto(BASE + "/login", { waitUntil: "networkidle2" });
  assert.equal(await page.evaluate(async (usr, pwd) => (await fetch("/api/method/login", {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ usr, pwd }),
  })).status, user, password), 200);
  await page.evaluate((l) => localStorage.setItem("rig_lang", l), lang);
  await page.goto(BASE + "/rig-platform", { waitUntil: "networkidle2" });
  assert.deepEqual(await page.evaluate(() => [document.documentElement.lang, document.documentElement.dir]), [lang, lang === "ar" ? "rtl" : "ltr"]);
  return page;
}

async function openMaintenance(page) {
  await page.waitForSelector('.nav [data-page="rigs"]');
  await page.click('.nav [data-page="rigs"]');
  await page.waitForSelector(".rt-rig.on");
  assert.equal(await page.$eval(".rt-rig.on", (el) => el.textContent.trim()), "DEMO-1");
  await page.waitForSelector('.rt-leaf[data-leaf="maintenance"]');
  await page.click('.rt-leaf[data-leaf="maintenance"]');
  await page.waitForSelector(".rt-panel .mw");
}

async function result(page) {
  return page.evaluate(async () => (await (await fetch("/api/method/rig_platform.maintenance.rig_orders?rig=DEMO-1")).json()).message.orders[0]);
}

(async () => {
  const browser = await puppeteer.launch({ executablePath: process.env.CHROME || "/usr/bin/google-chrome", args: ["--no-sandbox", "--disable-gpu"], headless: true });
  let page;
  try {
    page = await actor(browser, "ci.companyman@test.example.com", "ar");
    await openMaintenance(page);
    await page.waitForSelector("#mw-request");
    await page.screenshot({ fullPage: true, path: OUT + "/maintenance-request-ar.png" });
    async function choose(selector) {
      const value = await page.$eval(selector, (el) => el.options[1]?.value);
      assert.ok(value, "missing option: " + selector);
      await page.select(selector, value);
    }
    await choose("#mw-rule");
    await choose("#mw-report");
    await page.waitForFunction(() => document.querySelector("#mw-activity")?.options.length > 1);
    await choose("#mw-activity");
    await page.type("#mw-item", "CI-MAINT-FILTER-MVP");
    await page.type("#mw-quantity", "2");
    await page.type("#mw-summary", "استبدال فلتر مضخة الحفارة");
    await page.click("#mw-request button[type=submit]");
    await page.waitForSelector("#mw-outcome");
    const pending = await result(page);
    assert.equal(pending.docstatus, 0);
    assert.ok(!pending.stock_entry);
    assert.equal(pending.quantity, 2);
    assert.ok(pending.activity_ref);
    console.log("Maintenance draft persisted, no stock entry: " + pending.name);
    assert.equal(await page.$(".mw-approve"), null);
    await page.screenshot({ fullPage: true, path: OUT + "/maintenance-pending-ar.png" });
    await page.browserContext().close();

    page = await actor(browser, "ci.maintenance.approver@test.example.com", "ar");
    await openMaintenance(page);
    await page.waitForSelector(".mw-approve");
    await page.screenshot({ fullPage: true, path: OUT + "/maintenance-approval-ar.png" });
    assert.ok(await page.evaluate(() => typeof window.rig_csrf === "string" && /^[A-Za-z0-9]+$/.test(window.rig_csrf) && window.rig_csrf !== "None"),
      "missing Frappe CSRF token in the browser");
    // A request without the authenticated browser session must not be able to post.
    assert.ok([401, 403].includes(await page.evaluate(async (name) => (await fetch("/api/method/rig_platform.maintenance.approve_parts", {
      method: "POST", credentials: "omit", headers: { "Content-Type": "application/json", Authorization: "Bearer ignored-by-test" },
      body: JSON.stringify({ name }),
    })).status, pending.name)));
    assert.equal((await result(page)).docstatus, 0);
    await page.click(".mw-approve");
    await page.waitForSelector(".mw-reverse");
    const approved = await result(page);
    assert.equal(approved.name, pending.name);
    assert.equal(approved.docstatus, 1);
    assert.equal(approved.posted_cost, 50);
    assert.equal(approved.approval_user, "ci.maintenance.approver@test.example.com");
    assert.ok(approved.stock_entry);
    console.log("Maintenance posted at native valuation 50 " + approved.currency + ": " + approved.stock_entry);
    await page.screenshot({ fullPage: true, path: OUT + "/maintenance-posted-ar.png" });
    await page.click(".lang");
    await page.waitForFunction(() => document.documentElement.lang === "en" && document.documentElement.dir === "ltr");
    await page.screenshot({ fullPage: true, path: OUT + "/maintenance-posted-en.png" });
    await page.type(".mw-reason", "Filters unused and physically returned to stock");
    await page.click(".mw-reverse");
    await page.waitForFunction(() => document.querySelector("#mw-outcome")?.textContent.includes("original posting was retained"));
    await page.waitForFunction(() => !document.querySelector(".mw-reverse"));
    const reversed = await result(page);
    assert.equal(reversed.stock_entry, approved.stock_entry);
    assert.ok(reversed.reversal.stock_entry);
    assert.notEqual(reversed.reversal.stock_entry, approved.stock_entry);
    assert.equal(reversed.reversal.reversed_cost, 50);
    console.log("Separate maintenance return at 50 " + approved.currency + ": " + reversed.reversal.stock_entry);
    await page.screenshot({ fullPage: true, path: OUT + "/maintenance-reversed-en.png" });
  } catch (e) {
    if (page && !page.isClosed()) {
      console.error(await page.evaluate(() => document.querySelector(".main")?.innerText));
      await page.screenshot({ fullPage: true, path: OUT + "/maintenance-debug.png" });
    }
    throw e;
  } finally { await browser.close(); }
})().catch((e) => { console.error(e); process.exitCode = 1; });
