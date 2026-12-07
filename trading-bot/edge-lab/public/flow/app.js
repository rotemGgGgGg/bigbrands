// Flow - a standalone TradingView-style order-flow chart. Data: NinjaTrader FlowBridge (ws://127.0.0.1:8765, display only)
// or ?demo=1. Defaults: the user's TradingView look (black, no grid, white/black candles) + the Deepcharts settings from
// the video (Big Trades 30 / 2.5 / 5-10 / 10-40 %, Volume Profile VA 68 %, POC magenta, VWAP yellow dashed, valleys 40).
const SKEY = "flow.v2.settings", DKEY = "flow.v2.drawings";
const DEF = {
  url: "ws://127.0.0.1:8765", demo: false, tf: 1,
  showBody: true, bodyUp: "#ffffff", bodyDn: "#000000", showBorder: true, borderUp: "#ffffff", borderDn: "#ffffff", showWick: true, wickUp: "#ffffff", wickDn: "#ffffff",
  stTitle: true, stValues: true, stChange: true, stVolume: false, stInd: true,
  lastLine: true, countdown: true, scaleText: "#ffffff", scaleSize: 12, upLabel: "#089981", dnLabel: "#f23645",
  bg: "#000000", vgrid: false, hgrid: false, gridColor: "#1c1c1f", cross: "#ffffff", mTop: 10, mBot: 8, mRight: 10,
  bt: true, filterMin: 30, filterMax: 0, stdDev: 2.5, minSize: 5, maxSize: 10, minOp: 10, maxOp: 40, showText: true, askColor: "#19e619", bidColor: "#ff1a1a",
  dvp: false, vwap: false, va: 68, rth: true, pocColor: "#ff00ff", inColor: "#e8913a", outColor: "#f2d04b", vaLine: "#4f9aa6", vwapColor: "#ffd400",
  valleys: true, sens: 40, valleyColor: "#4fd1e8", deltaPos: "#22a650", deltaNeg: "#7a3fd6", vpWidth: 70, vpOpacity: 45,
  panel: true, risk: 300, exec: "MNQ", stopTicks: 40, rr: 2, tpColor: "#089981", slColor: "#f23645",
};
const ld = (k, d) => { try { const v = JSON.parse(localStorage.getItem(k)); return v ? (Array.isArray(d) ? v : { ...d, ...v }) : structuredClone(d); } catch { return structuredClone(d); } };
const sv = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* private mode */ } };
const S = ld(SKEY, DEF); let DR = ld(DKEY, []);
const qs = new URLSearchParams(location.search); if (qs.get("demo") === "1") S.demo = true;
const NYF = new Intl.DateTimeFormat("en-US", { timeZone: "America/New_York", hour: "2-digit", minute: "2-digit", hour12: false });
const NYD = new Intl.DateTimeFormat("en-US", { timeZone: "America/New_York", month: "short", day: "numeric" });
const NYS = new Intl.DateTimeFormat("en-US", { timeZone: "America/New_York", hour: "2-digit", minute: "2-digit", second: "2-digit", hour12: false });
const nyMin = (ms) => { const [h, m] = NYF.format(ms).split(":").map(Number); return (h % 24) * 60 + m; };
const hm = (ms) => NYF.format(ms).replace(/^24/, "00");
const uid = () => Math.random().toString(36).slice(2, 9);
const $ = (s, el = document) => el.querySelector(s);
const ICON = {
  back: '<path d="M15 5l-7 7 7 7"/>', cursor: '<path d="M6 3l12 9-6 1 3 7-2 1-3-7-4 4z"/>', cross: '<path d="M12 3v18M3 12h18"/>',
  trend: '<path d="M4 19L20 5"/><circle cx="4" cy="19" r="1.6"/><circle cx="20" cy="5" r="1.6"/>', hline: '<path d="M3 12h18"/><circle cx="12" cy="12" r="1.6"/>',
  rect: '<rect x="4" y="6" width="16" height="12" rx="1"/>', vp: '<path d="M4 4v16M4 7h9M4 10h14M4 13h11M4 16h6"/>',
  long: '<rect x="4" y="4" width="16" height="7" rx="1"/><rect x="4" y="13" width="16" height="7" rx="1" opacity=".5"/>', short: '<rect x="4" y="4" width="16" height="7" rx="1" opacity=".5"/><rect x="4" y="13" width="16" height="7" rx="1"/>',
  ruler: '<path d="M3 17L17 3l4 4L7 21z"/><path d="M7 13l2 2M10 10l2 2M13 7l2 2"/>', trash: '<path d="M5 7h14M10 11v6M14 11v6M6 7l1 13h10l1-13M9 7V4h6v3"/>',
  gear: '<circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M4.9 19.1L7 17M17 7l2.1-2.1"/>',
  full: '<path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/>', ind: '<path d="M3 17l5-6 4 4 8-10"/>', candles: '<path d="M7 4v16M17 4v16"/><rect x="5" y="7" width="4" height="8"/><rect x="15" y="9" width="4" height="6"/>',
  eye: '<path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
};
const ico = (k) => `<svg viewBox="0 0 24 24">${ICON[k]}</svg>`;

// ------------------------------------------------------------------ data
const D = { tick: 0.25, pv: 20, sym: "—", src: "", bars: new Map(), keys: [], bigs: [], last: null, lastTs: null, agg: null, book: { a: new Map(), b: new Map() }, ver: 0, odd: 0 };
function bar1(ms) {
  const k = Math.floor(ms / 60000) * 60000; let b = D.bars.get(k);
  if (!b) { b = { t: k, o: null, h: -Infinity, l: Infinity, c: null, v: 0, lv: new Map(), pv: 0 }; D.bars.set(k, b); const K = D.keys; K.push(k); if (K.length > 1 && K[K.length - 2] > k) K.sort((x, y) => x - y); }
  return b;
}
function print(ts, p, s, a) {
  if (!(p > 0) || !(s > 0)) return;
  if (D.last != null && Math.abs(p / D.last - 1) > 0.0025) { if (++D.odd < 50) return; }
  D.odd = 0;
  const b = bar1(ts); if (b.o == null) b.o = p; b.h = Math.max(b.h, p); b.l = Math.min(b.l, p); b.c = p; b.v += s; b.pv += p * s;
  const t = Math.round(p / D.tick), L = b.lv.get(t) || [0, 0]; if (a < 0) L[0] += s; else if (a > 0) L[1] += s; else { L[0] += s / 2; L[1] += s / 2; } b.lv.set(t, L);
  D.last = p; D.lastTs = ts; D.ver++;
  const g = D.agg;                                                 // Deepcharts 'aggregate trades': same time + same aggressor
  if (g && g.ts === ts && g.a === a) { g.s += s; g.pw += p * s; return; }
  flushAgg(); D.agg = { ts, a, s, pw: p * s };
}
function flushAgg() { const g = D.agg; D.agg = null; if (g && g.s >= 5) { D.bigs.push({ ts: g.ts, p: g.pw / g.s, s: g.s, a: g.a }); if (D.bigs.length > 300000) D.bigs.splice(0, 60000); } }
function onMsgs(arr) {
  for (const m of arr) {
    if (m.k === "t") print(m.ts, m.p, m.s, m.a);
    else if (m.k === "d") { const bk = D.book[m.sd]; if (m.op === 2) bk.delete(m.i); else bk.set(m.i, [m.p, m.s]); }
    else if (m.k === "i") { D.tick = m.tick || 0.25; D.pv = m.pv || 20; D.sym = (m.sym || "").replace(/ (\d\d)-(\d\d)$/, (x, mm) => " " + ["", "JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"][+mm] + x.slice(-2)); }
  }
  dirty = true;
}
let cache = { ver: -1, tf: 0, A: [] };
function bars() {                                                  // 1-min bars -> the chart's timeframe
  if (cache.ver === D.ver && cache.tf === S.tf) return cache.A;
  const A = [], ms = S.tf * 60000; let cur = null;
  for (const k of D.keys) {
    const b = D.bars.get(k); if (b.o == null) continue; const t = Math.floor(k / ms) * ms;
    if (!cur || cur.t !== t) { cur = { t, o: b.o, h: b.h, l: b.l, c: b.c, v: b.v }; A.push(cur); } else { cur.h = Math.max(cur.h, b.h); cur.l = Math.min(cur.l, b.l); cur.c = b.c; cur.v += b.v; }
  }
  cache = { ver: D.ver, tf: S.tf, A }; return A;
}
function profileOf(a, b, rth) {
  const rows = new Map(); let pv = 0, v = 0;
  for (const k of D.keys) {
    if (k < a || k > b) continue; if (rth) { const m = nyMin(k); if (m < 570 || m >= 960) continue; }
    const bb = D.bars.get(k); for (const [t, [x, y]] of bb.lv) { const r = rows.get(t) || [0, 0]; r[0] += x; r[1] += y; rows.set(t, r); } pv += bb.pv; v += bb.v;
  }
  if (!rows.size) return null;
  const ts = [...rows.keys()].sort((x, y) => x - y), lo = ts[0], hi = ts[ts.length - 1], tot = [], del = [];
  for (let t = lo; t <= hi; t++) { const r = rows.get(t) || [0, 0]; tot.push(r[0] + r[1]); del.push(r[1] - r[0]); }
  const all = tot.reduce((x, y) => x + y, 0); let poc = 0; tot.forEach((x, i) => { if (x > tot[poc]) poc = i; });
  let i0 = poc, i1 = poc, acc = tot[poc];
  while (acc < (S.va / 100) * all && (i0 > 0 || i1 < tot.length - 1)) { const up = i1 < tot.length - 1 ? tot[i1 + 1] : -1, dn = i0 > 0 ? tot[i0 - 1] : -1; if (up >= dn) { i1++; acc += up; } else { i0--; acc += dn; } }
  const sm = tot.map((_, i) => { let s = 0, n = 0; for (let j = i - 2; j <= i + 2; j++) if (j >= 0 && j < tot.length) { s += tot[j]; n++; } return s / n; });
  const valleys = [];
  if (S.valleys) for (let i = 3; i < sm.length - 3; i++) {
    if (!(sm[i] <= sm[i - 1] && sm[i] <= sm[i + 1])) continue; let L = 0, R = 0; for (let j = i; j >= 0; j--) L = Math.max(L, sm[j]); for (let j = i; j < sm.length; j++) R = Math.max(R, sm[j]);
    if (sm[i] <= (1 - S.sens / 100) * Math.min(L, R) && (!valleys.length || i - valleys[valleys.length - 1] > 3)) valleys.push(i);
  }
  return { lo, tot, del, poc, vah: i1, val: i0, max: Math.max(...tot), dmax: Math.max(1, ...del.map(Math.abs)), vwap: v ? pv / v : null, valleys };
}

