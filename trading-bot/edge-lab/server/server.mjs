// Edge Lab local server: static app + JSON API + Server-Sent Events for agent runs.
// Default: listens on 127.0.0.1 only, no login. With EDGE_LAB_PASSWORD every API call needs a session (see README).
// Always rejects unknown Host headers (DNS rebinding) and cross-origin writes.
import http from "node:http";
import fs from "node:fs";
import crypto from "node:crypto";
import path from "node:path";
import { execFile, spawn } from "node:child_process";
import os from "node:os";
import { fileURLToPath } from "node:url";
import { ResearchData, summary } from "./lib/data.mjs";
import { simulate } from "./lib/montecarlo.mjs";
import { portfolio } from "./lib/portfolio.mjs";
import { Store, id } from "./lib/store.mjs";
import { Agent, PERMISSIONS, MODELS, MODES } from "./lib/agent.mjs";
import { Auth } from "./lib/auth.mjs";

const ROOT = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
// Optional local secrets file (gitignored): EDGE_LAB_PASSWORD, EDGE_LAB_API_KEY, ALLOWED_HOSTS, PORT, HOST, CLAUDE_BIN, PYTHON.
if (fs.existsSync(path.join(ROOT, ".env"))) process.loadEnvFile(path.join(ROOT, ".env"));
const PORT = +(process.env.PORT || 3007);
const HOST = process.env.HOST || "127.0.0.1";
const PASSWORD = process.env.EDGE_LAB_PASSWORD || "";
const API_KEY = process.env.EDGE_LAB_API_KEY || process.env.ANTHROPIC_API_KEY || "";
const EXTRA_HOSTS = (process.env.ALLOWED_HOSTS || "").split(",").map((h) => h.trim().toLowerCase()).filter(Boolean);
// Bridge: lets a web front end you host elsewhere (e.g. your Lovable app) talk to this server on your computer,
// so the agent keeps running on your own Claude Code sign-in. Only the listed origins, and only with the pairing code.
const BRIDGE_ORIGINS = (process.env.EDGE_LAB_BRIDGE_ORIGINS || "").split(",").map((o) => o.trim().replace(/\/$/, "")).filter(Boolean);
if (!["127.0.0.1", "localhost", "::1"].includes(HOST) && PASSWORD.length < 12) {
  console.error(`Refusing to listen on ${HOST} without a password. Set EDGE_LAB_PASSWORD (12+ characters), or leave HOST unset.`);
  process.exit(1);
}
const RESEARCH = path.resolve(process.env.RESEARCH_DIR || path.join(ROOT, "..", "research"));
const LAB = path.join(RESEARCH, "lab");
const REPO = path.resolve(RESEARCH, "..", "..");
const PY = process.env.PYTHON || (process.platform === "win32" ? "python" : "python3");

const data = new ResearchData(LAB);
const store = new Store(process.env.EDGE_LAB_STORE || path.join(ROOT, "store"));
const agent = new Agent({ workspace: RESEARCH });
const auth = new Auth(store, PASSWORD);
const jobs = new Map();                       // jobId -> { events, listeners:Set, status, cancel, conversationId, experimentId }
const DEFAULT_SETTINGS = { permission: "analyze", model: "sonnet", userName: "Rotem", billing: "subscription", maxBudgetUsd: 2 };

const settings = () => ({ ...DEFAULT_SETTINGS, ...store.read("settings", {}) });
// One-time move off the CLI default model (Fable on some plans needs paid credits) to Sonnet.
{ const cur = store.read("settings", {}); if (cur.model === "" && !cur.modelMigrated) store.write("settings", { ...cur, model: "sonnet", modelMigrated: true }); }
const pairCode = () => {
  let b = store.read("bridge", null);
  if (!b?.code) b = store.write("bridge", { code: crypto.randomBytes(18).toString("base64url"), created: new Date().toISOString() });
  return b.code;
};
function bridgeRequest(req, url) {
  const origin = req.headers.origin;
  if (!origin || !BRIDGE_ORIGINS.includes(origin)) return null;
  const given = (req.headers.authorization || "").replace(/^Bearer\s+/i, "") || url.searchParams.get("token") || "";
  const a = Buffer.from(given), b = Buffer.from(pairCode());
  return { origin, ok: a.length === b.length && crypto.timingSafeEqual(a, b) };
}

// ---------------------------------------------------------------- helpers
const send = (res, code, body) => { res.writeHead(code, { "content-type": "application/json; charset=utf-8", "cache-control": "no-store" }); res.end(JSON.stringify(body)); };
const fail = (res, code, message) => send(res, code, { error: message });

async function body(req, max = 1.5e6) {
  let raw = ""; for await (const c of req) { raw += c; if (raw.length > max) throw Object.assign(new Error("Request too large"), { code: 413 }); }
  if (!raw) return {};
  try { return JSON.parse(raw); } catch { throw Object.assign(new Error("Body must be JSON"), { code: 400 }); }
}

function allowed(req) {
  const host = String(req.headers.host || "").toLowerCase();
  const hosts = [`localhost:${PORT}`, `127.0.0.1:${PORT}`, ...EXTRA_HOSTS.flatMap((h) => (h.includes(":") ? [h] : [h, `${h}:${PORT}`]))];
  if (!hosts.includes(host)) return { ok: false, why: `Host "${host}" is not allowed. Add it with ALLOWED_HOSTS=${host.split(":")[0]} (and set EDGE_LAB_PASSWORD).` };
  const origin = req.headers.origin;
  if (req.method !== "GET" && req.method !== "HEAD" && origin && !hosts.some((h) => origin === `http://${h}` || origin === `https://${h}`)) return { ok: false, why: "Cross-origin request blocked." };
  return { ok: true };
}

