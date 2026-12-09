// Real-site screenshots: logs in as the throwaway CI viewer, opens /rig-platform in Arabic and English.
// Always writes whatever it can, plus debug.txt (url, title, page state, html start) so a failure can be read.
const puppeteer = require("puppeteer-core");
const fs = require("fs");
const BASE = process.env.BASE || "http://127.0.0.1:8000";
const OUT = process.env.OUT || "screenshots";
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const debug = [];
const document_has = (txt) => /لا توقّع تقريرًا/.test(txt) && /تقارير يومية ناقصة/.test(txt);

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
    await page.screenshot({ fullPage: true, path: OUT + "/first-view-ar.png" });
    // the Naqla restyle loads Readex Pro from /assets; a wrong path falls back silently, so check the font really loaded
    const fontOk = await page.evaluate(() => document.fonts.check('16px "Readex Pro"') && document.fonts.check('700 16px "Readex Pro"', "\u0627"));
    debug.push("readex pro loaded " + fontOk);
    if (!fontOk) throw new Error("Readex Pro did not load (woff2 path or @font-face broken)");
    const shot = async (idx, name) => {
      const ok = await page.evaluate((i) => { const b = document.querySelectorAll(".nav button")[i]; if (!b || b.disabled) return false; b.click(); return true; }, idx);
      if (!ok) { debug.push("skipped " + name + " (button disabled)"); return; }
      await sleep(500);
      await page.screenshot({ fullPage: true, path: OUT + "/" + name + ".png" });
    };
    const PAGES = [[0, "flow"], [1, "overview"], [2, "fleet"], [3, "reports"], [4, "proposals"], [5, "schedule"], [6, "decisions"], [8, "billing"], [9, "automation"], [10, "kpi"], [11, "operations"], [12, "health"], [13, "import"], [14, "documents"], [15, "work"], [17, "rigs"]];
    for (const [i, n] of PAGES) {
      await shot(i, n + "-ar");
      const txt = await page.evaluate(() => document.querySelector(".main").innerText);
      debug.push(n + "-ar text: " + txt.replace(/\n/g, " | ").slice(0, 300));
      if (n === "billing" && (!/\u0645\u0644\u062e\u0635/.test(txt) || !/not computed|\u0644\u0645 \u064a\u064f\u062d\u0633\u0628/.test(txt))) throw new Error("billing page did not show the summary and a not-computed cell");
      if (n === "automation" && !document_has(txt)) throw new Error("automation page did not show the boundary line and an alert row");
      if (n === "kpi" && !/%/.test(txt)) throw new Error("kpi page shows no percentage");
      if (n === "reports" && !(await page.evaluate(() => !!document.querySelector("#x-csv") && !!document.querySelector(".xml-link")))) throw new Error("reports page shows no CSV or XML export link");
      if (n === "work" && !/\u0645\u0647\u0627\u0645\u064a/.test(txt)) throw new Error("work page did not render");
      if (n === "reports" && !(await page.evaluate(() => !!document.querySelector("#x-xlsx")))) throw new Error("reports page shows no Excel link");
      if (n === "documents" && !/DEMO/.test(txt)) throw new Error("documents page shows no demo document");
      if (n === "health" && (!/\d/.test(txt) || !/DEMO-1/.test(txt))) throw new Error("health page shows no check value or no data-quality row");
      if (n === "operations" && !/TEST|DEMO/.test(txt)) throw new Error("operations page shows no demo record");
      if (n === "rigs") {
        // click through every leaf of the tree for DEMO-1: each panel must render its demo content, one screenshot per panel
        const leaves = [
          ["books", /DEMO procedure/], ["parts", /Demo filter|DEMO-FILTER/], ["pms", /DEMO-PUMP/],
          ["onboard", /DEMO Person One/], ["offrig", /DEMO Person Three/], ["location", /Demo field 1/],
          ["status", /\u0642\u064A\u062F \u0627\u0644\u062A\u0634\u063A\u064A\u0644/], ["type", /\u0628\u0631\u064A/], ["mr", /DEMO-PUMP/],
        ];
        for (let li = 0; li < leaves.length; li++) {
          const clicked = await page.evaluate((i) => { const b = document.querySelectorAll(".rt-tree .rt-leaf")[i]; if (!b) return false; b.click(); return true; }, li);
          if (!clicked) throw new Error("rigs leaf button " + leaves[li][0] + " not found");
          await sleep(400);
          const ltxt = await page.evaluate(() => (document.querySelector(".rt-panel") || { innerText: "" }).innerText);
          debug.push("rigs-" + leaves[li][0] + " text: " + ltxt.replace(/\n/g, " | ").slice(0, 200));
          if (!leaves[li][1].test(ltxt)) throw new Error("rigs panel " + leaves[li][0] + " did not show its demo content");
          await page.screenshot({ fullPage: true, path: OUT + "/rigs-" + leaves[li][0] + "-ar.png" });
        }
      }
    }
    try {
      const rep = await page.evaluate(async () => (await (await fetch("/api/resource/Daily Report?fields=" + encodeURIComponent('["name"]') + "&limit_page_length=1")).json()).data);
      await page.goto(BASE + "/printview?doctype=Daily%20Report&name=" + encodeURIComponent(rep[0].name) + "&format=Rig%20Daily%20Report%20AR&no_letterhead=1", { waitUntil: "networkidle2" });
      await sleep(800);
      await page.screenshot({ fullPage: true, path: OUT + "/print-daily-report-ar.png" });
      debug.push("print view text: " + (await page.evaluate(() => document.body.innerText)).replace(/\n/g, " | ").slice(0, 300));
      await page.goto(BASE + "/rig-platform", { waitUntil: "networkidle2" });
      await page.waitForSelector(".nav button");
    } catch (e) { debug.push("print view screenshot skipped: " + e.message); }
    await page.evaluate(() => document.querySelector(".lang").click());
    await sleep(500);
    debug.push("after switch " + (await page.evaluate(() => document.documentElement.lang + "/" + document.documentElement.dir)));
    for (const [i, n] of PAGES) await shot(i, n + "-en");
    // tablet form end to end as the throwaway company man: fill, submit, then read the stored draft back from the API
    const lg = await page.evaluate(async () => {
      const r = await fetch("/api/method/login", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ usr: "ci.companyman@test.example.com", pwd: "ci-throwaway-1" }) });
      return r.status;
    });
    debug.push("company man login " + lg);
    await page.goto(BASE + "/rig-platform", { waitUntil: "networkidle2" });
    await page.waitForSelector(".nav button", { timeout: 20000 });
    await page.evaluate(() => { localStorage.setItem("rig_lang", "ar"); localStorage.removeItem("rig_queue"); });
    await page.reload({ waitUntil: "networkidle2" });
    await page.waitForSelector(".nav button");
    await sleep(1500);
    const cmw = await page.evaluate(() => document.querySelector(".main").innerText);
    debug.push("company man landing: " + cmw.replace(/\n/g, " | ").slice(0, 250));
    await page.screenshot({ fullPage: true, path: OUT + "/work-companyman-ar.png" });
    if (!/\u062f\u0648\u0631: \u0645\u062f\u064a\u0631 \u0627\u0644\u0645\u0648\u0642\u0639/.test(cmw)) throw new Error("company man did not land on the work page");
    await page.waitForSelector(".nav button");
    await shot(7, "tablet-ar-empty");
    await page.evaluate(() => {
      const set = (id, v) => { document.getElementById(id).value = v; };
      const sel = document.getElementById("f-rig"); sel.value = [...sel.options].find((o) => o.text === "DEMO-2").value;
      set("f-date", "2027-05-02"); set("f-start", "2027-05-02T00:00"); set("f-end", "2027-05-02T12:00"); set("f-hours", "6");
      set("a-start-0", "2027-05-02T00:00"); set("a-end-0", "2027-05-02T06:00"); set("a-code-0", "2"); set("a-rem-0", "CI tablet test");
    });
    // one generated photo through the real file input, compressed by the page itself
    await page.evaluate(async () => {
      const c = document.createElement("canvas"); c.width = 2400; c.height = 1800; const g = c.getContext("2d"); g.fillStyle = "#17a398"; g.fillRect(0, 0, 2400, 1800); g.fillStyle = "#e8604c"; g.fillRect(300, 300, 900, 600);
      const blob = await new Promise((r) => c.toBlob(r, "image/jpeg", 0.9));
      const dt = new DataTransfer(); dt.items.add(new File([blob], "ci-photo.jpg", { type: "image/jpeg" }));
      const inp = document.getElementById("f-photos"); inp.files = dt.files; inp.dispatchEvent(new Event("change", { bubbles: true }));
    });
    await sleep(1500);
    debug.push("photo line: " + (await page.evaluate(() => (document.getElementById("tb-photo-n") || {}).textContent)));
    await page.click("#b-save");
    await sleep(2500);
    await page.screenshot({ fullPage: true, path: OUT + "/tablet-ar-sent.png" });
    debug.push("tablet message: " + (await page.evaluate(() => (document.getElementById("tb-msg") || {}).textContent)));
    const found = await page.evaluate(async () => {
      const r = await fetch("/api/resource/Daily Report?filters=" + encodeURIComponent(JSON.stringify([["client_id", "like", "tab-%"]])) + "&fields=" + encodeURIComponent(JSON.stringify(["name", "docstatus", "rig", "report_date", "client_id"])));
      return r.json();
    });
    debug.push("tablet stored " + JSON.stringify(found));
    if (!found.data || found.data.length !== 1 || found.data[0].docstatus !== 0) throw new Error("tablet report was not stored as one draft");
    await sleep(2500);
    const att = await page.evaluate(async (name) => (await (await fetch("/api/resource/File?filters=" + encodeURIComponent(JSON.stringify([["attached_to_doctype", "=", "Daily Report"], ["attached_to_name", "=", String(name)]])) + "&fields=" + encodeURIComponent(JSON.stringify(["file_name", "is_private", "file_size"])))).json()), found.data[0].name);
    debug.push("photo attachments " + JSON.stringify(att));
    if (!att.data || att.data.length !== 1 || !att.data[0].is_private || !(att.data[0].file_size > 0 && att.data[0].file_size < 1500000)) throw new Error("the tablet photo was not attached once, private, under 1.5 MB");
    // CSV import check as the throwaway System Manager (the page and API are System Manager only). Check only: nothing is inserted.
    await page.deleteCookie(...(await page.cookies()));
    const lg2 = await page.evaluate(async () => (await fetch("/api/method/login", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ usr: "ci.admin@test.example.com", pwd: "ci-throwaway-1" }) })).status);
    debug.push("admin login " + lg2);
    await page.goto(BASE + "/rig-platform", { waitUntil: "networkidle2" });
    await page.waitForSelector(".nav button", { timeout: 20000 });
    await page.evaluate(() => { localStorage.setItem("rig_lang", "ar"); });
    await page.reload({ waitUntil: "networkidle2" });
    await page.waitForSelector(".nav button");
    await page.evaluate(() => document.querySelectorAll(".nav button")[13].click());
    await sleep(500);
    await page.evaluate(() => { const ta = document.querySelector(".main textarea"); ta.value = "tier_name,rate\nCI-IMPORT-CHECK,10"; ta.dispatchEvent(new Event("input")); [...document.querySelectorAll(".main button")].find((b) => !b.disabled).click(); });
    await sleep(1200);
    const it = await page.evaluate(() => document.querySelector(".main").innerText);
    debug.push("import check text: " + it.replace(/\n/g, " | ").slice(-200));
    if (/Server answered|exception|Traceback|Not permitted/.test(it) || !/1/.test(it)) throw new Error("import check did not report a valid file");
    await page.screenshot({ fullPage: true, path: OUT + "/import-checked-ar.png" });
    await page.evaluate(() => { const ta = document.getElementById("wi-text"); ta.value = '<logs xmlns="http://www.witsml.org/schemas/1series"><log><name>CI sample</name><logData><mnemonicList>DEPTH,HKLD</mnemonicList><unitList>m,kN</unitList><data>100,200</data><data>101,210</data></logData></log></logs>'; ta.dispatchEvent(new Event("input")); document.getElementById("wi-run").click(); });
    await sleep(1200);
    const wt = await page.evaluate(() => document.querySelector(".main").innerText);
    debug.push("witsml text: " + wt.replace(/\n/g, " | ").slice(-300));
    if (!/DEPTH/.test(wt) || !/101/.test(wt)) throw new Error("witsml preview did not show the curves");
    await page.evaluate(() => document.getElementById("wi-run").scrollIntoView());
    await page.screenshot({ fullPage: true, path: OUT + "/import-witsml-ar.png" });
    await page.evaluate(() => document.querySelectorAll(".nav button")[16].click());
    await sleep(1000);
    const au = await page.evaluate(() => document.querySelector(".main").innerText);
    debug.push("audit text: " + au.replace(/\n/g, " | ").slice(0, 300));
    if (/Server answered|Not permitted/.test(au) || !/\u0633\u062c\u0644 \u0627\u0644\u062a\u063a\u064a\u064a\u0631\u0627\u062a/.test(au)) throw new Error("change log page did not load for the System Manager");
    await page.screenshot({ fullPage: true, path: OUT + "/audit-ar.png" });
    // client portal: a client-only user sees one nav item and only client-visible documents
    await page.deleteCookie(...(await page.cookies()));
    const lg3 = await page.evaluate(async () => (await fetch("/api/method/login", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ usr: "ci.client@test.example.com", pwd: "ci-throwaway-1" }) })).status);
    debug.push("client login " + lg3);
    await page.goto(BASE + "/rig-platform", { waitUntil: "networkidle2" });
    await page.waitForSelector(".nav button", { timeout: 20000 });
    await sleep(1500);
    const cl = await page.evaluate(() => ({ nav: document.querySelectorAll(".nav button").length, text: document.querySelector(".main").innerText }));
    debug.push("client nav " + cl.nav + " text: " + cl.text.replace(/\n/g, " | ").slice(0, 300));
    await page.screenshot({ fullPage: true, path: OUT + "/documents-client-ar.png" });
    if (cl.nav !== 1 || !/DEMO procedure/.test(cl.text) || /internal inspection/.test(cl.text)) throw new Error("client portal did not show exactly the client-visible documents");
  } catch (e) {
    failed = e;
    debug.push("FAILED " + e.message);
    try { await page.screenshot({ fullPage: true, path: OUT + "/debug.png" }); } catch (_) {}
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