// ------------------------------------------------------------------ shell
document.body.style.background = S.bg;
$("#app").innerHTML = `
<div class="app">
  <div class="top">
    <a class="tb" href="/#algo" title="Back to Edge Lab">${ico("back")}</a>
    <button class="tb sym" id="sym">—</button>
    <div class="sep"></div>
    ${[1, 2, 3, 5, 15, 30, 60, 240].map((m) => `<button class="tb tf" data-tf="${m}">${m < 60 ? m + "m" : m / 60 + "h"}</button>`).join("")}
    <div class="sep"></div>
    <button class="tb" id="indbtn">${ico("ind")}<span>Indicators</span></button>
    <div class="sp"></div>
    <span class="conn"><span class="dot" id="dot"></span><span id="conn">connecting…</span></span>
    <button class="tb" id="setbtn" title="Settings">${ico("gear")}</button>
    <button class="tb" id="fsbtn" title="Fullscreen">${ico("full")}</button>
  </div>
  <div class="left">
    ${[["cursor", "Cursor (Esc)"], ["cross", "Crosshair"]].map(([k, t]) => `<button class="tool" data-tool="${k}" title="${t}">${ico(k)}</button>`).join("")}
    <div class="ltsep"></div>
    ${[["trend", "Trend line"], ["hline", "Horizontal line"], ["rect", "Rectangle"], ["vp", "Volume profile (fixed range)"], ["long", "Long position"], ["short", "Short position"], ["ruler", "Measure"]].map(([k, t]) => `<button class="tool" data-tool="${k}" title="${t}">${ico(k)}</button>`).join("")}
    <div class="ltsep"></div>
    <button class="tool" id="trash" title="Remove all drawings">${ico("trash")}</button>
  </div>
  <div class="chartwrap" id="wrap"><canvas id="cv"></canvas><div class="legend" id="legend"></div><div class="hint" id="hint"></div></div>
  <aside class="tp" id="tp"></aside>
  <div class="bottom">
    <span class="chip" data-tg="bt"><span class="r"></span>Big Trades</span>
    <span class="chip" data-tg="dvp"><span class="r"></span>D-VP</span>
    <span class="chip" data-tg="vwap"><span class="r"></span>VWAP</span>
    <div class="sp"></div>
    <span id="clock"></span>
    <span class="chip" id="tpsw">Trading panel <span class="sw"></span></span>
  </div>
</div>`;
const cv = $("#cv"), ctx = cv.getContext("2d");
let dirty = true;

// ------------------------------------------------------------------ view + geometry
const V = { barW: 8, off: 0, auto: true, yLo: 0, yHi: 1, mouse: null, drag: null, tool: "cross", sel: null, temp: null, tfType: "" };
const PS = 72, TS = 26;
function geo() {
  const W = cv.clientWidth, H = cv.clientHeight, PW = W - PS, PH = H - TS, A = bars(), N = A.length, tfms = S.tf * 60000;
  const right = N - 1 + S.mRight - V.off;                                 // fractional bar index at the right edge of the plot
  const x = (i) => PW - (right - i) * V.barW - V.barW / 2, ix = (px) => right - (PW - px - V.barW / 2) / V.barW;
  const i0 = Math.max(0, Math.floor(ix(0))), i1 = Math.min(N - 1, Math.ceil(ix(PW)));
  let lo = Infinity, hi = -Infinity; for (let i = i0; i <= i1; i++) { lo = Math.min(lo, A[i].l); hi = Math.max(hi, A[i].h); }
  if (!isFinite(lo)) { lo = (D.last ?? 100) - 10; hi = (D.last ?? 100) + 10; }
  if (hi - lo < D.tick * 8) { const c = (hi + lo) / 2; lo = c - D.tick * 4; hi = c + D.tick * 4; }
  let top = PH * S.mTop / 100, bot = PH * (1 - S.mBot / 100);
  if (!V.auto) { lo = V.yLo; hi = V.yHi; top = 0; bot = PH; } else { V.yLo = lo - (hi - lo) * S.mBot / (100 - S.mTop - S.mBot); V.yHi = hi + (hi - lo) * S.mTop / (100 - S.mTop - S.mBot); }
  const y = (p) => top + (hi - p) / (hi - lo) * (bot - top), py = (yy) => hi - (yy - top) / (bot - top) * (hi - lo);
  const tOf = (i) => { if (!N) return 0; if (i <= 0) return A[0].t + i * tfms; if (i >= N - 1) return A[N - 1].t + (i - (N - 1)) * tfms; const j = Math.floor(i); return A[j].t + (i - j) * tfms; };
  const iOf = (t) => { if (!N) return 0; if (t <= A[0].t) return (t - A[0].t) / tfms; if (t >= A[N - 1].t) return N - 1 + (t - A[N - 1].t) / tfms; let a = 0, b = N - 1; while (b - a > 1) { const m = (a + b) >> 1; if (A[m].t <= t) a = m; else b = m; } return a + Math.min(1, (t - A[a].t) / tfms); };
  return { W, H, PW, PH, A, N, tfms, x, ix, i0, i1, y, py, tOf, iOf, lo, hi };
}