const SECURITY_HEADERS = {
  "content-security-policy": "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; img-src 'self' data:; connect-src 'self' ws://127.0.0.1:* ws://localhost:*; frame-ancestors 'none'; base-uri 'none'; form-action 'self'",
  "x-frame-options": "DENY", "x-content-type-options": "nosniff", "referrer-policy": "no-referrer", "permissions-policy": "camera=(), microphone=(), geolocation=()",
};
const isHttps = (req) => req.headers["x-forwarded-proto"] === "https" || !!req.socket.encrypted;

const MIME = { ".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8", ".svg": "image/svg+xml", ".json": "application/json", ".png": "image/png", ".ico": "image/x-icon", ".webmanifest": "application/manifest+json", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp", ".mp4": "video/mp4" };
const PUB_DATA = new Set(["avp.json", "grind.json"]);
function serveStatic(req, res, pathname) {
  const pub = path.join(ROOT, "public");
  // data/*.json: the research lab's fresh build first (research/lab), then the copies kept in public/data. Hand-written
  // page data (avp, grind, journal) always comes from public/data, the same files the published page uses.
  const dm = /^\/data\/([\w.-]+\.json)$/.exec(pathname);
  if (dm && !PUB_DATA.has(dm[1])) { const lf = path.join(LAB, dm[1]); if (fs.existsSync(lf)) { res.writeHead(200, { "content-type": MIME[".json"], "cache-control": "no-cache" }); return fs.createReadStream(lf).pipe(res); } }
  // js/engine/*.mjs: the server's maths (server/lib), shared with the browser - the static build copies them there.
  const em = /^\/js\/engine\/(\w+\.mjs)$/.exec(pathname);
  if (em && fs.existsSync(path.join(ROOT, "server", "lib", em[1]))) { res.writeHead(200, { "content-type": MIME[".js"], "cache-control": "no-cache" }); return fs.createReadStream(path.join(ROOT, "server", "lib", em[1])).pipe(res); }
  let f = path.normalize(path.join(pub, decodeURIComponent(pathname)));
  if (!f.startsWith(pub)) return fail(res, 403, "Forbidden");
  if (dm && !fs.existsSync(f)) return fail(res, 404, "Not found");
  if (!fs.existsSync(f) || fs.statSync(f).isDirectory()) f = path.join(pub, "index.html");
  const type = MIME[path.extname(f)] || "application/octet-stream";
  // The sky video and the satellite photos are large and never edited in place: let the browser keep them and fetch them in
  // byte ranges (a looping <video> seeks). Everything else stays no-cache so an edit shows on the next reload.
  if (/^\/(media|img\/earth)\//.test(pathname)) {
    const st = fs.statSync(f), rg = /^bytes=(\d*)-(\d*)$/.exec(req.headers.range || "");
    const base = { "content-type": type, "cache-control": "public, max-age=86400", "accept-ranges": "bytes", "last-modified": st.mtime.toUTCString() };
    if (rg && (rg[1] || rg[2])) {
      const start = rg[1] ? Number(rg[1]) : Math.max(0, st.size - Number(rg[2])), end = rg[1] && rg[2] ? Math.min(Number(rg[2]), st.size - 1) : st.size - 1;
      if (start >= st.size || start > end) { res.writeHead(416, { "content-range": `bytes */${st.size}` }); return res.end(); }
      res.writeHead(206, { ...base, "content-range": `bytes ${start}-${end}/${st.size}`, "content-length": end - start + 1 });
      return fs.createReadStream(f, { start, end }).pipe(res);
    }
    res.writeHead(200, { ...base, "content-length": st.size });
    return fs.createReadStream(f).pipe(res);
  }
  res.writeHead(200, { "content-type": type, "cache-control": "no-cache" });
  fs.createReadStream(f).pipe(res);
}

// ---------------------------------------------------------------- agent jobs
const LOOP_RULE = "Loop mode: you are working through this task in iterations without the user. Each iteration, make real progress (run, check, fix), then end with two lines: what you did and what is next. When the whole task is done, finish your reply with a line that says exactly LOOP_DONE.";

function startJob({ prompt, conversationId, experimentId, displayText, images = [], modes = [], loop = null }) {
  const s = settings();
  const jobId = id("job");
  const job = { id: jobId, events: [], listeners: new Set(), status: "running", conversationId, experimentId, startedAt: Date.now(), text: "", activity: [], cost: 0, iteration: 1, loop };
  jobs.set(jobId, job);

  const userMsg = { id: id("msg"), role: "user", text: displayText ?? prompt, images, modes, loop, at: new Date().toISOString() };
  const asst = { id: id("msg"), role: "assistant", text: "", status: "running", jobId, activity: [], at: new Date().toISOString() };
  store.update("conversations", [], (all) => {
    const c = all.find((x) => x.id === conversationId);
    c.messages.push(userMsg, asst); c.updatedAt = new Date().toISOString(); return all;
  });

  const emit = (e) => { job.events.push(e); for (const l of job.listeners) l(e); };
  const dataNote = dataJob.state === "downloading" ? "Market data is still downloading in the background (log: edge-lab/data-download.log). Scripts that need 1-minute bars will fail until it finishes; say so and show the last log lines instead of retrying." : "";
  const extraSystem = [...modes.map((m) => MODES[m]).filter(Boolean), loop ? LOOP_RULE : "", dataNote].filter(Boolean).join("\n");
  const billing = s.billing === "api" ? { mode: "api", apiKey: API_KEY, maxBudgetUsd: s.maxBudgetUsd } : { mode: "subscription" };

  const runOnce = (text) => {
    let iterText = "";
    const conv = store.read("conversations", []).find((c) => c.id === conversationId);
    const run = agent.run({ prompt: text, sessionId: conv?.sessionId, permission: s.permission, model: s.model, billing, extraSystem, onEvent: (e) => {
      if (e.type === "delta") { job.text += e.text; iterText += e.text; }
      if (e.type === "tool") job.activity.push({ id: e.id, summary: e.summary, phase: e.phase, name: e.name, command: e.command, ok: null });
      if (e.type === "tool_result") { const a = job.activity.find((x) => x.id === e.id); if (a) a.ok = e.ok; }
      if (e.type === "init" && e.sessionId) store.update("conversations", [], (all) => { const c = all.find((x) => x.id === conversationId); if (c) c.sessionId = e.sessionId; return all; });
      if (e.type === "limits") store.write("limits", { info: e.info, at: new Date().toISOString() });
      if (e.type === "result") {
        job.cost += e.costUsd || 0; e = { ...e, costUsd: job.cost }; job.result = e;
        if (!iterText && e.text && e.ok) { job.text += e.text; iterText = e.text; }
        if (e.usage) store.update("conversations", [], (all) => { const c = all.find((x) => x.id === conversationId); if (c) c.lastUsage = e.usage; return all; });
      }
      if (e.type === "error") job.error = e.message;
      if (e.type === "cancelled") job.cancelledFlag = true;
      if (e.type === "end") {
        const more = job.loop && !job.cancelledFlag && !job.error && job.result?.ok !== false && job.iteration < job.loop && !/LOOP_DONE/.test(iterText);
        if (more) {
          job.iteration++;
          const sep = `\n\n---\n**Loop · iteration ${job.iteration}/${job.loop}**\n\n`;
          job.text += sep; emit({ type: "delta", text: sep }); emit({ type: "phase", phase: "working", label: `Loop · iteration ${job.iteration}/${job.loop}` });
          job.cancel = runOnce(`Continue the task. This is iteration ${job.iteration} of at most ${job.loop}. Pick up where you stopped; finish with LOOP_DONE when the whole task is done.`);
          return;
        }
        job.text = job.text.replace(/\n?LOOP_DONE\s*$/m, "");
        finishJob(job, asst.id);
      }
      emit(e);
    } });
    return run.cancel;
  };

  job.cancel = runOnce(prompt);
  store.log("agent", loop ? `Agent loop started (${loop} iterations max)` : "Agent run started", { conversationId, experimentId, permission: s.permission, modes });
  return { jobId, userMsg, assistantMsg: asst };
}

function finishJob(job, msgId) {
  job.status = job.cancelledFlag ? "cancelled" : job.error || job.result?.ok === false ? "error" : "done";
  const r = job.result || {};
  store.update("conversations", [], (all) => {
    const c = all.find((x) => x.id === job.conversationId); if (!c) return all;
    const m = c.messages.find((x) => x.id === msgId); if (!m) return all;
    Object.assign(m, { text: job.text || (r.ok ? r.text || "" : ""), status: job.status, error: job.error || r.error || null, activity: job.activity, costUsd: job.cost || null, durationMs: Date.now() - job.startedAt, denied: r.denied || [], usage: r.usage || null, iterations: job.loop ? job.iteration : null });
    c.updatedAt = new Date().toISOString(); return all;
  });
  if (job.experimentId) {
    store.update("experiments", [], (all) => {
      const x = all.find((e) => e.id === job.experimentId); if (!x) return all;
      x.status = job.status === "done" ? "completed" : "draft";
      x.result = { text: job.text || (r.ok ? r.text || "" : ""), metrics: parseMetrics(job.text || ""), at: new Date().toISOString(), status: job.status, error: job.error || null, conversationId: job.conversationId };
      x.history.push({ at: new Date().toISOString(), status: x.status, note: job.status === "done" ? "Agent run completed" : `Agent run ${job.status}` });
      return all;
    });
  }
  store.log("agent", `Agent run ${job.status}`, { conversationId: job.conversationId, experimentId: job.experimentId, costUsd: r.costUsd ?? null, error: job.error || null });
  setTimeout(() => jobs.delete(job.id), 10 * 60 * 1000).unref();
}

/** The agent ends a test report with a fenced json block; keep the last one that parses. */
function parseMetrics(text) {
  const blocks = [...text.matchAll(/```json\s*([\s\S]*?)```/g)].map((m) => m[1]);
  for (const b of blocks.reverse()) { try { const o = JSON.parse(b); if (o && typeof o === "object") return o; } catch { /* next */ } }
  return null;
}

/** Slash commands at the start of a message: /rotem, /usage, /loop [N] (any order), "/rotem off", "/usage off". */
function parseCommands(text) {
  const on = new Set(), off = new Set(); let loop = null, t = text.trim(), m;
  for (;;) {
    if ((m = t.match(/^\/(rotem|usage)(\s+off)?(?=\s|$)\s*/i))) { (m[2] ? off : on).add(m[1].toLowerCase()); t = t.slice(m[0].length); continue; }
    if ((m = t.match(/^\/loop(?:\s+(\d+))?(?=\s|$)\s*/i))) { loop = Math.min(Math.max(+(m[1] || 5), 1), 10); t = t.slice(m[0].length); continue; }
    break;
  }
  return { on, off, loop, text: t };
}

/** The pinned "Main" conversation always exists. */
function ensureMain() {
  const all = store.read("conversations", []);
  if (all.some((c) => c.main)) return;
  const c = { id: id("conv"), title: "Main", main: true, pinned: true, modes: ["rotem"], createdAt: new Date().toISOString(), updatedAt: new Date().toISOString(), sessionId: null, messages: [] };
  store.write("conversations", [c, ...all]);
}

const UPLOADS = path.join(RESEARCH, ".edge-uploads");
function saveImages(list) {
  const out = [];
  for (const im of (Array.isArray(list) ? list : []).slice(0, 4)) {
    const mt = String(im.type || ""), ext = { "image/png": "png", "image/jpeg": "jpg", "image/webp": "webp", "image/gif": "gif" }[mt];
    if (!ext) throw Object.assign(new Error("Images must be PNG, JPEG, WebP or GIF."), { code: 400 });
    const buf = Buffer.from(String(im.data || "").replace(/^data:[^,]+,/, ""), "base64");
    if (!buf.length || buf.length > 6e6) throw Object.assign(new Error("Each image must be under 6 MB."), { code: 400 });
    fs.mkdirSync(UPLOADS, { recursive: true });
    if (!fs.existsSync(path.join(UPLOADS, ".gitignore"))) fs.writeFileSync(path.join(UPLOADS, ".gitignore"), "*\n");
    const file = `${Date.now()}-${crypto.randomBytes(4).toString("hex")}.${ext}`;
    fs.writeFileSync(path.join(UPLOADS, file), buf);
    out.push({ name: String(im.name || file).slice(0, 80), file });
  }
  return out;
}

function newConversation(title) {
  const c = { id: id("conv"), title: (title || "New research").slice(0, 80), createdAt: new Date().toISOString(), updatedAt: new Date().toISOString(), sessionId: null, modes: [], messages: [] };
  store.update("conversations", [], (all) => [c, ...all]);
  return c;
}

// ---------------------------------------------------------------- git history (fixed command, no user input)
function gitHistory() {
  return new Promise((resolve) => {
    execFile("git", ["-C", REPO, "log", "-n", "200", "--date=iso-strict", "--format=%H%x1f%ad%x1f%s", "--", path.relative(REPO, RESEARCH), path.join(path.relative(REPO, RESEARCH), "..", "pine")], { timeout: 15000 }, (err, out) => {
      if (err) return resolve([]);
      resolve(out.trim().split("\n").filter(Boolean).map((l) => { const [h, at, s] = l.split("\x1f"); return { id: h.slice(0, 10), at, type: "commit", title: s }; }));
    });
  });
}

// ---------------------------------------------------------------- routes
const routes = [];
const route = (method, pattern, fn) => routes.push({ method, re: new RegExp(`^${pattern.replace(/:(\w+)/g, "(?<$1>[^/]+)")}$`), fn });

route("GET", "/api/session", (req, res) => send(res, 200, { authRequired: auth.enabled, authenticated: !!auth.session(req) }));
route("POST", "/api/login", async (req, res) => {
  const b = await body(req), r = auth.login(req, res, String(b.password || ""), isHttps(req));
  if (!r.ok) return fail(res, r.code, r.error);
  store.log("security", "Signed in", { agent: String(req.headers["user-agent"] || "").slice(0, 80) }); send(res, 200, { ok: true });
});
route("POST", "/api/logout", (req, res) => { auth.logout(req, res); send(res, 200, { ok: true }); });
route("POST", "/api/bridge/regenerate", (req, res) => {
  if (bridgeRequest(req, new URL(req.url, "http://x"))) return fail(res, 403, "Regenerate the pairing code from Edge Lab on your computer.");
  store.write("bridge", null); store.log("security", "Pairing code regenerated"); send(res, 200, { code: pairCode() });
});
route("POST", "/api/logout-all", (req, res) => { auth.logoutAll(); auth.logout(req, res); store.log("security", "Signed out everywhere"); send(res, 200, { ok: true }); });

route("GET", "/api/health", async (req, res) => {
  const st = agent.status || (await agent.detect());
  send(res, 200, {
    agent: st, workspace: RESEARCH, settings: settings(), permissions: PERMISSIONS, models: MODELS, files: data.fileInfo(), runningJobs: [...jobs.values()].filter((j) => j.status === "running").length,
    security: { passwordProtected: auth.enabled, host: HOST, allowedHosts: EXTRA_HOSTS, sessions: Object.keys(store.read("sessions", {})).length,
      bridgeOrigins: BRIDGE_ORIGINS, pairCode: BRIDGE_ORIGINS.length && !bridgeRequest(req, new URL(req.url, "http://x")) ? pairCode() : null },
    billing: { apiKeyConfigured: !!API_KEY },
  });
});
route("POST", "/api/agent/detect", async (req, res) => send(res, 200, await agent.detect()));

route("GET", "/api/overview", async (req, res) => {
  const d = data.load(), S = d.strategies, live = S.filter((s) => s.status === "LIVE");
  const best = [...live].filter((s) => s.oosT != null).sort((a, b) => b.oosT - a.oosT)[0];
  const exps = store.read("experiments", []);
  send(res, 200, {
    updated: d.meta.updated, theoriesTested: d.meta.theoriesTested, rounds: d.meta.rounds, book: d.meta.book,
    counts: { total: S.length, live: live.length, watch: S.filter((s) => s.status === "WATCH").length, dead: S.filter((s) => s.status === "DEAD").length, experiments: exps.length },
    best: best ? summary(best) : null,
    liveExpectancy: live.length ? live.reduce((a, s) => a + (s.expectancy ?? 0), 0) / live.length : null,
    live: live.map(summary),
    recentExperiments: exps.slice(0, 5),
    activity: [...store.read("events", []).slice(0, 8), ...(await gitHistory()).slice(0, 8)].sort((a, b) => b.at.localeCompare(a.at)).slice(0, 8),
  });
});

route("GET", "/api/strategies", (req, res) => send(res, 200, data.load().strategies.map(summary)));
route("GET", "/api/strategies/:id", (req, res, p) => {
  const s = data.load().strategies.find((x) => x.id === p.id);
  return s ? send(res, 200, s) : fail(res, 404, "Strategy not found");
});
route("GET", "/api/sp", (req, res) => send(res, 200, data.load().sp || {}));
// The Algo: research/lab/algo.json from lab/algo_build.py ({} until the first build).
route("GET", "/api/algo", (req, res) => {
  let a = {}, b = null;
  try { a = JSON.parse(fs.readFileSync(process.env.ALGO_JSON || path.join(LAB, "algo.json"), "utf8")); } catch { /* not built yet */ }
  try { b = JSON.parse(fs.readFileSync(path.join(LAB, "book.json"), "utf8")); } catch { /* not built yet */ }
  send(res, 200, b ? { ...a, book: b } : a);
});
// AVP Pierce: research/lab/avp.json from research/prop/avp_engine2.py ({} until the first run).
route("GET", "/api/avp", (req, res) => {
  try { send(res, 200, JSON.parse(fs.readFileSync(path.join(LAB, "avp.json"), "utf8"))); } catch { send(res, 200, {}); }
});

// Prop account rules: the researched profiles (rules_mffu.json) and the user's corrections (rules_user.json), both read by payout/sim.mjs.
const RULES_DIR = process.env.PROP_RULES_DIR || path.join(RESEARCH, "botnq", "payout");
const rulesFile = (f, d) => { try { return JSON.parse(fs.readFileSync(path.join(RULES_DIR, f), "utf8")); } catch { return d; } };
route("GET", "/api/prop-rules", (req, res) => send(res, 200, { ...rulesFile("rules_mffu.json", {}), user: rulesFile("rules_user.json", {}) }));
route("PUT", "/api/prop-rules", async (req, res) => {
  const b = await body(req), base = Object.hasOwn(rulesFile("rules_mffu.json", {}).profiles || {}, b.profile) ? rulesFile("rules_mffu.json", {}).profiles[b.profile] : null;
  if (!base || typeof b.values !== "object" || !b.values) return fail(res, 400, "Unknown account profile");
  const next = {};
  for (const [k, v] of Object.entries(b.values)) {
    if (k === "name" || !Object.hasOwn(base, k)) return fail(res, 400, `Unknown rule: ${k}`);
    const ok = k.endsWith("_loss_type") ? ["eod", "intraday", "static"].includes(v) : k === "above_buffer_only" ? typeof v === "boolean" : v === null ? base[k].value === null || ["reset", "payout_cap", "max_payouts", "fund_lock", "eval_lock", "max_accounts"].includes(k) : typeof v === "number" && Number.isFinite(v) && v >= 0 && (!["split", "eval_consistency"].includes(k) || (v > 0 && v <= 1));
    if (!ok) return fail(res, 400, `Not a valid value for ${k}`);
    next[k] = { value: v, confirmed: new Date().toISOString() };
  }
  const all = { ...rulesFile("rules_user.json", {}), [b.profile]: next }, f = path.join(RULES_DIR, "rules_user.json"), tmp = `${f}.${process.pid}.tmp`;
  fs.writeFileSync(tmp, JSON.stringify(all, null, 1)); fs.renameSync(tmp, f); store.log("prop", "Prop account rules saved", { profile: b.profile });
  send(res, 200, { user: all });
});

route("POST", "/api/montecarlo", async (req, res) => {
  const b = await body(req);
  let returns, label;
  if (b.weights) { const p = portfolio(data, b.weights, {}); return send(res, 200, { ...p.montecarlo, label: "Portfolio" }); }
  const s = data.series(b.strategy); if (!s) return fail(res, 404, "No trade series for that strategy");
  returns = s.r; label = b.strategy;
  const st = data.load().strategies.find((x) => x.id === b.strategy);
  const horizon = b.horizon || Math.round(st.perYear);
  send(res, 200, { ...simulate(returns, { ...b, horizon }), label, units: s.units });
});

route("POST", "/api/portfolio", async (req, res) => { const b = await body(req); send(res, 200, portfolio(data, b.weights || {}, b)); });

route("GET", "/api/conversations", (req, res) => {
  ensureMain();
  const list = store.read("conversations", []).map(({ messages, ...c }) => ({ ...c, count: messages.length, preview: messages.find((m) => m.role === "user")?.text?.slice(0, 120) || "" }));
  list.sort((a, b) => (b.main ? 1 : 0) - (a.main ? 1 : 0) || (b.pinned ? 1 : 0) - (a.pinned ? 1 : 0) || b.updatedAt.localeCompare(a.updatedAt));
  send(res, 200, list);
});
route("PATCH", "/api/conversations/:id", async (req, res, p) => {
  const b = await body(req); let out;
  store.update("conversations", [], (all) => {
    const c = all.find((x) => x.id === p.id); if (!c) return all;
    if (typeof b.title === "string" && b.title.trim()) c.title = b.title.trim().slice(0, 80);
    if (typeof b.pinned === "boolean" && !c.main) c.pinned = b.pinned;
    if (Array.isArray(b.modes)) c.modes = b.modes.filter((m) => MODES[m]);
    out = c; return all;
  });
  return out ? send(res, 200, { ...out, messages: undefined }) : fail(res, 404, "Conversation not found");
});
route("GET", "/api/usage", (req, res) => {
  const today = new Date().toISOString().slice(0, 10);
  const runs = store.read("events", []).filter((e) => e.type === "agent" && e.at.startsWith(today) && /^Agent (run|loop) (done|error|cancelled)/.test(e.title));
  send(res, 200, { limits: store.read("limits", null), today: { runs: runs.length, costUsd: runs.reduce((a, e) => a + (e.costUsd || 0), 0) } });
});
route("GET", "/api/uploads/:file", (req, res, p) => {
  if (!/^[\w.-]+\.(png|jpg|webp|gif)$/.test(p.file)) return fail(res, 400, "Bad file name");
  const f = path.join(UPLOADS, p.file); if (!fs.existsSync(f)) return fail(res, 404, "Not found");
  res.writeHead(200, { "content-type": { png: "image/png", jpg: "image/jpeg", webp: "image/webp", gif: "image/gif" }[p.file.split(".").pop()], "cache-control": "private, max-age=86400" });
  fs.createReadStream(f).pipe(res);
});
route("GET", "/api/conversations/:id", (req, res, p) => {
  const c = store.read("conversations", []).find((x) => x.id === p.id);
  return c ? send(res, 200, c) : fail(res, 404, "Conversation not found");
});
route("DELETE", "/api/conversations/:id", (req, res, p) => { store.update("conversations", [], (a) => a.filter((c) => c.id !== p.id)); send(res, 200, { ok: true }); });

route("POST", "/api/chat", async (req, res) => {
  const b = await body(req, 32e6);
  const raw = String(b.message || "").trim();
  if (!raw && !b.images?.length) return fail(res, 400, "Message is empty");
  if (raw.length > 20000) return fail(res, 400, "Message is too long (20,000 characters max)");
  const cmd = parseCommands(raw);
  let conv = b.conversationId ? store.read("conversations", []).find((c) => c.id === b.conversationId) : null;
  if (b.conversationId && !conv) return fail(res, 404, "Conversation not found");
  // Mode switches are sticky per conversation.
  const nextModes = new Set(conv?.modes || []); cmd.on.forEach((m) => nextModes.add(m)); cmd.off.forEach((m) => nextModes.delete(m));
  if (!cmd.text && !b.images?.length) {
    if (conv) store.update("conversations", [], (all) => { const c = all.find((x) => x.id === conv.id); c.modes = [...nextModes]; return all; });
    return send(res, 200, { conversationId: conv?.id || null, modes: [...nextModes], commandOnly: true });
  }
  const st = agent.status || (await agent.detect());
  if (!st.available) return fail(res, 503, st.error || "Claude Code CLI is not available");
  if (conv && [...jobs.values()].some((j) => j.status === "running" && j.conversationId === conv.id)) return fail(res, 409, "This conversation already has a run in progress");
  const images = saveImages(b.images);
  if (!conv) conv = newConversation(cmd.text || "Image");
  store.update("conversations", [], (all) => { const c = all.find((x) => x.id === conv.id); c.modes = [...nextModes]; return all; });
  const context = b.context ? `\n\n[Context from the Edge Lab screen: ${String(b.context).slice(0, 2000)}]` : "";
  const att = b.attachment && typeof b.attachment.content === "string" ? { name: String(b.attachment.name || "file").slice(0, 120), content: b.attachment.content.slice(0, 200000) } : null;
  const attached = att ? `\n\n[Attached file: ${att.name}]\n\`\`\`\n${att.content}\n\`\`\`` : "";
  const pics = images.length ? `\n\n[Attached image${images.length > 1 ? "s" : ""}: look at ${images.length > 1 ? "each" : "it"} with the Read tool: ${images.map((i) => path.join(UPLOADS, i.file)).join(", ")}]` : "";
  const text = cmd.text || "Look at the attached image.";
  const job = startJob({ prompt: text + attached + pics + context, displayText: att ? `${text}\n\n📎 ${att.name}` : text, conversationId: conv.id, images, modes: [...nextModes], loop: cmd.loop });
  send(res, 200, { conversationId: conv.id, modes: [...nextModes], ...job });
});

route("GET", "/api/jobs/:id/stream", (req, res, p) => {
  const job = jobs.get(p.id);
  if (!job) return fail(res, 404, "Run not found or already finished");
  res.writeHead(200, { "content-type": "text/event-stream", "cache-control": "no-store", connection: "keep-alive" });
  const write = (e) => res.write(`data: ${JSON.stringify(e)}\n\n`);
  job.events.forEach(write);
  if (job.status !== "running") return res.end();
  const l = (e) => { write(e); if (e.type === "end") res.end(); };
  job.listeners.add(l);
  const ping = setInterval(() => res.write(": ping\n\n"), 15000);
  req.on("close", () => { job.listeners.delete(l); clearInterval(ping); });
});
route("POST", "/api/jobs/:id/cancel", (req, res, p) => {
  const job = jobs.get(p.id);
  if (!job || job.status !== "running") return fail(res, 404, "No running job with that id");
  job.cancel(); send(res, 200, { ok: true });
});

// Experiments: Draft -> Running -> Completed -> Reviewed -> Accepted / Rejected
const EXP_FIELDS = ["name", "hypothesis", "entry", "exit", "filters", "params", "notes"];
const NEXT = { draft: ["running"], running: ["completed", "draft"], completed: ["reviewed", "draft"], reviewed: ["accepted", "rejected", "draft"], accepted: [], rejected: ["draft"] };
route("GET", "/api/experiments", (req, res) => send(res, 200, store.read("experiments", [])));
route("POST", "/api/experiments", async (req, res) => {
  const b = await body(req); const d = data.load();
  const base = b.baseId ? d.strategies.find((s) => s.id === b.baseId) : null;
  if (b.baseId && !base) return fail(res, 404, "Base strategy not found");
  const snapshot = base ? { entry: base.entry || base.rule || "", exit: base.exit || "", filters: "", params: base.params ? JSON.stringify(base.params) : "" } : { entry: "", exit: "", filters: "", params: "" };
  const x = { id: id("exp"), createdAt: new Date().toISOString(), status: "draft", baseId: base?.id || null, baseName: base?.name || null, base: snapshot,
    name: String(b.name || (base ? `${base.name} variation` : "Untitled experiment")).slice(0, 120), hypothesis: String(b.hypothesis || ""),
    entry: b.entry ?? snapshot.entry, exit: b.exit ?? snapshot.exit, filters: b.filters ?? "", params: b.params ?? snapshot.params, notes: String(b.notes || ""),
    history: [{ at: new Date().toISOString(), status: "draft", note: base ? `Created from ${base.name}` : "Created" }], result: null };
  store.update("experiments", [], (a) => [x, ...a]); store.log("experiment", `Experiment created: ${x.name}`, { experimentId: x.id });
  send(res, 200, x);
});
route("POST", "/api/experiments/:id/duplicate", (req, res, p) => {
  const src = store.read("experiments", []).find((e) => e.id === p.id); if (!src) return fail(res, 404, "Experiment not found");
  const x = { ...structuredClone(src), id: id("exp"), name: `${src.name} (copy)`, createdAt: new Date().toISOString(), status: "draft", result: null, history: [{ at: new Date().toISOString(), status: "draft", note: `Duplicated from ${src.name}` }] };
  store.update("experiments", [], (a) => [x, ...a]); store.log("experiment", `Experiment duplicated: ${x.name}`, { experimentId: x.id }); send(res, 200, x);
});
route("PATCH", "/api/experiments/:id", async (req, res, p) => {
  const b = await body(req); let out, err;
  store.update("experiments", [], (all) => {
    const x = all.find((e) => e.id === p.id); if (!x) { err = [404, "Experiment not found"]; return all; }
    if (b.status && b.status !== x.status) {
      if (!NEXT[x.status].includes(b.status) || b.status === "running") { err = [400, `Cannot move from ${x.status} to ${b.status}`]; return all; }
      x.status = b.status; x.history.push({ at: new Date().toISOString(), status: b.status, note: String(b.note || "") });
    }
    if (x.status === "draft") {
      for (const f of EXP_FIELDS) if (f in b) x[f] = String(b[f]);
    } else if ("notes" in b) {
      x.notes = String(b.notes);
    }
    out = x; return all;
  });
  if (err) return fail(res, ...err);
  if (b.status) store.log("experiment", `Experiment ${b.status}: ${out.name}`, { experimentId: out.id });
  send(res, 200, out);
});
route("DELETE", "/api/experiments/:id", (req, res, p) => { store.update("experiments", [], (a) => a.filter((e) => e.id !== p.id)); send(res, 200, { ok: true }); });
route("POST", "/api/experiments/:id/run", async (req, res, p) => {
  const x = store.read("experiments", []).find((e) => e.id === p.id); if (!x) return fail(res, 404, "Experiment not found");
  if (x.status !== "draft") return fail(res, 400, "Only a draft can be run");
  const st = agent.status || (await agent.detect()); if (!st.available) return fail(res, 503, st.error || "Claude Code CLI is not available");
  if (settings().permission === "read") return fail(res, 400, "Running an experiment needs the Analyze or Build permission level (Settings).");
  const changed = EXP_FIELDS.filter((f) => ["entry", "exit", "filters", "params"].includes(f) && (x[f] || "") !== (x.base[f] || ""));
  const prompt = [`Run this Edge Lab experiment and report the result.`, `Experiment: ${x.name}`, x.baseName ? `Base strategy: ${x.baseName} (id ${x.baseId}). Keep the original strategy files unchanged; write the variation as a new script.` : `New strategy.`,
    x.hypothesis && `Hypothesis: ${x.hypothesis}`, `Entry: ${x.entry || "(as base)"}`, `Exit: ${x.exit || "(as base)"}`, x.filters && `Filters: ${x.filters}`, x.params && `Parameters: ${x.params}`,
    changed.length ? `Changed vs base: ${changed.join(", ")}.` : `No rule changes vs base: reproduce the base result.`, x.notes && `Notes: ${x.notes}`,
    `Use the research gates (choose on 2012-19, judge 2020-26 once, costs, random twin) and end with the json metrics block.`].filter(Boolean).join("\n");
  const conv = newConversation(`Experiment: ${x.name}`);
  store.update("experiments", [], (all) => { const e = all.find((y) => y.id === x.id); e.status = "running"; e.history.push({ at: new Date().toISOString(), status: "running", note: "Sent to the research agent" }); e.conversationId = conv.id; return all; });
  const job = startJob({ prompt, conversationId: conv.id, experimentId: x.id });
  send(res, 200, { conversationId: conv.id, ...job });
});

route("GET", "/api/history", async (req, res) => {
  const convs = store.read("conversations", []).map((c) => ({ id: c.id, at: c.createdAt, type: "conversation", title: c.title, conversationId: c.id }));
  const all = [...store.read("events", []), ...convs, ...(await gitHistory())].sort((a, b) => b.at.localeCompare(a.at));
  send(res, 200, all);
});

route("GET", "/api/settings", (req, res) => send(res, 200, settings()));
route("PUT", "/api/settings", async (req, res) => {
  const b = await body(req), cur = settings();
  if (b.permission && !PERMISSIONS[b.permission]) return fail(res, 400, "Unknown permission level");
  if ("model" in b && !MODELS.some((m) => m.id === b.model)) return fail(res, 400, "Unknown model");
  if (b.billing && !["subscription", "api"].includes(b.billing)) return fail(res, 400, "Unknown billing mode");
  if (b.billing === "api" && !API_KEY) return fail(res, 400, "No API key on the server. Start it with EDGE_LAB_API_KEY set (see README); the key never goes through the browser.");
  const budget = "maxBudgetUsd" in b ? Math.min(Math.max(+b.maxBudgetUsd || 0, 0.1), 50) : cur.maxBudgetUsd;
  const next = { ...cur, ...(b.permission && { permission: b.permission }), ...("model" in b && { model: b.model }), ...(b.billing && { billing: b.billing }), maxBudgetUsd: budget };
  store.write("settings", next); store.log("settings", `Agent settings changed`, { permission: next.permission, model: next.model || "default", billing: next.billing });
  send(res, 200, next);
});

// Rebuild research/lab/data.json from the registry script (fixed command).
route("POST", "/api/data/rebuild", (req, res) => {
  execFile(PY, ["build.py"], { cwd: LAB, timeout: 120000 }, (err, stdout, stderr) => {
    if (err) return fail(res, 500, `build.py failed: ${(stderr || err.message).trim().slice(-500)}`);
    store.log("data", "Lab data rebuilt", {}); send(res, 200, { ok: true, output: stdout.trim() });
  });
});

// ---------------------------------------------------------------- server
const server = http.createServer(async (req, res) => {
  try {
    for (const [k, v] of Object.entries(SECURITY_HEADERS)) res.setHeader(k, v);
    const url = new URL(req.url, `http://${req.headers.host}`);
    const bridge = url.pathname.startsWith("/api/") ? bridgeRequest(req, url) : null;
    if (bridge) {
      res.setHeader("access-control-allow-origin", bridge.origin); res.setHeader("vary", "Origin");
      if (req.method === "OPTIONS") {
        res.writeHead(204, { "access-control-allow-methods": "GET, POST, PUT, PATCH, DELETE", "access-control-allow-headers": "content-type, authorization",
          "access-control-allow-private-network": "true", "access-control-max-age": "600" });
        return res.end();
      }
      if (!bridge.ok) return fail(res, 401, "Pairing code missing or wrong. Copy it from Edge Lab → Settings on your computer.");
    } else {
      const gate = allowed(req);
      if (!gate.ok) return fail(res, 403, gate.why);
    }
    if (url.pathname.startsWith("/api/")) {
      if (!bridge && !["/api/session", "/api/login"].includes(url.pathname) && !auth.session(req)) return fail(res, 401, "Sign in required.");
      for (const r of routes) {
        const m = r.method === req.method && url.pathname.match(r.re);
        if (m) return await r.fn(req, res, m.groups || {}, url);
      }
      return fail(res, 404, "Unknown endpoint");
    }
    serveStatic(req, res, url.pathname);
  } catch (e) {
    console.error(e);
    if (!res.headersSent) fail(res, e.code && Number.isInteger(e.code) ? e.code : 500, e.message);
  }
});

// Raw 1-minute data: downloaded automatically in the background the first time (see research/DATA.md).
const EDGE_DATA = path.resolve(process.env.EDGE_DATA || path.join(os.homedir(), "edge-data"));
const dataJob = { state: "unknown", log: path.join(ROOT, "data-download.log") };
function dataReady() {
  const hd = path.join(EDGE_DATA, "histdata");
  const hasHist = fs.existsSync(hd) && fs.readdirSync(hd).some((f) => /NSXUSD.*\.zip$/i.test(f));
  return hasHist || fs.existsSync(path.join(EDGE_DATA, "duka", "USATECHIDXUSD.npz"));
}
function ensureData() {
  if (dataReady()) { dataJob.state = "ready"; return; }
  if (process.env.EDGE_LAB_NO_DATA_DOWNLOAD) { dataJob.state = "missing"; return; }
  dataJob.state = "downloading";
  const out = fs.openSync(dataJob.log, "a");
  const child = spawn(PY, ["multi/duka.py", "USATECHIDXUSD"], { cwd: RESEARCH, env: { ...process.env, EDGE_DATA }, stdio: ["ignore", out, out], windowsHide: true });
  child.on("error", (e) => { dataJob.state = "failed"; dataJob.error = e.message; });
  child.on("exit", (code) => { dataJob.state = dataReady() ? "ready" : "failed"; dataJob.error = code ? `exit ${code}, see ${dataJob.log}` : null; store.log("data", `Market data download ${dataJob.state}`, { code }); });
  store.log("data", "Market data download started (NQ 1-minute, 2012-2026)", { folder: EDGE_DATA });
}
route("GET", "/api/data/status", (req, res) => {
  let tail = ""; try { tail = fs.readFileSync(dataJob.log, "utf8").split(/\r?\n/).filter(Boolean).slice(-3).join("\n"); } catch { /* no log yet */ }
  send(res, 200, { ...dataJob, folder: EDGE_DATA, tail });
});

server.on("error", (e) => { console.error(e.code === "EADDRINUSE" ? `Port ${PORT} is in use. Start with PORT=3008 npm start.` : e.message); process.exit(1); });
server.listen(PORT, HOST, async () => {
  const st = await agent.detect();
  console.log(`Edge Lab  →  http://localhost:${PORT}${HOST !== "127.0.0.1" ? `  (listening on ${HOST})` : ""}`);
  console.log(`Access    →  ${auth.enabled ? "password required" : "this computer only, no login"}${EXTRA_HOSTS.length ? ` · extra hosts: ${EXTRA_HOSTS.join(", ")}` : ""}`);
  if (BRIDGE_ORIGINS.length) console.log(`Bridge    →  ${BRIDGE_ORIGINS.join(", ")} · pairing code: ${pairCode()}`);
  console.log(`Billing   →  ${settings().billing === "api" ? (API_KEY ? "Claude API key (per-run cap)" : "API selected but no key set") : "your Claude subscription (Claude Code sign-in)"}`);
  console.log(`Workspace →  ${RESEARCH}`);
  console.log(`Agent     →  ${st.available ? `Claude Code ${st.version}` : st.error}`);
  ensureData();
  console.log(`Data      →  ${EDGE_DATA} · ${dataJob.state === "downloading" ? `downloading in the background (log: ${dataJob.log})` : dataJob.state}`);
});
