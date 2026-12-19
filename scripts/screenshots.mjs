// Toma las capturas del portafolio con Chrome en modo invisible (sin dependencias:
// Node 22+ trae fetch y WebSocket). Usa un perfil temporal, nunca el Chrome normal.
// Uso:  node scripts\screenshots.mjs
import { spawn } from "node:child_process";
import { mkdirSync, writeFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";

const BASE = "http://localhost:8069";
const DB = "portfolio";
const CHROME = "C:/Program Files/Google/Chrome/Application/chrome.exe";
const PORT = 9333;
const OUT = join(dirname(fileURLToPath(import.meta.url)), "..", "docs", "screenshots");
const PROFILE = join(tmpdir(), "odoo-portfolio-shots");
const ACTION = "/odoo/action-service_request.action_service_request";

const SHOTS = [
  { user: "admin", file: "01-backend-kanban", url: ACTION, wait: ".o_kanban_record" },
  { user: "admin", file: "02-backend-form", url: `${ACTION}/1`, wait: ".o_field_one2many .o_data_row" },
  { user: "admin", file: "03-backend-audit-tab", url: `${ACTION}/1`, wait: ".o_field_one2many .o_data_row",
    before: `document.querySelector('.o_notebook_headers a[name="audit"]').click()` },
  { user: "admin", file: "04-audit-log", url: "/odoo/action-service_request.action_service_request_audit", wait: ".o_data_row" },
  { user: "admin", file: "05-pdf-report", url: "/report/html/service_request.report_service_request/1", wait: ".page", fullPage: true },
  { user: "demo", file: "06-technician-view", url: `${ACTION}/4`, wait: ".o_form_view .o_statusbar_buttons" },
  { user: "portal", file: "07-portal-list", url: "/my/requests", wait: ".o_portal_my_doc_table" },
  { user: "portal", file: "08-portal-detail", url: "/my/requests/5", wait: ".o_portal_chatter", settle: 5000 },
  { user: "portal", file: "09-portal-new-request", url: "/my/requests/new", wait: "form[action='/my/requests/new']" },
];

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function login(login) {
  const res = await fetch(`${BASE}/web/session/authenticate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ jsonrpc: "2.0", method: "call", params: { db: DB, login, password: login } }),
  });
  const body = await res.json();
  if (body.error) throw new Error(`Login ${login}: ${body.error.data?.message || body.error.message}`);
  const cookie = res.headers.getSetCookie().find((c) => c.startsWith("session_id="));
  return cookie.split(";")[0].split("=")[1];
}

class Cdp {
  constructor(wsUrl) { this.ws = new WebSocket(wsUrl); this.id = 0; this.pending = new Map(); }
  async open() {
    await new Promise((ok, ko) => { this.ws.onopen = ok; this.ws.onerror = ko; });
    this.ws.onmessage = (ev) => {
      const msg = JSON.parse(ev.data);
      if (msg.id && this.pending.has(msg.id)) {
        const { ok, ko } = this.pending.get(msg.id);
        this.pending.delete(msg.id);
        msg.error ? ko(new Error(msg.error.message)) : ok(msg.result);
      }
    };
  }
  send(method, params = {}) {
    const id = ++this.id;
    this.ws.send(JSON.stringify({ id, method, params }));
    return new Promise((ok, ko) => this.pending.set(id, { ok, ko }));
  }
  async eval(expression) {
    const r = await this.send("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true });
    return r.result.value;
  }
  async waitFor(selector, timeout = 30000) {
    const end = Date.now() + timeout;
    while (Date.now() < end) {
      if (await this.eval(`!!document.querySelector(${JSON.stringify(selector)})`)) return;
      await sleep(300);
    }
    throw new Error(`Timeout waiting for ${selector}`);
  }
}

rmSync(PROFILE, { recursive: true, force: true });
mkdirSync(OUT, { recursive: true });
const chrome = spawn(CHROME, [
  "--headless=new", "--disable-gpu", "--hide-scrollbars", "--lang=en-US", `--remote-debugging-port=${PORT}`,
  `--user-data-dir=${PROFILE}`, "--window-size=1440,900", "about:blank",
], { stdio: "ignore" });

try {
  let version;
  for (let i = 0; i < 50 && !version; i++) {
    try { version = await (await fetch(`http://127.0.0.1:${PORT}/json/version`)).json(); } catch { await sleep(200); }
  }
  const targets = await (await fetch(`http://127.0.0.1:${PORT}/json/list`)).json();
  const page = new Cdp(targets.find((t) => t.type === "page").webSocketDebuggerUrl);
  await page.open();
  await page.send("Page.enable");
  await page.send("Network.enable");
  await page.send("Emulation.setDeviceMetricsOverride", { width: 1440, height: 900, deviceScaleFactor: 1, mobile: false });

  const sessions = {};
  for (const shot of SHOTS) {
    sessions[shot.user] ??= await login(shot.user);
    await page.send("Network.clearBrowserCookies");
    await page.send("Network.setCookie", { name: "session_id", value: sessions[shot.user], url: BASE });
    await page.send("Page.navigate", { url: BASE + shot.url });
    await page.waitFor(shot.wait);
    if (shot.before) { await page.eval(shot.before); }
    await sleep(shot.settle ?? 2000);
    const params = { format: "png" };
    if (shot.fullPage) {
      const { cssContentSize: s } = await page.send("Page.getLayoutMetrics");
      Object.assign(params, { captureBeyondViewport: true, clip: { x: 0, y: 0, width: s.width, height: s.height, scale: 1 } });
    }
    const { data } = await page.send("Page.captureScreenshot", params);
    writeFileSync(join(OUT, `${shot.file}.png`), Buffer.from(data, "base64"));
    console.log("saved", `${shot.file}.png`);
  }
} finally {
  chrome.kill();
}