// ------------------------------------------------------------------ drawing
const snapP = (p) => Math.round(p / D.tick) * D.tick;
const fmtP = (p) => p.toFixed(2);
function draw() {
  const dpr = window.devicePixelRatio || 1, W = cv.clientWidth, H = cv.clientHeight;
  if (cv.width !== Math.round(W * dpr) || cv.height !== Math.round(H * dpr)) { cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr); }
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.fillStyle = S.bg; ctx.fillRect(0, 0, W, H);
  const G = geo(), { PW, PH, A, x, y, i0, i1 } = G;
  ctx.save(); ctx.beginPath(); ctx.rect(0, 0, PW, PH); ctx.clip();
  // grid
  const pstep = niceStep((G.py(0) - G.py(PH)) / Math.max(3, PH / 60));
  if (S.hgrid) { ctx.strokeStyle = S.gridColor; ctx.lineWidth = 1; for (let p = Math.ceil(G.py(PH) / pstep) * pstep; p <= G.py(0); p += pstep) { const yy = Math.round(y(p)) + 0.5; ctx.beginPath(); ctx.moveTo(0, yy); ctx.lineTo(PW, yy); ctx.stroke(); } }
  const tl = timeLabels(G);
  if (S.vgrid) { ctx.strokeStyle = S.gridColor; for (const [xx] of tl) { ctx.beginPath(); ctx.moveTo(Math.round(xx) + 0.5, 0); ctx.lineTo(Math.round(xx) + 0.5, PH); ctx.stroke(); } }
  // session VWAP
  if (S.vwap) drawVwap(G);
  // profiles behind the candles
  if (S.dvp && A.length) { const last = D.keys[D.keys.length - 1], d0 = last - (((nyMin(last) - 570) + 1440) % 1440) * 60000; drawProfile(G, { t1: d0, t2: last + 60000 }, true); }
  for (const d of DR) if (d.type === "vp") drawProfile(G, d, false, d.id === V.sel);
  // candles
  const bw = Math.max(1, Math.round(V.barW * 0.72)) | 0;
  for (let i = i0; i <= i1; i++) {
    const b = A[i], up = b.c >= b.o, xx = Math.round(x(i)) + 0.5;
    if (S.showWick) { ctx.strokeStyle = up ? S.wickUp : S.wickDn; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(xx, y(b.h)); ctx.lineTo(xx, y(b.l)); ctx.stroke(); }
    const t = Math.round(y(Math.max(b.o, b.c))), bb = Math.round(y(Math.min(b.o, b.c))), h = Math.max(1, bb - t), lx = Math.round(xx - bw / 2);
    if (S.showBody) { ctx.fillStyle = up ? S.bodyUp : S.bodyDn; ctx.fillRect(lx, t, bw, h); }
    if (S.showBorder && bw > 2) { ctx.strokeStyle = up ? S.borderUp : S.borderDn; ctx.strokeRect(lx + 0.5, t + 0.5, bw - 1, Math.max(0, h - 1)); }
  }
  if (S.bt) drawBigs(G);
  for (const d of DR) if (d.type !== "vp") drawShape(G, d, d.id === V.sel);
  if (V.temp) drawShape(G, V.temp, true);
  if (V.ruler) drawShape(G, V.ruler, false);
  // last price line
  if (D.last != null && S.lastLine) { const yy = Math.round(y(D.last)) + 0.5, up = A.length ? A[A.length - 1].c >= A[A.length - 1].o : true; ctx.strokeStyle = up ? S.upLabel : S.dnLabel; ctx.setLineDash([1, 2]); ctx.beginPath(); ctx.moveTo(0, yy); ctx.lineTo(PW, yy); ctx.stroke(); ctx.setLineDash([]); }
  // crosshair
  if (V.mouse) { const { mx, my } = V.mouse; if (mx < PW && my < PH) { ctx.strokeStyle = S.cross; ctx.globalAlpha = 0.55; ctx.setLineDash([4, 4]); ctx.beginPath(); ctx.moveTo(0, Math.round(my) + 0.5); ctx.lineTo(PW, Math.round(my) + 0.5); const ci = Math.round(G.ix(mx)), cx = Math.round(x(ci)) + 0.5; ctx.moveTo(cx, 0); ctx.lineTo(cx, PH); ctx.stroke(); ctx.setLineDash([]); ctx.globalAlpha = 1; } }
  ctx.restore();
  // price scale
  ctx.font = `${S.scaleSize}px ${getComputedStyle(document.body).fontFamily}`; ctx.textBaseline = "middle"; ctx.fillStyle = S.scaleText; ctx.textAlign = "left";
  for (let p = Math.ceil(G.py(PH) / pstep) * pstep; p <= G.py(0); p += pstep) { const yy = y(p); if (yy > 8 && yy < PH - 8) ctx.fillText(fmtP(p), PW + 8, yy); }
  // time scale
  ctx.textAlign = "center"; for (const [xx, lab] of tl) ctx.fillText(lab, xx, PH + TS / 2);
  ctx.strokeStyle = "#1c1c1f"; ctx.beginPath(); ctx.moveTo(PW + 0.5, 0); ctx.lineTo(PW + 0.5, PH); ctx.moveTo(0, PH + 0.5); ctx.lineTo(PW, PH + 0.5); ctx.stroke();
  // labels on the scales
  if (D.last != null) {
    const up = A.length ? A[A.length - 1].c >= A[A.length - 1].o : true, yy = y(D.last), cd = S.countdown && A.length, hh = cd ? 30 : 18;
    if (yy > -20 && yy < PH + 20) { ctx.fillStyle = up ? S.upLabel : S.dnLabel; roundRect(PW + 1, yy - 9, PS - 2, hh, 2); ctx.fill(); ctx.fillStyle = "#fff"; ctx.textAlign = "left"; ctx.fillText(fmtP(D.last), PW + 8, yy); if (cd) { const rem = Math.max(0, A[A.length - 1].t + G.tfms - (D.lastTs || Date.now())); ctx.fillText(mmss(rem), PW + 8, yy + 13); } }
  }
  for (const d of DR) if (d.type === "pos") for (const [p, c] of [[d.tp, S.tpColor], [d.sl, S.slColor]]) { const yy = y(p); ctx.fillStyle = c; roundRect(PW + 1, yy - 9, PS - 2, 18, 2); ctx.fill(); ctx.fillStyle = "#fff"; ctx.textAlign = "left"; ctx.fillText(fmtP(p), PW + 8, yy); }
  if (V.mouse) {
    const { mx, my } = V.mouse;
    if (my < PH) { ctx.fillStyle = "#363a45"; roundRect(PW + 1, my - 9, PS - 2, 18, 2); ctx.fill(); ctx.fillStyle = "#fff"; ctx.textAlign = "left"; ctx.fillText(fmtP(G.py(my)), PW + 8, my); }
    if (mx < PW && G.N) { const ci = Math.round(G.ix(mx)), cx = x(ci), t = G.tOf(ci), lab = `${NYD.format(t)}  ${hm(t)}`, w = ctx.measureText(lab).width + 16; ctx.fillStyle = "#363a45"; roundRect(cx - w / 2, PH + 2, w, TS - 4, 2); ctx.fill(); ctx.fillStyle = "#fff"; ctx.textAlign = "center"; ctx.fillText(lab, cx, PH + TS / 2); }
  }
  ctx.textAlign = "left";
  $("#hint").textContent = G.N ? "" : (status === "on" ? "Connected - waiting for trades (press Play in NinjaTrader Playback)." : "Waiting for NinjaTrader FlowBridge on " + S.url + " …");
  legend(G); panel(); clock(); const sb = $("#sym"); if (sb.textContent !== D.sym) sb.textContent = D.sym;
}
const mmss = (ms) => { const s = Math.ceil(ms / 1000), h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), x = s % 60; return (h ? h + ":" : "") + String(m).padStart(2, "0") + ":" + String(x).padStart(2, "0"); };
function roundRect(x, y, w, h, r) { ctx.beginPath(); ctx.moveTo(x + r, y); ctx.arcTo(x + w, y, x + w, y + h, r); ctx.arcTo(x + w, y + h, x, y + h, r); ctx.arcTo(x, y + h, x, y, r); ctx.arcTo(x, y, x + w, y, r); ctx.closePath(); }
function niceStep(raw) { const m = Math.pow(10, Math.floor(Math.log10(raw || 1))); return [1, 2, 2.5, 5, 10].map((k) => k * m).find((s) => s >= raw) || raw; }
function timeLabels(G) {
  const out = []; if (!G.N) return out; const minPx = 80, every = [1, 2, 5, 10, 15, 30, 60, 120, 240, 360, 720, 1440].find((m) => (m / S.tf) * V.barW >= minPx) || 1440;
  let lastDay = null;
  for (let i = G.i0; i <= G.i1; i++) { const t = G.A[i].t, m = nyMin(t), day = NYD.format(t); if (m % every === 0 || (lastDay && day !== lastDay)) { const xx = G.x(i); if (!out.length || xx - out[out.length - 1][0] > minPx * 0.8) out.push([xx, m === 0 || (lastDay && day !== lastDay) ? day : hm(t)]); } lastDay = day; }
  return out;
}
function drawBigs(G) {
  const { A, N } = G; if (!N) return; const t0 = G.tOf(G.i0), t1 = G.tOf(G.i1) + G.tfms;
  const vis = D.bigs.filter((g) => g.s >= S.filterMin && (!S.filterMax || g.s <= S.filterMax) && g.ts >= t0 && g.ts < t1);
  const mean = vis.reduce((a, g) => a + g.s, 0) / (vis.length || 1), sd = Math.sqrt(vis.reduce((a, g) => a + (g.s - mean) ** 2, 0) / (vis.length || 1)) || 1, scale = Math.max(1, Math.min(3, V.barW / 5));
  ctx.textAlign = "center"; ctx.textBaseline = "middle"; ctx.font = "10px " + getComputedStyle(document.body).fontFamily;
  for (const g of vis) {
    const f = Math.max(0, Math.min(1, (g.s - S.filterMin) / (S.stdDev * sd))), r = (S.minSize + (S.maxSize - S.minSize) * f) * scale, xx = G.x(G.iOf(g.ts) - 0.5), yy = G.y(g.p), col = g.a < 0 ? S.bidColor : S.askColor;
    ctx.globalAlpha = (S.minOp + (S.maxOp - S.minOp) * f) / 100; ctx.fillStyle = col; ctx.beginPath(); ctx.arc(xx, yy, r, 0, 7); ctx.fill();
    ctx.globalAlpha = Math.min(1, 0.45 + f); ctx.strokeStyle = col; ctx.lineWidth = 1; ctx.stroke(); ctx.globalAlpha = 1;
    if (S.showText && r >= 9) { ctx.fillStyle = "#fff"; ctx.fillText(String(Math.round(g.s)), xx, yy); }
  }
  ctx.textAlign = "left";
}
function drawVwap(G) {
  let day = null, pv = 0, v = 0, prev = null; ctx.strokeStyle = S.vwapColor; ctx.setLineDash([5, 4]); ctx.lineWidth = 1.2; ctx.beginPath();
  const pts = new Map();
  for (const k of D.keys) { const m = nyMin(k); if (m < 570 || m >= 960) continue; const d = NYD.format(k); if (d !== day) { day = d; pv = 0; v = 0; prev = null; } const b = D.bars.get(k); pv += b.pv; v += b.v; if (v) pts.set(Math.floor(k / G.tfms) * G.tfms, [pv / v, d]); }
  let lastD = null;
  for (let i = G.i0; i <= G.i1; i++) { const e = pts.get(G.A[i].t); if (!e) { prev = null; continue; } const [p, d] = e, xx = G.x(i), yy = G.y(p); if (prev && d === lastD) ctx.lineTo(xx, yy); else ctx.moveTo(xx, yy); prev = 1; lastD = d; }
  ctx.stroke(); ctx.setLineDash([]); ctx.lineWidth = 1;
}
function drawProfile(G, r, daily, selected) {
  const P = profileOf(r.t1, r.t2 - 1, daily && S.rth); if (!P) return;
  const xa = daily ? G.x(G.N - 1) + V.barW : G.x(G.iOf(r.t1)) - V.barW / 2, xb = daily ? G.PW - 4 : G.x(G.iOf(r.t2)) - V.barW / 2;
  const wide = daily ? Math.max(60, xb - xa) : Math.max(20, (xb - xa) * S.vpWidth / 100), dw = wide * 0.22, rh = Math.max(1, Math.abs(G.y(0) - G.y(D.tick)));
  if (selected) { ctx.fillStyle = "rgba(41,98,255,.06)"; ctx.fillRect(xa, 0, xb - xa, G.PH); }
  for (let i = 0; i < P.tot.length; i++) {
    const p = (P.lo + i) * D.tick, yy = G.y(p) - rh / 2, inVA = i >= P.val && i <= P.vah;
    ctx.globalAlpha = i === P.poc ? 0.9 : S.vpOpacity / 100; ctx.fillStyle = i === P.poc ? S.pocColor : inVA ? S.inColor : S.outColor;
    ctx.fillRect(xa + dw, yy, (P.tot[i] / P.max) * (wide - dw), Math.max(1, rh - 0.5));
    ctx.globalAlpha = 0.75; ctx.fillStyle = P.del[i] >= 0 ? S.deltaPos : S.deltaNeg; const w = (Math.abs(P.del[i]) / P.dmax) * dw; ctx.fillRect(xa + dw - w, yy, w, Math.max(1, rh - 0.5));
  }
  ctx.globalAlpha = 1;
  const hl = (p, c, dash) => { ctx.strokeStyle = c; ctx.setLineDash(dash || []); ctx.beginPath(); ctx.moveTo(xa, Math.round(G.y(p)) + 0.5); ctx.lineTo(xa + wide, Math.round(G.y(p)) + 0.5); ctx.stroke(); ctx.setLineDash([]); };
  hl((P.lo + P.vah) * D.tick + D.tick / 2, S.vaLine); hl((P.lo + P.val) * D.tick - D.tick / 2, S.vaLine); hl((P.lo + P.poc) * D.tick, S.pocColor);
  if (P.vwap) hl(P.vwap, S.vwapColor, [5, 4]);
  for (const i of P.valleys) hl((P.lo + i) * D.tick, S.valleyColor, [2, 3]);
}
const posCalc = (d) => { const pts = Math.abs(d.e - d.sl), pv = S.exec === "NQ" ? 20 : 2, n = pts > 0 ? Math.floor(S.risk / (pts * pv)) : 0, rew = Math.abs(d.tp - d.e); return { pts, n, pv, risk: n * pts * pv, reward: n * rew * pv, rr: pts ? rew / pts : 0, rew }; };
function drawShape(G, d, sel) {
  const { x, y, iOf } = G; ctx.lineWidth = 1;
  const H = (px, py) => { if (!sel) return; ctx.fillStyle = "#000"; ctx.strokeStyle = "#2962ff"; ctx.beginPath(); ctx.arc(px, py, 4.5, 0, 7); ctx.fill(); ctx.stroke(); };
  if (d.type === "hline") { const yy = Math.round(y(d.p)) + 0.5; ctx.strokeStyle = d.color || "#2962ff"; ctx.beginPath(); ctx.moveTo(0, yy); ctx.lineTo(G.PW, yy); ctx.stroke(); H(G.PW / 2, yy); }
  if (d.type === "trend") { const ax = x(iOf(d.t1)), ay = y(d.p1), bx = x(iOf(d.t2)), by = y(d.p2); ctx.strokeStyle = d.color || "#2962ff"; ctx.beginPath(); ctx.moveTo(ax, ay); ctx.lineTo(bx, by); ctx.stroke(); H(ax, ay); H(bx, by); }
  if (d.type === "rect") { const ax = x(iOf(d.t1)), ay = y(d.p1), bx = x(iOf(d.t2)), by = y(d.p2); ctx.fillStyle = "rgba(41,98,255,.12)"; ctx.fillRect(Math.min(ax, bx), Math.min(ay, by), Math.abs(bx - ax), Math.abs(by - ay)); ctx.strokeStyle = d.color || "#2962ff"; ctx.strokeRect(Math.min(ax, bx) + 0.5, Math.min(ay, by) + 0.5, Math.abs(bx - ax), Math.abs(by - ay)); H(ax, ay); H(bx, by); }
  if (d.type === "vp" && sel) { /* drawn in drawProfile */ }
  if (d.type === "ruler") {
    const ax = x(iOf(d.t1)), ay = y(d.p1), bx = x(iOf(d.t2)), by = y(d.p2), up = d.p2 >= d.p1; ctx.fillStyle = up ? "rgba(41,98,255,.15)" : "rgba(242,54,69,.15)"; ctx.fillRect(Math.min(ax, bx), Math.min(ay, by), Math.abs(bx - ax), Math.abs(by - ay));
    const dp = d.p2 - d.p1, bars = Math.round(iOf(d.t2) - iOf(d.t1)), lab = `${dp >= 0 ? "+" : ""}${dp.toFixed(2)} (${(dp / d.p1 * 100).toFixed(2)}%) ${Math.round(dp / D.tick)} ticks · ${bars} bars · $${Math.abs(dp * (S.exec === "NQ" ? 20 : 2)).toFixed(0)} / ${S.exec}`;
    ctx.font = "12px " + getComputedStyle(document.body).fontFamily; const w = ctx.measureText(lab).width + 14; ctx.fillStyle = up ? "#2962ff" : "#f23645"; roundRect((ax + bx) / 2 - w / 2, (up ? Math.min(ay, by) - 28 : Math.max(ay, by) + 6), w, 22, 4); ctx.fill(); ctx.fillStyle = "#fff"; ctx.textAlign = "center"; ctx.textBaseline = "middle"; ctx.fillText(lab, (ax + bx) / 2, (up ? Math.min(ay, by) - 17 : Math.max(ay, by) + 17)); ctx.textAlign = "left";
  }
  if (d.type === "pos") {
    const ax = x(iOf(d.t1)), bx = x(iOf(d.t2)), ye = y(d.e), ys = y(d.sl), yt = y(d.tp), L = Math.min(ax, bx), Wd = Math.abs(bx - ax), c = posCalc(d);
    ctx.fillStyle = hexA(S.tpColor, 0.22); ctx.fillRect(L, Math.min(ye, yt), Wd, Math.abs(yt - ye)); ctx.fillStyle = hexA(S.slColor, 0.22); ctx.fillRect(L, Math.min(ye, ys), Wd, Math.abs(ys - ye));
    ctx.strokeStyle = "#9598a1"; ctx.beginPath(); ctx.moveTo(L, Math.round(ye) + 0.5); ctx.lineTo(L + Wd, Math.round(ye) + 0.5); ctx.stroke();
    ctx.font = "11.5px " + getComputedStyle(document.body).fontFamily; ctx.textBaseline = "middle"; ctx.textAlign = "center";
    const tag = (txt, yy, col) => { const w = ctx.measureText(txt).width + 12; ctx.fillStyle = col; roundRect(L + Wd / 2 - w / 2, yy - 10, w, 20, 3); ctx.fill(); ctx.fillStyle = "#fff"; ctx.fillText(txt, L + Wd / 2, yy); };
    const sgn = d.side;
    tag(`Target ${c.rew.toFixed(2)} (${Math.round(c.rew / D.tick)}) · $${Math.round(c.reward)}`, yt + (sgn > 0 ? -14 : 14), S.tpColor);
    tag(`Stop ${c.pts.toFixed(2)} (${Math.round(c.pts / D.tick)}) · $${Math.round(c.risk)}`, ys + (sgn > 0 ? 14 : -14), S.slColor);
    tag(`${sgn > 0 ? "Long" : "Short"} ${c.n} ${S.exec} · R:R ${c.rr.toFixed(2)}`, ye + (sgn > 0 ? 14 : -14) * 0 - 0, "#363a45");
    ctx.textAlign = "left"; H(L, ye); H(L + Wd, ye); H(L, yt); H(L, ys);
  }
}
const hexA = (h, a) => { const n = parseInt(h.slice(1), 16); return `rgba(${n >> 16},${(n >> 8) & 255},${n & 255},${a})`; };

