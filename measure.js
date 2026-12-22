// Measures one app in headless Chromium. Prints one JSON line per result.
//
//   node measure.js '{"url": "...", "mode": "load", "runs": 5, "phone": false}'
//   node measure.js '{"url": "...", "mode": "interact", "runs": 5}'
//   node measure.js '{"url": "...", "mode": "sessions", "n": 20}'     (prints READY, then waits to be killed)
//
// "Content" means: the page shows "200 people" and the search box. "Usable" means: a search typed then works.
// "Search" means: type "eng" (then Enter for Streamlit, which only searches on Enter), and wait for "120 people".
const { chromium } = require("playwright");
const zlib = require("zlib");

const opts = JSON.parse(process.argv[2]);
const READY = () =>
  document.body && document.body.innerText.includes("200 people") && !!document.querySelector('[placeholder="Search by name or role"]');
const PHONE = { latency: 150, downloadThroughput: 1.6e6 / 8, uploadThroughput: 750e3 / 8, cpu: 4 };   // "Slow 4G" + 4x slower CPU

async function newPage(browser, phone) {
  const context = await browser.newContext({ viewport: { width: 1280, height: 900 } });
  const page = await context.newPage();
  const cdp = await context.newCDPSession(page);
  await cdp.send("Network.enable");
  await cdp.send("Network.setCacheDisabled", { cacheDisabled: true });
  if (phone) {
    await cdp.send("Network.emulateNetworkConditions", { offline: false, latency: PHONE.latency, downloadThroughput: PHONE.downloadThroughput, uploadThroughput: PHONE.uploadThroughput });
    await cdp.send("Emulation.setCPUThrottlingRate", { rate: PHONE.cpu });
  }
  return { context, page };
}

async function load(browser, phone) {
  const { context, page } = await newPage(browser, phone);
  const bodies = [];
  let wsBytes = 0, requests = 0, counting = true;
  page.on("response", async (r) => {
    if (!counting) return;
    requests++;
    try { const b = await r.body(); bodies.push({ url: r.url(), raw: b.length, gz: zlib.gzipSync(b, { level: 6 }).length, type: r.headers()["content-type"] || "" }); } catch { /* redirects, aborted */ }
  });
  page.on("websocket", (ws) => ws.on("framereceived", (f) => { if (counting) wsBytes += typeof f.payload === "string" ? Buffer.byteLength(f.payload) : f.payload.length; }));
  const t0 = Date.now();
  await page.goto(opts.url, { waitUntil: "commit", timeout: 180000 });
  await page.waitForFunction(READY, null, { timeout: 180000, polling: 50 });
  const content = Date.now() - t0;
  // Usable: a search typed now gives the right answer. Pages that show pre-rendered HTML before their
  // JavaScript has started can drop early keys, so retry until a search works.
  const box = page.locator('[placeholder="Search by name or role"]').first();
  let usable = null;
  while (usable === null && Date.now() - t0 < 180000) {
    await box.click();
    await page.keyboard.press("ControlOrMeta+A");
    await page.keyboard.type("eng");
    if (opts.enter) await page.keyboard.press("Enter");
    try {
      await page.waitForFunction(() => document.body.innerText.includes("120 people"), null, { timeout: 3000, polling: 50 });
      usable = Date.now() - t0;
    } catch { /* not yet */ }
  }
  counting = false;   // bytes are counted up to the first working search
  await page.waitForTimeout(1500);
  const sum = (k, f = () => true) => bodies.filter(f).reduce((a, b) => a + b[k], 0);
  const isJs = (b) => /javascript|ecmascript/.test(b.type) || /\.m?js(\?|$)/.test(b.url);
  const isWasm = (b) => /wasm/.test(b.type) || /\.wasm(\?|$)/.test(b.url) || /\.zip(\?|$)/.test(b.url);
  await context.close();
  return { content_ms: content, usable_ms: usable, requests, raw_bytes: sum("raw"), gzip_bytes: sum("gz"), js_gzip_bytes: sum("gz", isJs), wasm_gzip_bytes: sum("gz", isWasm), ws_bytes: wsBytes };
}

async function interact(browser, phone) {
  const { context, page } = await newPage(browser, phone);
  await page.goto(opts.url, { waitUntil: "commit", timeout: 120000 });
  await page.waitForFunction(READY, null, { timeout: 120000, polling: 50 });
  await page.waitForTimeout(500);
  const box = page.locator('[placeholder="Search by name or role"]').first();
  await box.click();
  // Streamlit searches when Enter is pressed; the others as you type, so the clock starts at the last key.
  await page.keyboard.type("en");
  const t0 = Date.now();
  await page.keyboard.type("g");
  if (opts.enter) await page.keyboard.press("Enter");
  await page.waitForFunction(() => document.body.innerText.includes("120 people"), null, { timeout: 30000, polling: "raf" });
  const ms = Date.now() - t0;
  await context.close();
  return { search_ms: ms };
}

(async () => {
  const browser = await chromium.launch();
  if (opts.mode === "cpu") {
    // 50 searches and 50 clears on one page; the runner reads the server's CPU time around them
    const { page } = await newPage(browser, false);
    await page.goto(opts.url, { waitUntil: "commit", timeout: 120000 });
    await page.waitForFunction(READY, null, { timeout: 120000, polling: 50 });
    await page.waitForTimeout(1000);
    const box = page.locator('[placeholder="Search by name or role"]').first();
    console.log("START");
    await page.waitForTimeout(1500);
    for (let i = 0; i < 50; i++) {
      await box.click(); await page.keyboard.press("ControlOrMeta+A"); await page.keyboard.type("eng"); if (opts.enter) await page.keyboard.press("Enter");
      await page.waitForFunction(() => document.body.innerText.includes("120 people"), null, { timeout: 30000, polling: "raf" });
      await page.keyboard.press("ControlOrMeta+A"); await page.keyboard.press("Backspace"); if (opts.enter) await page.keyboard.press("Enter");
      await page.waitForFunction(() => document.body.innerText.includes("200 people"), null, { timeout: 30000, polling: "raf" });
    }
    console.log("DONE");
    await new Promise(() => {});
  }
  if (opts.mode === "sessions") {
    const pages = [];
    for (let i = 0; i < opts.n; i++) {
      const { page } = await newPage(browser, false);
      await page.goto(opts.url, { waitUntil: "commit", timeout: 120000 });
      await page.waitForFunction(READY, null, { timeout: 120000, polling: 100 });
      pages.push(page);
      if (i === 0) { console.log("FIRST"); await new Promise((r) => setTimeout(r, 4000)); }   // the runner reads the baseline now
    }
    console.log("READY");
    await new Promise(() => {});   // keep every session open until the runner kills us
  }
  for (let i = 0; i < (opts.runs || 1); i++) {
    const r = opts.mode === "load" ? await load(browser, opts.phone) : await interact(browser, opts.phone);
    console.log(JSON.stringify({ run: i, ...r }));
  }
  await browser.close();
})().catch((e) => { console.log(JSON.stringify({ error: String(e).split("\n")[0] })); process.exit(1); });
