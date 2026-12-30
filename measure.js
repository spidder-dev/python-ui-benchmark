// Measures one app in headless Chromium. Prints one JSON line per result.
//
//   node measure.js '{"url": "...", "mode": "load", "runs": 5, "profile": "phone"}'
//   node measure.js '{"url": "...", "mode": "interact", "runs": 5, "profile": "desktop"}'
//   node measure.js '{"url": "...", "mode": "sessions", "n": 21}'   (prints FIRST, READY, then waits to be killed)
//   node measure.js '{"url": "...", "mode": "cpu"}'                 (prints START, DONE, then waits to be killed)
//   node measure.js '{"url": "...", "mode": "axe"}'                 (accessibility audit with axe-core)
//   node measure.js '{"url": "...", "mode": "crowd", "n": 30, "k": 10}'
//   node measure.js '{"url": "...", "mode": "reload", "runs": 5, "file": "/path/to/the/app.py"}'   (changes that file)
//
// Every mode also takes: "total" and "hits" (the count shown with no search and for "eng"; 200 and 120
// by default), "unit" ("people" or "rows"), "table" (true: wait for a table or grid as well), and
// "enter" (true: press Enter to search; Streamlit and Gradio search on Enter).
// "shadow" (true: the app draws inside shadow roots, as Panel does: look inside them too), and "box",
// "totalText" and "hitsText" when an app's own component words the search box or the count differently.
//
// "pause" is how long the app itself waits after the last key before it searches (Reflex, Shiny), in ms; "keeps" (true) that it
// remembers keys typed before it has connected (NiceGUI).
//
// "Content" means: the page shows the full count and the search box. "Usable" means: a search typed
// then works. "Search" means: type "eng" and wait for the right count; the clock starts at the last key.
const { chromium } = require("playwright");
const zlib = require("zlib");
const fs = require("fs");

const opts = JSON.parse(process.argv[2]);
const TOTAL = opts.totalText || `${opts.total || 200} ${opts.unit || "people"}`;
const HITS = opts.hitsText || `${opts.hits || 120} ${opts.unit || "people"}`;
const TYPED = "eng";
const QUIET = 300 + (opts.pause || 0);   // ms without any sign of the search before it is typed again
const BOX = opts.box || '[placeholder="Search by name or role"]';
// The phone and far networks are made by shaper.py when the runner starts one (opts.shaper); the numbers here
// are then only used for the CPU, and are Chrome's fallback emulation otherwise.
const PROFILES = {
  desktop: null,
  phone: { latency: 150, down: 1.6e6, up: 750e3, cpu: 4 },   // "slow 4G" and a 4x slower CPU: a mid-range phone
  far: { latency: 300, down: 10e6, up: 5e6, cpu: 1 },        // a good connection, far from the server (India to the US)
};

// Added to every page. text(): what a person can read; find(): an element by selector. For an app that draws inside
// shadow roots they look inside those too; for every other app they are exactly innerText and querySelector.
const HELPERS = (shadow) => {
  const roots = (from) => {
    const found = [];
    const walk = (root) => { for (const el of root.querySelectorAll("*")) if (el.shadowRoot) { found.push(el.shadowRoot); walk(el.shadowRoot); } };
    walk(from);
    return found;
  };
  window.__bench = shadow
    ? {
        text: () => roots(document).flatMap((r) => [...r.children].map((c) => (c.tagName === "STYLE" || c.tagName === "LINK" ? "" : c.innerText || ""))).join("\n"),
        find: (sel) => document.querySelector(sel) || roots(document).map((r) => r.querySelector(sel)).find(Boolean) || null,
      }
    : { text: () => (document.body ? document.body.innerText : ""), find: (sel) => document.querySelector(sel) };
};

// Checks that run in the page: they get their values as arguments, since nothing else crosses over.
const READY = ([total, table, box]) =>
  !!document.body && window.__bench.text().includes(total) && !!window.__bench.find(box) &&
  (!table || !!window.__bench.find("table, [role=grid], [role=treegrid], canvas, .tabulator"));
const SHOWS = (text) => !!document.body && window.__bench.text().includes(text);