// ------------------------------------------------------------------ legend, panel, clock
function legend(G) {
  const el = $("#legend"), i0 = V.mouse && V.mouse.mx < G.PW ? Math.round(G.ix(V.mouse.mx)) : G.N - 1, b = G.A[Math.max(0, Math.min(G.N - 1, i0))];
  const col = b && b.c >= b.o ? S.upLabel : S.dnLabel, ch = b ? b.c - b.o : 0;
  const html = (S.stTitle ? `<div class="l1"><b>${D.sym}</b><span style="color:var(--text-2)">· ${S.tf < 60 ? S.tf : S.tf / 60 + "h"} · ${D.src || "—"}</span><span class="dot ${status}"></span></div>` : "")
    + (S.stValues && b ? `<div class="ohlc">O<i style="color:${col}">${fmtP(b.o)}</i>H<i style="color:${col}">${fmtP(b.h)}</i>L<i style="color:${col}">${fmtP(b.l)}</i>C<i style="color:${col}">${fmtP(b.c)}</i>${S.stChange ? `<i style="color:${col}">${ch >= 0 ? "+" : ""}${ch.toFixed(2)} (${(ch / b.o * 100).toFixed(2)}%)</i>` : ""}${S.stVolume ? `Vol<i>${Math.round(b.v)}</i>` : ""}</div>` : "")
    + (S.stInd ? [["bt", `Big Trades ${S.filterMin}`, "bt"], ["dvp", `Volume Profile (D) ${S.va}%`, "vp"], ["vwap", "VWAP (session)", "vp"]].filter(([k]) => S[k]).map(([k, lab, tab]) => `<div class="ind" data-k="${k}">${lab}<button data-eye="${k}" title="Hide">${ico("eye").replace("<svg", '<svg width="14" height="14" fill="none" stroke="currentColor"')}</button><button data-gear="${tab}" title="Settings">${ico("gear").replace("<svg", '<svg width="14" height="14" fill="none" stroke="currentColor"')}</button></div>`).join("") : "");
  if (html !== el._h) { el._h = html; el.innerHTML = html; }
}
function selPos() { return DR.find((d) => d.id === V.sel && d.type === "pos") || [...DR].reverse().find((d) => d.type === "pos"); }
let panelKey = "";
function panel() {
  const tp = $("#tp"); tp.hidden = !S.panel; $("#tpsw").classList.toggle("on", S.panel); if (!S.panel) return;
  const d = selPos(), c = d ? posCalc(d) : null, key = JSON.stringify([D.sym, S.tf, S.risk, S.exec, S.stopTicks, S.rr, d && [d.e, d.sl, d.tp, d.side]]);
  if (key === panelKey && tp.innerHTML) return; panelKey = key;
  const focus = document.activeElement?.dataset?.k;
  tp.innerHTML = `
    <div class="f"><b>${D.sym}</b><span>${S.tf < 60 ? S.tf + "m" : S.tf / 60 + "h"}</span></div>
    <div class="f">Risk $<input data-k="risk" type="number" min="1" step="10" value="${S.risk}"></div>
    <div class="g2"><div class="f">Exec<select data-k="exec"><option${S.exec === "MNQ" ? " selected" : ""}>MNQ</option><option${S.exec === "NQ" ? " selected" : ""}>NQ</option></select></div>
      <div class="f">R:R<input data-k="rr" type="number" min="0.5" step="0.5" value="${S.rr}"></div></div>
    <div class="f">Stop ticks<input data-k="stopTicks" type="number" min="1" step="1" value="${S.stopTicks}"></div>
    <div class="hdr"><span>BUY</span><span>SELL</span></div>
    <div class="g2"><button class="bt g" data-act="long">LONG</button><button class="bt p" data-act="short">SHORT</button></div>
    <div class="g2"><button class="bt g" data-act="longc">LONG @ click</button><button class="bt p" data-act="shortc">SHORT @ click</button></div>
    <div class="g2"><button class="bt o" data-act="be">Breakeven</button><button class="bt o" data-act="flip">Reverse</button></div>
    <button class="bt of" data-act="clear">Remove positions</button>
    <div class="res">${c ? `${d.side > 0 ? "LONG" : "SHORT"} · entry <b>${fmtP(d.e)}</b><br>Stop <b>${fmtP(d.sl)}</b> · ${c.pts.toFixed(2)} pts · ${Math.round(c.pts / D.tick)} ticks<br>Target <b>${fmtP(d.tp)}</b> · R:R ${c.rr.toFixed(2)}<br><b>${c.n} ${S.exec}</b> → risk $${Math.round(c.risk)} · reward $${Math.round(c.reward)}` : "No position. LONG / SHORT draws one at the last price; drag its lines on the chart."}</div>
    <div class="note">Display only - nothing is sent to a broker.</div>`;
  if (focus) { const f = tp.querySelector(`[data-k="${focus}"]`); if (f) { f.focus(); const v = f.value; f.value = ""; f.value = v; } }
}
let clockT = 0; function clock() { const now = Date.now(); if (now - clockT < 500) return; clockT = now; $("#clock").textContent = `${NYS.format(D.lastTs || now)} New York`; }

