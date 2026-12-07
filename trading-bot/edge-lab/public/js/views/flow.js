// Flow: order-flow chart in the style of the Deepcharts setup from the user's video (Big Trades + manual Volume Profile +
// risk sizing). Live data comes from NinjaTrader through trading-bot/flow/FlowBridge.cs (ws://127.0.0.1:8765), or from a
// built-in demo feed. Settings defaults = the video's: Big Trades aggregate trades, filter 30, std dev 2.5, size 5-10,
// opacity 10-40 %; Volume Profile delta + total volume, tick grouping 1, value area 68 %, POC magenta, outside-VA yellow,
// VA lines teal, peak & valley sensitivity 40 (high/low excluded), VWAP yellow dashed, RTH filter.
import { esc, toast } from "../util.js";

const KEY = "edge.flow.settings", PKEY = "edge.flow.profiles";
const DEF = {
  url: "ws://127.0.0.1:8765", filterMin: 30, filterMax: 0, stdDev: 2.5, minSize: 5, maxSize: 10, minOp: 10, maxOp: 40, showText: true,
  askColor: "#19e619", bidColor: "#ff1a1a", upColor: "#1fd65f", dnColor: "#7b3fd6", bg: "#08080a", grid: "#141418",
  va: 68, pocColor: "#ff00ff", outColor: "#f2d04b", inColor: "#e8913a", vaLine: "#4f9aa6", vwapColor: "#ffd400", valleys: true, sens: 40,
  deltaPos: "#1fd65f", deltaNeg: "#7b3fd6", rth: true, risk: 300, exec: "MNQ",
};
const load = (k, d) => { try { const v = localStorage.getItem(k); return v ? { ...d, ...JSON.parse(v) } : { ...d }; } catch { return { ...d }; } };
const loadArr = (k) => { try { return JSON.parse(localStorage.getItem(k) || "[]"); } catch { return []; } };
const save = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* private mode */ } };
const NY = new Intl.DateTimeFormat("en-US", { timeZone: "America/New_York", hour: "2-digit", minute: "2-digit", hour12: false });
const nyMin = (ms) => { const [h, m] = NY.format(ms).split(":").map(Number); return (h % 24) * 60 + m; };
const hhmm = (ms) => NY.format(ms);