async function newPage(browser, profile) {
  const context = await browser.newContext({ viewport: { width: 1280, height: 900 } });
  await context.addInitScript(HELPERS, !!opts.shadow);
  const page = await context.newPage();
  // How firstSearch knows that the app heard the typing: a request or WebSocket message that carries the typed word
  page.sent = 0;
  const count = (data) => { if (data && data.includes(TYPED)) page.sent++; };
  page.on("request", (r) => { count(r.url()); count(r.postDataBuffer()); });
  page.on("websocket", (ws) => ws.on("framesent", (f) => count(f.payload)));
  const cdp = await context.newCDPSession(page);
  await cdp.send("Network.enable");
  if (opts.mode !== "reload") await cdp.send("Network.setCacheDisabled", { cacheDisabled: true });   // a developer's browser keeps its cache
  const p = PROFILES[profile || "desktop"];
  if (opts.shaper) {
    // shaper.py slows the network for every kind of traffic; Chrome only slows the CPU
    const r = await fetch(`${opts.shaper}/${profile || "desktop"}`);
    if (!r.ok) throw new Error("the shaper refused profile " + profile);
  } else if (p) {
    // Chrome's emulation: note that it does not slow WebSocket messages
    await cdp.send("Network.emulateNetworkConditions", { offline: false, latency: p.latency, downloadThroughput: p.down / 8, uploadThroughput: p.up / 8 });
  }
  if (p && p.cpu > 1) await cdp.send("Emulation.setCPUThrottlingRate", { rate: p.cpu });
  return { context, page };
}

async function open(page, t0) {
  await page.goto(opts.url, { waitUntil: "commit", timeout: 240000 });
  await page.waitForFunction(READY, [TOTAL, !!opts.table, BOX], { timeout: 240000, polling: 50 });
  return Date.now() - t0;
}

async function search(page, text, expect) {
  const box = page.locator(BOX).first();
  await box.click();
  await page.keyboard.press("ControlOrMeta+A");
  if (text) await page.keyboard.type(text);
  else await page.keyboard.press("Backspace");
  if (opts.enter) await page.keyboard.press("Enter");
  await page.waitForFunction(SHOWS, expect, { timeout: 60000, polling: "raf" });
}

// The first search that works, in ms since t0. A page that shows its HTML before its code has started doesn't
// hear keys typed too early (or empties the box when its code takes over). So after typing, watch whether the app
// heard it: a request or WebSocket message with the typed word was sent, or the count changed. If it did, wait,
// however slow the answer: typing again would cancel or restart the search. If nothing happened within QUIET
// (300 ms, plus the app's own pause after the last key, "pause"), type the search again. An app that remembers
// early keys and sends them once it has connected ("keeps") is typed in once, as a person would.
async function firstSearch(page, t0, limit = 240000) {
  const box = page.locator(BOX).first();
  let tries = 0;
  const type = async () => {
    const seen = page.sent;   // read before typing: the search may be on its way before the last key returns
    tries++;
    await box.click();
    await page.keyboard.press("ControlOrMeta+A");
    await page.keyboard.type(TYPED);
    if (opts.enter) await page.keyboard.press("Enter");
    return { at: Date.now(), seen };
  };
  let typed = await type();
  let shown = null, since = Date.now();
  while (Date.now() - t0 < limit) {
    const s = await page.evaluate(([sel, hits, total]) => {
      const text = window.__bench.text();
      return { ok: text.includes(hits), moved: !text.includes(total), value: (window.__bench.find(sel) || {}).value, text: text.length };
    }, [BOX, HITS, TOTAL]);
    if (s.ok) return { ms: Date.now() - t0, tries };
    if (s.text !== shown) { shown = s.text; since = Date.now(); }
    const live = page.sent > typed.seen || s.moved;
    // A live page that shows a wrong answer and has stopped changing for 30 s lost the search: a failed run
    if (live && s.value === TYPED && Date.now() - since > 30000) throw new Error("stale: the page stopped on a wrong answer");
    if (s.value !== TYPED || (!live && !opts.keeps && Date.now() - typed.at > QUIET)) typed = await type();
    await page.waitForTimeout(50);
  }
  throw new Error("no search worked");
}