// ------------------------------------------------------------------ feed
let ws = null, status = "wait", retry = null, demoT = null;
function setStatus(s, txt) { status = s; $("#dot").className = "dot " + s; $("#conn").textContent = txt; dirty = true; }
function connect() {
  clearTimeout(retry); if (S.demo) return demo();
  setStatus("wait", "connecting…");
  try { ws = new WebSocket(S.url); } catch { setStatus("off", "bad address"); return; }
  ws.onopen = () => { D.src = "NinjaTrader"; setStatus("on", "NinjaTrader"); };
  ws.onmessage = (e) => { try { onMsgs(JSON.parse(e.data)); } catch { /* bad frame */ } };
  ws.onclose = () => { setStatus("off", "NinjaTrader offline - retrying"); retry = setTimeout(connect, 3000); };
}
function demo() {
  D.src = "Demo"; D.sym = "NQ DEMO"; setStatus("wait", "demo data (random)");
  let p = 21500, seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const gen = (ts) => { const n = 1 + Math.floor(rnd() * 4), dr = (rnd() - 0.5) * 0.6; for (let i = 0; i < n; i++) { const a = rnd() < 0.5 + dr ? 1 : -1; p += a * (rnd() < 0.35 ? D.tick : 0); const big = rnd() < 0.0025; onMsgs([{ k: "t", ts, p, s: big ? 30 + Math.floor(rnd() * rnd() * 220) : 1 + Math.floor(-Math.log(rnd() + 1e-9) * 2.5), a }]); } };
  const now = Date.now(); for (let ts = now - 400 * 60000; ts < now; ts += 250) gen(ts);
  demoT = setInterval(() => gen(Date.now()), 120);
}