export default async function flow(main) {
  const S = load(KEY, DEF); document.body.classList.add("fl-mode");
  let profiles = loadArr(PKEY);                                   // [{a: minute ms, b: minute ms}]
  const D = { tick: 0.25, pv: 20, sym: "—", bars: new Map(), keys: [], bigs: [], last: null, agg: null, book: { a: new Map(), b: new Map() } };
  const V = { barW: 8, end: null, follow: true, yLo: null, yHi: null, autoY: true, tool: null, drag: null, sel: null, mouse: null, stopPx: null, entryPx: null };
  let ws = null, demoT = null, raf = 0, dirty = true, status = "off";

  main.innerHTML = `
    <div class="fl">
      <div class="fl-bar">
        <span class="fl-dot" id="fl-dot"></span><b id="fl-sym">—</b><span class="fl-muted" id="fl-stat">not connected</span>
        <div class="fl-sp"></div>
        <button class="fl-btn" id="fl-conn" title="Connect to NinjaTrader FlowBridge">Connect</button>
        <button class="fl-btn" id="fl-demo" title="Demo feed (no NinjaTrader needed)">Demo</button>
        <button class="fl-btn" id="fl-prof" title="Draw a volume profile: drag across bars">Profile</button>
        <button class="fl-btn" id="fl-day" title="Today's RTH profile on the right">Daily VP</button>
        <button class="fl-btn" id="fl-clear" title="Remove drawn profiles">Clear</button>
        <button class="fl-btn" id="fl-set" title="Settings">Settings</button>
      </div>
      <div class="fl-body">
        <canvas id="fl-cv"></canvas>
        <aside class="fl-side">
          <div class="fl-card"><div class="fl-h">RISK</div>
            <label>Risk $ <input id="fl-risk" type="number" min="10" step="10" value="${S.risk}"></label>
            <label>Execute on <select id="fl-exec"><option${S.exec === "MNQ" ? " selected" : ""}>MNQ</option><option${S.exec === "NQ" ? " selected" : ""}>NQ</option></select></label>
            <div class="fl-row"><button class="fl-btn" id="fl-setE">Set entry</button><button class="fl-btn" id="fl-setS">Set stop</button></div>
            <div id="fl-rout" class="fl-out">Click "Set entry" / "Set stop", then click the chart.</div></div>
          <div class="fl-card"><div class="fl-h">DOM</div><div id="fl-dom" class="fl-dom"></div></div>
        </aside>
      </div>
      <div class="fl-modal" id="fl-modal" hidden></div>
    </div>`;
  const cv = main.querySelector("#fl-cv"), ctx = cv.getContext("2d"), $ = (s) => main.querySelector(s);

  // ------------------------------------------------------------------ data
  const snap = (p) => Math.round(p / D.tick);                     // price -> ticks
  function bar(ms) {
    const k = Math.floor(ms / 60000) * 60000; let b = D.bars.get(k);
    if (!b) { b = { t: k, o: null, h: -Infinity, l: Infinity, c: null, v: 0, lv: new Map(), pv: 0 }; D.bars.set(k, b); D.keys.push(k); if (D.keys.length > 1 && D.keys[D.keys.length - 2] > k) D.keys.sort((x, y) => x - y); }
    return b;
  }
  function print(ts, p, s, a) {                                    // one exchange print
    if (!(p > 0) || !(s > 0)) return;
    if (D.last != null && Math.abs(p / D.last - 1) > 0.0025) { D.odd = (D.odd || 0) + 1; if (D.odd < 50) return; }   // stray print (> 0.25 % away): skip, unless the market really moved
    D.odd = 0;
    const b = bar(ts); if (b.o == null) b.o = p; b.h = Math.max(b.h, p); b.l = Math.min(b.l, p); b.c = p; b.v += s; b.pv += p * s;
    const t = snap(p), L = b.lv.get(t) || [0, 0]; if (a < 0) L[0] += s; else if (a > 0) L[1] += s; else { L[0] += s / 2; L[1] += s / 2; } b.lv.set(t, L);
    D.last = p;
    const g = D.agg;                                                 // aggregate trades: same timestamp + same aggressor
    if (g && g.ts === ts && g.a === a) { g.s += s; g.pw += p * s; return; }
    if (g) flushAgg(); D.agg = { ts, a, s, pw: p * s, p0: p };
  }
  function flushAgg() {
    const g = D.agg; D.agg = null; if (!g || g.s < Math.min(5, S.filterMin)) return;
    D.bigs.push({ ts: g.ts, p: g.pw / g.s, s: g.s, a: g.a }); if (D.bigs.length > 200000) D.bigs.splice(0, 50000);
  }
  function onMsgs(arr) {
    for (const m of arr) {
      if (m.k === "t") print(m.ts, m.p, m.s, m.a);
      else if (m.k === "d") { const book = D.book[m.sd]; if (m.op === 2) book.delete(m.i); else book.set(m.i, [m.p, m.s]); }
      else if (m.k === "i") { D.tick = m.tick || 0.25; D.pv = m.pv || 20; D.sym = m.sym; $("#fl-sym").textContent = m.sym; }
    }
    if (D.agg && Date.now() - D.agg.ts > 1000) flushAgg();
    dirty = true;
  }

  // ------------------------------------------------------------------ feeds
  function setStatus(st, txt) { status = st; $("#fl-dot").className = "fl-dot " + st; $("#fl-stat").textContent = txt; }
  function reset() { D.bars.clear(); D.keys = []; D.bigs = []; D.agg = null; D.book.a.clear(); D.book.b.clear(); V.end = null; V.follow = true; }
  function connect() {
    stopDemo(); try { ws?.close(); } catch { /* closed */ }
    reset(); setStatus("busy", "connecting to " + S.url + " …");
    try { ws = new WebSocket(S.url); } catch { setStatus("off", "bad address"); return; }
    ws.onopen = () => setStatus("on", "live · NinjaTrader");
    ws.onmessage = (e) => { try { onMsgs(JSON.parse(e.data)); } catch { /* skip bad frame */ } };
    ws.onclose = () => { if (status !== "demo") setStatus("off", "disconnected - is NinjaTrader running with FlowBridge on the chart?"); };
    ws.onerror = () => setStatus("off", "no FlowBridge at " + S.url);
  }
  function stopDemo() { clearInterval(demoT); demoT = null; }
  function demo() {
    try { ws?.close(); } catch { /* closed */ } ws = null; stopDemo(); reset();
    D.tick = 0.25; D.pv = 20; D.sym = "DEMO NQ"; $("#fl-sym").textContent = D.sym; setStatus("demo", "demo feed (random, not real data)");
    let p = 21500, seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
    const gen = (ts) => {
      const n = 1 + Math.floor(rnd() * 4); const drift = (rnd() - 0.5) * 0.6;
      for (let i = 0; i < n; i++) {
        const a = rnd() < 0.5 + drift ? 1 : -1; p += a * (rnd() < 0.35 ? D.tick : 0); p = Math.round(p / D.tick) * D.tick;
        const big = rnd() < 0.0025, s = big ? 30 + Math.floor(rnd() * rnd() * 220) : 1 + Math.floor(-Math.log(rnd() + 1e-9) * 2.5);
        onMsgs([{ k: "t", ts, p, s, a }]);
      }
    };
    const now = Date.now(), start = now - 360 * 60000;              // 6 hours of history, then live
    for (let ts = start; ts < now; ts += 250) gen(ts);
    const book = () => { const m = []; for (let i = 0; i < 10; i++) { m.push({ k: "d", sd: "a", op: 1, i, p: D.last + (i + 1) * D.tick, s: 5 + Math.floor(rnd() * 60) }, { k: "d", sd: "b", op: 1, i, p: D.last - i * D.tick, s: 5 + Math.floor(rnd() * 60) }); } onMsgs(m); };
    book(); demoT = setInterval(() => { gen(Date.now()); if (rnd() < 0.3) book(); }, 120);
  }

  // ------------------------------------------------------------------ profile maths
  function profileOf(a, b, rth) {                                       // minute keys a..b inclusive -> rows
    const rows = new Map(); let pv = 0, v = 0;
    for (const k of D.keys) {
      if (k < a || k > b) continue; const bb = D.bars.get(k);
      if (rth) { const m = nyMin(k); if (m < 570 || m >= 960) continue; }
      for (const [t, [bv, av]] of bb.lv) { const r = rows.get(t) || [0, 0]; r[0] += bv; r[1] += av; rows.set(t, r); }
      pv += bb.pv; v += bb.v;
    }
    if (!rows.size) return null;
    const ts = [...rows.keys()].sort((x, y) => x - y), lo = ts[0], hi = ts[ts.length - 1];
    const tot = [], del = []; for (let t = lo; t <= hi; t++) { const r = rows.get(t) || [0, 0]; tot.push(r[0] + r[1]); del.push(r[1] - r[0]); }
    const all = tot.reduce((x, y) => x + y, 0); let poc = 0; tot.forEach((x, i) => { if (x > tot[poc]) poc = i; });
    let i0 = poc, i1 = poc, acc = tot[poc];                         // value area: grow from the POC towards the bigger side
    while (acc < (S.va / 100) * all && (i0 > 0 || i1 < tot.length - 1)) {
      const up = i1 < tot.length - 1 ? tot[i1 + 1] : -1, dn = i0 > 0 ? tot[i0 - 1] : -1;
      if (up >= dn) { i1++; acc += up; } else { i0--; acc += dn; }
    }
    const sm = tot.map((_, i) => { let s = 0, n = 0; for (let j = i - 2; j <= i + 2; j++) if (j >= 0 && j < tot.length) { s += tot[j]; n++; } return s / n; });
    const valleys = [];                                             // LVN: local minimum, depth >= sens % below the lower surrounding peak
    if (S.valleys) for (let i = 3; i < sm.length - 3; i++) {
      if (!(sm[i] <= sm[i - 1] && sm[i] <= sm[i + 1])) continue;
      let L = 0, R = 0; for (let j = i; j >= 0; j--) L = Math.max(L, sm[j]); for (let j = i; j < sm.length; j++) R = Math.max(R, sm[j]);
      if (sm[i] <= (1 - S.sens / 100) * Math.min(L, R) && (!valleys.length || i - valleys[valleys.length - 1] > 3)) valleys.push(i);
    }
    return { lo, tot, del, poc, vah: i1, val: i0, max: Math.max(...tot), dmax: Math.max(1, ...del.map(Math.abs)), vwap: v ? pv / v : null, valleys };
  }

  // ------------------------------------------------------------------ drawing
  const PAD_R = 64, PAD_B = 22, GAP_R = 6;   // GAP_R = empty bars right of the newest one
  function view() {
    const W = cv.clientWidth, H = cv.clientHeight, n = Math.max(5, Math.floor((W - PAD_R) / V.barW) - (V.daily ? Math.ceil(170 / V.barW) : GAP_R));
    const K = D.keys, endIdx = V.follow || V.end == null ? K.length - 1 : Math.min(K.length - 1, V.end);
    const i0 = endIdx - n + 1, s0 = Math.max(0, i0), vis = K.slice(s0, endIdx + 1);   // newest bar at the right edge
    let lo = Infinity, hi = -Infinity; for (const k of vis) { const b = D.bars.get(k); lo = Math.min(lo, b.l); hi = Math.max(hi, b.h); }
    if (!V.autoY && V.yLo != null) { lo = V.yLo; hi = V.yHi; } else if (isFinite(lo)) { const pad = (hi - lo) * 0.08 + D.tick * 4; lo -= pad; hi += pad; }
    if (!isFinite(lo)) { lo = 0; hi = 1; }
    const x = (i) => (i - i0) * V.barW + V.barW / 2, y = (p) => PAD_B / 2 + (H - PAD_B * 1.5) * (1 - (p - lo) / (hi - lo));
    const py = (yy) => lo + (1 - (yy - PAD_B / 2) / (H - PAD_B * 1.5)) * (hi - lo);
    return { W, H, i0, s0, endIdx, vis, lo, hi, x, y, py, n };
  }
  function draw() {
    const dpr = window.devicePixelRatio || 1, W = cv.clientWidth, H = cv.clientHeight;
    if (cv.width !== W * dpr || cv.height !== H * dpr) { cv.width = W * dpr; cv.height = H * dpr; }
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.fillStyle = S.bg; ctx.fillRect(0, 0, W, H);
    const G = view(); const { x, y, lo, hi, s0, vis } = G;
    ctx.font = "11px ui-monospace, Menlo, monospace"; ctx.textBaseline = "middle";
    // grid + price axis
    const step = (() => { const raw = (hi - lo) / 10, m = Math.pow(10, Math.floor(Math.log10(raw || 1))); return [1, 2, 2.5, 5, 10].map((k) => k * m).find((s) => s >= raw) || raw; })();
    ctx.strokeStyle = S.grid; ctx.fillStyle = "#6b6b73"; ctx.lineWidth = 1;
    for (let p = Math.ceil(lo / step) * step; p <= hi; p += step) { const yy = Math.round(y(p)) + 0.5; ctx.beginPath(); ctx.moveTo(0, yy); ctx.lineTo(W - PAD_R, yy); ctx.stroke(); ctx.fillText(p.toFixed(2), W - PAD_R + 6, yy); }
    // time axis
    let lastLbl = -1e9; vis.forEach((k, j) => { const xx = x(s0 + j); if (nyMin(k) % 30 === 0 && xx - lastLbl > 60) { ctx.fillStyle = "#6b6b73"; ctx.fillText(hhmm(k), xx - 14, H - 8); lastLbl = xx; ctx.strokeStyle = S.grid; ctx.beginPath(); ctx.moveTo(xx + 0.5, 0); ctx.lineTo(xx + 0.5, H - PAD_B); ctx.stroke(); } });
    // candles
    const bw = Math.max(1, V.barW * 0.7);
    vis.forEach((k, j) => {
      const b = D.bars.get(k); if (b.o == null) return; const xx = x(s0 + j), up = b.c >= b.o; ctx.strokeStyle = ctx.fillStyle = up ? S.upColor : S.dnColor;
      ctx.beginPath(); ctx.moveTo(xx + 0.5, y(b.h)); ctx.lineTo(xx + 0.5, y(b.l)); ctx.stroke();
      const t = y(Math.max(b.o, b.c)), bb = y(Math.min(b.o, b.c)); ctx.fillRect(xx - bw / 2, t, bw, Math.max(1, bb - t));
    });
    // profiles (drawn ranges + optional daily)
    const ranges = [...profiles]; if (V.sel) ranges.push(V.sel);
    if (V.daily && D.keys.length) { const last = D.keys[D.keys.length - 1], d0 = last - (nyMin(last) - 570) * 60000; ranges.push({ a: d0, b: last, daily: true }); }
    for (const r of ranges) drawProfile(G, r);
    // big trades
    const inView = D.bigs.filter((g) => g.s >= S.filterMin && (!S.filterMax || g.s <= S.filterMax) && g.ts >= (vis[0] ?? Infinity) && g.ts < (vis[vis.length - 1] ?? 0) + 60000);
    const mean = inView.reduce((a, g) => a + g.s, 0) / (inView.length || 1), sd = Math.sqrt(inView.reduce((a, g) => a + (g.s - mean) ** 2, 0) / (inView.length || 1)) || 1;
    const vIdx = new Map(vis.map((k, j) => [k, j])), scale = Math.max(1, Math.min(3, V.barW / 5));
    for (const g of inView) {
      const f = Math.max(0, Math.min(1, (g.s - S.filterMin) / (S.stdDev * sd))), r = (S.minSize + (S.maxSize - S.minSize) * f) * scale;
      const j = vIdx.get(Math.floor(g.ts / 60000) * 60000); if (j == null) continue;
      const xx = x(s0 + j) - V.barW / 2 + ((g.ts % 60000) / 60000) * V.barW, yy = y(g.p), col = g.a < 0 ? S.bidColor : S.askColor;
      ctx.globalAlpha = (S.minOp + (S.maxOp - S.minOp) * f) / 100; ctx.fillStyle = col; ctx.beginPath(); ctx.arc(xx, yy, r, 0, 7); ctx.fill();
      ctx.globalAlpha = Math.min(1, 0.4 + f); ctx.strokeStyle = col; ctx.stroke(); ctx.globalAlpha = 1;
      if (S.showText && r >= 9) { ctx.fillStyle = "#fff"; ctx.textAlign = "center"; ctx.fillText(String(Math.round(g.s)), xx, yy); ctx.textAlign = "start"; }
    }
    // last price, risk lines, crosshair
    if (D.last != null) { const yy = y(D.last); ctx.fillStyle = "#ef4b4b"; ctx.fillRect(W - PAD_R, yy - 8, PAD_R, 16); ctx.fillStyle = "#fff"; ctx.fillText(D.last.toFixed(2), W - PAD_R + 6, yy); }
    for (const [p, c, lab] of [[V.entryPx, "#e0e0e0", "ENTRY"], [V.stopPx, "#ef4b4b", "STOP"]]) if (p != null) { ctx.strokeStyle = c; ctx.setLineDash([4, 3]); ctx.beginPath(); ctx.moveTo(0, y(p)); ctx.lineTo(W - PAD_R, y(p)); ctx.stroke(); ctx.setLineDash([]); ctx.fillStyle = c; ctx.fillText(`${lab} ${p.toFixed(2)}`, 6, y(p) - 8); }
    if (V.mouse) { const { mx, my } = V.mouse; ctx.strokeStyle = "#3a3a42"; ctx.setLineDash([3, 3]); ctx.beginPath(); ctx.moveTo(0, my); ctx.lineTo(W - PAD_R, my); ctx.moveTo(mx, 0); ctx.lineTo(mx, H - PAD_B); ctx.stroke(); ctx.setLineDash([]); ctx.fillStyle = "#2a2a30"; ctx.fillRect(W - PAD_R, my - 8, PAD_R, 16); ctx.fillStyle = "#ddd"; ctx.fillText(G.py(my).toFixed(2), W - PAD_R + 6, my); }
    if (!D.keys.length) { ctx.fillStyle = "#6b6b73"; ctx.font = "13px system-ui"; ctx.fillText("No data. Press Connect (NinjaTrader + FlowBridge) or Demo.", 24, 40); }
    drawDom(); risk();
  }
  function drawProfile(G, r) {
    const { x, y, i0 } = G, K = D.keys; const ia = K.findIndex((k) => k >= r.a); let ib = -1; for (let i = K.length - 1; i >= 0; i--) if (K[i] <= r.b) { ib = i; break; }
    if (ia < 0 || ib < ia) return; const P = profileOf(K[ia], K[ib], r.daily && S.rth); if (!P) return;
    const xa = r.daily ? G.W - PAD_R - 160 : x(ia) - V.barW / 2, wide = r.daily ? 150 : Math.max(30, (ib - ia + 1) * V.barW * 0.7), rh = Math.max(1, y(G.lo) - y(G.lo + D.tick));
    const dw = wide * 0.22;
    for (let i = 0; i < P.tot.length; i++) {
      const p = (P.lo + i) * D.tick, yy = y(p) - rh / 2, inVA = i >= P.val && i <= P.vah;
      ctx.fillStyle = i === P.poc ? S.pocColor : inVA ? S.inColor : S.outColor; ctx.globalAlpha = i === P.poc ? 0.85 : 0.45;
      ctx.fillRect(xa + dw, yy, (P.tot[i] / P.max) * (wide - dw), Math.max(1, rh - 0.5));
      ctx.globalAlpha = 0.7; ctx.fillStyle = P.del[i] >= 0 ? S.deltaPos : S.deltaNeg; const w = (Math.abs(P.del[i]) / P.dmax) * dw; ctx.fillRect(xa + dw - w, yy, w, Math.max(1, rh - 0.5));
    }
    ctx.globalAlpha = 1; ctx.lineWidth = 1;
    const hl = (p, c, dash) => { ctx.strokeStyle = c; ctx.setLineDash(dash || []); ctx.beginPath(); ctx.moveTo(xa, y(p)); ctx.lineTo(xa + wide, y(p)); ctx.stroke(); ctx.setLineDash([]); };
    hl((P.lo + P.vah) * D.tick + D.tick / 2, S.vaLine); hl((P.lo + P.val) * D.tick - D.tick / 2, S.vaLine); hl((P.lo + P.poc) * D.tick, S.pocColor);
    if (P.vwap) hl(P.vwap, S.vwapColor, [5, 4]);
    for (const i of P.valleys) hl((P.lo + i) * D.tick, "#4fd1e8", [2, 3]);
    ctx.fillStyle = "#9a9aa3"; ctx.fillText(`VAH ${((P.lo + P.vah) * D.tick).toFixed(2)}  VAL ${((P.lo + P.val) * D.tick).toFixed(2)}`, xa, y((P.lo + P.tot.length) * D.tick) - 8);
  }
  function drawDom() {
    const a = [...D.book.a.values()].sort((x, y) => y[0] - x[0]).slice(-10), b = [...D.book.b.values()].sort((x, y) => y[0] - x[0]).slice(0, 10);
    const mx = Math.max(1, ...a.map((r) => r[1]), ...b.map((r) => r[1]));
    const row = (r, c) => `<div class="fl-dr"><i style="width:${(r[1] / mx) * 100}%;background:${c}"></i><span>${r[0].toFixed(2)}</span><b>${r[1]}</b></div>`;
    $("#fl-dom").innerHTML = a.length || b.length ? a.map((r) => row(r, S.bidColor)).join("") + `<div class="fl-dsp"></div>` + b.map((r) => row(r, S.askColor)).join("") : `<span class="fl-muted">no book yet</span>`;
  }
  function risk() {
    const e = V.entryPx ?? D.last, s = V.stopPx; const out = $("#fl-rout");
    if (e == null || s == null) { out.textContent = 'Click "Set entry" / "Set stop", then click the chart.'; return; }
    const pts = Math.abs(e - s), pv = S.exec === "NQ" ? 20 : 2, n = pts > 0 ? Math.floor(S.risk / (pts * pv)) : 0;
    out.innerHTML = `${e > s ? "LONG" : "SHORT"} · stop ${pts.toFixed(2)} pts (${Math.round(pts / D.tick)} ticks)<br><b>${n} ${S.exec}</b> → risk $${(n * pts * pv).toFixed(0)} of $${S.risk}<br>1R target ${(e + (e - s)).toFixed(2)} · 2R ${(e + 2 * (e - s)).toFixed(2)} · 3R ${(e + 3 * (e - s)).toFixed(2)}`;
  }
  const loop = () => { if (dirty) { dirty = false; draw(); } raf = requestAnimationFrame(loop); };

  // ------------------------------------------------------------------ interaction
  const G0 = () => view();
  cv.addEventListener("wheel", (e) => { e.preventDefault(); V.barW = Math.max(2, Math.min(40, V.barW * (e.deltaY > 0 ? 0.88 : 1.14))); dirty = true; }, { passive: false });
  cv.addEventListener("mousedown", (e) => {
    const G = G0(), r = cv.getBoundingClientRect(), mx = e.clientX - r.left, my = e.clientY - r.top;
    if (V.tool === "entry" || V.tool === "stop") { const p = Math.round(G.py(my) / D.tick) * D.tick; if (V.tool === "entry") V.entryPx = p; else V.stopPx = p; V.tool = null; cv.style.cursor = ""; dirty = true; return; }
    const idx = G.i0 + Math.floor(mx / V.barW);
    if (V.tool === "profile") { V.drag = { kind: "prof", i: idx }; return; }
    if (mx > G.W - PAD_R) { V.drag = { kind: "y", my, lo: G.lo, hi: G.hi }; V.autoY = false; return; }
    V.drag = { kind: "pan", mx, end: G.endIdx };
  });
  window.addEventListener("mouseup", () => {
    if (V.drag?.kind === "prof" && V.sel) { profiles.push({ a: V.sel.a, b: V.sel.b }); save(PKEY, profiles); V.sel = null; V.tool = null; cv.style.cursor = ""; $("#fl-prof").classList.remove("on"); }
    V.drag = null; dirty = true;
  });
  cv.addEventListener("mousemove", (e) => {
    const r = cv.getBoundingClientRect(), mx = e.clientX - r.left, my = e.clientY - r.top; V.mouse = { mx, my }; dirty = true;
    const d = V.drag; if (!d) return; const G = G0();
    if (d.kind === "pan") { const shift = Math.round((d.mx - mx) / V.barW); V.end = Math.max(5, Math.min(D.keys.length - 1, d.end + shift)); V.follow = V.end >= D.keys.length - 1; }
    else if (d.kind === "y") { const f = Math.exp((my - d.my) / 200), c = (d.lo + d.hi) / 2, h = ((d.hi - d.lo) / 2) * f; V.yLo = c - h; V.yHi = c + h; }
    else if (d.kind === "prof") { const i = G.i0 + Math.floor(mx / V.barW), a = Math.max(0, Math.min(d.i, i)), b = Math.min(D.keys.length - 1, Math.max(d.i, i)); V.sel = { a: D.keys[a], b: D.keys[b] }; }
  });
  cv.addEventListener("mouseleave", () => { V.mouse = null; dirty = true; });
  cv.addEventListener("dblclick", () => { V.autoY = true; V.follow = true; dirty = true; });
  $("#fl-conn").onclick = connect; $("#fl-demo").onclick = demo;
  $("#fl-prof").onclick = () => { V.tool = V.tool === "profile" ? null : "profile"; $("#fl-prof").classList.toggle("on", V.tool === "profile"); cv.style.cursor = V.tool ? "crosshair" : ""; };
  $("#fl-day").onclick = () => { V.daily = !V.daily; $("#fl-day").classList.toggle("on", V.daily); dirty = true; };
  $("#fl-clear").onclick = () => { profiles = []; save(PKEY, profiles); dirty = true; };
  $("#fl-setE").onclick = () => { V.tool = "entry"; cv.style.cursor = "crosshair"; };
  $("#fl-setS").onclick = () => { V.tool = "stop"; cv.style.cursor = "crosshair"; };
  $("#fl-risk").oninput = (e) => { S.risk = Math.max(1, +e.target.value || 0); save(KEY, S); dirty = true; };
  $("#fl-exec").onchange = (e) => { S.exec = e.target.value; save(KEY, S); dirty = true; };

  // settings modal (every value from the video is the default; changes are saved in this browser)
  const FIELDS = [
    ["Connection", [["url", "FlowBridge address", "text"]]],
    ["Big Trades", [["filterMin", "Filter min (contracts)", "number"], ["filterMax", "Filter max (0 = none)", "number"], ["stdDev", "Standard dev.", "number"], ["minSize", "Minimum size", "number"], ["maxSize", "Maximum size", "number"], ["minOp", "Minimum opacity %", "number"], ["maxOp", "Maximum opacity %", "number"], ["showText", "Show text", "checkbox"], ["askColor", "Ask color", "color"], ["bidColor", "Bid color", "color"]]],
    ["Volume Profile", [["va", "% Value area", "number"], ["rth", "Daily VP: RTH only", "checkbox"], ["pocColor", "POC color", "color"], ["inColor", "Inside VA", "color"], ["outColor", "Outside VA", "color"], ["vaLine", "VA lines", "color"], ["vwapColor", "VWAP", "color"], ["valleys", "Show valleys (LVN)", "checkbox"], ["sens", "Peak/valley sensitivity", "number"], ["deltaPos", "Delta +", "color"], ["deltaNeg", "Delta −", "color"]]],
    ["Chart", [["upColor", "Up candle", "color"], ["dnColor", "Down candle", "color"], ["bg", "Background", "color"], ["grid", "Grid", "color"]]],
  ];
  $("#fl-set").onclick = () => {
    const m = $("#fl-modal");
    m.innerHTML = `<div class="fl-dlg"><div class="fl-h">SETTINGS</div>${FIELDS.map(([g, fs]) => `<div class="fl-grp">${g}</div>${fs.map(([k, lab, t]) => `<label class="fl-f">${lab}<input data-k="${k}" type="${t}" ${t === "checkbox" ? (S[k] ? "checked" : "") : `value="${esc(S[k])}"`} ${t === "number" ? 'step="any"' : ""}></label>`).join("")}`).join("")}
      <div class="fl-row"><button class="fl-btn" id="fl-def">Video defaults</button><div class="fl-sp"></div><button class="fl-btn" id="fl-close">Close</button></div></div>`;
    m.hidden = false;
    m.querySelectorAll("input").forEach((i) => (i.oninput = () => { const k = i.dataset.k; S[k] = i.type === "checkbox" ? i.checked : i.type === "number" ? +i.value : i.value; save(KEY, S); dirty = true; }));
    m.querySelector("#fl-close").onclick = () => { m.hidden = true; };
    m.querySelector("#fl-def").onclick = () => { Object.assign(S, DEF, { risk: S.risk, exec: S.exec, url: S.url }); save(KEY, S); m.hidden = true; dirty = true; toast("Video defaults restored"); };
  };

  const ro = new ResizeObserver(() => (dirty = true)); ro.observe(cv);
  const tick = setInterval(() => { if (D.agg && Date.now() - D.agg.ts > 1000) { flushAgg(); dirty = true; } }, 500);
  raf = requestAnimationFrame(loop);
  connect();
  return () => { document.body.classList.remove("fl-mode"); cancelAnimationFrame(raf); clearInterval(tick); stopDemo(); ro.disconnect(); try { ws?.close(); } catch { /* closed */ } };
}