async function load(browser) {
  const { context, page } = await newPage(browser, opts.profile);
  const bodies = [];
  let wsBytes = 0, requests = 0, counting = true;
  page.on("response", async (r) => {
    if (!counting) return;
    requests++;
    try { const b = await r.body(); bodies.push({ url: r.url(), raw: b.length, gz: zlib.gzipSync(b, { level: 6 }).length, type: r.headers()["content-type"] || "" }); } catch { /* redirects, aborted */ }
  });
  page.on("websocket", (ws) => ws.on("framereceived", (f) => { if (counting) wsBytes += typeof f.payload === "string" ? Buffer.byteLength(f.payload) : f.payload.length; }));
  const t0 = Date.now();
  const content = await open(page, t0);
  let usable = null, tries = null, failed = null;   // usable: a search typed now gives the right answer
  try { ({ ms: usable, tries } = await firstSearch(page, t0)); } catch (e) { failed = String(e.message || e).slice(0, 80); }
  counting = false;   // bytes are counted up to the first working search
  await page.waitForTimeout(1500);
  const sum = (k, f = () => true) => bodies.filter(f).reduce((a, b) => a + b[k], 0);
  const isJs = (b) => /javascript|ecmascript/.test(b.type) || /\.m?js(\?|$)/.test(b.url);
  const isWasm = (b) => /wasm/.test(b.type) || /\.wasm(\?|$)/.test(b.url) || /\.zip(\?|$)/.test(b.url);
  await context.close();
  const here = new URL(opts.url).host;
  const external = [...new Set(bodies.map((b) => { try { return new URL(b.url).host; } catch { return ""; } }).filter((h) => h && h !== here))];
  return { content_ms: content, usable_ms: usable, tries, failed, external, requests, raw_bytes: sum("raw"), gzip_bytes: sum("gz"), js_gzip_bytes: sum("gz", isJs), wasm_gzip_bytes: sum("gz", isWasm), ws_bytes: wsBytes };
}

async function interact(browser) {
  const { context, page } = await newPage(browser, opts.profile);
  await open(page, Date.now());
  try {
    await firstSearch(page, Date.now());   // a first search, so every app is running and warmed up the same way
    await search(page, "", TOTAL);
    const box = page.locator(BOX).first();
    await box.click();
    await page.keyboard.type("en");
    const t0 = Date.now();
    await page.keyboard.type("g");
    if (opts.enter) await page.keyboard.press("Enter");
    await page.waitForFunction(SHOWS, HITS, { timeout: 30000, polling: "raf" });
    const ms = Date.now() - t0;
    await context.close();
    return { search_ms: ms, failed: null };
  } catch (e) {
    await context.close();
    return { search_ms: null, failed: String(e.message || e).split("\n")[0].slice(0, 80) };   // the search never showed the right answer
  }
}