// ------------------------------------------------------------------ interaction
const wrap = $("#wrap");
function hit(G, mx, my) {                                          // -> {d, part} topmost drawing under the mouse
  const near = (a, b) => Math.abs(a - b) < 6;
  for (const d of [...DR].reverse()) {
    if (d.type === "hline") { if (near(my, G.y(d.p))) return { d, part: "body" }; }
    else if (d.type === "trend" || d.type === "rect" || d.type === "vp") {
      const ax = G.x(G.iOf(d.t1)), bx = G.x(G.iOf(d.t2));
      if (d.type === "vp") { if (Math.abs(mx - ax) < 6) return { d, part: "a" }; if (Math.abs(mx - bx) < 6) return { d, part: "b" }; if (mx > Math.min(ax, bx) && mx < Math.max(ax, bx) && d.id === V.sel) return { d, part: "body" }; continue; }
      const ay = G.y(d.p1), by = G.y(d.p2);
      if (Math.hypot(mx - ax, my - ay) < 7) return { d, part: "a" }; if (Math.hypot(mx - bx, my - by) < 7) return { d, part: "b" };
      if (d.type === "trend") { const L = Math.hypot(bx - ax, by - ay) || 1, t = ((mx - ax) * (bx - ax) + (my - ay) * (by - ay)) / (L * L); if (t > 0 && t < 1 && Math.abs((by - ay) * mx - (bx - ax) * my + bx * ay - by * ax) / L < 5) return { d, part: "body" }; }
      else if (mx > Math.min(ax, bx) && mx < Math.max(ax, bx) && my > Math.min(ay, by) && my < Math.max(ay, by)) return { d, part: "body" };
    } else if (d.type === "pos") {
      const ax = G.x(G.iOf(d.t1)), bx = G.x(G.iOf(d.t2)), L = Math.min(ax, bx), R = Math.max(ax, bx);
      if (mx < L - 6 || mx > R + 6) continue;
      if (near(my, G.y(d.tp))) return { d, part: "tp" }; if (near(my, G.y(d.sl))) return { d, part: "sl" };
      if (near(mx, R) && near(my, G.y(d.e))) return { d, part: "w" };
      const top = Math.min(G.y(d.tp), G.y(d.sl)), bot = Math.max(G.y(d.tp), G.y(d.sl)); if (my > top && my < bot) return { d, part: "body" };
    }
  }
  return null;
}
function newPos(side, e, t1) {
  const sl = snapP(e - side * S.stopTicks * D.tick), tp = snapP(e + side * S.rr * Math.abs(e - sl)), G = geo();
  const d = { id: uid(), type: "pos", side, e: snapP(e), sl, tp, t1, t2: t1 + 25 * G.tfms }; DR.push(d); V.sel = d.id; sv(DKEY, DR); dirty = true;
}
cv.addEventListener("wheel", (e) => {
  e.preventDefault(); const G = geo(), r = cv.getBoundingClientRect(), mx = e.clientX - r.left;
  if (e.ctrlKey || e.metaKey || Math.abs(e.deltaX) < Math.abs(e.deltaY)) {
    const before = G.ix(mx), f = e.deltaY > 0 ? 0.9 : 1.1; V.barW = Math.max(1.5, Math.min(60, V.barW * f));
    const G2 = geo(); V.off += (G2.ix(mx) - before) * (mx < G.PW ? 1 : 0); V.off = Math.max(-200, V.off);
  } else V.off = Math.max(-200, V.off + e.deltaX / V.barW);
  dirty = true;
}, { passive: false });
cv.addEventListener("mousedown", (e) => {
  if (e.button !== 0) return; V.ruler = null; const G = geo(), r = cv.getBoundingClientRect(), mx = e.clientX - r.left, my = e.clientY - r.top, t = G.tOf(Math.round(G.ix(mx) * 4) / 4), p = snapP(G.py(my));
  if (mx > G.PW) { V.drag = { kind: "yscale", my, lo: G.py(G.PH), hi: G.py(0) }; return; }
  if (my > G.PH) { V.drag = { kind: "xscale", mx, w: V.barW }; return; }
  const tool = V.tool;
  if (tool === "hline") { const d = { id: uid(), type: "hline", p }; DR.push(d); V.sel = d.id; sv(DKEY, DR); setTool("cross"); return; }
  if (tool === "long" || tool === "short") { newPos(tool === "long" ? 1 : -1, p, t); setTool("cross"); return; }
  if (tool === "trend" || tool === "rect" || tool === "vp" || tool === "ruler") { V.temp = { id: uid(), type: tool, t1: t, p1: p, t2: t, p2: p }; V.drag = { kind: "create" }; return; }
  const h = hit(G, mx, my);
  if (h) { V.sel = h.d.id; V.drag = { kind: "edit", h, mx, my, orig: structuredClone(h.d), t0: t, p0: G.py(my) }; dirty = true; return; }
  V.sel = null; V.drag = { kind: "pan", mx, my, off: V.off, lo: G.py(G.PH), hi: G.py(0), moved: false }; dirty = true;
});
window.addEventListener("mousemove", (e) => {
  const r = cv.getBoundingClientRect(), mx = e.clientX - r.left, my = e.clientY - r.top; V.mouse = mx >= 0 && my >= 0 && mx <= r.width && my <= r.height ? { mx, my } : null; dirty = true;
  const d = V.drag; if (!d) { const G = geo(); cv.style.cursor = mx > G.PW ? "ns-resize" : my > G.PH ? "ew-resize" : V.tool !== "cross" && V.tool !== "cursor" ? "crosshair" : hit(G, mx, my) ? "pointer" : V.tool === "cross" ? "crosshair" : "default"; return; }
  const G = geo(), t = G.tOf(Math.round(G.ix(mx) * 4) / 4), p = snapP(G.py(my));
  if (d.kind === "pan") { V.off = d.off + (mx - d.mx) / V.barW; if (!V.auto || Math.abs(my - d.my) > 30) { V.auto = false; const dp = (my - d.my) / G.PH * (d.hi - d.lo); V.yLo = d.lo + dp; V.yHi = d.hi + dp; } }
  else if (d.kind === "yscale") { const f = Math.exp((my - d.my) / 150), c = (d.lo + d.hi) / 2, h = (d.hi - d.lo) / 2 * f; V.auto = false; V.yLo = c - h; V.yHi = c + h; }
  else if (d.kind === "xscale") { V.barW = Math.max(1.5, Math.min(60, d.w * Math.exp((mx - d.mx) / 150))); }
  else if (d.kind === "create") { V.temp.t2 = t; V.temp.p2 = p; }
  else if (d.kind === "edit") {
    const o = d.orig, x = d.h.d, dt = t - d.t0, dp = snapP(G.py(my) - d.p0);
    if (x.type === "hline") x.p = snapP(o.p + dp);
    else if (x.type === "pos") { if (d.h.part === "tp") x.tp = p; else if (d.h.part === "sl") x.sl = p; else if (d.h.part === "w") x.t2 = Math.max(o.t1 + G.tfms, t); else { x.e = snapP(o.e + dp); x.sl = snapP(o.sl + dp); x.tp = snapP(o.tp + dp); x.t1 = o.t1 + dt; x.t2 = o.t2 + dt; } }
    else if (d.h.part === "a") { x.t1 = t; if ("p1" in x) x.p1 = p; } else if (d.h.part === "b") { x.t2 = t; if ("p2" in x) x.p2 = p; }
    else { x.t1 = o.t1 + dt; x.t2 = o.t2 + dt; if ("p1" in x) { x.p1 = snapP(o.p1 + dp); x.p2 = snapP(o.p2 + dp); } }
  }
});
window.addEventListener("mouseup", () => {
  const d = V.drag; V.drag = null;
  if (d?.kind === "create" && V.temp) { const x = V.temp; V.temp = null; if (x.type !== "ruler" && (x.t1 !== x.t2 || x.p1 !== x.p2)) { if (x.t2 < x.t1 && x.type === "vp") [x.t1, x.t2] = [x.t2, x.t1]; DR.push(x); V.sel = x.id; sv(DKEY, DR); } if (x.type === "ruler") { V.ruler = x; } setTool("cross"); }
  if (d?.kind === "edit") sv(DKEY, DR);
  dirty = true;
});
cv.addEventListener("dblclick", (e) => { const r = cv.getBoundingClientRect(), G = geo(); if (e.clientX - r.left > G.PW || e.clientY - r.top > G.PH) { V.auto = true; } else { V.auto = true; V.off = 0; } dirty = true; });
cv.addEventListener("mouseleave", () => { if (!V.drag) { V.mouse = null; dirty = true; } });
cv.addEventListener("contextmenu", (e) => e.preventDefault());