async function axe(browser) {
  const { context, page } = await newPage(browser, "desktop");
  await open(page, Date.now());
  await page.waitForTimeout(1500);
  await page.addScriptTag({ path: require.resolve("axe-core/axe.min.js") });
  const r = await page.evaluate(async () => {
    const res = await window.axe.run(document, { runOnly: { type: "tag", values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"] } });
    return res.violations.map((v) => ({ id: v.id, impact: v.impact, nodes: v.nodes.length, help: v.help }));
  });
  await context.close();
  return { violations: r };
}

async function crowd(browser) {
  // n users at once, each searching and clearing k times; every change's time is recorded
  const users = [];
  for (let i = 0; i < opts.n; i++) {
    const { page } = await newPage(browser, "desktop");
    await open(page, Date.now());
    await firstSearch(page, Date.now());
    await search(page, "", TOTAL);
    users.push(page);
  }
  console.log("START");
  const times = [];
  const t0 = Date.now();
  await Promise.all(users.map(async (page) => {
    for (let j = 0; j < opts.k; j++) {
      for (const [text, expect] of [["eng", HITS], ["", TOTAL]]) {
        const a = Date.now();
        await search(page, text, expect);
        times.push(Date.now() - a);
      }
    }
  }));
  const wall = Date.now() - t0;
  console.log("DONE");
  times.sort((a, b) => a - b);
  const q = (p) => times[Math.min(times.length - 1, Math.floor(p * times.length))];
  return { users: opts.n, changes: times.length, wall_ms: wall, p50_ms: q(0.5), p95_ms: q(0.95), max_ms: times[times.length - 1] };
}

// Save to screen: with the app running in its own development mode and open in the browser, changes a word in the
// app's file and times how long the page takes to show it. Two kinds of change, in turn, that every app has: the
// search box's grey text (what the page looks like) and the count's words (what the code works out). The wait
// between saves has a random part, so that a watcher that looks every N ms is not always caught at the same moment.
async function reload(browser) {
  const { context, page } = await newPage(browser, "desktop");
  await open(page, Date.now());
  const source = fs.readFileSync(opts.file, "utf8");
  const KINDS = {
    look: { find: "Search by name or role", put: (n) => `Search by name or role ${n}`, seen: ([, t]) => !!window.__bench.find(`[placeholder="${t}"]`) },
    code: { find: "} people", put: (n) => `} people ${n}`, seen: ([t]) => !!document.body && window.__bench.text().includes(t) },
  };
  for (const k of Object.values(KINDS)) if (!source.includes(k.find)) throw new Error(`"${k.find}" is not in ${opts.file}`);
  const out = [];
  for (let i = 0; i <= opts.runs; i++) {
    for (const [kind, k] of Object.entries(KINDS)) {
      await page.waitForTimeout(3000 + Math.random() * 1000);
      const mark = `v${100 + out.length}`;   // never a part of another one
      const t0 = Date.now();
      fs.writeFileSync(opts.file, source.replaceAll(k.find, k.put(mark)));
      let ms = null;
      try {
        await page.waitForFunction(k.seen, [`${opts.total} people ${mark}`, `Search by name or role ${mark}`], { timeout: 30000, polling: "raf" });
        ms = Date.now() - t0;
      } catch { await page.reload(); }   // never shown: a failed run, and the page is opened again
      out.push({ kind, ms, warm_up: i === 0 });
    }
  }
  fs.writeFileSync(opts.file, source);
  await context.close();
  return out;
}

(async () => {
  // CHROMIUM_PATH: use a browser already installed (the runs in results/ used Playwright's headless shell, build 1243)
  const browser = await chromium.launch(process.env.CHROMIUM_PATH ? { executablePath: process.env.CHROMIUM_PATH } : {});
  if (opts.mode === "sessions") {
    for (let i = 0; i < opts.n; i++) {
      const { page } = await newPage(browser, "desktop");
      await open(page, Date.now());
      if (i === 0) { console.log("FIRST"); await new Promise((r) => setTimeout(r, 4000)); }   // the runner reads the baseline now
    }
    console.log("READY");
    await new Promise(() => {});   // keep every session open until the runner kills us
  }
  if (opts.mode === "cpu") {
    // 50 searches and 50 clears on one page; the runner reads the server's CPU time around them
    const { page } = await newPage(browser, "desktop");
    await open(page, Date.now());
    await firstSearch(page, Date.now());
    await search(page, "", TOTAL);
    console.log("START");
    await page.waitForTimeout(1500);
    for (let i = 0; i < 50; i++) { await search(page, "eng", HITS); await search(page, "", TOTAL); }
    console.log("DONE");
    await new Promise(() => {});
  }
  if (opts.mode === "axe") { console.log(JSON.stringify(await axe(browser))); await browser.close(); return; }
  if (opts.mode === "reload") { for (const r of await reload(browser)) console.log(JSON.stringify(r)); await browser.close(); return; }
  if (opts.mode === "crowd") { console.log(JSON.stringify(await crowd(browser))); await browser.close(); return; }
  for (let i = 0; i < (opts.runs || 1); i++) {
    const r = opts.mode === "load" ? await load(browser) : await interact(browser);
    console.log(JSON.stringify({ run: i, ...r }));
  }
  await browser.close();
})().catch((e) => { console.log(JSON.stringify({ error: String(e).split("\n")[0] })); process.exit(1); });