// keyboard: type a number (+ h) then Enter to change the timeframe, like TradingView
let tfBox = null;
window.addEventListener("keydown", (e) => {
  if (e.target.closest("input,select,textarea")) return;
  if (e.key === "Escape") { if (tfBox) { tfBox.remove(); tfBox = null; V.tfType = ""; } else { V.sel = null; V.temp = null; setTool("cross"); } dirty = true; return; }
  if ((e.key === "Delete" || e.key === "Backspace") && V.sel && !tfBox) { DR = DR.filter((d) => d.id !== V.sel); V.sel = null; sv(DKEY, DR); dirty = true; return; }
  if (e.altKey && e.key.toLowerCase() === "r") { V.auto = true; V.off = 0; dirty = true; return; }
  if (/^[0-9]$/.test(e.key) || (tfBox && /^[hmHM]$/.test(e.key))) {
    V.tfType += e.key.toLowerCase();
    if (!tfBox) { tfBox = document.createElement("div"); tfBox.className = "tfbox"; wrap.append(tfBox); }
    tfBox.innerHTML = `<small>Change interval</small><div>${V.tfType}</div>`; e.preventDefault(); return;
  }
  if (tfBox && e.key === "Backspace") { V.tfType = V.tfType.slice(0, -1); tfBox.innerHTML = `<small>Change interval</small><div>${V.tfType}</div>`; return; }
  if (tfBox && e.key === "Enter") { const m = /^(\d+)(h|m)?$/.exec(V.tfType); if (m) setTf(+m[1] * (m[2] === "h" ? 60 : 1)); tfBox.remove(); tfBox = null; V.tfType = ""; }
});
function setTf(m) { if (!(m > 0 && m <= 1440)) return; S.tf = m; sv(SKEY, S); V.off = 0; V.auto = true; document.querySelectorAll(".tf").forEach((b) => b.classList.toggle("on", +b.dataset.tf === m)); dirty = true; }
function setTool(t) { V.tool = t; document.querySelectorAll(".tool[data-tool]").forEach((b) => b.classList.toggle("on", b.dataset.tool === t)); dirty = true; }
document.querySelectorAll(".tf").forEach((b) => (b.onclick = () => setTf(+b.dataset.tf)));
document.querySelectorAll(".tool[data-tool]").forEach((b) => (b.onclick = () => setTool(V.tool === b.dataset.tool && b.dataset.tool !== "cross" ? "cross" : b.dataset.tool)));
$("#trash").onclick = () => { DR = []; V.sel = null; sv(DKEY, DR); dirty = true; };
$("#fsbtn").onclick = () => (document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen());
document.querySelectorAll(".chip[data-tg]").forEach((c) => (c.onclick = () => { S[c.dataset.tg] = !S[c.dataset.tg]; sv(SKEY, S); syncChips(); dirty = true; }));
function syncChips() { document.querySelectorAll(".chip[data-tg]").forEach((c) => c.classList.toggle("on", !!S[c.dataset.tg])); }
$("#tpsw").onclick = () => { S.panel = !S.panel; sv(SKEY, S); panelKey = ""; dirty = true; };
$("#legend").addEventListener("click", (e) => { const eye = e.target.closest("[data-eye]"), g = e.target.closest("[data-gear]"); if (eye) { S[eye.dataset.eye] = false; sv(SKEY, S); syncChips(); dirty = true; } if (g) openSettings(g.dataset.gear); });
$("#tp").addEventListener("input", (e) => { const k = e.target.dataset.k; if (!k) return; S[k] = e.target.tagName === "SELECT" ? e.target.value : +e.target.value; sv(SKEY, S); const d = selPos(); if (d && (k === "rr")) { d.tp = snapP(d.e + d.side * S.rr * Math.abs(d.e - d.sl)); sv(DKEY, DR); } dirty = true; });
$("#tp").addEventListener("click", (e) => {
  const a = e.target.closest("[data-act]")?.dataset.act; if (!a) return; const G = geo(), d = selPos();
  if ((a === "long" || a === "short") && D.last != null) { newPos(a === "long" ? 1 : -1, D.last, G.N ? G.A[G.N - 1].t - 14 * G.tfms : Date.now()); const n = DR[DR.length - 1]; n.t2 = (G.N ? G.A[G.N - 1].t : Date.now()) + Math.max(2, S.mRight - 2) * G.tfms; sv(DKEY, DR); }
  if (a === "longc") setTool("long"); if (a === "shortc") setTool("short");
  if (a === "be" && d) { d.sl = d.e; sv(DKEY, DR); }
  if (a === "flip" && d) { d.side = -d.side; const s = d.sl; d.sl = d.tp; d.tp = s; sv(DKEY, DR); }
  if (a === "clear") { DR = DR.filter((x) => x.type !== "pos"); sv(DKEY, DR); }
  panelKey = ""; dirty = true;
});
$("#indbtn").onclick = (e) => {
  const old = $(".menu"); if (old) { old.remove(); return; }
  const m = document.createElement("div"); m.className = "menu"; const r = e.currentTarget.getBoundingClientRect(); m.style.left = r.left + "px"; m.style.top = r.bottom + 4 + "px";
  const items = [["bt", "Big Trades (aggregated, min " + S.filterMin + ")"], ["dvp", "Session Volume Profile (D-VP)"], ["vwap", "VWAP (session)"]];
  m.innerHTML = items.map(([k, t]) => `<div class="mi" data-k="${k}"><span class="ck">${S[k] ? "✓" : ""}</span>${t}</div>`).join("") + `<div class="mi" data-k="__vp"><span class="ck"></span>Fixed-range Volume Profile → draw with the tool on the left</div>`;
  document.body.append(m);
  m.onclick = (ev) => { const k = ev.target.closest(".mi")?.dataset.k; if (!k) return; if (k === "__vp") setTool("vp"); else { S[k] = !S[k]; sv(SKEY, S); syncChips(); } m.remove(); dirty = true; };
  setTimeout(() => document.addEventListener("mousedown", function off(ev) { if (!m.contains(ev.target)) { m.remove(); document.removeEventListener("mousedown", off); } }), 0);
};
$("#sym").onclick = () => openSettings("conn");
$("#setbtn").onclick = () => openSettings("symbol");

// ------------------------------------------------------------------ settings (TradingView layout)
const TABS = [
  ["symbol", "Symbol", "candles", [["CANDLES", [["Body", "pair", "showBody", "bodyUp", "bodyDn"], ["Borders", "pair", "showBorder", "borderUp", "borderDn"], ["Wick", "pair", "showWick", "wickUp", "wickDn"]]]]],
  ["status", "Status line", "ind", [["INSTRUMENT", [["Title", "check", "stTitle"], ["Chart values", "check", "stValues"], ["Bar change values", "check", "stChange"], ["Volume", "check", "stVolume"]]], ["INDICATORS", [["Titles", "check", "stInd"]]]]],
  ["scales", "Scales and lines", "ruler", [["PRICE LABELS & LINES", [["Last price line", "check", "lastLine"], ["Countdown to bar close", "check", "countdown"], ["Label colors (up / down)", "colors", "upLabel", "dnLabel"]]], ["SCALES", [["Text", "colornum", "scaleText", "scaleSize"]]]]],
  ["canvas", "Canvas", "rect", [["CHART BASIC STYLES", [["Background", "color", "bg"], ["Vertical grid lines", "checkcolor", "vgrid", "gridColor"], ["Horizontal grid lines", "checkcolor", "hgrid", "gridColor"], ["Cursor lines", "color", "cross"]]], ["MARGINS", [["Top %", "num", "mTop"], ["Bottom %", "num", "mBot"], ["Right (bars)", "num", "mRight"]]]]],
  ["bt", "Big Trades", "eye", [["DATA SETTINGS", [["Show", "check", "bt"], ["Filter min", "num", "filterMin"], ["Filter max (0 = none)", "num", "filterMax"]]], ["PLOT SETTINGS", [["Show text", "check", "showText"], ["Standard dev.", "num", "stdDev"], ["Minimum size", "num", "minSize"], ["Maximum size", "num", "maxSize"], ["Minimum opacity", "num", "minOp"], ["Maximum opacity", "num", "maxOp"], ["Ask / Bid color", "colors", "askColor", "bidColor"]]]]],
  ["vp", "Volume Profile", "vp", [["GENERAL", [["Session profile (D-VP)", "check", "dvp"], ["D-VP: RTH only", "check", "rth"], ["Width of range %", "num", "vpWidth"], ["Opacity %", "num", "vpOpacity"]]], ["VALUE AREA", [["% Value area", "num", "va"], ["Inside / outside color", "colors", "inColor", "outColor"], ["Line color", "color", "vaLine"]]], ["POINT OF CONTROL", [["Color", "color", "pocColor"]]], ["PEAK AND VALLEY", [["Valley enable", "check", "valleys"], ["Sensitivity", "num", "sens"], ["Valley color", "color", "valleyColor"]]], ["VWAP / DELTA", [["VWAP color", "color", "vwapColor"], ["Session VWAP line", "check", "vwap"], ["Delta + / −", "colors", "deltaPos", "deltaNeg"]]]]],
  ["trading", "Trading", "long", [["POSITION TOOL", [["Target / stop color", "colors", "tpColor", "slColor"], ["Default stop (ticks)", "num", "stopTicks"], ["Default R:R", "num", "rr"], ["Show trading panel", "check", "panel"]]]]],
  ["conn", "Connection", "full", [["DATA", [["FlowBridge address", "text", "url"], ["Demo data (no NinjaTrader)", "check", "demo"]]]]],
];
function openSettings(tab = "symbol") {
  const backup = structuredClone(S); const ov = document.createElement("div"); ov.className = "ov";
  const field = ([lab, type, a, b, c]) => {
    const col = (k) => `<span class="sw2" style="background:${S[k]}"><input type="color" data-k="${k}" value="${S[k]}"></span>`;
    const ck = (k) => `<input class="cb" type="checkbox" data-k="${k}" ${S[k] ? "checked" : ""}>`;
    if (type === "pair") return `<div class="row"><label>${ck(a)}${lab}</label><div class="ctl">${col(b)}${col(c)}</div></div>`;
    if (type === "check") return `<div class="row"><label>${ck(a)}${lab}</label><span></span></div>`;
    if (type === "checkcolor") return `<div class="row"><label>${ck(a)}${lab}</label><div class="ctl">${col(b)}</div></div>`;
    if (type === "color") return `<div class="row"><label>${lab}</label><div class="ctl">${col(a)}</div></div>`;
    if (type === "colors") return `<div class="row"><label>${lab}</label><div class="ctl">${col(a)}${col(b)}</div></div>`;
    if (type === "colornum") return `<div class="row"><label>${lab}</label><div class="ctl">${col(a)}<input class="inp" style="width:70px" type="number" data-k="${b}" value="${S[b]}"></div></div>`;
    if (type === "num") return `<div class="row"><label>${lab}</label><input class="inp" type="number" step="any" data-k="${a}" value="${S[a]}"></div>`;
    return `<div class="row"><label>${lab}</label><input class="inp" style="width:220px" data-k="${a}" value="${S[a]}"></div>`;
  };
  const render = (t) => {
    const T = TABS.find((x) => x[0] === t) || TABS[0];
    ov.innerHTML = `<div class="dlg"><h2>Settings<button data-x>×</button></h2>
      <div class="tabs">${TABS.map(([id, nm, ic]) => `<div class="tab ${id === T[0] ? "on" : ""}" data-tab="${id}">${ico(ic).replace("<svg", '<svg width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.4"')}${nm}</div>`).join("")}</div>
      <div class="pane">${T[3].map(([h, fs]) => `<h4>${h}</h4>${fs.map(field).join("")}`).join("")}</div>
      <div class="foot"><select class="sel" data-tpl><option value="">Template</option><option value="tv">My TradingView look</option><option value="video">Deepcharts video settings</option><option value="reset">Reset everything</option></select><span class="sp"></span><button class="btn" data-cancel>Cancel</button><button class="btn w" data-ok>Ok</button></div></div>`;
  };
  render(tab); document.body.append(ov);
  ov.addEventListener("input", (e) => { const k = e.target.dataset.k; if (!k) return; S[k] = e.target.type === "checkbox" ? e.target.checked : e.target.type === "number" ? +e.target.value : e.target.value; if (e.target.type === "color") e.target.parentElement.style.background = e.target.value; document.body.style.background = S.bg; syncChips(); panelKey = ""; dirty = true; });
  ov.addEventListener("change", (e) => {
    const tpl = e.target.dataset.tpl !== undefined ? e.target.value : null; if (!tpl) return;
    const keep = { url: S.url, demo: S.demo, tf: S.tf, risk: S.risk, exec: S.exec };
    const tv = ["showBody", "bodyUp", "bodyDn", "showBorder", "borderUp", "borderDn", "showWick", "wickUp", "wickDn", "bg", "vgrid", "hgrid", "cross", "scaleText", "scaleSize", "mTop", "mBot", "mRight"];
    const vid = ["bt", "filterMin", "filterMax", "stdDev", "minSize", "maxSize", "minOp", "maxOp", "showText", "askColor", "bidColor", "va", "pocColor", "outColor", "vaLine", "vwapColor", "valleys", "sens"];
    if (tpl === "tv") tv.forEach((k) => (S[k] = DEF[k])); if (tpl === "video") vid.forEach((k) => (S[k] = DEF[k])); if (tpl === "reset") Object.assign(S, structuredClone(DEF), keep);
    render(ov.querySelector(".tab.on").dataset.tab); document.body.style.background = S.bg; syncChips(); panelKey = ""; dirty = true;
  });
  ov.addEventListener("click", (e) => {
    const tb = e.target.closest("[data-tab]"); if (tb) return render(tb.dataset.tab);
    if (e.target.closest("[data-ok]")) { const re = S.url !== backup.url || S.demo !== backup.demo; sv(SKEY, S); ov.remove(); if (re) location.reload(); }
    else if (e.target.closest("[data-cancel],[data-x]") || e.target === ov) { Object.assign(S, backup); document.body.style.background = S.bg; syncChips(); panelKey = ""; ov.remove(); dirty = true; }
  });
}

// ------------------------------------------------------------------ start
setTf(S.tf); setTool("cross"); syncChips();
new ResizeObserver(() => (dirty = true)).observe(cv);
setInterval(() => { if (D.agg && (D.lastTs ?? 0) - D.agg.ts > 1000) flushAgg(); dirty = true; }, 500);
(function loop() { if (dirty) { dirty = false; draw(); } requestAnimationFrame(loop); })();
connect();
