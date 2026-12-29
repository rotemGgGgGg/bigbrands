// Flow - standalone TradingView-style order-flow chart (Deepcharts accents, glass UI). Data: NinjaTrader FlowBridge
// (ws://127.0.0.1:8765, display only) or ?demo=1. Defaults: the user's TradingView look + the Deepcharts video settings.
const SKEY = "flow.v3.settings", DKEY = "flow.v3.drawings";
const TOOLDEF = {
  trend: { color: "#2962ffff", width: 2, dash: "solid", extL: false, extR: false, arrow: false, info: true, text: "", textColor: "#ffffffff", fontSize: 12 },
  hline: { color: "#2962ffff", width: 1, dash: "solid", axis: true, text: "", textColor: "#ffffffff", fontSize: 12 },
  vline: { color: "#2962ffff", width: 1, dash: "solid" },
  rect: { color: "#2962ffff", width: 1, dash: "solid", border: true, fill: "#2962ff26", mid: false, extR: false, text: "", textColor: "#ffffffff", fontSize: 12 },
  text: { text: "Text", textColor: "#ffffffff", fontSize: 14, bold: false, bg: "#00000000" },
  ray: { color: "#2962ffff", width: 2, dash: "solid", extL: false, extR: true, arrow: false, info: true, text: "", textColor: "#ffffffff", fontSize: 12 },
  arrow: { color: "#ff9800ff", width: 2, dash: "solid", extL: false, extR: false, arrow: true, info: false, text: "", textColor: "#ffffffff", fontSize: 12 },
  hray: { color: "#2962ffff", width: 1, dash: "solid", axis: true, text: "", textColor: "#ffffffff", fontSize: 12 },
  fib: { color: "#787b86ff", width: 1, dash: "solid", levels: "0, 0.236, 0.382, 0.5, 0.618, 0.786, 1", extR: false, labels: true, bgFill: true, textColor: "#d1d4dcff", fontSize: 11 },
};
// Theme presets: each sets the interface and the chart surface (not the candles - those stay in the Symbol tab).
const THEME_KEYS = ["bg", "uiGlass", "uiBlur", "uiText", "uiText2", "uiEdge", "accent", "longBtn", "shortBtn", "orbs", "orbA", "orbB", "orbC", "orbPower",
  "orbs", "orbA", "orbB", "orbC", "orbPower", "cross", "crossLabel", "crossLabelText", "scaleText", "scaleLine", "gridColor", "legendText", "upLabel", "dnLabel",
  "legendUp", "legendDn", "bodyUp", "bodyDn", "showBorder", "wickUp", "wickDn", "askColor", "bidColor", "btStyle", "showText"];
const PRESETS = {
  deep: { name: "Deep", sub: "lime / purple on charcoal", bg: "#1b1b1bff", uiGlass: "#1b1b1bff", uiBlur: 0, uiText: "#e2e2e2ff", uiText2: "#9a9a9aff", uiEdge: "#ffffff17", accent: "#2ee82eff", longBtn: "#1f9d3aff", shortBtn: "#6a2fc0ff", orbs: false, orbA: "#2ee82eff", orbB: "#7d3fc8ff", orbC: "#0d3b12ff", orbPower: 55,
    cross: "#ffffff66", crossLabel: "#3a3a3aff", crossLabelText: "#ffffffff", scaleText: "#e2e2e2ff", scaleLine: "#ffffff17", gridColor: "#ffffff08", legendText: "#e2e2e2ff", legendUp: "#22dd22ff", legendDn: "#7d3fc8ff", upLabel: "#22dd22ff", dnLabel: "#7d3fc8ff",
    bodyUp: "#22dd22ff", bodyDn: "#7d3fc8ff", showBorder: false, wickUp: "#22dd22ff", wickDn: "#7d3fc8ff", askColor: "#22dd22ff", bidColor: "#8a4fe0ff", btStyle: "ring", showText: true },
  neon: { name: "Neon", sub: "electric green, glass", bg: "#030805a0", uiGlass: "#06120ab0", uiBlur: 18, uiText: "#eafff0ff", uiText2: "#7fb08fff", uiEdge: "#39ff1426", accent: "#39ff14ff", longBtn: "#16b80cff", shortBtn: "#e0245eff", orbs: true, orbA: "#39ff14ff", orbB: "#00ffa3ff", orbC: "#ff2d6fff", orbPower: 50,
    cross: "#39ff1470", crossLabel: "#0f2a17ff", crossLabelText: "#ffffffff", scaleText: "#c8f7d4ff", scaleLine: "#39ff1426", gridColor: "#39ff140b", legendText: "#eafff0ff", legendUp: "#39ff14ff", legendDn: "#ff2d6fff", upLabel: "#39ff14ff", dnLabel: "#ff2d6fff",
    bodyUp: "#39ff14ff", bodyDn: "#ff2d6fff", showBorder: false, wickUp: "#39ff14ff", wickDn: "#ff2d6fff", askColor: "#39ff14ff", bidColor: "#ff2d6fff", btStyle: "ring", showText: true },
  aurora: { name: "Aurora", sub: "purple glow, glass", bg: "#000000a8", uiGlass: "#0a0912a6", uiBlur: 22, uiText: "#e4e4eeff", uiText2: "#8f8ca3ff", uiEdge: "#ffffff17", accent: "#9b6bffff", longBtn: "#16a34aff", shortBtn: "#7c3aedff", orbs: true, orbA: "#7c3aedff", orbB: "#2563ebff", orbC: "#db2777ff", orbPower: 85,
    cross: "#ffffff8c", crossLabel: "#2a2d36ff", crossLabelText: "#ffffffff", scaleText: "#c8cad0ff", scaleLine: "#ffffff17", gridColor: "#ffffff10", legendText: "#d9dbe1ff", legendUp: "#f4f4ffff", legendDn: "#8b5cf6ff", upLabel: "#22c55eff", dnLabel: "#8b5cf6ff",
    bodyUp: "#f4f4ffff", bodyDn: "#8b5cf6ff", showBorder: false, wickUp: "#f4f4ffff", wickDn: "#8b5cf6ff", askColor: "#34d399ff", bidColor: "#a78bfaff", btStyle: "ring", showText: true },
  ice: { name: "Ice", sub: "cyan on deep blue, glass", bg: "#020a16a8", uiGlass: "#071426b0", uiBlur: 20, uiText: "#e6f6ffff", uiText2: "#7d9bb5ff", uiEdge: "#7dd3fc26", accent: "#22d3eeff", longBtn: "#0891b2ff", shortBtn: "#e11d48ff", orbs: true, orbA: "#0ea5e9ff", orbB: "#1e3a8aff", orbC: "#22d3eeff", orbPower: 70,
    cross: "#7dd3fc70", crossLabel: "#0c2440ff", crossLabelText: "#ffffffff", scaleText: "#bfe3f5ff", scaleLine: "#7dd3fc26", gridColor: "#7dd3fc0b", legendText: "#e6f6ffff", legendUp: "#22d3eeff", legendDn: "#f43f5eff", upLabel: "#22d3eeff", dnLabel: "#f43f5eff",
    bodyUp: "#22d3eeff", bodyDn: "#f43f5eff", showBorder: false, wickUp: "#22d3eeff", wickDn: "#f43f5eff", askColor: "#22d3eeff", bidColor: "#f43f5eff", btStyle: "ring", showText: true },
  sunset: { name: "Sunset", sub: "amber / rose, glass", bg: "#120806a8", uiGlass: "#1c0d0ab0", uiBlur: 20, uiText: "#fff1e8ff", uiText2: "#b39181ff", uiEdge: "#fdba7426", accent: "#fb923cff", longBtn: "#d97706ff", shortBtn: "#e11d48ff", orbs: true, orbA: "#f97316ff", orbB: "#db2777ff", orbC: "#7c3aedff", orbPower: 70,
    cross: "#fdba7470", crossLabel: "#3a1a10ff", crossLabelText: "#ffffffff", scaleText: "#f5d6c4ff", scaleLine: "#fdba7426", gridColor: "#fdba740b", legendText: "#fff1e8ff", legendUp: "#fbbf24ff", legendDn: "#f43f5eff", upLabel: "#fbbf24ff", dnLabel: "#f43f5eff",
    bodyUp: "#fbbf24ff", bodyDn: "#f43f5eff", showBorder: false, wickUp: "#fbbf24ff", wickDn: "#f43f5eff", askColor: "#fbbf24ff", bidColor: "#f43f5eff", btStyle: "ring", showText: true },
  carbon: { name: "Carbon", sub: "black, white, Edge Lab red", bg: "#050505ff", uiGlass: "#0b0b0bff", uiBlur: 0, uiText: "#f2f2f2ff", uiText2: "#8a8a8aff", uiEdge: "#ffffff17", accent: "#ff1a1aff", longBtn: "#e5e5e5ff", shortBtn: "#ff1a1aff", orbs: false, orbA: "#ff1a1aff", orbB: "#3f3f46ff", orbC: "#18181bff", orbPower: 45,
    cross: "#ffffff59", crossLabel: "#262626ff", crossLabelText: "#ffffffff", scaleText: "#d4d4d4ff", scaleLine: "#ffffff17", gridColor: "#ffffff08", legendText: "#f2f2f2ff", legendUp: "#f2f2f2ff", legendDn: "#ff1a1aff", upLabel: "#e5e5e5ff", dnLabel: "#ff1a1aff",
    bodyUp: "#f2f2f2ff", bodyDn: "#ff1a1aff", showBorder: false, wickUp: "#f2f2f2ff", wickDn: "#ff1a1aff", askColor: "#f2f2f2ff", bidColor: "#ff1a1aff", btStyle: "ring", showText: true },
  pulse: { name: "Pulse", sub: "order-flow terminal: navy, cyan ask, rose bid", bg: "#05080fff", uiGlass: "#080d18f0", uiBlur: 0, uiText: "#dfe8f5ff", uiText2: "#6f819cff", uiEdge: "#5b8cff1f", accent: "#2ad4ffff", longBtn: "#0ea5c6ff", shortBtn: "#e5336bff", orbs: false, orbA: "#2ad4ffff", orbB: "#3b5bdbff", orbC: "#e5336bff", orbPower: 35,
    cross: "#9fb4d680", crossLabel: "#13203aff", crossLabelText: "#ffffffff", scaleText: "#b7c6dcff", scaleLine: "#5b8cff26", gridColor: "#5b8cff0c", legendText: "#dfe8f5ff", legendUp: "#2ad4ffff", legendDn: "#ff4d86ff", upLabel: "#2ad4ffff", dnLabel: "#ff4d86ff",
    bodyUp: "#2ad4ffff", bodyDn: "#ff4d86ff", showBorder: false, wickUp: "#2ad4ffff", wickDn: "#ff4d86ff", askColor: "#2ad4ffff", bidColor: "#ff4d86ff", btStyle: "ring", showText: true },
  terminal: { name: "Terminal", sub: "amber on black, like a quote screen", bg: "#000000ff", uiGlass: "#070604ff", uiBlur: 0, uiText: "#ffcf66ff", uiText2: "#a3803aff", uiEdge: "#ffb00022", accent: "#ffb000ff", longBtn: "#c98a00ff", shortBtn: "#d93b1fff", orbs: false, orbA: "#ffb000ff", orbB: "#ff4d2eff", orbC: "#3a2a00ff", orbPower: 45,
    cross: "#ffb00066", crossLabel: "#2a1f00ff", crossLabelText: "#ffffffff", scaleText: "#ffcf66ff", scaleLine: "#ffb00022", gridColor: "#ffb0000a", legendText: "#ffcf66ff", legendUp: "#ffb000ff", legendDn: "#ff4d2eff", upLabel: "#ffb000ff", dnLabel: "#ff4d2eff",
    bodyUp: "#ffb000ff", bodyDn: "#ff4d2eff", showBorder: false, wickUp: "#ffb000ff", wickDn: "#ff4d2eff", askColor: "#ffb000ff", bidColor: "#ff4d2eff", btStyle: "ring", showText: true },
};
// 22 Dec 2026: Deep+ (Deep on pure black), Cobalt (blue), Obsidian / Emerald / Mono, and the two modes Mira (light) and Flow+.
const _P = (base, o) => ({ ...PRESETS[base], ...o });
Object.assign(PRESETS, {
  deepplus: _P("deep", { name: "Deep+", sub: "Deep on pure black", bg: "#000000ff", uiGlass: "#000000d9", uiBlur: 16, uiEdge: "#ffffff12", crossLabel: "#1c1c1cff", gridColor: "#ffffff06", scaleLine: "#ffffff12" }),
  cobalt: _P("deep", { name: "Cobalt", sub: "deep blue glass, electric blue / coral", bg: "#020611ff", uiGlass: "#081226b8", uiBlur: 20, uiText: "#e8f0ffff", uiText2: "#7f93b8ff", uiEdge: "#5b8cff24", accent: "#3d8bffff",
    longBtn: "#2563ebff", shortBtn: "#e11d48ff", cross: "#8fb4ff80", crossLabel: "#10224aff", scaleText: "#c4d4f2ff", scaleLine: "#5b8cff24", gridColor: "#5b8cff0a", legendText: "#e8f0ffff",
    legendUp: "#3d8bffff", legendDn: "#ff5c7aff", bodyUp: "#3d8bffff", bodyDn: "#ff5c7aff", wickUp: "#3d8bffff", wickDn: "#ff5c7aff", askColor: "#3d8bffff", bidColor: "#ff5c7aff" , upLabel: "#3d8bffff", dnLabel: "#ff5c7aff"}),
  obsidian: _P("deep", { name: "Obsidian", sub: "grey candles, green / red bubbles", bg: "#000000ff", uiGlass: "#0a0a0ad0", uiBlur: 18, uiText: "#ededeeff", uiText2: "#8d8d93ff", uiEdge: "#ffffff14", accent: "#ededeeff",
    longBtn: "#22c55eff", shortBtn: "#ef4444ff", legendUp: "#d4d4d8ff", legendDn: "#71717aff", bodyUp: "#d4d4d8ff", bodyDn: "#52525bff", showBorder: false, wickUp: "#a1a1aaff", wickDn: "#71717aff", askColor: "#22c55eff", bidColor: "#ef4444ff" , upLabel: "#22c55eff", dnLabel: "#ef4444ff"}),
  emerald: _P("deep", { name: "Emerald", sub: "green / white on black", bg: "#020402ff", uiGlass: "#050a06d0", uiBlur: 18, uiText: "#ecfdf0ff", uiText2: "#7c9a85ff", uiEdge: "#4ade8020", accent: "#4ade80ff",
    longBtn: "#16a34aff", shortBtn: "#e4e4e7ff", legendUp: "#4ade80ff", legendDn: "#f4f4f5ff", bodyUp: "#4ade80ff", bodyDn: "#f4f4f5ff", wickUp: "#4ade80ff", wickDn: "#f4f4f5ff", askColor: "#4ade80ff", bidColor: "#f4f4f5ff" , upLabel: "#4ade80ff", dnLabel: "#a1a1aaff"}),
  mono: _P("deep", { name: "Mono", sub: "black and white glass", bg: "#050505ff", uiGlass: "#ffffff0d", uiBlur: 24, uiText: "#f5f5f5ff", uiText2: "#8a8a8aff", uiEdge: "#ffffff1f", accent: "#ffffffff",
    longBtn: "#f5f5f5ff", shortBtn: "#3f3f46ff", legendUp: "#f5f5f5ff", legendDn: "#8a8a8aff", bodyUp: "#f5f5f5ff", bodyDn: "#3f3f46ff", wickUp: "#f5f5f5ff", wickDn: "#71717aff", askColor: "#f5f5f5ff", bidColor: "#8a8a8aff" , upLabel: "#f5f5f5ff", dnLabel: "#71717aff"}),
  mira: _P("deep", { name: "Mira", sub: "light, clean, white", bg: "#ffffffff", uiGlass: "#ffffffd9", uiBlur: 20, uiText: "#131722ff", uiText2: "#6b7280ff", uiEdge: "#0000001a", accent: "#131722ff",
    longBtn: "#26a69aff", shortBtn: "#ef5350ff", cross: "#13172266", crossLabel: "#131722ff", crossLabelText: "#ffffffff", scaleText: "#131722ff", scaleLine: "#0000001a", gridColor: "#0000000a", legendText: "#131722ff",
    legendUp: "#26a69aff", legendDn: "#ef5350ff", bodyUp: "#26a69aff", bodyDn: "#ef5350ff", wickUp: "#26a69aff", wickDn: "#ef5350ff", askColor: "#26a69aff", bidColor: "#ef5350ff", upLabel: "#26a69aff", dnLabel: "#ef5350ff", orbs: false }),
  flowplus: _P("deep", { name: "Flow+", sub: "order-flow pro: black, green / white, red trading", bg: "#030303ff", uiGlass: "#0b0b0be6", uiBlur: 12, uiText: "#e6e6e6ff", uiText2: "#8b8b8bff", uiEdge: "#ffffff14", accent: "#ff2a2aff",
    longBtn: "#e6e6e6ff", shortBtn: "#ff2a2aff", legendUp: "#3dff3dff", legendDn: "#ffffffff", bodyUp: "#3dff3dff", bodyDn: "#ffffffff", wickUp: "#3dff3dff", wickDn: "#ffffffff", askColor: "#3dff3dff", bidColor: "#ffffffff", upLabel: "#3dff3dff", dnLabel: "#ff2a2aff", orbs: false }),
});
for (const k in PRESETS) PRESETS[k].btStyle = "solid";
const DEF = {
  url: "ws://127.0.0.1:8765", demo: false, tf: 1, magnet: false, hideDr: false,
  glass: true, fakeBt: false, volBars: true, watermark: true, sessLines: true, liveDot: true,
  showBody: true, bodyUp: "#ffffffff", bodyDn: "#000000ff", showBorder: true, borderUp: "#ffffffff", borderDn: "#ffffffff", showWick: true, wickUp: "#ffffffff", wickDn: "#ffffffff",
  stTitle: true, stValues: true, stChange: true, stVolume: false, stInd: true, legendText: "#d9dbe1ff", legendUp: "#089981ff", legendDn: "#f23645ff",
  lastLine: true, countdown: true, scaleText: "#c8cad0ff", scaleSize: 12, upLabel: "#089981ff", dnLabel: "#f23645ff", crossLabel: "#2a2d36ff", crossLabelText: "#ffffffff", scaleLine: "#ffffff14",
  bg: "#000000a8", vgrid: false, hgrid: false, gridColor: "#ffffff10", cross: "#ffffff8c", crossDash: "dash", mTop: 10, mBot: 8, mRight: 10,
  uiGlass: "#0a0912a6", uiBlur: 22, uiText: "#e4e4eeff", uiText2: "#8f8ca3ff", uiEdge: "#ffffff17", accent: "#9b6bffff", longBtn: "#16a34aff", shortBtn: "#7c3aedff",
  orbs: true, orbA: "#7c3aedff", orbB: "#2563ebff", orbC: "#db2777ff", orbPower: 85, orbMove: true, uiv: 6, theme: "deep", btStyle: "fill",
  bt: true, aggMode: "ts", filterMin: 30, filterMax: 0, stdDev: 2.5, minSize: 5, maxSize: 10, minOp: 10, maxOp: 40, showText: true, btText: "#ffffffff", askColor: "#19e619ff", bidColor: "#ff1a1aff",
  dvp: false, dvpSess: "ETH", vwap: false, vwapSess: "ETH", va: 68, pocColor: "#ff00ffff", inColor: "#ff8a1aff", outColor: "#ffd84dff", vaLine: "#4f9aa6ff", vpExtend: "off", vwapColor: "#ffd400ff",
  valleys: true, sens: 40, maxValleys: 4, valleyColor: "#4fd1e8cc", deltaPos: "#22c55eff", deltaNeg: "#8b3fd6ff", vpWidth: 30, vpBox: "#a5a53acc", vpLabelMode: "full", vpv: 3,
  panel: true, risk: 300, exec: "MNQ", stopTicks: 40, stopPts: 10, rr: 2, dayLoss: 300, autoBE: false, execs: true, sym: "NQ", btMinR: 5, btMaxR: 24, btCap: 300, btCenter: true, tpColor: "#089981ff", slColor: "#f23645ff", posAlpha: 22, posSim: true, posFill: 30, posPath: true, posPathColor: "#dcdee4cc",
  vwapBands: false, volOp: 30, avp: false, avpDays: 3, avpTransp: 90, avpUp: "#e74747ff", avpDn: "#8fb89aff", avpBlue: "#5a8cffff", avpLbl: true, avpSig: true, avpEps: 0.0011, avpLam: 0.59, avpStop: 0.4, avpTgt: 1.5, fp: false, fpMode: "profile", fpImb: 3, fpRamp: "thermal", fpDelta: true, cvd: true, ladder: true, caption: true,
  tools: structuredClone(TOOLDEF), inds: [], favs: ["trend", "hline", "rect", "fib", "long", "short"], favOn: true, favPos: { x: 64, y: 58 }, mode: "flow",
};
Object.assign(DEF, PRESETS.deep); delete DEF.name; delete DEF.sub; DEF.stTitle = false; DEF.volBars = false; DEF.sessLines = false; DEF.liveDot = false; DEF.watermark = false;
function applyPreset(obj, id) { const P = PRESETS[id]; if (!P) return; for (const k of THEME_KEYS) if (k in P) obj[k] = P[k]; obj.theme = id; }
const ld = (k, d) => { try { const v = JSON.parse(localStorage.getItem(k)); if (!v) return structuredClone(d); if (Array.isArray(d)) return v; const o = { ...structuredClone(d), ...v }; o.tools = {}; for (const t in TOOLDEF) o.tools[t] = { ...TOOLDEF[t], ...((v.tools || {})[t] || {}) }; return o; } catch { return structuredClone(d); } };
const sv = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* private mode */ } };
const S = ld(SKEY, DEF); let DR = ld(DKEY, []);
if ((S.vpv || 0) < 2) for (const k of ["inColor", "outColor", "deltaPos", "deltaNeg", "vpWidth", "vpBox"]) S[k] = DEF[k];
for (const d of DR) if (d.type === "vp" && !d.c) { d.t2 -= 60000; d.c = 1; }
if ((S.vpv || 0) < 3) { S.vpLabelMode = DEF.vpLabelMode; S.vpv = 3; }
if ((S.uiv || 0) < 1) { for (const k of ["uiGlass", "uiBlur", "uiText", "accent"]) S[k] = DEF[k]; if (S.bg === "#000000ff") S.bg = "#000000a8"; S.uiv = 1; }   // the glow redesign: orbs show through
if ((S.uiv || 0) < 3) { applyPreset(S, "deep"); Object.assign(S, { stTitle: false, volBars: false, sessLines: false, liveDot: false, watermark: false, uiv: 3 }); sv(SKEY, S); }
if (!PRESETS[S.theme]) { applyPreset(S, "deep"); sv(SKEY, S); }
if ((S.uiv || 0) < 5) { S.glass = true; S.uiv = 5; sv(SKEY, S); }
if ((S.uiv || 0) < 6) { applyPreset(S, "pulse"); Object.assign(S, { cvd: true, ladder: true, caption: true, glass: false, uiv: 6 }); sv(SKEY, S); }   // the order-flow terminal redesign, once
if ((S.uiv || 0) < 4) { if (S.theme === "deep") { S.showText = true; S.bidColor = "#8a4fe0ff"; } S.uiv = 4; sv(SKEY, S); }   // the Deepcharts look, once
if ((S.uiv || 0) < 7) { S.btStyle = "solid"; S.cvd = false; S.glass = true; S.exec = "AUTO"; S.stopPts = Math.max(1, Math.round((S.stopTicks || 40) * 0.25)); S.uiv = 7; sv(SKEY, S); }   // 22 Dec 2026: bubbles fixed, CVD off, stop in points
if ((S.uiv || 0) < 8) { S.fpMode = "profile"; S.uiv = 8; sv(SKEY, S); }   // the readable footprint
if (new URLSearchParams(location.search).get("demo") === "1") S.demo = true;
const NYF = new Intl.DateTimeFormat("en-US", { timeZone: "America/New_York", hour: "2-digit", minute: "2-digit", hour12: false });
const NYD = new Intl.DateTimeFormat("en-US", { timeZone: "America/New_York", month: "short", day: "numeric" });
const NYS = new Intl.DateTimeFormat("en-US", { timeZone: "America/New_York", hour: "2-digit", minute: "2-digit", second: "2-digit", hour12: false });
// New York minute of the day. Intl formatting is slow (a few µs), and the loops call this for every minute of history, so the
// New York offset is worked out once per UTC hour (it only moves at the clock change) and cached.
const nyOffC = new Map(), nyDayC = new Map();
const nyMin = (ms) => {
  const hr = Math.floor(ms / 3600000); let o = nyOffC.get(hr);
  if (o === undefined) { const t = hr * 3600000, [h, m] = NYF.format(t).split(":").map(Number); o = ((((h % 24) * 60 + m) - Math.floor(t / 60000) % 1440) % 1440 + 1440) % 1440; nyOffC.set(hr, o); }
  return ((Math.floor(ms / 60000) + o) % 1440 + 1440) % 1440;
};
const nyDay = (ms) => { const hr = Math.floor(ms / 3600000); let d = nyDayC.get(hr); if (d === undefined) { d = NYD.format(hr * 3600000); nyDayC.set(hr, d); } return d; };
const hm = (ms) => NYF.format(ms).replace(/^24/, "00");
const uid = () => Math.random().toString(36).slice(2, 9);
const $ = (s, el = document) => el.querySelector(s);
let FONTF = "sans-serif"; const MONOF = '"JetBrains Mono", ui-monospace, Menlo, Consolas, monospace';

// ------------------------------------------------------------------ colours (#rrggbbaa everywhere)
const h8 = (h) => (h && h.length === 7 ? h + "ff" : h || "#000000ff");
const rgbaC = new Map();                                    // thousands of calls a frame with a few dozen colours: cache them
const rgba = (h) => { let r = rgbaC.get(h); if (r) return r; const x = h8(h), n = parseInt(x.slice(1, 7), 16), a = parseInt(x.slice(7, 9), 16) / 255; r = `rgba(${n >> 16},${(n >> 8) & 255},${n & 255},${a.toFixed(3)})`; if (rgbaC.size > 4000) rgbaC.clear(); rgbaC.set(h, r); return r; };
const alphaOf = (h) => parseInt(h8(h).slice(7, 9), 16) / 255;
const withA = (h, a) => h8(h).slice(0, 7) + Math.round(Math.max(0, Math.min(1, a)) * 255).toString(16).padStart(2, "0");
const DASH = { solid: [], dash: [7, 5], dot: [1, 4], dashdot: [8, 4, 1, 4] };
const PALETTE = ["#ffffff", "#d1d4dc", "#b2b5be", "#9598a1", "#787b86", "#5d606b", "#434651", "#2a2e39", "#131722", "#000000",
  "#f23645", "#ff9800", "#ffeb3b", "#4caf50", "#089981", "#00bcd4", "#2962ff", "#673ab7", "#9c27b0", "#e91e63",
  "#fccbcd", "#ffe0b2", "#fff9c4", "#c8e6c9", "#ace5dc", "#b2ebf2", "#bbd9fb", "#d1c4e9", "#e1bee7", "#f8bbd0",
  "#f7525f", "#ffb74d", "#fff176", "#81c784", "#42bda8", "#4dd0e1", "#5b9cf6", "#9575cd", "#ba68c8", "#f06292",
  "#b22833", "#f57c00", "#fbc02d", "#388e3c", "#056656", "#0097a7", "#1848cc", "#512da8", "#7b1fa2", "#c2185b"];

// ------------------------------------------------------------------ icons
const ICON = {
  cursor: '<path d="M6 3l12 9-6 1 3 7-2 1-3-7-4 4z"/>', cross: '<path d="M12 3v18M3 12h18"/>',
  trend: '<path d="M4 19L20 5"/><circle cx="4" cy="19" r="1.6"/><circle cx="20" cy="5" r="1.6"/>', hline: '<path d="M3 12h18"/><circle cx="12" cy="12" r="1.6"/>', vline: '<path d="M12 3v18"/><circle cx="12" cy="12" r="1.6"/>',
  rect: '<rect x="4" y="6" width="16" height="12" rx="1"/>', vp: '<path d="M4 4v16M4 7h9M4 10h14M4 13h11M4 16h6"/>', text: '<path d="M5 6V4h14v2M12 4v16M9 20h6"/>',
  long: '<rect x="4" y="4" width="16" height="7" rx="1"/><path d="M4 13h16v7H4z" opacity=".45"/>', short: '<path d="M4 4h16v7H4z" opacity=".45"/><rect x="4" y="13" width="16" height="7" rx="1"/>',
  ruler: '<path d="M3 17L17 3l4 4L7 21z"/><path d="M7 13l2 2M10 10l2 2M13 7l2 2"/>', trash: '<path d="M5 7h14M10 11v6M14 11v6M6 7l1 13h10l1-13M9 7V4h6v3"/>',
  magnet: '<path d="M6 3v8a6 6 0 0 0 12 0V3"/><path d="M6 7h4M14 7h4"/>', eye: '<path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
  eyeoff: '<path d="M3 3l18 18M10.6 6.1A10 10 0 0 1 12 6c6 0 10 6 10 6a17 17 0 0 1-3.2 3.7M6.6 6.6A17 17 0 0 0 2 12s4 7 10 7a9 9 0 0 0 4.4-1.1"/>',
  gear: '<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z"/>',
  full: '<path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/>', ind: '<path d="M3 17l5-6 4 4 8-10"/>', candles: '<path d="M7 4v16M17 4v16"/><rect x="5" y="7" width="4" height="8"/><rect x="15" y="9" width="4" height="6"/>',
  clone: '<rect x="8" y="8" width="12" height="12" rx="2"/><path d="M16 8V5a1 1 0 0 0-1-1H5a1 1 0 0 0-1 1v10a1 1 0 0 0 1 1h3"/>', lock: '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>',
  unlock: '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 7.5-2"/>', reset: '<path d="M4 12a8 8 0 1 0 3-6.2"/><path d="M4 4v4h4"/>', copy: '<rect x="8" y="8" width="12" height="12" rx="2"/><path d="M16 8V4H4v12h4"/>',
  front: '<rect x="8" y="8" width="12" height="12" rx="2"/><path d="M4 16V4h12"/>', undo: '<path d="M9 14L4 9l5-5"/><path d="M4 9h11a5 5 0 0 1 0 10h-3"/>', palette: '<circle cx="12" cy="12" r="9"/><circle cx="8" cy="10" r="1.3"/><circle cx="12" cy="7.5" r="1.3"/><circle cx="16" cy="10" r="1.3"/>',
};
Object.assign(ICON, {
  ray: '<path d="M4 19L21 4"/><circle cx="4" cy="19" r="1.6"/><circle cx="11" cy="13" r="1.6"/>',
  arrow: '<path d="M4 20L19 5"/><path d="M11 5h8v8"/>',
  hray: '<path d="M7 12h14"/><circle cx="5" cy="12" r="1.8"/>',
  fib: '<path d="M3 5h18M3 9h18M3 12h18M3 15h18M3 19h18" opacity=".55"/><path d="M5 19L19 5"/>',
  star: '<path d="M12 3l2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1L3.2 9.5l6.1-.9z"/>',
  code: '<path d="M8 7l-5 5 5 5M16 7l5 5-5 5M14 4l-4 16"/>',
});
const ico = (k, s = 18) => `<svg viewBox="0 0 24 24" width="${s}" height="${s}">${ICON[k] || ""}</svg>`;

// ------------------------------------------------------------------ data
const D = { tick: 0.25, pv: 20, sym: "—", src: "", bars: new Map(), keys: [], bigs: [], last: null, lastTs: null, agg: null, book: { a: new Map(), b: new Map() }, ver: 0, odd: 0,
  hv: 0, log: [], logK: null, logBase: 0, trimmed: false, hist: null };
// 22 Dec 2026 speed rework. Every change to a 1-minute bar is logged as (version, minute) - one entry per run of trades in the
// same minute - so the caches (candles per time frame, footprints, CVD, VWAP) redo only the minutes that changed instead of
// the whole history on every trade. D.hv = a slower copy of D.ver (4x a second) for the heavy whole-day things
// (profile, ladder, AVP, script indicators).
const lowerBound = (K, t) => { let lo = 0, hi = K.length; while (lo < hi) { const m = (lo + hi) >> 1; if (K[m] < t) lo = m + 1; else hi = m; } return lo; };
function touch(k) {
  if (D.logK === k) return; D.logK = k; D.log.push(D.ver, k);
  if (D.log.length > 16384) { D.log.splice(0, 8192); D.trimmed = true; }
}
// smallest minute changed after version v: -Infinity = unknown (rebuild all), Infinity = nothing changed
function changedFrom(v) {
  if (v === D.ver) return Infinity; if (v < D.logBase) return -Infinity;
  const L = D.log; let lo = Infinity, j = L.length - 2;
  for (; j >= 0 && L[j] > v; j -= 2) lo = Math.min(lo, L[j + 1]);
  if (j >= 0) lo = Math.min(lo, L[j + 1]);                  // the minute being written at v may have kept changing
  else if (D.trimmed) return -Infinity;
  return lo;
}
function resetData() {
  D.bars = new Map(); D.keys = []; D.bigs = []; D.last = null; D.lastTs = null; D.agg = null; D.odd = 0; D.ver++; D.hv = D.ver;
  D.log = []; D.logK = null; D.logBase = D.ver; D.trimmed = false;
}
function bar1(ms) {
  const k = Math.floor(ms / 60000) * 60000; let b = D.bars.get(k);
  if (!b) { b = { t: k, o: null, h: -Infinity, l: Infinity, c: null, v: 0, lv: new Map(), pv: 0 }; D.bars.set(k, b); const K = D.keys; if (!K.length || K[K.length - 1] < k) K.push(k); else K.splice(lowerBound(K, k), 0, k); }
  return b;
}
// a plain 1-minute candle (older days, no trades): no footprint, only OHLC + volume. The first real trade in that minute
// replaces it with trade data.
function candle(m) {
  if (!(m.h > 0) || !(m.l > 0)) return;
  const b = bar1(m.t); if (b.o != null && !b.cb) return;          // that minute already has trades: keep them
  b.cb = 1; b.o = m.o; b.h = m.h; b.l = m.l; b.c = m.c; b.v = m.v || 0; b.pv = ((m.h + m.l + m.c) / 3) * b.v; b.lv = new Map();
  D.ver++; touch(b.t);
}
// volume per price of an older minute, summed by FlowBridge: [first tick, bid, ask, step to the next tick, bid, ask, ...].
// Only fills a plain candle; a minute that has real trades keeps them.
function levels(m) {
  const b = D.bars.get(m.t), l = m.l; if (!b || !b.cb || b.o == null || !Array.isArray(l) || l.length < 3) return;
  const lv = new Map(); let t = 0, q = 0, pq = 0;
  for (let i = 0; i + 2 < l.length; i += 3) { t += l[i]; const x = l[i + 1], y = l[i + 2]; lv.set(t, [x, y]); q += x + y; pq += (x + y) * t * D.tick; }
  if (!(q > 0)) return; b.lv = lv; b.pv = (pq / q) * b.v; D.ver++; touch(b.t);
}
function print(ts, p, s, a) {
  if (!(p > 0) || !(s > 0)) return;
  if (D.last != null && Math.abs(p / D.last - 1) > 0.0025) { if (++D.odd < 50) return; }
  D.odd = 0;
  const b = bar1(ts); if (b.cb) { b.cb = 0; b.o = null; b.h = -Infinity; b.l = Infinity; b.v = 0; b.pv = 0; b.lv = new Map(); }
  if (b.o == null) b.o = p; b.h = Math.max(b.h, p); b.l = Math.min(b.l, p); b.c = p; b.v += s; b.pv += p * s;
  const t = Math.round(p / D.tick), L = b.lv.get(t) || [0, 0]; if (a < 0) L[0] += s; else if (a > 0) L[1] += s; else { L[0] += s / 2; L[1] += s / 2; } b.lv.set(t, L);
  D.last = p; D.lastTs = ts; D.ver++; touch(b.t);
  const g = D.agg, win = S.aggMode === "100ms" ? 100 : 0;
  if (g && S.aggMode !== "none" && g.a === a && ts - g.ts <= win) { g.s += s; g.pw += p * s; g.n++; g.t1 = ts; g.lo = Math.min(g.lo, p); g.hi = Math.max(g.hi, p); return; }
  flushAgg(); D.agg = { ts, a, s, pw: p * s, n: 1, t1: ts, lo: p, hi: p };
}
function flushAgg() { const g = D.agg; D.agg = null; if (g && g.s >= 5) { D.bigs.push({ ts: g.ts, p: g.pw / g.s, s: g.s, a: g.a, n: g.n, t1: g.t1, lo: g.lo, hi: g.hi }); if (D.bigs.length > 300000) D.bigs.splice(0, 60000); } }
const MON = ["", "JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"];
// ------------------------------------------------------------------ live orders (23 Dec 2026)
// Orders go to FlowBridge (NinjaTrader), which checks them again and holds the real stop / target orders there. Flow only
// sends: a bracket (entry + stop and target as POINTS from the fill), moves, close, flatten. Nothing is sent unless the
// bridge has "Trading enabled" AND you pressed ARM here (arming is never saved: every page load starts disarmed).
const T = { on: false, accts: [], max: 0, brs: new Map(), pos: new Map(), pnl: new Map(), ords: new Map(), ex: new Map(), msg: "", msgT: 0, mv: {} };
const tLocked = () => !!T.pnl.get(S.tacct)?.lock;
let ARMED = false;
function tmsg(t, bad) { T.msg = t; T.bad = !!bad; T.msgT = performance.now(); panelKey = ""; dirty = true; }
function tsend(o) { if (!ws || ws.readyState !== 1) { tmsg("Not connected to NinjaTrader - nothing sent", true); return false; } ws.send(JSON.stringify(o)); return true; }
const liveBrs = () => [...T.brs.values()].filter((b) => b.st === "pending" || b.st === "open");
function tradeSplit(n) {                                       // the size you would trade, as [symbol, contracts] orders
  const F = family(); if (S.exec !== "AUTO") return n > 0 ? [[PV[S.exec] ? S.exec : F.micro, n]] : [];
  const big = Math.floor(n / 10), sm = n % 10; return [big && [F.mini, big], sm && [F.micro, sm]].filter(Boolean);
}
const fullN = () => (S.stopPts > 0 ? Math.floor(S.risk / (S.stopPts * execPv())) : 0);
const sizeN = () => { const n = fullN(), p = S.sizePct || 100; return n ? Math.max(1, Math.floor(n * p / 100)) : 0; };   // the % chosen under Buy / Sell
function sendBracket(side, lmtPx) {
  if (!ARMED) { tmsg("Press ARM first", true); return; }
  if (tLocked()) { ARMED = false; tmsg("Daily loss limit hit - locked until 18:00 New York", true); return; }
  const n = sizeN(), parts = tradeSplit(n);
  if (!parts.length) { tmsg(`Stop too wide for $${S.risk} - nothing sent`, true); return; }
  for (const [sym, q] of parts) if (q > T.max) { tmsg(`${q} ${sym} is over the bridge limit (${T.max}) - nothing sent`, true); return; }
  for (const [sym, q] of parts) tsend({ cmd: "br", id: uid() + uid(), acct: S.tacct, sym, side, qty: q, type: lmtPx ? "LMT" : "MKT", px: lmtPx ? snapP(lmtPx) : 0, sl: S.stopPts, tp: +(S.stopPts * S.rr).toFixed(2), abe: S.autoBE ? 1 : 0 });
  tmsg(`${side > 0 ? "BUY" : "SELL"} ${parts.map(([s2, q]) => q + " " + s2).join(" + ")} ${lmtPx ? "limit " + fmtP(snapP(lmtPx)) : "market"} sent`);
}
function onMsg(m) {
  if (Array.isArray(m)) { if (m.length && typeof m[0] === "object") { m.forEach(onMsg); return; }       // a nested batch: handle what is inside
    print(m[0], m[1], m[2], m[3]); if (D.hist) D.hist.n++; else lagNote(m[0]); return; }   // compact trade [ts, price, size, side]
  if (m.k === "t") { print(m.ts, m.p, m.s, m.a); if (D.hist) D.hist.n++; }
  else if (m.k === "d") { const bk = D.book[m.sd]; if (m.op === 2) bk.delete(m.i); else bk.set(m.i, [m.p, m.s]); }
  else if (m.k === "b") { candle(m); if (D.hist) D.hist.n++; }
  else if (m.k === "p") { levels(m); if (D.hist) D.hist.n++; }
  else if (m.k === "e") { D.hist = null; D.hv = D.ver; }
  else if (m.k === "br") { T.brs.set(m.id, m); delete T.mv[m.id + "sl"]; delete T.mv[m.id + "tp"]; delete T.mv[m.id + "e"];
    if (m.st === "rejected") tmsg(`Order rejected: ${m.err || "by the broker"}`, true); else if (m.err) tmsg(m.err, true);
    else if (m.st === "closed") tmsg(`${m.sym} closed ${m.why === "tp" ? "at target" : m.why === "sl" ? "at stop" : "by you"} · ${fmtP(m.x)}`); panelKey = ""; dirty = true; }
  else if (m.k === "pos") { T.pos.set(m.acct + "|" + m.sym, m); panelKey = ""; dirty = true; }
  else if (m.k === "ex") { let M = T.ex.get(m.acct); if (!M) T.ex.set(m.acct, (M = new Map())); for (const x of m.list || []) M.set(x.id, x); T.exV = (T.exV || 0) + 1; dirty = true; }
  else if (m.k === "ords") { T.ords.set(m.acct, m.list || []); for (const k of Object.keys(T.mv)) if (k.startsWith("o|")) delete T.mv[k]; dirty = true; }
  else if (m.k === "pnl") { const was = T.pnl.get(m.acct); T.pnl.set(m.acct, m); if (m.lock && m.acct === S.tacct && ARMED) { ARMED = false; tmsg("Daily loss limit hit - flattened, locked until 18:00 New York", true); }
    if (!was || was.lock !== m.lock || Math.round(was.r) !== Math.round(m.r) || was.lim !== m.lim) panelKey = ""; }
  else if (m.k === "err") { tmsg(m.err, true); T.mv = {}; }
  else if (m.k === "i") {
    T.on = !!m.trade; T.accts = m.accts || []; T.max = m.max || 0; if (!T.accts.includes(S.tacct)) S.tacct = T.accts[0] || ""; T.brs = new Map(); T.pos = new Map(); T.pnl = new Map(); T.ords = new Map(); T.ex = new Map(); panelKey = "";
    D.tick = m.tick || 0.25; D.pv = m.pv || 20; D.sym = String(m.sym || "").replace(/ (\d\d)-(\d\d)$/, (x, mm, yy) => ` ${MON[+mm]}${yy}`);
    if (m.nt != null || m.nb != null) { if (D.keys.length) resetData(); D.hist = { n: 0, tot: (m.nt || 0) + (m.nb || 0), t0: performance.now() }; }
  }
}
function onMsgs(arr) { for (const m of arr) onMsg(m); dirty = true; }
// WebSocket frames are queued as text and handled a slice at a time (a few ms per screen frame), so a big history never
// freezes the page: the chart keeps drawing while it loads, and live trades are handled the moment they arrive.
const INQ = []; let inArr = null, inPos = 0, inSeen = 0;
function pump(budget) {
  const t0 = performance.now();
  while (performance.now() - t0 < budget) {
    if (!inArr) { if (!INQ.length) break; const txt = INQ.shift(); try { inArr = JSON.parse(txt); } catch { inArr = null; continue; } inPos = 0; if (!Array.isArray(inArr)) { inArr = null; continue; } }
    const end = Math.min(inArr.length, inPos + 3000); for (; inPos < end; inPos++) onMsg(inArr[inPos]);
    if (inPos >= inArr.length) inArr = null;
    dirty = true;
  }
}
const busy = () => INQ.length > 0 || inArr != null;
let cache = { ver: -1, tf: 0, A: [] };
function bars() {
  if (cache.ver === D.ver && cache.tf === S.tf) return cache.A;
  const ms = S.tf * 60000, K = D.keys, from = cache.tf === S.tf ? changedFrom(cache.ver) : -Infinity;
  let A = cache.A, j = 0;
  if (from === -Infinity || cache.tf !== S.tf) A = [];
  else { const t = Math.floor(from / ms) * ms; while (A.length && A[A.length - 1].t >= t) A.pop(); j = lowerBound(K, t); }   // redo only from the first changed bar
  let cur = A.length ? A[A.length - 1] : null;
  for (; j < K.length; j++) {
    const k = K[j], b = D.bars.get(k); if (b.o == null) continue; const t = Math.floor(k / ms) * ms;
    if (!cur || cur.t !== t) { cur = { t, o: b.o, h: b.h, l: b.l, c: b.c, v: b.v }; A.push(cur); } else { cur.h = Math.max(cur.h, b.h); cur.l = Math.min(cur.l, b.l); cur.c = b.c; cur.v += b.v; }
  }
  cache = { ver: D.ver, tf: S.tf, A }; return A;
}
const sessStart = (t) => t - (((nyMin(t) - 1080) + 1440) % 1440) * 60000;          // 18:00 NY of the trading day
const inRth = (t) => { const m = nyMin(t); return m >= 570 && m < 960; };
// volume profile of 1-min data between a and b. grp = ticks per row. Valleys: smoothed over ~3 % of the rows, at least
// 'sens' % below the lower of the two peaks around them, at least ~8 % of the rows apart, the deepest maxValleys only.
function profileOf(a, b, rth, grp) {
  const rows = new Map(); let pv = 0, v = 0, miss = 0, from = null, late = false; const K = D.keys;   // miss = minutes without volume per price
  for (let j = lowerBound(K, a); j < K.length && K[j] <= b; j++) {
    const k = K[j]; if (rth && !inRth(k)) continue;
    const bb = D.bars.get(k); if (!bb.lv.size) { if (bb.v > 0) { miss++; if (from != null) late = true; } continue; } if (from == null) from = k;
    for (const [t, [x, y]] of bb.lv) { const g = Math.floor(t / grp), r = rows.get(g) || [0, 0]; r[0] += x; r[1] += y; rows.set(g, r); } pv += bb.pv; v += bb.v;
  }
  if (!rows.size) return null;
  const ks = [...rows.keys()].sort((x, y) => x - y), lo = ks[0], hi = ks[ks.length - 1], tot = [], del = [];
  for (let g = lo; g <= hi; g++) { const r = rows.get(g) || [0, 0]; tot.push(r[0] + r[1]); del.push(r[1] - r[0]); }
  const all = tot.reduce((x, y) => x + y, 0); let poc = 0; tot.forEach((x, i) => { if (x > tot[poc]) poc = i; });
  let i0 = poc, i1 = poc, acc = tot[poc];
  while (acc < (S.va / 100) * all && (i0 > 0 || i1 < tot.length - 1)) { const up = i1 < tot.length - 1 ? tot[i1 + 1] : -1, dn = i0 > 0 ? tot[i0 - 1] : -1; if (up >= dn) { i1++; acc += up; } else { i0--; acc += dn; } }
  const n = tot.length, w = Math.max(2, Math.round(n * 0.03)), gap = Math.max(4, Math.round(n * 0.08));
  const sm = tot.map((_, i) => { let s = 0, c = 0; for (let j = i - w; j <= i + w; j++) if (j >= 0 && j < n) { s += tot[j]; c++; } return s / c; });
  let cand = [];
  if (S.valleys && n > 12) for (let i = gap; i < n - gap; i++) {
    let isMin = true; for (let j = i - w; j <= i + w; j++) if (j !== i && j >= 0 && j < n && sm[j] < sm[i]) { isMin = false; break; } if (!isMin) continue;
    let L = 0, R = 0; for (let j = i; j >= 0; j--) L = Math.max(L, sm[j]); for (let j = i; j < n; j++) R = Math.max(R, sm[j]);
    const ref = Math.min(L, R), depth = ref ? 1 - sm[i] / ref : 0; if (depth >= S.sens / 100) cand.push([depth, i]);
  }
  cand.sort((x, y) => y[0] - x[0]); const valleys = [];
  for (const [, i] of cand) { if (valleys.every((j) => Math.abs(j - i) >= gap)) valleys.push(i); if (valleys.length >= S.maxValleys) break; }
  return { lo, grp, tot, del, poc, vah: i1, val: i0, max: Math.max(...tot), dmax: Math.max(1, ...del.map(Math.abs)), vwap: v ? pv / v : null, valleys, all, miss, from, late };
}

const profMemo = { hv: -1, M: new Map() };
function profileMemo(a, b, rth, grp) {                    // same profile for the same range until the slow version moves
  if (profMemo.hv !== D.hv) { profMemo.hv = D.hv; profMemo.M = new Map(); }
  const key = [a, b, rth, grp, S.va, S.valleys, S.sens, S.maxValleys].join("|"); if (profMemo.M.has(key)) return profMemo.M.get(key);
  const P = profileOf(a, b, rth, grp); if (profMemo.M.size > 64) profMemo.M.clear(); profMemo.M.set(key, P); return P;
}

// ------------------------------------------------------------------ Edge Script: a small Pine-like language for indicators
// One statement per line:  name = expr  |  plot(expr, "title", color=..., linewidth=2)  |  hline(price, "title", color=...)
// indicator("Name", overlay=true|false)  |  // comments.  Series: open high low close volume hl2 hlc3 ohlc4 bar_index.
// Functions: ta.sma ema rma wma stdev highest lowest atr rsi vwap change crossover crossunder, math.abs max min sqrt log pow round,
// nz, input / input.int / input.float (number, "title"), color.red/green/... and color.new(c, transp), "#rrggbb", x[n] = n bars ago.
// Operators: + - * / %  == != > < >= <=  and or not  cond ? a : b. Everything is computed on whole series at once (no loops).
const ES = (() => {
  const COLORS = { red: "#f23645", green: "#089981", blue: "#2962ff", orange: "#ff9800", yellow: "#ffeb3b", purple: "#9c27b0", aqua: "#00bcd4", teal: "#26a69a", white: "#ffffff", black: "#000000", gray: "#787b86", silver: "#b2b5be", lime: "#00e676", fuchsia: "#e040fb", maroon: "#880e4f", navy: "#311b92", olive: "#808000" };
  function lex(src) {
    const T = []; let i = 0;
    while (i < src.length) {
      const c = src[i];
      if (c === " " || c === "\t" || c === "\r") { i++; continue; }
      if (c === "/" && src[i + 1] === "/") { while (i < src.length && src[i] !== "\n") i++; continue; }
      if (c === "\n") { T.push({ t: "nl" }); i++; continue; }
      if (/[0-9]/.test(c) || (c === "." && /[0-9]/.test(src[i + 1] || ""))) { let j = i; while (j < src.length && /[0-9.eE]/.test(src[j])) j++; T.push({ t: "num", v: parseFloat(src.slice(i, j)) }); i = j; continue; }
      if (c === '"' || c === "'") { let j = i + 1; while (j < src.length && src[j] !== c) j++; T.push({ t: "str", v: src.slice(i + 1, j) }); i = j + 1; continue; }
      if (c === "#" && /[0-9a-fA-F]{6}/.test(src.slice(i + 1, i + 7))) { const n = /[0-9a-fA-F]{8}/.test(src.slice(i + 1, i + 9)) ? 9 : 7; T.push({ t: "col", v: src.slice(i, i + n) }); i += n; continue; }
      if (/[A-Za-z_]/.test(c)) { let j = i; while (j < src.length && /[A-Za-z0-9_.]/.test(src[j])) j++; const w = src.slice(i, j); T.push(["and", "or", "not", "true", "false", "na"].includes(w) ? { t: "kw", v: w } : { t: "id", v: w }); i = j; continue; }
      const two = src.slice(i, i + 2); if (["==", "!=", ">=", "<=", ":="].includes(two)) { T.push({ t: "op", v: two === ":=" ? "=" : two }); i += 2; continue; }
      if ("+-*/%()[],=<>?:".includes(c)) { T.push({ t: "op", v: c }); i++; continue; }
      throw new Error(`unexpected "${c}"`);
    }
    T.push({ t: "nl" }); return T;
  }
  function parse(src) {
    const T = lex(src); let k = 0; const pk = () => T[k], nx = () => T[k++], is = (t, v) => T[k] && T[k].t === t && (v === undefined || T[k].v === v);
    const want = (t, v) => { if (!is(t, v)) throw new Error(`expected ${v || t}`); return nx(); };
    const BP = { "?": 1, or: 2, and: 3, "==": 4, "!=": 4, ">": 4, "<": 4, ">=": 4, "<=": 4, "+": 5, "-": 5, "*": 6, "/": 6, "%": 6 };
    function prim() {
      const t = nx(); if (!t) throw new Error("unexpected end");
      if (t.t === "num") return { k: "num", v: t.v }; if (t.t === "str") return { k: "str", v: t.v }; if (t.t === "col") return { k: "col", v: t.v };
      if (t.t === "kw" && (t.v === "true" || t.v === "false")) return { k: "num", v: t.v === "true" ? 1 : 0 }; if (t.t === "kw" && t.v === "na") return { k: "num", v: NaN };
      if (t.t === "kw" && t.v === "not") return { k: "un", op: "not", a: expr(7) };
      if (t.t === "op" && t.v === "-") return { k: "un", op: "-", a: expr(7) }; if (t.t === "op" && t.v === "+") return expr(7);
      if (t.t === "op" && t.v === "(") { const e = expr(0); want("op", ")"); return e; }
      if (t.t === "id") {
        if (is("op", "(")) { nx(); const args = [], kw = {}; while (!is("op", ")")) { if (is("id") && T[k + 1] && T[k + 1].t === "op" && T[k + 1].v === "=") { const n = nx().v; nx(); kw[n] = expr(0); } else args.push(expr(0)); if (is("op", ",")) nx(); else break; } want("op", ")"); return { k: "call", f: t.v, args, kw }; }
        return { k: "id", v: t.v };
      }
      throw new Error(`unexpected ${t.v ?? t.t}`);
    }
    function expr(min) {
      let a = prim();
      for (;;) {
        if (is("op", "[")) { nx(); const n = expr(0); want("op", "]"); a = { k: "hist", a, n }; continue; }
        const t = pk(); const op = t && (t.t === "op" || t.t === "kw") ? t.v : null; const bp = op ? BP[op] : undefined; if (bp === undefined || bp <= min) break; nx();
        if (op === "?") { const b = expr(0); want("op", ":"); const c = expr(0); a = { k: "tern", c: a, a: b, b: c }; continue; }
        a = { k: "bin", op, a, b: expr(bp) };
      }
      return a;
    }
    const st = [];
    while (k < T.length) {
      if (is("nl")) { nx(); continue; }
      if (is("id") && T[k + 1] && T[k + 1].t === "op" && T[k + 1].v === "=") { const n = nx().v; nx(); st.push({ k: "set", n, e: expr(0) }); }
      else st.push({ k: "do", e: expr(0) });
      if (!is("nl")) throw new Error(`unexpected ${pk().v ?? pk().t}`); nx();
    }
    return st;
  }
  // ---- series maths (Float64Array; NaN = na)
  const N_ = (x, n) => (typeof x === "number" ? new Float64Array(n).fill(x) : x);
  const map2 = (a, b, f, n) => { if (typeof a === "number" && typeof b === "number") return f(a, b); const A = N_(a, n), B = N_(b, n), o = new Float64Array(n); for (let i = 0; i < n; i++) o[i] = f(A[i], B[i]); return o; };
  const map1 = (a, f, n) => { if (typeof a === "number") return f(a); const o = new Float64Array(n); for (let i = 0; i < n; i++) o[i] = f(a[i]); return o; };
  const lenOf = (v) => Math.max(1, Math.round(typeof v === "number" ? v : v[v.length - 1]));
  const sma = (s, L, n) => { s = N_(s, n); const o = new Float64Array(n).fill(NaN); let sum = 0, c = 0; for (let i = 0; i < n; i++) { const v = s[i]; if (Number.isFinite(v)) { sum += v; c++; } if (i >= L) { const w = s[i - L]; if (Number.isFinite(w)) { sum -= w; c--; } } if (i >= L - 1 && c === L) o[i] = sum / L; } return o; };
  const emaG = (s, L, n, alpha) => { s = N_(s, n); const o = new Float64Array(n).fill(NaN); let e = NaN, seed = 0, c = 0; for (let i = 0; i < n; i++) { const v = s[i]; if (!Number.isFinite(v)) { o[i] = e; continue; } if (!Number.isFinite(e)) { seed += v; c++; if (c === L) { e = seed / L; o[i] = e; } continue; } e = alpha * v + (1 - alpha) * e; o[i] = e; } return o; };
  const wma = (s, L, n) => { s = N_(s, n); const o = new Float64Array(n).fill(NaN), den = L * (L + 1) / 2; for (let i = L - 1; i < n; i++) { let a = 0; for (let j = 0; j < L; j++) a += s[i - j] * (L - j); o[i] = a / den; } return o; };
  const roll = (s, L, n, f) => { s = N_(s, n); const o = new Float64Array(n).fill(NaN); for (let i = L - 1; i < n; i++) o[i] = f(s.subarray(i - L + 1, i + 1)); return o; };
  const shift = (s, m, n) => { if (typeof s === "number") return s; const o = new Float64Array(n).fill(NaN); for (let i = m; i < n; i++) o[i] = s[i - m]; return o; };
  function run(st, A, params, sessKey) {
    const n = A.length, cols = (f) => Float64Array.from(A, f);
    const env = { open: cols((b) => b.o), high: cols((b) => b.h), low: cols((b) => b.l), close: cols((b) => b.c), volume: cols((b) => b.v), bar_index: cols((_, i) => i) };
    env.hl2 = map2(env.high, env.low, (a, b) => (a + b) / 2, n); env.hlc3 = cols((b) => (b.h + b.l + b.c) / 3); env.ohlc4 = cols((b) => (b.o + b.h + b.l + b.c) / 4);
    const out = { name: "Script", overlay: true, plots: [], hlines: [], inputs: [] };
    const colorOf = (v) => (typeof v === "string" ? v : null);
    const F = {
      "ta.sma": (s, L) => sma(s, lenOf(L), n), "ta.ema": (s, L) => emaG(s, lenOf(L), n, 2 / (lenOf(L) + 1)), "ta.rma": (s, L) => emaG(s, lenOf(L), n, 1 / lenOf(L)), "ta.wma": (s, L) => wma(s, lenOf(L), n),
      "ta.stdev": (s, L) => roll(s, lenOf(L), n, (w) => { let m = 0; for (const v of w) m += v; m /= w.length; let q = 0; for (const v of w) q += (v - m) ** 2; return Math.sqrt(q / w.length); }),
      "ta.highest": (s, L) => roll(s, lenOf(L), n, (w) => Math.max(...w)), "ta.lowest": (s, L) => roll(s, lenOf(L), n, (w) => Math.min(...w)),
      "ta.change": (s, m = 1) => map2(s, shift(s, lenOf(m), n), (a, b) => a - b, n),
      "ta.atr": (L) => { const tr = new Float64Array(n); for (let i = 0; i < n; i++) tr[i] = i ? Math.max(env.high[i] - env.low[i], Math.abs(env.high[i] - env.close[i - 1]), Math.abs(env.low[i] - env.close[i - 1])) : env.high[i] - env.low[i]; return emaG(tr, lenOf(L), n, 1 / lenOf(L)); },
      "ta.rsi": (s, L) => { s = N_(s, n); const up = new Float64Array(n), dn = new Float64Array(n); for (let i = 1; i < n; i++) { const d = s[i] - s[i - 1]; up[i] = Math.max(d, 0); dn[i] = Math.max(-d, 0); } const a = emaG(up, lenOf(L), n, 1 / lenOf(L)), b = emaG(dn, lenOf(L), n, 1 / lenOf(L)); return map2(a, b, (u, d) => (d === 0 ? 100 : 100 - 100 / (1 + u / d)), n); },
      "ta.vwap": (s) => { s = N_(s ?? env.hlc3, n); const o = new Float64Array(n); let pv = 0, v = 0, ss = null; for (let i = 0; i < n; i++) { const k = sessKey(A[i].t); if (k !== ss) { ss = k; pv = 0; v = 0; } pv += s[i] * A[i].v; v += A[i].v; o[i] = v ? pv / v : NaN; } return o; },
      "ta.crossover": (a, b) => { const A1 = N_(a, n), B1 = N_(b, n), o = new Float64Array(n); for (let i = 1; i < n; i++) o[i] = A1[i] > B1[i] && A1[i - 1] <= B1[i - 1] ? 1 : 0; return o; },
      "ta.crossunder": (a, b) => { const A1 = N_(a, n), B1 = N_(b, n), o = new Float64Array(n); for (let i = 1; i < n; i++) o[i] = A1[i] < B1[i] && A1[i - 1] >= B1[i - 1] ? 1 : 0; return o; },
      "math.abs": (a) => map1(a, Math.abs, n), "math.sqrt": (a) => map1(a, Math.sqrt, n), "math.log": (a) => map1(a, Math.log, n), "math.round": (a) => map1(a, Math.round, n),
      "math.max": (a, b) => map2(a, b, Math.max, n), "math.min": (a, b) => map2(a, b, Math.min, n), "math.pow": (a, b) => map2(a, b, Math.pow, n),
      nz: (a, v = 0) => map1(a, (x) => (Number.isFinite(x) ? x : v), n),
      "color.new": (c, tr = 0) => { const h = String(c).slice(0, 7), a = Math.round(Math.max(0, Math.min(100, 100 - (typeof tr === "number" ? tr : 0))) * 2.55); return h + a.toString(16).padStart(2, "0"); },
    };
    const ev = (e) => {
      switch (e.k) {
        case "num": return e.v; case "str": return e.v; case "col": return e.v;
        case "id": { if (e.v in env) return env[e.v]; if (e.v.startsWith("color.") && COLORS[e.v.slice(6)]) return COLORS[e.v.slice(6)]; throw new Error(`unknown name "${e.v}"`); }
        case "un": { const a = ev(e.a); return e.op === "-" ? map1(a, (x) => -x, n) : map1(a, (x) => (x ? 0 : 1), n); }
        case "hist": return shift(ev(e.a), lenOf(ev(e.n)), n);
        case "tern": { const c = ev(e.c), a = ev(e.a), b = ev(e.b); if (typeof c === "number") return c ? a : b; const A1 = N_(a, n), B1 = N_(b, n), o = new Float64Array(n); for (let i = 0; i < n; i++) o[i] = c[i] ? A1[i] : B1[i]; return o; }
        case "bin": { const a = ev(e.a), b = ev(e.b), O = { "+": (x, y) => x + y, "-": (x, y) => x - y, "*": (x, y) => x * y, "/": (x, y) => x / y, "%": (x, y) => x % y, "==": (x, y) => +(x === y), "!=": (x, y) => +(x !== y), ">": (x, y) => +(x > y), "<": (x, y) => +(x < y), ">=": (x, y) => +(x >= y), "<=": (x, y) => +(x <= y), and: (x, y) => +(!!x && !!y), or: (x, y) => +(!!x || !!y) }[e.op]; return map2(a, b, O, n); }
        case "call": {
          const f = e.f, args = e.args.map(ev), kw = Object.fromEntries(Object.entries(e.kw).map(([k2, v]) => [k2, ev(v)]));
          if (f === "indicator") { out.name = String(args[0] ?? kw.title ?? "Script"); if ("overlay" in kw) out.overlay = !!kw.overlay; return 0; }
          if (f === "input" || f === "input.int" || f === "input.float") { const title = String(args[1] ?? kw.title ?? `input ${out.inputs.length + 1}`), def = args[0] ?? kw.defval ?? 0; const v = params && title in params ? params[title] : def; out.inputs.push({ title, def, v }); return v; }
          if (f === "plot") { out.plots.push({ s: N_(args[0], n), title: String(args[1] ?? kw.title ?? `plot ${out.plots.length + 1}`), color: colorOf(args[2] ?? kw.color) || "#2962ff", width: Math.max(1, Math.min(4, +(kw.linewidth ?? 1.5))) }); return 0; }
          if (f === "hline") { out.hlines.push({ p: +args[0], title: String(args[1] ?? kw.title ?? ""), color: colorOf(args[2] ?? kw.color) || "#787b86" }); return 0; }
          if (F[f]) return F[f](...args); throw new Error(`unknown function "${f}"`);
        }
      }
      throw new Error("bad expression");
    };
    for (const s of st) { if (s.k === "set") env[s.n] = ev(s.e); else ev(s.e); }
    return out;
  }
  return { parse, run };
})();
const LIB = {
  ema: 'indicator("EMA", overlay=true)\nlen = input(20, "Length")\nplot(ta.ema(close, len), "EMA", color.orange)',
  sma: 'indicator("SMA", overlay=true)\nlen = input(50, "Length")\nplot(ta.sma(close, len), "SMA", color.blue)',
  bb: 'indicator("Bollinger Bands", overlay=true)\nlen = input(20, "Length")\nmult = input(2, "StdDev")\nbasis = ta.sma(close, len)\ndev = mult * ta.stdev(close, len)\nplot(basis, "Basis", color.orange)\nplot(basis + dev, "Upper", color.blue)\nplot(basis - dev, "Lower", color.blue)',
  keltner: 'indicator("Keltner Channels", overlay=true)\nlen = input(20, "Length")\nmult = input(2, "ATR x")\nmid = ta.ema(close, len)\nplot(mid, "Mid", color.teal)\nplot(mid + mult * ta.atr(len), "Upper", color.gray)\nplot(mid - mult * ta.atr(len), "Lower", color.gray)',
  donchian: 'indicator("Donchian", overlay=true)\nlen = input(20, "Length")\nplot(ta.highest(high, len), "Upper", color.green)\nplot(ta.lowest(low, len), "Lower", color.red)',
  rsi: 'indicator("RSI", overlay=false)\nlen = input(14, "Length")\nplot(ta.rsi(close, len), "RSI", color.purple)\nhline(70, "Overbought", color.gray)\nhline(30, "Oversold", color.gray)',
  atr: 'indicator("ATR", overlay=false)\nlen = input(14, "Length")\nplot(ta.atr(len), "ATR", color.red)',
  emacross: 'indicator("EMA 9 / 21", overlay=true)\nfast = ta.ema(close, input(9, "Fast"))\nslow = ta.ema(close, input(21, "Slow"))\nplot(fast, "Fast", color.lime)\nplot(slow, "Slow", color.fuchsia)',
};
const LIBNAMES = { ema: "EMA", sma: "SMA", bb: "Bollinger Bands", keltner: "Keltner Channels", donchian: "Donchian Channel", rsi: "RSI (pane)", atr: "ATR (pane)", emacross: "EMA 9 / 21" };
let indCache = { key: "", R: [] };
function indResults(A) {
  const key = JSON.stringify([D.hv, S.tf, A.length, (S.inds || []).map((d) => [d.id, d.src, d.params, d.on])]);
  if (key === indCache.key) return indCache.R;
  const R = (S.inds || []).filter((d) => d.on !== false).map((d) => { try { return { d, r: ES.run(ES.parse(d.src), A, d.params || {}, (t) => sessStart(t)) }; } catch (err) { return { d, err: String(err.message || err) }; } });
  indCache = { key, R }; return R;
}
const paneOn = () => S.cvd || indResults(bars()).some((x) => x.r && !x.r.overlay);
function drawInds(G, pane) {
  const R = indResults(G.A); if (!R.length) return;
  if (!pane) { for (const { r } of R) { if (!r || !r.overlay) continue; for (const pl of r.plots) polyline(G, pl, (v) => G.y(v)); for (const h of r.hlines) { ctx.strokeStyle = h.color; ctx.setLineDash([4, 4]); const yy = Math.round(G.y(h.p)) + 0.5; line(G.PX0, yy, G.PX1, yy); ctx.setLineDash([]); } } return; }
  const P = R.filter((x) => x.r && !x.r.overlay); if (!P.length) return;
  const top = G.PY1 + TS, bot = top + CH - 6; let lo = Infinity, hi = -Infinity;
  for (const { r } of P) { for (const pl of r.plots) for (let i = G.i0; i <= G.i1; i++) { const v = pl.s[i]; if (Number.isFinite(v)) { lo = Math.min(lo, v); hi = Math.max(hi, v); } } for (const h of r.hlines) { lo = Math.min(lo, h.p); hi = Math.max(hi, h.p); } }
  if (!isFinite(lo)) return; if (hi - lo < 1e-9) { hi += 1; lo -= 1; } const pad = (hi - lo) * 0.08; lo -= pad; hi += pad; const yy = (v) => top + 6 + (hi - v) / (hi - lo) * (bot - top - 6);
  ctx.save(); ctx.strokeStyle = rgba(S.scaleLine); line(G.PX0, top + 0.5, G.PX1 + PS, top + 0.5); ctx.beginPath(); ctx.rect(G.PX0, top, G.PX1 - G.PX0, CH); ctx.clip();
  for (const { r } of P) { for (const h of r.hlines) { ctx.strokeStyle = h.color; ctx.setLineDash([3, 4]); const y0 = Math.round(yy(h.p)) + 0.5; line(G.PX0, y0, G.PX1, y0); ctx.setLineDash([]); } for (const pl of r.plots) polyline(G, pl, yy); }
  ctx.restore();
  ctx.font = `10.5px ${MONOF}`; ctx.textBaseline = "middle"; ctx.textAlign = "left"; ctx.fillStyle = rgba(S.uiText2); ctx.fillText(P.map((x) => x.r.name).join(" · ").toUpperCase(), G.PX0 + 8, top + 12);
  for (const { r } of P) for (const pl of r.plots) { const v = pl.s[G.N - 1]; if (!Number.isFinite(v)) continue; const ly = Math.max(top + 10, Math.min(bot, yy(v))); ctx.fillStyle = pl.color; rr(G.PX1 + 1, ly - 9, PS - 3, 18, 3); ctx.fill(); ctx.fillStyle = onColor(h8(pl.color)); ctx.fillText(v.toFixed(2), G.PX1 + 8, ly); }
}
function polyline(G, pl, Y) { ctx.strokeStyle = pl.color; ctx.lineWidth = pl.width; ctx.beginPath(); let pen = false; for (let i = Math.max(0, G.i0 - 1); i <= Math.min(G.N - 1, G.d1 != null ? G.d1 : G.i1 + 1); i++) { const v = pl.s[i]; if (!Number.isFinite(v)) { pen = false; continue; } const X = G.x(i), YY = Y(v); if (pen) ctx.lineTo(X, YY); else { ctx.moveTo(X, YY); pen = true; } } ctx.stroke(); ctx.lineWidth = 1; }
function openIndicators() {
  S.inds = S.inds || []; closeMenus(); document.querySelector(".ov.indov")?.remove();
  const ov = document.createElement("div"); ov.className = "ov indov"; document.body.append(ov);
  const render = () => {
    const R = indResults(bars());
    ov.innerHTML = `<div class="dlg small inddlg"><h2>Indicators<button data-x>×</button></h2>
      <div class="indl"><div class="mh">BUILT-IN</div>${Object.keys(LIB).map((k) => `<div class="mi" data-add="${k}">${ico("ind", 16)}<span>${LIBNAMES[k]}</span></div>`).join("")}
        <div class="mh">ORDER FLOW</div>${[["avp", "AVP zones + 10:00 pierce signal"], ["bt", "Big Trades"], ["dvp", "Session volume profile"], ["vwap", "VWAP"], ["fp", "Footprint"], ["ladder", "Price ladder"], ["volBars", "Volume bars"]].map(([k, t]) => `<div class="mi" data-tg2="${k}"><span class="ck">${S[k] ? "✓" : ""}</span><span>${t}</span></div>`).join("")}
        <div class="mh">YOUR SCRIPTS</div><div class="mi" data-new>${ico("code", 16)}<span>New script…</span></div></div>
      <div class="indr"><div class="mh">ON THE CHART</div>${S.inds.length ? S.inds.map((d, j) => { const res = R.find((x) => x.d.id === d.id); return `<div class="indrow"><span class="${d.on === false ? "off" : ""}">${(res && res.r && res.r.name) || d.name}${res && res.err ? `<em> · error: ${res.err}</em>` : ""}</span><button data-tog="${j}" title="Show / hide">${ico(d.on === false ? "eyeoff" : "eye", 15)}</button><button data-ed="${j}" title="Edit">${ico("code", 15)}</button><button data-del="${j}" title="Remove">${ico("trash", 15)}</button></div>`; }).join("") : `<p class="note">Nothing yet. Pick one on the left, or write your own script.</p>`}</div></div>`;
  };
  render();
  ov.addEventListener("click", (e) => {
    const t = e.target.closest("[data-add],[data-tg2],[data-new],[data-tog],[data-ed],[data-del],[data-x]"); if (!t && e.target === ov) { ov.remove(); return; } if (!t) return;
    if (t.dataset.x !== undefined) { ov.remove(); return; }
    if (t.dataset.add) { S.inds.push({ id: uid(), name: LIBNAMES[t.dataset.add], src: LIB[t.dataset.add], params: {}, on: true }); }
    if (t.dataset.tg2) { S[t.dataset.tg2] = !S[t.dataset.tg2]; syncTogs(); }
    if (t.dataset.new !== undefined) { const d = { id: uid(), name: "My script", src: 'indicator("My script", overlay=true)\nlen = input(20, "Length")\nplot(ta.ema(close, len), "EMA", color.orange)', params: {}, on: true }; S.inds.push(d); sv(SKEY, S); ov.remove(); scriptEditor(d, true); return; }
    if (t.dataset.tog) { const d = S.inds[+t.dataset.tog]; d.on = d.on === false; }
    if (t.dataset.ed) { sv(SKEY, S); ov.remove(); scriptEditor(S.inds[+t.dataset.ed]); return; }
    if (t.dataset.del) S.inds.splice(+t.dataset.del, 1);
    sv(SKEY, S); dirty = true; render();
  });
}
function scriptEditor(d, isNew) {
  document.querySelector(".ov.scrov")?.remove(); const ov = document.createElement("div"); ov.className = "ov scrov"; document.body.append(ov); const orig = structuredClone(d);
  const inputsOf = () => { try { return ES.run(ES.parse(d.src), bars(), d.params || {}, (t) => sessStart(t)).inputs; } catch { return []; } };
  ov.innerHTML = `<div class="dlg small scrdlg"><h2>${ico("code", 16)} Edge Script<button data-x>×</button></h2>
    <div class="scrb"><textarea spellcheck="false">${d.src.replace(/</g, "&lt;")}</textarea><div class="scrin"></div><div class="screrr"></div>
    <p class="note">Pine-like: <code>len = input(20, "Length")</code>, <code>plot(ta.ema(close, len), "EMA", color.orange)</code>, <code>indicator("Name", overlay=false)</code> puts it in a pane under the chart. ta.sma ema rma wma stdev highest lowest atr rsi vwap change crossover crossunder, math.*, nz, x[1] = one bar ago, cond ? a : b.</p></div>
    <div class="foot"><button class="btn ghost" data-remove style="margin-right:auto">Remove from chart</button><button class="btn ghost" data-cancel>Cancel</button><button class="btn" data-ok>Save</button></div></div>`;
  const ta = ov.querySelector("textarea"), err = ov.querySelector(".screrr"), ins = ov.querySelector(".scrin");
  const check = () => { try { const r = ES.run(ES.parse(ta.value), bars(), d.params || {}, (t) => sessStart(t)); err.textContent = `OK · ${r.name} · ${r.plots.length} plot${r.plots.length === 1 ? "" : "s"}${r.overlay ? "" : " · in a pane"}`; err.className = "screrr ok"; d.src = ta.value; d.name = r.name;
      ins.innerHTML = r.inputs.map((x) => `<label>${x.title}<input type="number" step="any" data-in="${x.title.replace(/"/g, "&quot;")}" value="${x.v}"></label>`).join(""); dirty = true; return true; } catch (e2) { const full = /^\s*var\s|^\s*(if|for|while)\s|=>\s*$|\barray\.|\bbox\.|\btable\.|\blabel\.new|\bline\.new/m.test(ta.value);
      ins.innerHTML = ""; err.textContent = full ? "This is a full Pine program (var / if / for / arrays / boxes / tables). Edge Script runs one-line indicators only - ask Claude to build it in natively (AVP already is: Indicators -> AVP zones)." : "Error: " + (e2.message || e2); err.className = "screrr bad"; return false; } };
  ta.addEventListener("input", check); ta.addEventListener("keydown", (e) => { e.stopPropagation(); if (e.key === "Tab") { e.preventDefault(); const p = ta.selectionStart; ta.value = ta.value.slice(0, p) + "  " + ta.value.slice(ta.selectionEnd); ta.selectionStart = ta.selectionEnd = p + 2; } });
  ins.addEventListener("input", (e) => { const k = e.target.dataset.in; if (!k) return; d.params = { ...(d.params || {}), [k]: +e.target.value }; dirty = true; });
  ov.addEventListener("click", (e) => { if (e.target.closest("[data-remove]")) { S.inds = S.inds.filter((x) => x !== d); sv(SKEY, S); ov.remove(); dirty = true; return; } if (e.target.closest("[data-ok]")) { if (check()) { sv(SKEY, S); ov.remove(); } } else if (e.target.closest("[data-cancel],[data-x]")) { if (isNew) S.inds = S.inds.filter((x) => x !== d); else Object.assign(d, orig); sv(SKEY, S); ov.remove(); dirty = true; } });
  check(); ta.focus();
}

// ------------------------------------------------------------------ AVP zones + the 10:00 pierce signal (native port of the user's
// Pine v6 indicator "μ ± kλσ̄", research/prop/avp_pierce.py round 33). Runs on the 1-minute data whatever the chart's time frame.
// Session 18:00 -> 17:00 NY. μ, σ = volume-weighted mean / sd of hlc3 over 18:00 -> 16:00. At each new session: B = C(1 ± ε)
// (C = the last close before 18:00), L_k± = μ ± k·S, S = λ · mean of the last 3 σ, each zone ± 0.10 S tall.
// Signal: first touch of an L1 zone of the day (from 09:30), inside 09:45-10:05, coming from outside; price trades through the
// whole zone within 30 min -> fade it at the far edge. Stop 0.4 S, target 1.5 x stop, out after 90 min or 15:55. One a day.
let avpCache = { key: "", R: null };
function avpCompute() {
  const key = JSON.stringify([D.hv, D.keys.length, S.avpEps, S.avpLam, S.avpStop, S.avpTgt]); if (key === avpCache.key) return avpCache.R;
  const EPS = S.avpEps ?? 0.0011, LAM = S.avpLam ?? 0.59, N = 3, HH = 0.1, stopK = S.avpStop ?? 0.4, tgtR = S.avpTgt ?? 1.5;
  const sess = [], sigs = []; let ss = null, sv = 0, spv = 0, sp2v = 0, sp = 0, sp2 = 0, nb = 0, prevC = null; const hist = []; let cur = null;
  let tUp = false, tDn = false, aUp = 0, aDn = 0, fUp = 0, fDn = 0, dUp = 0, dDn = 0, traded = false, pos = null, prevClose = null;
  for (const k of D.keys) {
    const b = D.bars.get(k); if (b.o == null) continue; const s0 = sessStart(k), m = nyMin(k);
    if (s0 !== ss) {
      if (nb > 0) { const mu = sv > 0 ? spv / sv : sp / nb, sg = Math.sqrt(Math.max(sv > 0 ? sp2v / sv - mu * mu : sp2 / nb - mu * mu, 0)); hist.push(sg);
        if (hist.length >= N && prevC != null) { const Sx = LAM * hist.slice(-N).reduce((a, x) => a + x, 0) / N; cur = { t0: s0, t1: s0 + 23 * 3600000, M: mu, S: Sx, C: prevC, B: [prevC * (1 - EPS), prevC * (1 + EPS)] }; sess.push(cur); } else cur = null; }
      ss = s0; sv = spv = sp2v = sp = sp2 = 0; nb = 0; tUp = tDn = false; aUp = aDn = 0; traded = false;
    }
    const tp = (b.h + b.l + b.c) / 3;
    if (m < 960 || m >= 1080) { sv += b.v; spv += tp * b.v; sp2v += tp * tp * b.v; sp += tp; sp2 += tp * tp; nb++; }
    // signal (RTH only)
    if (cur && m >= 570 && m < 960) {
      const Sx = cur.S, M = cur.M, sl = stopK * Sx, upLo = M + Sx - HH * Sx, upHi = M + Sx + HH * Sx, dnLo = M - Sx - HH * Sx, dnHi = M - Sx + HH * Sx, inWin = m >= 585 && m < 605;
      if (pos && k > pos.t) { const hitS = pos.side > 0 ? b.l <= pos.sl : b.h >= pos.sl, hitT = pos.side > 0 ? b.h >= pos.tp : b.l <= pos.tp;
        if (hitS) pos.r = -1; else if (hitT) pos.r = tgtR; else if (k >= pos.end || m >= 955) pos.r = (b.c - pos.e) * pos.side / sl;
        if (pos.r != null) { pos.tx = k; pos.px = pos.r === -1 ? pos.sl : pos.r === tgtR ? pos.tp : b.c; pos = null; } }
      if (!tUp && b.h >= upLo && b.l <= upHi) { tUp = true; if (inWin && prevClose != null && (prevClose < upLo || prevClose > upHi)) { aUp = prevClose < upLo ? -1 : 1; fUp = aUp === -1 ? upHi : upLo; dUp = k + 30 * 60000; } }
      if (!tDn && b.h >= dnLo && b.l <= dnHi) { tDn = true; if (inWin && prevClose != null && (prevClose < dnLo || prevClose > dnHi)) { aDn = prevClose < dnLo ? -1 : 1; fDn = aDn === -1 ? dnHi : dnLo; dDn = k + 30 * 60000; } }
      if (!traded && !pos) { let side = 0, far = 0;
        if (aUp && k <= dUp && (aUp === -1 ? b.h > fUp : b.l < fUp)) { side = aUp; far = fUp; } else if (aDn && k <= dDn && (aDn === -1 ? b.h > fDn : b.l < fDn)) { side = aDn; far = fDn; }
        if (side) { traded = true; pos = { side, e: far, sl: far - side * sl, tp: far + side * tgtR * sl, t: k, end: k + 90 * 60000, r: null }; sigs.push(pos);
          if (side > 0 ? b.l <= pos.sl : b.h >= pos.sl) { pos.r = -1; pos.tx = k; pos.px = pos.sl; pos = null; } } }
    }
    prevClose = b.c; prevC = b.c;
  }
  const done = sigs.filter((x) => x.r != null), R = { sess, sigs, n: done.length, w: done.filter((x) => x.r > 0).length, sum: done.reduce((a, x) => a + x.r, 0) };
  avpCache = { key, R }; return R;
}
function drawAvp(G) {
  const R = avpCompute(); if (!R.sess.length || !G.N) return; const days = S.avpDays ?? 3, lastT = G.A[G.N - 1].t, tA = G.tOf(G.i0), tB = G.tOf(G.i1) + G.tfms, op = 1 - (S.avpTransp ?? 90) / 100;
  const zones = (z) => [["B", z.B[0], z.B[1], S.avpBlue], ...[1, 2, 3].flatMap((k) => [[`L${k}+`, z.M + k * z.S - 0.1 * z.S, z.M + k * z.S + 0.1 * z.S, S.avpUp], [`L${k}−`, z.M - k * z.S - 0.1 * z.S, z.M - k * z.S + 0.1 * z.S, S.avpDn]])];
  ctx.font = `10.5px ${MONOF}`; ctx.textBaseline = "middle";
  for (const z of R.sess.slice(-days)) {
    const t1 = z.t1 > lastT ? Math.min(z.t1, lastT + 2 * G.tfms) : z.t1; if (t1 < tA || z.t0 > tB) continue;
    const x0 = Math.max(G.PX0, G.x(G.iOf(z.t0)) - V.barW / 2), x1 = Math.min(G.PX1, G.x(G.iOf(t1)));
    for (const [nm, lo, hi, col] of zones(z)) { const y0 = G.y(hi), y1 = G.y(lo); ctx.fillStyle = rgba(withA(col, Math.max(0.04, op))); ctx.fillRect(x0, y0, x1 - x0, Math.max(1, y1 - y0));
      if (S.avpLbl && x1 > x0 + 20) { ctx.fillStyle = rgba(withA(col, 0.9)); ctx.textAlign = "left"; ctx.fillText(nm, x1 + 4, (y0 + y1) / 2); } }
  }
  if (S.avpSig) for (const s of R.sigs) {
    if (s.t < tA - 90 * 60000 || s.t > tB) continue; const xa = G.x(G.iOf(s.t)), xb = G.x(G.iOf(s.tx ?? Math.min(s.end, lastT))), col = s.side > 0 ? "#1e9e6a" : "#d64545";
    ctx.setLineDash([4, 3]); ctx.strokeStyle = "rgba(242,54,69,.9)"; line(xa, G.y(s.sl), xb, G.y(s.sl)); ctx.strokeStyle = "rgba(38,166,154,.9)"; line(xa, G.y(s.tp), xb, G.y(s.tp)); ctx.setLineDash([]);
    ctx.strokeStyle = "#ffd400"; line(xa, G.y(s.e), xb, G.y(s.e));
    const txt = `${s.side > 0 ? "BUY" : "SELL"} ${fmtP(s.e)}`; ctx.font = `600 11px ${FONTF}`; const w = ctx.measureText(txt).width + 12, yy = G.y(s.e) + (s.side > 0 ? 14 : -14);
    ctx.fillStyle = col; rr(xa - w / 2, yy - 9, w, 18, 4); ctx.fill(); ctx.fillStyle = "#fff"; ctx.textAlign = "center"; ctx.fillText(txt, xa, yy);
    if (s.r != null) { const t2 = `${s.r > 0 ? "W" : "L"} ${s.r.toFixed(2)}R`, w2 = ctx.measureText(t2).width + 10, y2 = G.y(s.px) + (s.side > 0 ? -14 : 14); ctx.fillStyle = s.r > 0 ? "rgba(38,166,154,.85)" : "rgba(242,54,69,.85)"; rr(xb - w2 / 2, y2 - 8, w2, 16, 4); ctx.fill(); ctx.fillStyle = "#fff"; ctx.fillText(t2, xb, y2); }
  }
  ctx.textAlign = "left";
}

// ------------------------------------------------------------------ shell
document.getElementById("app").innerHTML = `
<canvas id="cv"></canvas>
<div class="top glass">
  <a class="brand" href="${window.top !== window ? "../edge-lab.html#home" : "../#home"}" title="Back to Edge Lab"><img class="mk" src="/img/edge-lab-mark.png" alt="Edge Lab"></a>
  <button class="tb ic" id="indbtn" title="Indicators">${ico("candles")}</button>
  <button class="tb ic" id="volbtn" title="Volume bars"><svg viewBox="0 0 24 24"><path d="M5 20V12M10 20V6M15 20V10M20 20V4"/></svg></button>
  <button class="tb ic" id="setbtn" title="Settings">${ico("gear")}</button>
  <button class="tb ic" id="tpbtn" title="Trading panel"><svg viewBox="0 0 24 24"><path d="M12 3v18M16.5 7.5c0-1.7-2-3-4.5-3s-4.5 1.3-4.5 3 2 2.6 4.5 3 4.5 1.3 4.5 3-2 3-4.5 3-4.5-1.3-4.5-3"/></svg></button>
  <div class="mid"><img class="wm" src="/img/edge-lab-wordmark.png" alt="Edge Lab"><span class="msep"></span><button class="symchip" id="sym" title="Symbol / connection"><img src="/img/brands/nasdaq.png" alt=""><b>NQ1!</b></button><button class="tfchip" id="tfbtn">1m</button><span class="msep"></span><div class="modeseg" id="modeseg"></div></div>
  <div class="sp"></div>
  <button class="tb ic" id="undobtn" title="Undo (Ctrl+Z)">${ico("undo")}</button>
  <button class="tb ic" id="cmdbtn" title="Command palette (${/Mac|iPhone|iPad/.test(navigator.platform) ? "⌘" : "Ctrl"} K)"><svg viewBox="0 0 24 24"><circle cx="11" cy="11" r="6"/><path d="M20 20l-4.5-4.5"/></svg></button>
  <span class="chain" title="Lucid account (Tradovate login) -> NinjaTrader -> Flow"><img src="/img/brands/tradovate.png" alt="Tradovate"><i></i><img src="/img/brands/ninjatrader.png" alt="NinjaTrader"><i></i><span class="dot" id="dot"></span></span>
  <span class="conn"><span id="conn">connecting…</span></span>
  <button class="tb ic" id="fsbtn" title="Fullscreen">${ico("full")}</button>
</div>
<div class="left glass">
  ${[["cursor", "Cursor"], ["cross", "Crosshair"]].map(([k, t]) => `<button class="tool" data-tool="${k}" title="${t}">${ico(k, 20)}</button>`).join("")}
  <div class="ltsep"></div>
  ${[["trend", "Trend line - Shift = straight"], ["ray", "Ray"], ["arrow", "Arrow"], ["hline", "Horizontal line"], ["hray", "Horizontal ray"], ["vline", "Vertical line"], ["rect", "Rectangle"], ["fib", "Fib retracement"], ["text", "Text"], ["vp", "Fixed-range volume profile"], ["long", "Long position"], ["short", "Short position"], ["ruler", "Measure - click, move, click (or Shift + click anywhere)"]].map(([k, t]) => `<button class="tool" data-tool="${k}" title="${t}">${ico(k, 20)}</button>`).join("")}
  <div class="ltsep"></div>
  <button class="tool tog" id="magbtn" title="Magnet: snap to open / high / low / close (or hold Ctrl)">${ico("magnet", 20)}</button>
  <button class="tool tog" id="hidebtn" title="Hide all drawings">${ico("eye", 20)}</button>
  <button class="tool tog" id="favbtn" title="Favorites bar (right-click any tool above to add or remove it)">${ico("star", 20)}</button>
  <button class="tool" id="trash" title="Remove all drawings">${ico("trash", 20)}</button>
</div>
<div class="legend" id="legend"></div><div class="srcmark" id="srcmark"></div><button class="golive" id="golive" title="Back to the live edge">▶</button><div class="hint" id="hint"></div>
<div class="dtb glass" id="dtb" hidden></div><div class="favbar glass" id="favbar" hidden></div>
<aside class="tp glass" id="tp"></aside>
<div class="bottom glass">
  <button class="sq" id="sqbtn" title="Theme"></button>
  <span class="chip tpl" id="tplbtn"><svg viewBox="0 0 24 24"><path d="M4 18L9 6M9 18l5-12M14 18l5-12"/></svg>Templates</span>
  <span class="chip" data-tg="bt"><span class="r"></span>Big Trades</span><span class="chip" data-tg="dvp"><span class="r"></span>D-VP</span><span class="chip" data-tg="vwap"><span class="r"></span>VWAP</span><span class="chip" data-tg="volBars"><span class="r"></span>VOL</span><span class="chip" data-tg="fp"><span class="r"></span>Footprint</span><span class="chip" data-tg="ladder"><span class="r"></span>Ladder</span><span class="chip" data-tg="execs"><span class="r"></span>Trades</span>
  <div class="sp"></div><span id="clock"></span><span class="chip" id="perfbtn" title="Performance: only what matters for trading (no glow, blur, shadows, animations, watermark, bubble halos)">⚡ Performance <span class="sw"></span></span><span class="chip" id="tpsw">Trading panel <span class="sw"></span></span>
</div>`;
const cv = $("#cv"), MCTX = cv.getContext("2d", { alpha: false, desynchronized: true }); let ctx = MCTX;
// layered drawing: everything that does not move with each trade is kept on this offscreen canvas and copied in one step
const bcv = document.createElement("canvas"); bcv.setAttribute("aria-hidden", "true"); bcv.style.cssText = "position:fixed;left:0;top:0;width:1px;height:1px;visibility:hidden;pointer-events:none"; document.body.append(bcv);
const BCTX = bcv.getContext("2d", { alpha: false, desynchronized: true });
const fcv = document.createElement("canvas"); fcv.setAttribute("aria-hidden", "true"); fcv.style.cssText = bcv.style.cssText; document.body.append(fcv);
const FCTX = fcv.getContext("2d", { alpha: false, desynchronized: true });   // the live strip, reused while only the mouse moves   // in the page + same options as the screen canvas = same anti-aliasing   // opaque + low-latency canvas: frames reach the screen without waiting for the page compositor
let dirty = true;
const mix = (h, t, w) => { const a = h8(h), b = h8(t), f = (i) => Math.round(parseInt(a.slice(i, i + 2), 16) * (1 - w) + parseInt(b.slice(i, i + 2), 16) * w).toString(16).padStart(2, "0"); return "#" + f(1) + f(3) + f(5) + a.slice(7, 9); };
const LUM = (h) => { const x = h8(h); const c = [1, 3, 5].map((i) => { const v = parseInt(x.slice(i, i + 2), 16) / 255; return v <= 0.04 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }); return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]; };
const onColor = (bg) => (LUM(bg) > 0.45 ? "#0b0b0bff" : "#ffffffff");
const glassOf = () => (S.glass ? withA(S.uiGlass, Math.min(alphaOf(S.uiGlass), 0.55)) : S.uiGlass);
const bgOf = () => (S.glass && !S.perf && LUM(S.bg) < 0.5 ? withA(S.bg, Math.min(alphaOf(S.bg), 0.6)) : S.bg);
function applyUi() {
  const r = document.documentElement.style, set = (k, v) => r.setProperty(k, v), gl = glassOf();
  set("--bg", rgba(withA(S.bg, 1))); set("--glass", rgba(gl)); set("--glass-2", rgba(withA(mix(gl, "#ffffff", 0.035), Math.min(S.glass ? 0.82 : 1, alphaOf(gl) + 0.25)))); set("--blur", (S.glass ? Math.max(18, S.uiBlur) : S.uiBlur) + "px");
  document.body.classList.toggle("is-glass", !!(S.glass || alphaOf(S.uiGlass) < 0.95));
  set("--text", rgba(S.uiText)); set("--text-2", rgba(S.uiText2)); set("--text-3", rgba(withA(S.uiText2, alphaOf(S.uiText2) * 0.62)));
  set("--edge", rgba(S.uiEdge)); set("--edge-2", rgba(withA(S.uiEdge, Math.min(1, alphaOf(S.uiEdge) * 1.6))));
  set("--hover", rgba(withA(S.uiText, 0.05))); set("--active", rgba(withA(S.uiText, 0.09)));
  set("--acc", rgba(S.accent)); set("--acc-soft", rgba(withA(S.accent, 0.12))); set("--acc-glow", rgba(withA(S.accent, S.orbs ? 0.45 : 0)));
  const lum = LUM; const _unused = (h) => { const x = h8(h); const c = [1, 3, 5].map((i) => { const v = parseInt(x.slice(i, i + 2), 16) / 255; return v <= 0.04 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }); return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]; };
  set("--long-fg", lum(S.longBtn) > 0.45 ? "#0b0b0b" : "#ffffff"); set("--short-fg", lum(S.shortBtn) > 0.45 ? "#0b0b0b" : "#ffffff"); set("--acc-fg", lum(S.accent) > 0.45 ? "#0b0b0b" : "#ffffff");
  set("--green", rgba(withA(S.longBtn, 1))); set("--green-hi", rgba(withA(S.longBtn, 1))); set("--purple", rgba(withA(S.shortBtn, 1))); set("--purple-hi", rgba(withA(S.shortBtn, 1)));
  document.body.style.background = rgba(withA(S.bg, 1));
  FONTF = getComputedStyle(document.body).fontFamily;
}

// ------------------------------------------------------------------ view + geometry
const V = { barW: 11, off: 0, auto: true, yLo: 0, yHi: 1, mouse: null, drag: null, tool: "cross", sel: null, create: null, ruler: null, tfType: "", shift: false };
const PS = 86, TS = 26, L0 = 40, T0 = 40, B0 = 34, LW = 168, CH = 96;   // LW ladder width, CH cvd pane height
function geo() {
  const W = cv.clientWidth, H = cv.clientHeight, RP = S.panel ? 244 : 0, PX0 = L0, PX1 = W - PS - RP - (S.ladder && !S.panel ? LW : 0), PY0 = T0, PY1 = H - B0 - TS - (paneOn() ? CH : 0), PW = PX1 - PX0;
  const A = bars(), N = A.length, tfms = S.tf * 60000, right = N - 1 + S.mRight - V.off;
  const x = (i) => PX1 - (right - i) * V.barW - V.barW / 2, ix = (px) => right - (PX1 - px - V.barW / 2) / V.barW;
  const i0 = Math.max(0, Math.floor(ix(PX0))), i1 = Math.min(N - 1, Math.ceil(ix(PX1)));
  let lo = Infinity, hi = -Infinity; for (let i = i0; i <= i1; i++) { lo = Math.min(lo, A[i].l); hi = Math.max(hi, A[i].h); }
  if (!isFinite(lo)) { lo = (D.last ?? 100) - 10; hi = (D.last ?? 100) + 10; }
  if (V.auto && typeof T !== "undefined") for (const b of T.brs.values()) if ((b.st === "open" || b.st === "pending") && b.acct === S.tacct) for (const v of [b.sl, b.tp, b.e || b.lmt]) if (v > 0 && Math.abs(v - (D.last ?? v)) < 0.03 * v) { lo = Math.min(lo, v); hi = Math.max(hi, v); }   // live stop / target always on screen
  if (V.auto && typeof T !== "undefined") { const vs = [...(T.ords.get(S.tacct) || []).map((o) => o.px), ...[...T.pos.values()].filter((q) => q.acct === S.tacct && q.q).map((q) => q.avg)]; for (const v of vs) if (v > 0 && Math.abs(v - (D.last ?? v)) < 0.03 * v) { lo = Math.min(lo, v); hi = Math.max(hi, v); } }
  if (hi - lo < D.tick * 8) { const c = (hi + lo) / 2; lo = c - D.tick * 4; hi = c + D.tick * 4; }
  const PH = PY1 - PY0; let top = PY0 + PH * S.mTop / 100, bot = PY0 + PH * (1 - S.mBot / 100);
  if (!V.auto) { lo = V.yLo; hi = V.yHi; top = PY0; bot = PY1; }
  const y = (p) => top + (hi - p) / (hi - lo) * (bot - top), py = (yy) => hi - (yy - top) / (bot - top) * (hi - lo);
  if (V.auto) { V.yLo = py(PY1); V.yHi = py(PY0); }
  const tOf = (i) => { if (!N) return 0; if (i <= 0) return A[0].t + i * tfms; if (i >= N - 1) return A[N - 1].t + (i - (N - 1)) * tfms; const j = Math.floor(i); return A[j].t + (i - j) * tfms; };
  const iOf = (t) => { if (!N) return 0; if (t <= A[0].t) return (t - A[0].t) / tfms; if (t >= A[N - 1].t) return N - 1 + (t - A[N - 1].t) / tfms; let a = 0, b = N - 1; while (b - a > 1) { const m = (a + b) >> 1; if (A[m].t <= t) a = m; else b = m; } return a + Math.min(1, (t - A[a].t) / tfms); };
  return { W, H, PX0, PX1, PY0, PY1, PW, PH, RP, A, N, tfms, x, ix, i0, i1, y, py, tOf, iOf };
}
const snapP = (p) => Math.round(p / D.tick) * D.tick, fmtP = (p) => (p == null ? "—" : p.toFixed(2));
function pointAt(G, mx, my, e) {
  const fi = G.ix(mx), i = Math.max(0, Math.min(G.N - 1, Math.round(fi))); let p = G.py(my), t = G.tOf(Math.round(fi * 4) / 4), mag = false;
  if ((S.magnet || e?.ctrlKey || V.ctrl) && G.N && Math.abs(fi - i) < 1.5) { const b = G.A[i]; let best = null; for (const v of [b.h, b.l, b.o, b.c]) { const d = Math.abs(G.y(v) - my); if (!best || d < best[0]) best = [d, v]; } p = best[1]; t = G.tOf(i); mag = true; }
  V.magPt = mag ? { t, p } : null;
  return { t, p: mag ? p : snapP(p), tb: G.tOf(Math.round(fi + 0.5)), tc: G.tOf(i), mag };
}

// ------------------------------------------------------------------ painting
const line = (a, b, c, d) => { ctx.beginPath(); ctx.moveTo(a, b); ctx.lineTo(c, d); ctx.stroke(); };
const mmss = (ms) => { const s = Math.ceil(ms / 1000), h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), x = s % 60; return (h ? h + ":" : "") + String(m).padStart(2, "0") + ":" + String(x).padStart(2, "0"); };
function rr(x, y, w, h, r) { ctx.beginPath(); ctx.moveTo(x + r, y); ctx.arcTo(x + w, y, x + w, y + h, r); ctx.arcTo(x + w, y + h, x, y + h, r); ctx.arcTo(x, y + h, x, y, r); ctx.arcTo(x, y, x + w, y, r); ctx.closePath(); }
function niceStep(raw) { const m = Math.pow(10, Math.floor(Math.log10(raw || 1))); return [1, 2, 2.5, 5, 10].map((k) => k * m).find((s) => s >= raw) || raw; }
// Glowing orbs, painted into the chart itself: a small offscreen canvas (1/8 size, so scaling it up blurs it for free)
// with three soft radial gradients that drift slowly. No CSS blur layers - those cost a full re-composite every frame.
const orbCv = document.createElement("canvas"), orbCtx = orbCv.getContext("2d");
function drawOrbs(W, H, tms = Date.now()) {
  const w = Math.max(40, Math.round(W / 8)), h = Math.max(24, Math.round(H / 8)); if (orbCv.width !== w || orbCv.height !== h) { orbCv.width = w; orbCv.height = h; }
  const k = S.orbMove ? tms / 1000 : 0, o = orbCtx;
  o.clearRect(0, 0, w, h);
  const blob = (cx, cy, r, col) => { const g = o.createRadialGradient(cx, cy, 0, cx, cy, r); g.addColorStop(0, rgba(col)); g.addColorStop(1, rgba(withA(col, 0))); o.fillStyle = g; o.fillRect(0, 0, w, h); };
  blob(w * (0.12 + 0.08 * Math.sin(k / 17)), h * (0.1 + 0.12 * Math.cos(k / 23)), w * 0.42, S.orbA);
  blob(w * (0.88 - 0.08 * Math.sin(k / 21)), h * (0.92 - 0.12 * Math.cos(k / 19)), w * 0.38, S.orbB);
  blob(w * (0.55 + 0.14 * Math.sin(k / 29)), h * (0.45 + 0.15 * Math.sin(k / 31)), w * 0.24, S.orbC);
  ctx.save(); ctx.globalAlpha = Math.min(1, S.orbPower / 100); ctx.imageSmoothingEnabled = true; ctx.imageSmoothingQuality = "high"; ctx.drawImage(orbCv, 0, 0, W, H); ctx.restore();
}
function candleAt(G, i) {
  const b = G.A[i], up = b.c >= b.o, xx = Math.round(G.x(i)) + 0.5, bw = Math.max(1, Math.round(V.barW * 0.72)), y = G.y;
  if (S.showWick) { ctx.strokeStyle = rgba(up ? S.wickUp : S.wickDn); line(xx, y(b.h), xx, y(b.l)); }
  const t = Math.round(y(Math.max(b.o, b.c))), bb = Math.round(y(Math.min(b.o, b.c))), h = Math.max(1, bb - t), lx = Math.round(xx - bw / 2);
  if (S.showBody) { ctx.fillStyle = rgba(up ? S.bodyUp : S.bodyDn); ctx.fillRect(lx, t, bw, h); }
  if (S.showBorder && bw > 2) { ctx.strokeStyle = rgba(up ? S.borderUp : S.borderDn); ctx.strokeRect(lx + 0.5, t + 0.5, bw - 1, Math.max(0, h - 1)); }
}
// Layered drawing (26 Dec 2026). The BASE (background, grid, profiles, drawings, every candle / footprint / bubble except the
// live one) is drawn on an offscreen canvas only when something besides the live candle changes: the view, the scale, a
// setting, the mouse, the slow version (4x a second), a new candle, or once a second for safety. On every other trade only
// the live candle column and the overlays (price line, scales, ladder, panel) are drawn over a copy of the base.
let baseKey = "", baseAt = 0, baseVer = -1, fullGen = 0, FORCE = null, DIRECT = false, orbT = 0, stripVer = -1, stripAt = -1, STRIPBIGS = [], SR = null, uiT = 0, uiPend = false, hintTxt = null;
window.__layers = { direct: (on) => { DIRECT = !!on; baseKey = ""; dirty = true; }, force: (m) => { FORCE = m; dirty = true; }, stats: () => ({ full: HL.nFull || 0, part: HL.nPart || 0, reuse: HL.nReuse || 0 }),
  time: (m, n = 20) => { const f = FORCE; FORCE = m; const t = performance.now(); for (let i = 0; i < n; i++) draw(); const dt = (performance.now() - t) / n; FORCE = f; return dt; } };
addEventListener("pointermove", (e) => { if (V.drag && V.drag.kind === "edit") fullGen++;   // a drawing being dragged lives in the base: rebuild it on every move
  const r = cv.getBoundingClientRect(), mx = e.clientX - r.left, my = e.clientY - r.top, n = EXH.some(([x, y]) => Math.hypot(mx - x, my - y) < 16); if (n || exNear) fullGen++; exNear = n; }, true);   // the trade-arrow tooltip lives in the base
for (const ev of ["pointerdown", "pointerup", "wheel", "keydown", "keyup", "input", "change", "click", "contextmenu"]) addEventListener(ev, () => { fullGen++; }, true);
function liveDotAt(G) { const { x, y, A, PX0, PX1 } = G;  const X = x(G.N - 1), Y = y(D.last); if (X > PX0 && X < PX1) { const up = A[G.N - 1].c >= A[G.N - 1].o, col = up ? S.upLabel : S.dnLabel; ctx.fillStyle = rgba(withA(col, 0.18)); ctx.beginPath(); ctx.arc(X, Y, 7, 0, 7); ctx.fill(); ctx.fillStyle = rgba(col); ctx.beginPath(); ctx.arc(X, Y, 2.6, 0, 7); ctx.fill(); } }
function drawStack(G, GS, W, H, orbT) {                    // the chart in the ORIGINAL order (same as before layering)
  const { PX0, PY0, PY1, A, y } = G, pstep = niceStep((G.py(PY0) - G.py(PY1)) / Math.max(3, G.PH / 56)), tl = timeLabels(G);
  ctx.fillStyle = LUM(S.bg) < 0.5 ? "#000" : "#fff"; ctx.fillRect(0, 0, W, H); if (S.orbs && !S.perf && S.orbPower > 0 && LUM(S.bg) < 0.5) drawOrbs(W, H, orbT); ctx.fillStyle = rgba(bgOf()); ctx.fillRect(0, 0, W, H);
  ctx.save(); ctx.beginPath(); ctx.rect(PX0, PY0, G.PW, G.PH); ctx.clip(); ctx.lineWidth = 1;
  if (S.hgrid) { ctx.strokeStyle = rgba(S.gridColor); for (let p = Math.ceil(G.py(PY1) / pstep) * pstep; p <= G.py(PY0); p += pstep) { const yy = Math.round(y(p)) + 0.5; line(PX0, yy, G.PX1, yy); } }
  if (S.vgrid) { ctx.strokeStyle = rgba(S.gridColor); for (const [xx] of tl) { const X = Math.round(xx) + 0.5; line(X, PY0, X, PY1); } }
  if (S.vwap) drawVwap(GS);                                   // (the dashed VWAP always starts at the left edge, so the dashes line up in the strip)
  drawInds(GS, false);
  if (S.avp) drawAvp(G);
  if (S.dvp && A.length) { const last = D.keys[D.keys.length - 1]; drawProfile(G, { t1: sessStart(last), t2: last + 60000 }, true); }
  if (!S.hideDr) for (const d of DR) if (d.type === "vp") drawProfile(G, d, false, d.id === V.sel);
  if (S.watermark && !S.perf && G.N) drawWatermark(G);
  if (S.sessLines) drawSessions(G);
  if (S.volBars) drawVolume(GS);
  if (S.fp) drawFootprint(GS); else for (let i = GS.d0; i <= GS.d1; i++) candleAt(G, i);
  if (S.bt) drawBigs(GS); else { BIGS = []; BIGS_BASE = []; V.hb = null; }
  drawExecs(G);
  if (S.liveDot && D.last != null && G.N) liveDotAt(G);
  if (!S.hideDr) for (const d of DR) if (d.type !== "vp") drawShape(G, d, d.id === V.sel);
  ctx.restore();
}
function draw() {
  const dpr = window.devicePixelRatio || 1, W = cv.clientWidth, H = cv.clientHeight, PW_ = Math.round(W * dpr), PH_ = Math.round(H * dpr);
  if (cv.width !== PW_ || cv.height !== PH_) { cv.width = PW_; cv.height = PH_; }
  if (bcv.width !== PW_ || bcv.height !== PH_) { bcv.width = fcv.width = PW_; bcv.height = fcv.height = PH_; baseKey = ""; }
  const G = geo(), { PX0, PX1, PY0, PY1, A, x, y, i0, i1 } = G;
  const pstep = niceStep((G.py(PY0) - G.py(PY1)) / Math.max(3, G.PH / 56)), tl = timeLabels(G);
  const N = G.N, live = N - 1, liveT = N ? A[live].t : Infinity, now = performance.now();
  const key = [PW_, PH_, PX0, PX1, PY0, PY1, G.py(PY0).toFixed(6), G.py(PY1).toFixed(6), V.barW, V.off, N, i0, i1, D.hv, fullGen, T.exV || 0, D.tick, S.tf, S.perf ? 1 : 0, V.sel, DR.length, S.hideDr ? 1 : 0].join("|");
  if (FORCE === "partial") stripVer = -1;
  const full = FORCE === "full" || (FORCE !== "partial" && (key !== baseKey || now - baseAt > 1000 || changedFrom(baseVer) < liveT || !!D.hist));
  const GA = { ...G, d0: i0, d1: i1 };
  if (DIRECT) { ctx.setTransform(dpr, 0, 0, dpr, 0, 0); drawStack(G, GA, W, H, Date.now()); baseKey = ""; }
  else {
    if (full) { orbT = Date.now(); ctx = BCTX; ctx.setTransform(dpr, 0, 0, dpr, 0, 0); try { drawStack(G, GA, W, H, orbT); } finally { ctx = MCTX; } BIGS_BASE = BIGS.slice(); baseKey = key; baseAt = now; baseVer = D.ver; HL.nFull = (HL.nFull || 0) + 1; }
    if (full || stripVer !== D.ver || stripAt !== baseAt) {    // redraw the live strip once per data change (onto its own canvas)
      SR = null;
      if (!full && N && live >= i0 && live <= i1) {             // only a strip around the live candle is drawn again, every layer in the original order
        const rMax = Math.max(S.btMaxR || 24, 8), xl = x(live) - V.barW / 2, rNear = S.bt ? nearR(xl - 2 * rMax - 40, A[live].t) : 0;
        const stripW = Math.max(2 * rNear + 40, 2 * V.barW), kc = Math.ceil((stripW + 2 * rMax + 40) / Math.max(V.barW, 0.5)) + 1;
        const sn = (v, up) => (up ? Math.ceil(v * dpr) : Math.floor(v * dpr)) / dpr;   // strip edges on whole device pixels: no blended seam
        let xs = xl - stripW;
        if (!S.hideDr) for (const d of DR) if (d.type === "pos") { const ax = x(G.iOf(d.t1)), bx = x(G.iOf(d.t2)); if (Math.max(ax, bx) >= xs) xs = Math.min(xs, Math.min(ax, bx) - 4); }   // a position box follows the live price
        const x0 = Math.max(sn(PX0, true), sn(xs, false)), y0 = sn(PY0, false), y1 = sn(PY1, true), x1 = sn(PX1, true);
        const d0 = Math.max(i0, live - Math.max(kc, Math.ceil((xl - x0 + 2 * rMax + 40) / Math.max(V.barW, 0.5)) + 1)), GR = { ...G, d0, d1: i1 }, tR = G.tOf(d0);
        ctx = FCTX; try { ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.save(); ctx.beginPath(); ctx.rect(x0, y0, x1 - x0, y1 - y0); ctx.clip(); drawStack(G, GR, W, H, orbT); ctx.restore(); } finally { ctx = MCTX; }
        SR = [Math.round(x0 * dpr), Math.round(y0 * dpr), Math.round((x1 - x0) * dpr), Math.round((y1 - y0) * dpr)];
        if (S.bt) STRIPBIGS = BIGS_BASE.filter((b) => b[3].ts < tR).concat(BIGS);
        HL.nPart = (HL.nPart || 0) + 1;
      } else STRIPBIGS = BIGS_BASE.slice();
      stripVer = D.ver; stripAt = baseAt;
    } else HL.nReuse = (HL.nReuse || 0) + 1;
    if (S.bt) BIGS = STRIPBIGS;
    ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.drawImage(bcv, 0, 0); if (SR && SR[2] > 0 && SR[3] > 0) ctx.drawImage(fcv, SR[0], SR[1], SR[2], SR[3], SR[0], SR[1], SR[2], SR[3]); ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }
  ctx.save(); ctx.beginPath(); ctx.rect(PX0, PY0, G.PW, G.PH); ctx.clip(); ctx.lineWidth = 1;
  if (V.create) { if (V.create.d.type === "vp") drawProfile(G, { t1: Math.min(V.create.d.t1, V.create.d.t2), t2: Math.max(V.create.d.t1, V.create.d.t2) }, false, true, true); else drawShape(G, V.create.d, true, true); }
  if (V.ruler) drawShape(G, V.ruler, false);
  if (V.magPt && (V.create || V.drag?.kind === "edit" || V.tool !== "cross")) { const X = G.x(G.iOf(V.magPt.t)), Y = G.y(V.magPt.p); ctx.strokeStyle = rgba(S.accent); ctx.lineWidth = 1.5; ctx.beginPath(); ctx.arc(X, Y, 6, 0, 7); ctx.stroke(); ctx.fillStyle = rgba(S.accent); ctx.beginPath(); ctx.arc(X, Y, 2, 0, 7); ctx.fill(); ctx.lineWidth = 1; }
  if (V.hb) { const [xx, yy, r, g] = V.hb, NYM = new Intl.DateTimeFormat("en-US", { timeZone: "America/New_York", hour: "2-digit", minute: "2-digit", second: "2-digit", hour12: false, fractionalSecondDigits: 3 });
    const l1 = `${g.a < 0 ? "SELL at bid" : g.a > 0 ? "BUY at ask" : "unknown side"} · ${Math.round(g.s)} contracts`, l2 = `avg ${fmtP(g.p)}${g.hi > g.lo ? ` (${fmtP(g.lo)}-${fmtP(g.hi)})` : ""} · ${g.n || 1} print${(g.n || 1) > 1 ? "s" : ""}`, l3 = `${NYD.format(g.ts)} ${NYM.format(g.ts)}${g.t1 && g.t1 !== g.ts ? " → " + NYM.format(g.t1).slice(-6) : ""} NY`;
    ctx.font = `600 11.5px ${FONTF}`; const w = Math.max(...[l1, l2, l3].map((t) => ctx.measureText(t).width)) + 18, X = Math.min(xx + r + 8, G.PX1 - w - 4), Y = Math.max(G.PY0 + 4, yy - 30);
    ctx.fillStyle = "rgba(14,14,18,.92)"; rr(X, Y, w, 58, 6); ctx.fill(); ctx.strokeStyle = rgba(g.a < 0 ? S.bidColor : S.askColor); ctx.stroke();
    ctx.fillStyle = "#fff"; ctx.textAlign = "left"; ctx.textBaseline = "middle"; ctx.fillText(l1, X + 9, Y + 13); ctx.font = `11px ${FONTF}`; ctx.fillStyle = "#b8bac2"; ctx.fillText(l2, X + 9, Y + 29); ctx.fillText(l3, X + 9, Y + 45); }
  if (D.last != null && S.lastLine) { const up = A.length ? A[A.length - 1].c >= A[A.length - 1].o : true, yy = Math.round(y(D.last)) + 0.5; ctx.strokeStyle = rgba(up ? S.upLabel : S.dnLabel); ctx.setLineDash([1, 2]); line(PX0, yy, PX1, yy); ctx.setLineDash([]); }
  if (V.mouse && V.mouse.mx >= PX0 && V.mouse.mx <= PX1 && V.mouse.my >= PY0 && V.mouse.my <= PY1 && V.tool !== "cursor") {
    const { mx, my } = V.mouse, cx = Math.round(x(Math.round(G.ix(mx)))) + 0.5; ctx.strokeStyle = rgba(S.cross); ctx.setLineDash(DASH[S.crossDash] || DASH.dash); line(PX0, Math.round(my) + 0.5, PX1, Math.round(my) + 0.5); line(cx, PY0, cx, PY1); ctx.setLineDash([]);
  }
  ctx.restore();
  ctx.strokeStyle = rgba(S.scaleLine); line(PX1 + 0.5, PY0, PX1 + 0.5, PY1);
  ctx.save(); ctx.beginPath(); ctx.rect(PX0, PY0, G.PW + PS, G.PH); ctx.clip(); drawLive(G); ctx.restore(); line(PX0, PY1 + 0.5, PX1, PY1 + 0.5);
  ctx.font = `${S.scaleSize}px ${FONTF}`; ctx.textBaseline = "middle"; ctx.fillStyle = rgba(S.scaleText); ctx.textAlign = "left";
  for (let p = Math.ceil(G.py(PY1) / pstep) * pstep; p <= G.py(PY0); p += pstep) { const yy = y(p); if (yy > PY0 + 8 && yy < PY1 - 8) ctx.fillText(fmtP(p), PX1 + 8, yy); }
  ctx.textAlign = "center"; for (const [xx, lab] of tl) if (xx > PX0 + 20 && xx < PX1 - 20) ctx.fillText(lab, xx, PY1 + TS / 2);
  const plab = (p, bg, fg = onColor(bg), sub) => { const yy = y(p); if (yy < PY0 - 10 || yy > PY1 + 10) return; ctx.fillStyle = rgba(bg); rr(PX1 + 1, yy - 9, PS - 3, sub ? 30 : 18, 3); ctx.fill(); ctx.fillStyle = rgba(fg); ctx.textAlign = "left"; ctx.fillText(fmtP(p), PX1 + 8, yy); if (sub) ctx.fillText(sub, PX1 + 8, yy + 13); };
  const tlab = (t, bg, fg = onColor(bg)) => { const xx = x(G.iOf(t)); if (xx < PX0 || xx > PX1) return; const lab = `${NYD.format(t)}  ${hm(t)}`; const w = ctx.measureText(lab).width + 16; ctx.fillStyle = rgba(bg); rr(xx - w / 2, PY1 + 3, w, TS - 6, 3); ctx.fill(); ctx.fillStyle = rgba(fg); ctx.textAlign = "center"; ctx.fillText(lab, xx, PY1 + TS / 2); };
  if (D.last != null && A.length) { const up = A[A.length - 1].c >= A[A.length - 1].o; plab(D.last, up ? S.upLabel : S.dnLabel, onColor(up ? S.upLabel : S.dnLabel), S.countdown ? mmss(Math.max(0, A[A.length - 1].t + G.tfms - (D.lastTs || Date.now()))) : null); }
  if (!S.hideDr) for (const d of DR) { if (d.type === "pos") { plab(d.tp, S.tpColor); plab(d.sl, S.slColor); } if ((d.type === "hline" || d.type === "hray") && stOf(d).axis) plab(d.p, stOf(d).color); }
  const mk = V.create ? V.create.d : DR.find((d) => d.id === V.sel);
  if (mk && !S.hideDr) { const B = "#2962ffff";
    if (mk.type === "vp") { const a = Math.min(mk.t1, mk.t2), b = Math.max(mk.t1, mk.t2); tlab(a, B); if (b > a) tlab(b, B); }
    else { if (mk.p1 != null) plab(mk.p1, B); if (mk.p2 != null && mk.p2 !== mk.p1) plab(mk.p2, B); if (mk.t1 != null) tlab(mk.t1, B); if (mk.t2 != null && mk.t2 !== mk.t1) tlab(mk.t2, B); } if (mk.type === "pos") plab(mk.e, "#787b86ff"); }
  if (V.mouse) {
    const { mx, my } = V.mouse;
    if (my >= PY0 && my <= PY1 && mx >= PX0) { ctx.fillStyle = rgba(S.crossLabel); rr(PX1 + 1, my - 9, PS - 3, 18, 3); ctx.fill(); ctx.fillStyle = rgba(S.crossLabelText); ctx.textAlign = "left"; ctx.fillText(fmtP(G.py(my)), PX1 + 8, my); }
    if (mx >= PX0 && mx <= PX1 && my >= PY0 && G.N) { const ci = Math.round(G.ix(mx)), cx = x(ci), t = G.tOf(ci), lab = `${NYD.format(t)}  ${hm(t)}`, w = ctx.measureText(lab).width + 16; ctx.fillStyle = rgba(S.crossLabel); rr(cx - w / 2, PY1 + 3, w, TS - 6, 3); ctx.fill(); ctx.fillStyle = rgba(S.crossLabelText); ctx.textAlign = "center"; ctx.fillText(lab, cx, PY1 + TS / 2); }
  }
  if (S.cvd) drawCvd(G); else drawInds(G, true); if (S.ladder && !S.panel) drawLadder(G); if (S.ladder && S.panel) drawPanelLadder(); if (S.caption) drawCaption(G);
  ctx.textAlign = "left";
  const hint = D.hist ? `Loading history… ${D.hist.tot ? Math.min(99, Math.floor(100 * D.hist.n / D.hist.tot)) + "%" : ""}` : busy() && INQ.length > 3 ? "Catching up…" : G.N ? "" : status === "on" ? "Connected - waiting for trades (press Play in NinjaTrader Playback)." : "Waiting for NinjaTrader FlowBridge on " + S.url + " …";
  if (hint !== hintTxt) { hintTxt = hint; $("#hint").textContent = hint; }
  if (full || now - uiT >= 16) { uiT = now; uiPend = false; legend(G); panel(); dtb(); clock(); } else uiPend = true;
  const sb = $("#sym"); if (sb._t !== D.sym) { sb._t = D.sym; sb.title = `${D.sym} - ${D.src || "no data"}`; }
}
// ------------------------------------------------------------------ footprint (bid x ask per price inside each bar)
// Each 1-minute bar already keeps volume per tick split by side (b.lv: tick -> [at bid, at ask]); a footprint bar merges
// those for its time frame. Wide bars show "bid x ask" numbers, narrow bars a heat cell. POC row outlined, delta per bar
// underneath, diagonal imbalances (ask at p vs bid one tick lower, >= fpImb : 1) in bold side colour.
const FP_RAMPS = { thermal: ["#0b1026", "#2b1b6b", "#7a1fa2", "#d1366b", "#f9844a", "#ffe066"], fire: ["#120400", "#4a0d00", "#9c2700", "#e05a00", "#ffae00", "#fff2a8"],
  aurora: ["#04121a", "#0b3d4f", "#11727a", "#23a986", "#8ee07c", "#e9ff9c"], grey: ["#101010", "#2a2a2a", "#4a4a4a", "#777777", "#aaaaaa", "#eeeeee"] };
let fpCache = { ver: -1, tf: 0, M: new Map() };
function fpOf(bar) {
  if (fpCache.tf !== S.tf) fpCache = { ver: D.ver, tf: S.tf, M: new Map() };
  else if (fpCache.ver !== D.ver) {
    const from = changedFrom(fpCache.ver), ms = S.tf * 60000;
    if (from === -Infinity) fpCache.M = new Map(); else if (from !== Infinity) { const t = Math.floor(from / ms) * ms; for (const k of fpCache.M.keys()) if (k >= t) fpCache.M.delete(k); }
    fpCache.ver = D.ver;
  }
  let f = fpCache.M.get(bar.t); if (f) return f;
  const lv = new Map(), end = bar.t + S.tf * 60000; let dl = 0, vol = 0;
  for (let k = bar.t; k < end; k += 60000) { const b = D.bars.get(k); if (!b) continue; for (const [t, [bi, as]] of b.lv) { const L = lv.get(t) || [0, 0]; L[0] += bi; L[1] += as; lv.set(t, L); dl += as - bi; vol += bi + as; } }
  let poc = null, pv = -1, mx = 1; for (const [t, [bi, as]] of lv) { if (bi + as > pv) { pv = bi + as; poc = t; } mx = Math.max(mx, bi + as); }
  f = { lv, dl, vol, poc, mx }; fpCache.M.set(bar.t, f); return f;
}
const ramp = (r, q) => { const R = FP_RAMPS[r] || FP_RAMPS.thermal, z = Math.max(0, Math.min(1, q)) * (R.length - 1), i = Math.min(R.length - 2, Math.floor(z)); return mix(R[i] + "ff", R[i + 1] + "ff", z - i); };
const kfmt = (v) => (v >= 1000 ? (v / 1000).toFixed(v >= 10000 ? 0 : 1) + "k" : String(Math.round(v)));
function drawFootprint(G) {
  // 22 Dec 2026 redesign. Each candle becomes a column of price rows: sold at bid grows LEFT from the middle, bought at ask grows
  // RIGHT, both against the biggest single side in that candle, so the strong rows stand out at a glance. Bold colour = diagonal
  // imbalance (ask at p >= ratio x bid one tick lower, and the mirror); 3+ in a row = stacked, marked with a bar on the outer
  // edge. Accent box = the candle's POC; the thin line on the left = its 70 % value area; open -> close drawn on the left edge.
  const { A, x, y, i0, i1 } = G, tickH = Math.abs(y(0) - y(D.tick)), cw = Math.max(2, V.barW - 2);
  const grp = cw >= 54 ? Math.max(1, Math.ceil(12 / Math.max(tickH, 0.01))) : Math.max(1, Math.ceil(2 / Math.max(tickH, 0.01))), rowH = tickH * grp, text = cw >= 54 && rowH >= 9;
  const fs = Math.min(11, Math.max(8, rowH - 2)), mode = S.fpMode || "profile";
  ctx.textBaseline = "middle";
  for (let i = G.d0 ?? i0; i <= (G.d1 ?? i1); i++) {
    const b = A[i], f0 = fpOf(b); if (!f0.lv.size) { candleAt(G, i); continue; } const xc = x(i), lx = Math.round(xc - cw / 2), half = cw / 2 - 1;
    const lv = new Map(); for (const [t, [bi, as]] of f0.lv) { const g = Math.floor(t / grp), L = lv.get(g) || [0, 0]; L[0] += bi; L[1] += as; lv.set(g, L); }
    const ks = [...lv.keys()].sort((p, q) => p - q); let mxS = 1, mxT = 1, poc = ks[0], pv = -1, tot = 0;
    for (const g of ks) { const [bi, as] = lv.get(g); mxS = Math.max(mxS, bi, as); mxT = Math.max(mxT, bi + as); tot += bi + as; if (bi + as > pv) { pv = bi + as; poc = g; } }
    // value area of this candle (70 %), grown from the POC toward the bigger neighbour
    let va0 = ks.indexOf(poc), va1 = va0, acc = pv; while (acc < 0.7 * tot && (va0 > 0 || va1 < ks.length - 1)) { const up = va1 < ks.length - 1 ? lv.get(ks[va1 + 1])[0] + lv.get(ks[va1 + 1])[1] : -1, dn = va0 > 0 ? lv.get(ks[va0 - 1])[0] + lv.get(ks[va0 - 1])[1] : -1; if (up >= dn) { va1++; acc += up; } else { va0--; acc += dn; } }
    const imb = ks.map((g) => { const [bi, as] = lv.get(g), dn = lv.get(g - 1), up = lv.get(g + 1); return [up && bi >= S.fpImb * Math.max(1, up[1]) && bi >= 5, dn && as >= S.fpImb * Math.max(1, dn[0]) && as >= 5]; });
    const yTop = y((ks[ks.length - 1] * grp + grp) * D.tick - D.tick / 2), yBot = y(ks[0] * grp * D.tick - D.tick / 2);
    ctx.fillStyle = rgba(withA(S.uiText, 0.035)); ctx.fillRect(lx, Math.round(yTop), cw, Math.max(1, Math.round(yBot - yTop)));
    ks.forEach((g, j) => {
      const [bi, as] = lv.get(g), p = (g * grp + (grp - 1) / 2) * D.tick, yy = y(p), top = Math.round(yy - rowH / 2), h = Math.max(1, Math.round(rowH) - (rowH > 4 ? 1 : 0)), [iB, iA] = imb[j];
      if (mode === "profile") {
        const wb = half * bi / mxS, wa = half * as / mxS;
        ctx.fillStyle = rgba(withA(S.bidColor, iB ? 0.9 : 0.32)); ctx.fillRect(xc - wb, top, wb, h);
        ctx.fillStyle = rgba(withA(S.askColor, iA ? 0.9 : 0.32)); ctx.fillRect(xc, top, wa, h);
      } else if (mode === "delta") { const d = as - bi; ctx.fillStyle = rgba(withA(d >= 0 ? S.askColor : S.bidColor, 0.15 + 0.75 * Math.min(1, Math.abs(d) / Math.max(1, mxT * 0.6)))); ctx.fillRect(lx, top, cw, h); }
      else { ctx.fillStyle = rgba(withA(ramp(S.fpRamp, Math.sqrt((bi + as) / mxT)), text ? 0.35 : 0.95)); ctx.fillRect(lx, top, cw, h); }
      if (g === poc) { ctx.strokeStyle = rgba(S.accent); ctx.lineWidth = 1; ctx.strokeRect(lx + 0.5, top + 0.5, cw - 1, h - 1); }
      if (text) {
        ctx.font = `${iB ? 700 : 500} ${fs}px ${MONOF}`; ctx.textAlign = "right"; ctx.fillStyle = rgba(iB && mode !== "profile" ? S.bidColor : S.uiText); ctx.fillText(kfmt(bi), xc - 3, yy);
        ctx.font = `${iA ? 700 : 500} ${fs}px ${MONOF}`; ctx.textAlign = "left"; ctx.fillStyle = rgba(iA && mode !== "profile" ? S.askColor : S.uiText); ctx.fillText(kfmt(as), xc + 3, yy);
      }
    });
    // stacked imbalances: 3 or more rows in a row on one side
    for (const side of [0, 1]) { let run = 0; for (let j = 0; j <= ks.length; j++) { const on = j < ks.length && imb[j][side]; if (on) { run++; continue; } if (run >= 3) { const a0 = ks[j - run], a1 = ks[j - 1], ya = y((a1 * grp + grp) * D.tick - D.tick / 2), yb = y(a0 * grp * D.tick - D.tick / 2);
      ctx.fillStyle = rgba(side ? S.askColor : S.bidColor); ctx.fillRect(side ? lx + cw - 2 : lx, Math.round(ya), 2, Math.max(2, Math.round(yb - ya))); } run = 0; } }
    // value area on the left edge, open -> close beside it
    const vaT = y((ks[va1] * grp + grp) * D.tick - D.tick / 2), vaB = y(ks[va0] * grp * D.tick - D.tick / 2); ctx.fillStyle = rgba(withA(S.uiText2, 0.8)); ctx.fillRect(lx - 3, Math.round(vaT), 1, Math.max(1, Math.round(vaB - vaT)));
    const up = b.c >= b.o; ctx.strokeStyle = rgba(up ? S.wickUp : S.wickDn); ctx.lineWidth = 2; line(lx - 1, y(b.o), lx - 1, y(b.c)); ctx.lineWidth = 1;
    if (S.fpDelta) { const yy = G.PY1 - 22, dl = f0.dl; ctx.textAlign = "center"; ctx.font = `600 10px ${MONOF}`; ctx.fillStyle = rgba(dl >= 0 ? S.askColor : S.bidColor);
      if (cw >= 26) { ctx.fillText((dl > 0 ? "+" : dl < 0 ? "-" : "") + kfmt(Math.abs(dl)), xc, yy); ctx.fillStyle = rgba(S.uiText2); ctx.font = `10px ${MONOF}`; ctx.fillText(kfmt(f0.vol), xc, yy + 12); }
      else { ctx.fillRect(lx, yy - 3, cw, 6); } }
  }
  ctx.textAlign = "left";
}

// ------------------------------------------------------------------ CVD pane, price ladder, panel caption
// CVD: cumulative (ask - bid) volume, reset at 18:00 NY each session; one step per bar, zero line, last value on the axis.
let cvdCache = { ver: -1, tf: 0, C: [] };
function cvdOf(A) {
  if (cvdCache.ver === D.ver && cvdCache.tf === S.tf && cvdCache.C.length === A.length) return cvdCache.C;
  let i0 = 0; const ms = S.tf * 60000;
  if (cvdCache.tf === S.tf) { const from = changedFrom(cvdCache.ver); if (from === Infinity) i0 = cvdCache.C.length; else if (from !== -Infinity) { const t = Math.floor(from / ms) * ms; let lo = 0, hi = A.length; while (lo < hi) { const m = (lo + hi) >> 1; if (A[m].t < t) lo = m + 1; else hi = m; } i0 = lo; } }
  i0 = Math.min(i0, cvdCache.C.length, A.length); const C = i0 ? cvdCache.C : []; C.length = A.length;
  let run = i0 ? C[i0 - 1] : 0, ss = i0 ? sessStart(A[i0 - 1].t) : null;
  for (let i = i0; i < A.length; i++) { const s0 = sessStart(A[i].t); if (s0 !== ss) { ss = s0; run = 0; } run += fpOf(A[i]).dl; C[i] = run; }
  cvdCache = { ver: D.ver, tf: S.tf, C }; return C;
}
function drawCvd(G) {
  const { A, x, i0, i1, PX0, PX1 } = G, top = G.PY1 + TS, bot = top + CH - 6; if (!A.length) return;
  const C = cvdOf(A); let lo = Infinity, hi = -Infinity; for (let i = i0; i <= i1; i++) { const v0 = C[i] - fpOf(A[i]).dl; lo = Math.min(lo, C[i], v0); hi = Math.max(hi, C[i], v0); } if (!isFinite(lo)) { lo = -1; hi = 1; }
  if (hi - lo < 1) { hi += 1; lo -= 1; } const pad = (hi - lo) * 0.08; lo -= pad; hi += pad; const yy = (v) => top + 6 + (hi - v) / (hi - lo) * (bot - top - 6);
  ctx.save(); ctx.strokeStyle = rgba(S.scaleLine); ctx.lineWidth = 1; line(PX0, top + 0.5, PX1 + PS, top + 0.5); ctx.beginPath(); ctx.rect(PX0, top, PX1 - PX0, CH); ctx.clip();
  if (lo < 0 && hi > 0) { const z = Math.round(yy(0)) + 0.5; ctx.setLineDash([2, 3]); ctx.strokeStyle = rgba(withA(S.uiText2, 0.5)); line(PX0, z, PX1, z); ctx.setLineDash([]); }
  const bw = Math.max(1, Math.round(V.barW * 0.72));
  for (let i = i0; i <= i1; i++) { const d = fpOf(A[i]).dl, v = C[i], v0 = v - d, a = yy(Math.max(v, v0)), b = yy(Math.min(v, v0)); ctx.fillStyle = rgba(withA(d >= 0 ? S.askColor : S.bidColor, 0.85)); ctx.fillRect(Math.round(x(i) - bw / 2), Math.round(a), bw, Math.max(1, Math.round(b - a))); }
  ctx.restore();
  const last = C[A.length - 1] ?? 0; ctx.font = `600 10.5px ${MONOF}`; ctx.textBaseline = "middle"; ctx.textAlign = "left";
  ctx.fillStyle = rgba(withA(S.uiGlass, 0.9)); ctx.fillRect(PX0 + 4, top + 4, ctx.measureText("CVD · SESSION").width + 12, 16); ctx.fillStyle = rgba(withA(S.uiText2, 0.95)); ctx.fillText("CVD · SESSION", PX0 + 10, top + 12);
  const ly = Math.max(top + 10, Math.min(bot, yy(last))), col = last >= 0 ? S.askColor : S.bidColor; ctx.fillStyle = rgba(col); rr(PX1 + 1, ly - 9, PS - 3, 18, 3); ctx.fill();
  ctx.fillStyle = rgba(onColor(col)); ctx.fillText((last > 0 ? "+" : last < 0 ? "-" : "") + kfmt(Math.abs(last)), PX1 + 8, ly);
}
// Ladder: one row per price (grouped so rows stay >= 12 px). Sold at bid grows left, bought at ask grows right, both for
// this session; resting book size on the outer edges when the bridge sends depth. Last price row lit, POC marked.
let ladCache = { ver: -1, ss: 0, last: null, M: null };
function ladderParts() {
  const last = D.keys[D.keys.length - 1]; if (last == null) return [new Map()]; const ss = sessStart(last);
  // finished minutes are summed 4x a second (slow version); the live minute is added on every draw, so the ladder moves with each trade
  const add = (M, b) => { for (const [t, [bi, as]] of b.lv) { const L = M.get(t) || [0, 0]; L[0] += bi; L[1] += as; M.set(t, L); } };
  if (!(ladCache.ver === D.hv && ladCache.ss === ss)) {
    const M = new Map(); for (let j = D.keys.length - 2; j >= 0 && D.keys[j] >= ss; j--) add(M, D.bars.get(D.keys[j]));
    ladCache = { ver: D.hv, ss, last, M };
  } else if (ladCache.last !== last) {                       // a new minute started: fold in only the minutes that just finished
    for (let j = D.keys.length - 2; j >= 0 && D.keys[j] >= ladCache.last; j--) add(ladCache.M, D.bars.get(D.keys[j]));
    ladCache.last = last;
  }
  const lb = D.bars.get(last); return lb && lb.lv.size ? [ladCache.M, lb.lv] : [ladCache.M];
}
function ladderVol() {                                       // one merged map (tests); the ladder itself reads the parts without copying
  const P = ladderParts(); if (P.length === 1) return P[0];
  const out = new Map(P[0]); for (const [t, [bi, as]] of P[1]) { const L = out.get(t); out.set(t, L ? [L[0] + bi, L[1] + as] : [bi, as]); }
  return out;
}
// the ladder inside the trading panel (28 Dec 2026): one row per tick around the last price, sold at bid grows left, bought at
// ask grows right (this session), resting book on the outer edges when the bridge sends depth, price in the middle.
function drawPanelLadder() {
  const c = document.getElementById("tplad"); if (!c || !D.tick || D.last == null) return;
  const dpr = window.devicePixelRatio || 1, W = c.clientWidth, H = c.clientHeight; if (W < 40 || H < 40) return;
  if (c.width !== Math.round(W * dpr) || c.height !== Math.round(H * dpr)) { c.width = Math.round(W * dpr); c.height = Math.round(H * dpr); }
  const g = c.getContext("2d"); g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, W, H);
  const rowH = 17, n = Math.max(3, Math.floor(H / rowH)), mid = Math.floor(n / 2), lastT = Math.round(D.last / D.tick), y0 = Math.round((H - n * rowH) / 2);
  const rows = new Map(); for (const vol of ladderParts()) for (const [t, [bi, as]] of vol) { const L = rows.get(t) || [0, 0, 0, 0]; L[0] += bi; L[1] += as; rows.set(t, L); }
  for (const [side, k] of [["b", 2], ["a", 3]]) for (const [, [p, sz]] of D.book[side]) { const t = Math.round(p / D.tick), L = rows.get(t) || [0, 0, 0, 0]; L[k] += sz; rows.set(t, L); }
  let mx = 1, mb = 1, poc = null, pv = -1; for (let r = 0; r < n; r++) { const L = rows.get(lastT + mid - r); if (!L) continue; mx = Math.max(mx, L[0], L[1]); mb = Math.max(mb, L[2], L[3]); if (L[0] + L[1] > pv) { pv = L[0] + L[1]; poc = lastT + mid - r; } }
  const depth = D.book.a.size + D.book.b.size > 0, dW = depth ? 34 : 0, pw = 62, cx = W / 2, half = cx - pw / 2 - dW - 2;
  g.textBaseline = "middle"; const F = (w, s) => `${w} ${s}px Inter, system-ui, sans-serif`;
  for (let r = 0; r < n; r++) {
    const t = lastT + mid - r, L = rows.get(t), y = y0 + r * rowH, yc = y + rowH / 2, last = t === lastT;
    if (last) { g.fillStyle = rgba(withA(S.accent, 0.18)); rr2(g, 1, y + 1, W - 2, rowH - 2, 5); g.fill(); }
    else if (r % 2) { g.fillStyle = "rgba(255,255,255,.022)"; g.fillRect(0, y, W, rowH); }
    if (L) {
      const wb = half * L[0] / mx, wa = half * L[1] / mx;
      g.fillStyle = rgba(withA(S.bidColor, 0.42)); g.fillRect(cx - pw / 2 - 2 - wb, y + 2, wb, rowH - 4);
      g.fillStyle = rgba(withA(S.askColor, 0.42)); g.fillRect(cx + pw / 2 + 2, y + 2, wa, rowH - 4);
      g.font = F(500, 10.5); g.fillStyle = "rgba(255,255,255,.78)";
      if (L[0]) { g.textAlign = "right"; g.fillText(kfmt(L[0]), cx - pw / 2 - 5, yc); } if (L[1]) { g.textAlign = "left"; g.fillText(kfmt(L[1]), cx + pw / 2 + 5, yc); }
      if (depth) { if (L[2]) { g.fillStyle = rgba(withA(S.bidColor, 0.2 + 0.55 * L[2] / mb)); g.fillRect(1, y + 2, dW - 4, rowH - 4); g.fillStyle = "rgba(255,255,255,.85)"; g.textAlign = "left"; g.fillText(kfmt(L[2]), 4, yc); }
        if (L[3]) { g.fillStyle = rgba(withA(S.askColor, 0.2 + 0.55 * L[3] / mb)); g.fillRect(W - dW + 3, y + 2, dW - 4, rowH - 4); g.fillStyle = "rgba(255,255,255,.85)"; g.textAlign = "right"; g.fillText(kfmt(L[3]), W - 4, yc); } }
      if (t === poc) { g.strokeStyle = rgba(withA(S.accent, 0.9)); g.lineWidth = 1; rr2(g, cx - pw / 2 + 0.5, y + 1.5, pw - 1, rowH - 3, 4); g.stroke(); }
    }
    g.font = F(last ? 700 : 500, 11); g.textAlign = "center"; g.fillStyle = last ? "#fff" : "rgba(255,255,255,.55)"; g.fillText(fmtP(t * D.tick), cx, yc + 0.5);
  }
}
function rr2(g, x, y, w, h, r) { g.beginPath(); g.moveTo(x + r, y); g.arcTo(x + w, y, x + w, y + h, r); g.arcTo(x + w, y + h, x, y + h, r); g.arcTo(x, y + h, x, y, r); g.arcTo(x, y, x + w, y, r); g.closePath(); }
function drawLadder(G) {
  const X0 = G.PX1 + PS, X1 = X0 + LW, top = G.PY0, bot = G.PY1, tickH = Math.abs(G.y(0) - G.y(D.tick)), grp = Math.max(1, Math.ceil(12 / Math.max(tickH, 0.01))), rowH = tickH * grp;
  ctx.save(); ctx.fillStyle = rgba(withA(S.uiGlass, 1)); ctx.fillRect(X0, top - 1, LW, bot - top + 1); ctx.strokeStyle = rgba(S.scaleLine); line(X0 + 0.5, top, X0 + 0.5, bot);
  ctx.beginPath(); ctx.rect(X0, top, LW, bot - top); ctx.clip();
  const rows = new Map(); for (const vol of ladderParts()) for (const [t, [bi, as]] of vol) { const g = Math.floor(t / grp), L = rows.get(g) || [0, 0, 0, 0]; L[0] += bi; L[1] += as; rows.set(g, L); }
  const bk = (side, k) => { for (const [, [p, s]] of D.book[side]) { const g = Math.floor(Math.round(p / D.tick) / grp), L = rows.get(g) || [0, 0, 0, 0]; L[k] += s; rows.set(g, L); } };
  bk("b", 2); bk("a", 3);
  const g0 = Math.floor(Math.round(G.py(bot) / D.tick) / grp), g1 = Math.ceil(Math.round(G.py(top) / D.tick) / grp);
  let mx = 1, mb = 1, poc = null, pv = -1; for (let g = g0; g <= g1; g++) { const L = rows.get(g); if (!L) continue; mx = Math.max(mx, L[0], L[1]); mb = Math.max(mb, L[2], L[3]); if (L[0] + L[1] > pv) { pv = L[0] + L[1]; poc = g; } }
  const lastG = D.last != null ? Math.floor(Math.round(D.last / D.tick) / grp) : null, cx = X0 + LW / 2, half = LW / 2 - 4, depth = D.book.a.size + D.book.b.size > 0, dW = depth ? 30 : 0;
  ctx.font = `${Math.min(10.5, Math.max(8, rowH - 3))}px ${MONOF}`; ctx.textBaseline = "middle";
  for (let g = g0; g <= g1; g++) {
    const L = rows.get(g), p = (g * grp + (grp - 1) / 2) * D.tick, yy = G.y(p), y0 = Math.round(yy - rowH / 2), h = Math.max(1, Math.round(rowH) - 1);
    if (g === lastG) { ctx.fillStyle = rgba(withA(S.accent, 0.16)); ctx.fillRect(X0 + 1, y0, LW - 1, h); }
    if (!L) continue;
    const wb = (half - dW) * L[0] / mx, wa = (half - dW) * L[1] / mx;
    ctx.fillStyle = rgba(withA(S.bidColor, 0.55)); ctx.fillRect(cx - wb, y0, wb, h); ctx.fillStyle = rgba(withA(S.askColor, 0.55)); ctx.fillRect(cx, y0, wa, h);
    if (g === poc) { ctx.strokeStyle = rgba(S.accent); ctx.strokeRect(X0 + 2.5, y0 + 0.5, LW - 5, h - 1); }
    if (depth) { if (L[2]) { ctx.fillStyle = rgba(withA(S.bidColor, 0.25 + 0.6 * L[2] / mb)); ctx.fillRect(X0 + 3, y0, dW - 4, h); } if (L[3]) { ctx.fillStyle = rgba(withA(S.askColor, 0.25 + 0.6 * L[3] / mb)); ctx.fillRect(X1 - dW + 1, y0, dW - 4, h); } }
    if (rowH >= 10) { const imbA = L[1] >= S.fpImb * Math.max(1, L[0]) && L[1] >= 20, imbB = L[0] >= S.fpImb * Math.max(1, L[1]) && L[0] >= 20;
      ctx.textAlign = "right"; ctx.fillStyle = rgba(imbB ? S.bidColor : withA(S.uiText, 0.85)); ctx.fillText(kfmt(L[0]), cx - 3, yy);
      ctx.textAlign = "left"; ctx.fillStyle = rgba(imbA ? S.askColor : withA(S.uiText, 0.85)); ctx.fillText(kfmt(L[1]), cx + 3, yy);
      if (depth) { ctx.fillStyle = rgba(S.uiText2); if (L[2]) { ctx.textAlign = "left"; ctx.fillText(kfmt(L[2]), X0 + 5, yy); } if (L[3]) { ctx.textAlign = "right"; ctx.fillText(kfmt(L[3]), X1 - 5, yy); } } }
  }
  ctx.restore();
  ctx.font = `600 9.5px ${MONOF}`; ctx.fillStyle = rgba(S.uiText2); ctx.textBaseline = "middle"; ctx.textAlign = "center";
  ctx.fillText(depth ? "BID · SOLD │ BOUGHT · ASK" : "SOLD │ BOUGHT · SESSION", X0 + LW / 2, bot + TS / 2);
}
// caption: what this pane is, in one quiet uppercase line (symbol · exchange · time frame · what is on)
function drawCaption(G) {
  const on = [S.fp && "BID × ASK PER PRICE", S.fp && S.fpDelta && "DELTA", S.dvp && "PROFILE", S.vwap && "VWAP", S.bt && "BIG TRADES", S.cvd && "CVD", S.ladder && "LADDER"].filter(Boolean);
  const txt = [String(D.sym || "—").toUpperCase(), "CME FUTURES", S.tf + "M", ...on].join("  ·  ");
  ctx.font = `500 10px ${MONOF}`; ctx.textAlign = "right"; ctx.textBaseline = "middle"; ctx.fillStyle = rgba(withA(S.uiText2, 0.75)); ctx.fillText(txt, G.PX1 - 10, S.cvd ? G.PY1 + TS + 12 : G.PY1 - (S.fp && S.fpDelta ? 44 : 12));
}

// a quiet symbol watermark in the middle of the chart
function drawWatermark(G) {
  ctx.save(); ctx.fillStyle = rgba(withA(S.uiText, 0.035)); ctx.textAlign = "center"; ctx.textBaseline = "middle";
  const size = Math.max(28, Math.min(110, G.PW / 9)); ctx.font = `700 ${size}px ${MONOF}`; ctx.fillText(String(D.sym || "").split(" ")[0], (G.PX0 + G.PX1) / 2, (G.PY0 + G.PY1) / 2 - size * 0.25);
  ctx.font = `500 ${size * 0.22}px ${MONOF}`; ctx.fillText(`${S.tf < 60 ? S.tf + "m" : S.tf / 60 + "h"}  ·  FLOW`, (G.PX0 + G.PX1) / 2, (G.PY0 + G.PY1) / 2 + size * 0.45); ctx.restore();
}
// thin markers where the session (18:00) and the regular session (09:30) open, with a tiny tag
function drawSessions(G) {
  if (!G.N || S.tf >= 240) return; ctx.save(); ctx.setLineDash([2, 4]); ctx.font = `500 9.5px ${MONOF}`; ctx.textAlign = "left"; ctx.textBaseline = "top";
  for (let i = Math.max(1, G.i0); i <= G.i1; i++) {
    const t = G.A[i].t, m = nyMin(t), mp = nyMin(G.A[i - 1].t), cross = (k) => (m >= k && (mp < k || mp > m)) || (k === 1080 && m >= 1080 && mp < 1080);
    const tag = cross(570) ? "RTH" : cross(1080) ? "GLOBEX" : null; if (!tag) continue;
    const X = Math.round(G.x(i) - V.barW / 2) + 0.5; ctx.strokeStyle = rgba(withA(S.uiText, tag === "RTH" ? 0.16 : 0.09)); line(X, G.PY0, X, G.PY1);
    ctx.fillStyle = rgba(withA(S.uiText2, 0.7)); ctx.fillText(tag, X + 4, G.PY0 + 4);
  }
  ctx.restore();
}
// volume bars along the bottom (14 % of the chart), up / down tinted, very low contrast
function drawVolume(G) {
  let mx = 0; for (let i = G.i0; i <= G.i1; i++) mx = Math.max(mx, G.A[i].v); if (!mx) return;
  const h = G.PH * 0.1, bw = Math.max(1, Math.round(V.barW * 0.72));
  for (let i = G.d0 ?? G.i0; i <= (G.d1 ?? G.i1); i++) { const b = G.A[i], hh = Math.max(1, (b.v / mx) * h), X = Math.round(G.x(i) - bw / 2); ctx.fillStyle = rgba(withA(b.c >= b.o ? S.upLabel : S.dnLabel, (S.volOp ?? 30) / 100)); ctx.fillRect(X, G.PY1 - hh, bw, hh); }
}
function timeLabels(G) {
  const out = []; if (!G.N) return out; const minPx = 80, every = [1, 2, 5, 10, 15, 30, 60, 120, 240, 360, 720, 1440].find((m) => (m / S.tf) * V.barW >= minPx) || 1440;
  let lastDay = null;
  for (let i = G.i0; i <= G.i1; i++) { const t = G.A[i].t, m = nyMin(t), day = NYD.format(t), nd = lastDay && day !== lastDay; if (m % every === 0 || nd) { const xx = G.x(i); if (!out.length || xx - out[out.length - 1][0] > minPx * 0.8) out.push([xx, nd ? day : hm(t)]); } lastDay = day; }
  return out;
}
let BIGS = [], BIGS_BASE = []; window.__bigs = () => BIGS.map(([x, y, r, g]) => [x, y, r, g.ts, g.s, g.p]);
function drawBigs(G) {
  // 22 Dec 2026 fix: a bubble's size depends ONLY on its contracts (square root, from Filter min to "biggest bubble"), never on
  // the zoom or on which other bubbles are on screen - before, both changed the sizes as you zoomed or scrolled.
  BIGS = []; if (!G.N) return; const t0 = G.tOf(G.d0 ?? G.i0), t1 = G.tOf(G.d1 ?? G.i1) + G.tfms;
  const Bg = D.bigs; let lo = 0, hi = Bg.length; while (lo < hi) { const m = (lo + hi) >> 1; if (Bg[m].ts < t0) lo = m + 1; else hi = m; }
  let vis = []; for (let j = lo; j < Bg.length && Bg[j].ts < t1; j++) { const g = Bg[j]; if (g.s >= S.filterMin && (!S.filterMax || g.s <= S.filterMax)) vis.push(g); }
  if (vis.length > 2500) { vis.sort((a, b) => b.s - a.s); vis = vis.slice(0, 2500); }   // zoomed far out: the biggest only
  const cap = Math.max(S.filterMin + 1, S.btCap || 300), rMin = S.btMinR || 5, rMax = Math.max(rMin, S.btMaxR || 24);
  vis.sort((a, b) => a.s - b.s);                                   // the big ones drawn last, on top
  const labels = [];
  for (const g of vis) {
    const f = Math.sqrt(Math.max(0, Math.min(1, (g.s - S.filterMin) / (cap - S.filterMin)))), r = rMin + (rMax - rMin) * f;
    const xx = S.btCenter ? G.x(Math.floor(G.iOf(g.ts) + 1e-9)) : G.x(G.iOf(g.ts) - 0.5), yy = G.y(g.p), col = g.a < 0 ? S.bidColor : S.askColor;
    const bst = S.perf ? "solid" : S.btStyle;
    if (bst === "solid") {                                    // flat disc + soft halo, the number outside (buys above, sells below)
      if (!S.perf) { ctx.fillStyle = rgba(withA(col, 0.13)); ctx.beginPath(); ctx.arc(xx, yy, r + Math.max(2, r * 0.28), 0, 7); ctx.fill(); }
      ctx.fillStyle = rgba(withA(col, 0.92 * alphaOf(col))); ctx.beginPath(); ctx.arc(xx, yy, r, 0, 7); ctx.fill();
      ctx.strokeStyle = "rgba(0,0,0,.55)"; ctx.lineWidth = 1; ctx.stroke();
      if (S.showText) labels.push([g.s, xx, g.a < 0 ? yy + r + 9 : yy - r - 9, Math.round(g.s), col]);
    } else if (bst === "ring") {
      ctx.fillStyle = rgba(withA(col, 0.16 + 0.14 * f)); ctx.beginPath(); ctx.arc(xx, yy, r, 0, 7); ctx.fill();
      ctx.strokeStyle = rgba(col); ctx.lineWidth = Math.max(1.4, Math.min(2.6, r / 6)); ctx.stroke(); ctx.lineWidth = 1;
      if (S.showText && r >= 8) labels.push([g.s, xx, yy, Math.round(g.s), null, r]);
    } else {
      const op = (S.minOp + (S.maxOp - S.minOp) * f) / 100 * alphaOf(col), gr = ctx.createRadialGradient(xx - r * 0.3, yy - r * 0.3, r * 0.1, xx, yy, r);
      gr.addColorStop(0, rgba(withA(col, Math.min(1, op * 1.9)))); gr.addColorStop(1, rgba(withA(col, op * 0.55))); ctx.fillStyle = gr; ctx.beginPath(); ctx.arc(xx, yy, r, 0, 7); ctx.fill();
      ctx.strokeStyle = rgba(withA(col, Math.min(1, 0.3 + 0.5 * f) * alphaOf(col))); ctx.lineWidth = 0.75; ctx.stroke(); ctx.lineWidth = 1;
      if (S.showText && r >= 9) labels.push([g.s, xx, yy, Math.round(g.s), null, r]);
    }
    BIGS.push([xx, yy, r, g]);
  }
  if (labels.length) {                                              // biggest first; a label that would overlap one already drawn is skipped
    labels.sort((a, b) => b[0] - a[0]); const placed = []; ctx.textAlign = "center"; ctx.textBaseline = "middle";
    for (const [, xx, yy, n, col, r] of labels) {
      const fs = col ? 11 : Math.max(8, Math.min(14, r * (n >= 100 ? 0.62 : 0.8))); ctx.font = `700 ${fs}px ${FONTF}`; const w = ctx.measureText(String(n)).width / 2 + 2, h = fs / 2 + 1;
      if (placed.some(([x, y, pw, ph]) => Math.abs(x - xx) < w + pw && Math.abs(y - yy) < h + ph)) continue;
      placed.push([xx, yy, w, h]);
      if (col) { ctx.fillStyle = "rgba(0,0,0,.6)"; ctx.fillText(String(n), xx + 0.6, yy + 0.8); ctx.fillStyle = rgba(col); ctx.fillText(String(n), xx, yy); }
      else { ctx.fillStyle = "rgba(0,0,0,.55)"; ctx.fillText(String(n), xx + 0.6, yy + 1.2); ctx.fillStyle = rgba(S.btText); ctx.fillText(String(n), xx, yy + 0.5); }
    }
  }
  ctx.textAlign = "left";
}
let vwC = { ver: -1, key: "", pts: new Map(), bd: new Map(), st: new Map() };
function vwapSeries(tfms) {
  // running sums after every minute are kept (st), so a live trade redoes only its own minute, not the whole session
  const key = [S.vwapSess, !!S.vwapBands, tfms].join("|"), K = D.keys, rth = S.vwapSess === "RTH";
  if (vwC.key === key && vwC.ver === D.ver) return vwC;
  const skip = (k) => rth && !inRth(k), sk = (k) => (rth ? nyDay(k) : sessStart(k));
  const from = vwC.key === key ? changedFrom(vwC.ver) : -Infinity; let j = K.length, z = [null, 0, 0, 0, 0, 0];
  if (from !== Infinity && from !== -Infinity) { j = lowerBound(K, from); if (j > 0) { const prev = vwC.st.get(K[j - 1]); if (prev) z = prev.slice(); else j = -1; } }
  if (from === -Infinity || j < 0) { vwC = { ver: D.ver, key, pts: new Map(), bd: new Map(), st: new Map() }; j = 0; z = [null, 0, 0, 0, 0, 0]; }
  let [ss, pv, v, sw, swp, swp2] = z;
  for (; j < K.length; j++) {
    const k = K[j];
    if (!skip(k)) {
      const s0 = sk(k); if (s0 !== ss) { ss = s0; pv = 0; v = 0; sw = 0; swp = 0; swp2 = 0; }
      const b = D.bars.get(k); pv += b.pv; v += b.v; const tk = Math.floor(k / tfms) * tfms; if (v) vwC.pts.set(tk, [pv / v, ss]);
      if (S.vwapBands) { for (const [t, [bi, as]] of b.lv) { const q = bi + as, pr = t * D.tick; sw += q; swp += q * pr; swp2 += q * pr * pr; } if (sw) { const m = swp / sw; vwC.bd.set(tk, [m, Math.sqrt(Math.max(0, swp2 / sw - m * m)), ss]); } }
    }
    vwC.st.set(k, [ss, pv, v, sw, swp, swp2]);
  }
  vwC.ver = D.ver; return vwC;
}
function drawVwap(G) {
  const VW = vwapSeries(G.tfms), pts = VW.pts;
  ctx.strokeStyle = rgba(S.vwapColor); ctx.setLineDash([5, 4]); ctx.lineWidth = 1.3; ctx.beginPath(); let prev = null;
  for (let i = G.i0; i <= (G.d1 ?? G.i1); i++) { const e = pts.get(G.A[i].t); if (!e) { prev = null; continue; } const xx = G.x(i), yy = G.y(e[0]); if (prev === e[1]) ctx.lineTo(xx, yy); else ctx.moveTo(xx, yy); prev = e[1]; }
  ctx.stroke(); ctx.setLineDash([]); ctx.lineWidth = 1;
  if (S.vwapBands) {                                               // volume-weighted standard deviation bands, same session reset
    const bd = VW.bd;
    for (const n of [1, 2]) for (const sg of [1, -1]) { ctx.strokeStyle = rgba(withA(S.vwapColor, n === 1 ? 0.55 : 0.35)); ctx.beginPath(); let pr = null;
      for (let i = G.i0; i <= (G.d1 ?? G.i1); i++) { const e = bd.get(G.A[i].t); if (!e) { pr = null; continue; } const xx = G.x(i), yy = G.y(e[0] + sg * n * e[1]); if (pr === e[2]) ctx.lineTo(xx, yy); else ctx.moveTo(xx, yy); pr = e[2]; } ctx.stroke(); }
  }
}
const fresh = () => { D.hv = D.ver; };
window.__flow = { D, S, geo: () => geo(), profileOf: (...a) => profileOf(...a), inds: () => (fresh(), indResults(bars())), avp: () => (fresh(), avpCompute()), ladderVol: () => (fresh(), ladderVol()), fpOf: (b) => fpOf(b), bars: () => bars(),
  feed: (txt) => INQ.push(txt), busy: () => busy(), vwap: () => vwapSeries(S.tf * 60000), cvd: () => cvdOf(bars()), msgs: (a) => onMsgs(a), setDR: (a) => { DR = a; dirty = true; } }; window.__dr = () => DR;            // hooks for the self-tests            // read-only hook for the self-tests
// profile drawing: rows grouped so each row is >= ~2.5 px; edges of the range always visible (brackets), handles when selected
function drawProfile(G, r, daily, selected, creating) { return drawProfile2(G, r, daily, selected, creating); }
// Deepcharts-style profile: exact 1-tick rows (VA / POC never depend on zoom), solid colours, volume to the right of the
// start candle, delta to the left of it, POC / VAH / VAL / VWAP lines to the end of the range, a thin box from the
// range's low to its high with corner + edge handles when selected or while drawing. No shading over the range.
function vpWarn(G, txt, x, y, xr) {                          // part of a drawn range has no volume per price: say so next to it
  if (D.hist || !D.keys.length || xr < G.PX0 || x > G.PX1) return;                                            // history still loading, or the range is off the screen
  ctx.font = `600 11px ${FONTF}`; ctx.textAlign = "left"; ctx.textBaseline = "middle"; const w = ctx.measureText(txt).width + 12;
  const X = Math.max(G.PX0 + 4, Math.min(x, G.PX1 - w - 4)), Y = Math.max(G.PY0 + 52, Math.min(y, G.PY1 - 12));
  ctx.fillStyle = "rgba(245,158,11,.92)"; rr(X, Y - 8, w, 16, 4); ctx.fill(); ctx.fillStyle = "#111"; ctx.fillText(txt, X + 6, Y); (window.__vpWarn ||= []).push(txt); if (window.__vpWarn.length > 20) window.__vpWarn.shift();
}
function drawProfile2(G, r, daily, selected, creating) {
  const T = D.tick, tickPx = Math.abs(G.y(0) - G.y(T));
  const P = profileMemo(r.t1, daily ? r.t2 - 1 : r.t2 + G.tfms - 1, daily && S.dvpSess === "RTH", 1);    // drawn range: first..last candle, both whole
  const xa = daily ? G.x(G.N - 1) + V.barW * 1.5 : G.x(G.iOf(r.t1)), xb = daily ? G.PX1 - 4 : G.x(G.iOf(r.t2));       // edges on the candle centres (wicks)
  const L = Math.min(xa, xb), R = Math.max(xa, xb);
  if (!P) { if (!daily) { ctx.strokeStyle = rgba(S.vpBox); ctx.setLineDash([3, 3]); line(Math.round(L) + 0.5, G.PY0, Math.round(L) + 0.5, G.PY1); line(Math.round(R) + 0.5, G.PY0, Math.round(R) + 0.5, G.PY1); ctx.setLineDash([]); vpWarn(G, "No volume data for this range", L, G.PY0 + 52, R); } return; }
  const pAt = (i) => (P.lo + i) * T, top = G.y(pAt(P.tot.length - 1) + T / 2), bot = G.y(pAt(0) - T / 2);
  if (!daily) { ctx.strokeStyle = rgba(S.vpBox); ctx.lineWidth = 1; ctx.strokeRect(Math.round(L) + 0.5, Math.round(top) + 0.5, Math.round(R - L), Math.round(bot - top)); }
  if (!daily && P.miss) vpWarn(G, P.late ? `Volume missing for ${P.miss} min of this range` : `Volume only from ${nyDay(P.from)} ${NYF.format(P.from)}`, L, top - 12, R);
  const width = daily ? R - L : (R - L) * S.vpWidth / 100, dw = Math.min(70, Math.max(16, width * 0.45)), hRow = Math.max(1, tickPx);
  for (let i = 0; i < P.tot.length; i++) {
    const yT = G.y(pAt(i) + T / 2), inVA = i >= P.val && i <= P.vah;
    if (P.tot[i]) { ctx.fillStyle = rgba(inVA ? S.inColor : S.outColor); ctx.fillRect(L, yT, Math.max(1, (P.tot[i] / P.max) * width), hRow); }
    if (P.del[i] && !daily) { ctx.fillStyle = rgba(P.del[i] > 0 ? S.deltaPos : S.deltaNeg); const w = Math.max(1, (Math.abs(P.del[i]) / P.dmax) * dw); ctx.fillRect(L - w, yT, w, hRow); }
  }
  const hl = (p, c, dash, x0 = L, x1 = R, w = 1) => { ctx.strokeStyle = rgba(c); ctx.lineWidth = w; ctx.setLineDash(dash || []); const Y = Math.round(G.y(p)) + 0.5; line(x0, Y, x1, Y); ctx.setLineDash([]); ctx.lineWidth = 1; };
  const ext = daily ? "off" : (r.ext || S.vpExtend), XR = G.PX1 - 2;                      // extend right: to the live edge, moves with the chart
  hl(pAt(P.vah) + T / 2, S.vaLine, [2, 3], L, ext !== "off" ? XR : R); hl(pAt(P.val) - T / 2, S.vaLine, [2, 3], L, ext !== "off" ? XR : R);
  if (ext !== "off") {
    ctx.font = `600 10px ${FONTF}`; ctx.textAlign = "right"; ctx.textBaseline = "bottom"; ctx.fillStyle = rgba(S.vaLine);
    ctx.fillText(`VAH ${fmtP(pAt(P.vah))}`, XR - 2, G.y(pAt(P.vah) + T / 2) - 2); ctx.textBaseline = "top"; ctx.fillText(`VAL ${fmtP(pAt(P.val))}`, XR - 2, G.y(pAt(P.val) - T / 2) + 2);
    if (ext === "all") { ctx.textBaseline = "bottom"; ctx.fillStyle = rgba(S.pocColor); ctx.fillText(`POC ${fmtP(pAt(P.poc))}`, XR - 2, G.y(pAt(P.poc)) - 2); }
    ctx.textAlign = "left"; ctx.textBaseline = "middle";
  }
  if (P.vwap) hl(P.vwap, S.vwapColor, [2, 3]);
  for (const i of P.valleys) hl(pAt(i), S.valleyColor, [1, 3], L, L + width);
  hl(pAt(P.poc), S.pocColor, null, daily ? L : L - dw, ext === "all" ? XR : R, 1.5);
  const mode = (selected || creating) && !daily ? "full" : S.vpLabelMode;
  if (mode === "full") {
    ctx.font = `600 10.5px ${FONTF}`; ctx.textAlign = "right";
    const tagL = (txt, yy, c, below) => { const w = ctx.measureText(txt).width + 10, X = R - w - 2, Y = below ? yy + 2 : yy - 16; ctx.fillStyle = rgba(withA(c, 0.85)); rr(X, Y, w, 14, 3); ctx.fill(); ctx.fillStyle = "#fff"; ctx.textBaseline = "middle"; ctx.fillText(txt, R - 7, Y + 7); };
    tagL(`Value Area High ${fmtP(pAt(P.vah))}`, G.y(pAt(P.vah) + T / 2), S.vaLine, false); tagL(`Value Area Low ${fmtP(pAt(P.val))}`, G.y(pAt(P.val) - T / 2), S.vaLine, true); tagL(`POC ${fmtP(pAt(P.poc))}`, G.y(pAt(P.poc)), S.pocColor, false);
    ctx.textAlign = "left"; ctx.textBaseline = "middle";
  } else if (mode === "simple") {
    ctx.font = `700 10px ${FONTF}`; ctx.textAlign = "right"; ctx.textBaseline = "bottom"; ctx.fillStyle = rgba(S.slColor); ctx.fillText("Shorts", R - 3, G.y(pAt(P.vah) + T / 2) - 1);
    ctx.textBaseline = "top"; ctx.fillStyle = rgba(S.tpColor); ctx.fillText("Longs", R - 3, G.y(pAt(P.val) - T / 2) + 1); ctx.textAlign = "left"; ctx.textBaseline = "middle";
  }
  if ((selected || creating) && !daily) {
    const pts = [[L, top], [R, top], [L, bot], [R, bot], [(L + R) / 2, top], [(L + R) / 2, bot], [L, (top + bot) / 2], [R, (top + bot) / 2]];
    for (const [px, py] of pts) { ctx.fillStyle = "#ffffff"; ctx.strokeStyle = "rgba(0,0,0,.6)"; ctx.beginPath(); ctx.arc(px, py, 3.5, 0, 7); ctx.fill(); ctx.stroke(); }
    if (creating) { ctx.strokeStyle = "rgba(255,255,255,.35)"; ctx.setLineDash([3, 3]); line(Math.round(L) + 0.5, G.PY0, Math.round(L) + 0.5, G.PY1); line(Math.round(R) + 0.5, G.PY0, Math.round(R) + 0.5, G.PY1); ctx.setLineDash([]); }
  }
}
// Simulated fill, like TradingView: entry = first 1-min bar from t1 that trades through the entry price; then the first
// bar that touches the stop or the target closes it (stop wins inside the same bar, and in the entry bar only the stop
// counts - the order inside a bar is unknown). No exit before the box ends: closed at that bar's close, or still open.
function simPos(d) {
  const K = D.keys; if (!K.length) return null;
  const t0 = Math.floor(d.t1 / 60000) * 60000, tEnd = d.t2; let lo = 0, hi = K.length; while (lo < hi) { const m = (lo + hi) >> 1; if (K[m] < t0) lo = m + 1; else hi = m; }
  let tE = null, last = null;
  for (let j = lo; j < K.length && K[j] <= tEnd; j++) {
    const b = D.bars.get(K[j]); if (b.o == null) continue; last = b;
    const hitS = d.side > 0 ? b.l <= d.sl : b.h >= d.sl, hitT = d.side > 0 ? b.h >= d.tp : b.l <= d.tp;
    if (tE == null) { if (b.l <= d.e && b.h >= d.e) { tE = b.t; if (hitS) return { tE, tX: b.t, px: d.sl, res: "stop" }; } continue; }
    if (hitS) return { tE, tX: b.t, px: d.sl, res: "stop" };
    if (hitT) return { tE, tX: b.t, px: d.tp, res: "target" };
  }
  if (tE == null) return { tE: null, res: "wait" };
  const open = K[K.length - 1] <= tEnd, px = open ? (D.last ?? last.c) : last.c;
  return { tE, tX: open ? K[K.length - 1] : last.t, px, res: open ? "open" : "end" };
}
const usd = (v) => (v < 0 ? "-$" : "$") + Math.abs(Math.round(v));
const SIMTXT = { stop: "Stopped", target: "Target hit", open: "Open", end: "Closed at box end", wait: "Not filled" };
const simLine = (d, c) => { const m = S.posSim ? simPos(d) : null; if (!m) return ""; if (m.tE == null) return "<br>Status <b>Not filled</b>"; const pl = (m.px - d.e) * d.side; return `<br>Status <b>${SIMTXT[m.res]}</b> · ${pl >= 0 ? "+" : ""}${pl.toFixed(2)} pts · ${usd(pl * c.n * (S.exec === "NQ" ? 20 : 2))}`; };
// Position size from risk: contracts = floor(risk $ / (stop points x $ per point)). "Auto" counts in micros and writes every 10 micros as 1 mini
// (same risk, a tenth of the commissions). The risk shown is the real one after rounding down, never more than the risk asked.
const SYMS = { NQ: { mini: "NQ", micro: "MNQ", pv: 20, mpv: 2, logo: "nasdaq" }, ES: { mini: "ES", micro: "MES", pv: 50, mpv: 5, logo: "sp500" } };
const PV = { NQ: 20, MNQ: 2, ES: 50, MES: 5 };
const family = () => (S.sym === "ES" || S.sym === "MES" ? SYMS.ES : SYMS.NQ);
const execPv = () => (S.exec === "AUTO" ? family().mpv : PV[S.exec] || family().mpv);
const sizeTxt = (n) => { const F = family(); if (S.exec !== "AUTO") return `${n} ${PV[S.exec] ? S.exec : F.micro}`; const big = Math.floor(n / 10), sm = n % 10; return [big ? `${big} ${F.mini}` : "", sm ? `${sm} ${F.micro}` : ""].filter(Boolean).join(" + ") || `0 ${F.micro}`; };
const posCalc = (d) => { const pts = Math.abs(d.e - d.sl), pv = execPv(), n = pts > 0 ? Math.floor(S.risk / (pts * pv)) : 0, rew = Math.abs(d.tp - d.e); return { pts, n, pv, risk: n * pts * pv, reward: n * rew * pv, rr: pts ? rew / pts : 0, rew, txt: sizeTxt(n) }; };
const stOf = (d) => ({ ...(S.tools[d.type] || {}), ...(d.s || {}) });
function stroke(s) { ctx.strokeStyle = rgba(s.color); ctx.lineWidth = s.width || 1; ctx.setLineDash((DASH[s.dash] || []).map((v) => v * Math.max(1, (s.width || 1) * 0.8))); ctx.lineCap = s.dash === "dot" ? "round" : "butt"; }
function label(txt, xx, yy, s, align = "left", bg) { if (!txt) return; ctx.font = `${s.bold ? "600 " : ""}${s.fontSize || 12}px ${FONTF}`; ctx.textAlign = align; ctx.textBaseline = "middle"; if (bg && alphaOf(bg) > 0) { const w = ctx.measureText(txt).width + 10, X = align === "center" ? xx - w / 2 : align === "right" ? xx - w : xx - 5; ctx.fillStyle = rgba(bg); rr(X, yy - (s.fontSize || 12) * 0.8, w, (s.fontSize || 12) * 1.6, 3); ctx.fill(); } ctx.fillStyle = rgba(s.textColor || "#ffffffff"); ctx.fillText(txt, xx, yy); ctx.textAlign = "left"; }
function drawShape(G, d, sel, creating) {
  const { x, y, iOf } = G, s = stOf(d); ctx.lineWidth = 1;
  const H = (px, py, start) => { if (!sel) return; ctx.setLineDash([]); ctx.lineWidth = 1.5; const big = start && creating; ctx.fillStyle = big ? "#2962ff" : "#000"; ctx.strokeStyle = "#2962ff"; ctx.beginPath(); ctx.arc(px, py, big ? 5 : 4.5, 0, 7); ctx.fill(); ctx.stroke(); if (big) { ctx.beginPath(); ctx.arc(px, py, 10, 0, 7); ctx.strokeStyle = "rgba(41,98,255,.45)"; ctx.stroke(); } ctx.lineWidth = 1; };
  if (d.type === "hline") { const yy = Math.round(y(d.p)) + 0.5; stroke(s); line(G.PX0, yy, G.PX1, yy); ctx.setLineDash([]); label(s.text, G.PX0 + 8, yy - 10, s); H((G.PX0 + G.PX1) / 2, yy); }
  else if (d.type === "vline") { const xx = Math.round(x(iOf(d.t1))) + 0.5; stroke(s); line(xx, G.PY0, xx, G.PY1); ctx.setLineDash([]); H(xx, (G.PY0 + G.PY1) / 2); }
  else if (d.type === "hray") { const xx = x(iOf(d.t1)), yy = Math.round(y(d.p)) + 0.5; stroke(s); line(xx, yy, G.PX1, yy); ctx.setLineDash([]); label(s.text, xx + 8, yy - 10, s); H(xx, yy, true); }
  else if (d.type === "fib") {
    const ax = x(iOf(d.t1)), bx = x(iOf(d.t2)), L = Math.min(ax, bx), R = s.extR ? G.PX1 : Math.max(ax, bx), lv = String(s.levels || "").split(",").map(Number).filter((v) => Number.isFinite(v)).sort((a, b) => a - b);
    const pAt = (f) => d.p2 + (d.p1 - d.p2) * f, FC = ["#787b86", "#f23645", "#ff9800", "#4caf50", "#089981", "#00bcd4", "#787b86", "#2962ff", "#9c27b0"];
    lv.forEach((f, k) => { const yy = Math.round(y(pAt(f))) + 0.5, col = FC[k % FC.length];
      if (s.bgFill && k < lv.length - 1) { ctx.fillStyle = col + "14"; const y2 = y(pAt(lv[k + 1])); ctx.fillRect(L, Math.min(yy, y2), R - L, Math.abs(y2 - yy)); }
      ctx.strokeStyle = col; ctx.lineWidth = s.width || 1; ctx.setLineDash((DASH[s.dash] || []).slice()); line(L, yy, R, yy); ctx.setLineDash([]);
      if (s.labels) { ctx.font = `${s.fontSize || 11}px ${FONTF}`; ctx.fillStyle = col; ctx.textAlign = "right"; ctx.textBaseline = "middle"; ctx.fillText(`${f} (${fmtP(pAt(f))})`, L - 6, yy); ctx.textAlign = "left"; } });
    ctx.strokeStyle = rgba(withA(s.color, 0.6)); ctx.setLineDash([3, 3]); line(ax, y(d.p1), bx, y(d.p2)); ctx.setLineDash([]);
    H(ax, y(d.p1), true); H(bx, y(d.p2));
  }
  else if (d.type === "trend" || d.type === "ray" || d.type === "arrow") {
    const s0 = s; { const s = { ...s0, extR: d.type === "ray" ? true : s0.extR, arrow: d.type === "arrow" ? true : s0.arrow };
    const ax = x(iOf(d.t1)), ay = y(d.p1), bx = x(iOf(d.t2)), by = y(d.p2), dx = bx - ax, dy = by - ay; let sx = ax, sy = ay, ex = bx, ey = by;
    if (s.extL && dx) { sx = G.PX0; sy = ay + (G.PX0 - ax) * dy / dx; } if (s.extR && dx) { ex = G.PX1; ey = ay + (G.PX1 - ax) * dy / dx; }
    stroke(s); line(sx, sy, ex, ey); ctx.setLineDash([]);
    if (s.arrow) { const a = Math.atan2(by - ay, bx - ax), L = 8 + (s.width || 1) * 2; ctx.fillStyle = rgba(s.color); ctx.beginPath(); ctx.moveTo(bx, by); ctx.lineTo(bx - L * Math.cos(a - 0.4), by - L * Math.sin(a - 0.4)); ctx.lineTo(bx - L * Math.cos(a + 0.4), by - L * Math.sin(a + 0.4)); ctx.closePath(); ctx.fill(); }
    if (s.info && (sel || creating)) { const dp = d.p2 - d.p1, bars = Math.round(iOf(d.t2) - iOf(d.t1)), ang = Math.round(-Math.atan2(by - ay, bx - ax) * 180 / Math.PI); label(`${dp >= 0 ? "+" : ""}${dp.toFixed(2)} (${Math.round(dp / D.tick)} t) · ${bars} bars · ${ang}°`, bx + 12, by, { fontSize: 11, textColor: "#ffffffff" }, "left", "#2962ffd9"); }
    if (s.text) label(s.text, (ax + bx) / 2, (ay + by) / 2 - 12, s, "center");
    H(ax, ay, true); H(bx, by); }
  }
  else if (d.type === "rect") {
    const ax = x(iOf(d.t1)), ay = y(d.p1), bx0 = x(iOf(d.t2)), bx = s.extR ? G.PX1 : bx0, by = y(d.p2), X = Math.min(ax, bx), Y = Math.min(ay, by), Wd = Math.abs(bx - ax), Hh = Math.abs(by - ay);
    ctx.fillStyle = rgba(s.fill); ctx.fillRect(X, Y, Wd, Hh);
    if (s.border) { stroke(s); ctx.strokeRect(Math.round(X) + 0.5, Math.round(Y) + 0.5, Math.round(Wd), Math.round(Hh)); ctx.setLineDash([]); }
    if (s.mid) { ctx.strokeStyle = rgba(withA(s.color, 0.6)); ctx.setLineDash([4, 4]); line(X, Y + Hh / 2, X + Wd, Y + Hh / 2); ctx.setLineDash([]); }
    if (s.text) label(s.text, X + 6, Y + (s.fontSize || 12), s);
    H(ax, ay, true); H(bx0, by); H(ax, by); H(bx0, ay);
  }
  else if (d.type === "text") { const xx = x(iOf(d.t1)), yy = y(d.p1); label(s.text || "Text", xx, yy, s, "left", s.bg); if (sel) { ctx.font = `${s.bold ? "600 " : ""}${s.fontSize}px ${FONTF}`; const w = ctx.measureText(s.text || "Text").width; ctx.strokeStyle = "#2962ff"; ctx.setLineDash([3, 3]); ctx.strokeRect(xx - 6, yy - s.fontSize * 0.85, w + 12, s.fontSize * 1.7); ctx.setLineDash([]); } }
  else if (d.type === "ruler") {
    const ax = x(iOf(d.t1)), ay = y(d.p1), bx = x(iOf(d.t2)), by = y(d.p2), up = d.p2 >= d.p1, c = up ? "41,98,255" : "242,54,69";
    ctx.fillStyle = `rgba(${c},.16)`; ctx.fillRect(Math.min(ax, bx), Math.min(ay, by), Math.abs(bx - ax), Math.abs(by - ay));
    ctx.strokeStyle = `rgba(${c},.9)`; line((ax + bx) / 2, ay, (ax + bx) / 2, by); line(ax, (ay + by) / 2, bx, (ay + by) / 2);
    const dp = d.p2 - d.p1, bars = Math.round(iOf(d.t2) - iOf(d.t1)), mins = Math.round(Math.abs(d.t2 - d.t1) / 60000), pvx = S.exec === "NQ" ? 20 : 2;
    const l1 = `${dp >= 0 ? "+" : ""}${dp.toFixed(2)} (${(dp / d.p1 * 100).toFixed(2)}%)  ${Math.round(dp / D.tick)} ticks`, l2 = `${bars} bars · ${mins >= 60 ? Math.floor(mins / 60) + "h " : ""}${mins % 60}m · $${Math.abs(Math.round(dp * pvx))} / ${S.exec}`;
    ctx.font = `12px ${FONTF}`; const w = Math.max(ctx.measureText(l1).width, ctx.measureText(l2).width) + 18, bx0 = (ax + bx) / 2 - w / 2, by0 = up ? Math.min(ay, by) - 46 : Math.max(ay, by) + 6;
    ctx.fillStyle = `rgba(${c},.92)`; rr(bx0, by0, w, 40, 6); ctx.fill(); ctx.fillStyle = "#fff"; ctx.textAlign = "center"; ctx.textBaseline = "middle"; ctx.fillText(l1, bx0 + w / 2, by0 + 12); ctx.fillText(l2, bx0 + w / 2, by0 + 28); ctx.textAlign = "left";
    H(ax, ay, true); H(bx, by);
  }
  else if (d.type === "pos") {
    const ax = x(iOf(d.t1)), bx = x(iOf(d.t2)), ye = y(d.e), ys = y(d.sl), yt = y(d.tp), L = Math.min(ax, bx), Wd = Math.abs(bx - ax), c = posCalc(d), a = S.posAlpha / 100;
    ctx.fillStyle = rgba(withA(S.tpColor, a)); ctx.fillRect(L, Math.min(ye, yt), Wd, Math.abs(yt - ye)); ctx.fillStyle = rgba(withA(S.slColor, a)); ctx.fillRect(L, Math.min(ye, ys), Wd, Math.abs(ys - ye));
    ctx.strokeStyle = "rgba(149,152,161,.9)"; line(L, Math.round(ye) + 0.5, L + Wd, Math.round(ye) + 0.5);
    const sm = S.posSim ? simPos(d) : null;
    if (sm && sm.tE != null) {                                   // the traded part: entry -> exit, darker, plus the path line
      const xE = Math.max(L, x(iOf(sm.tE))), xX = Math.min(L + Wd, Math.max(xE + 2, x(iOf(sm.tX)))), yx = y(sm.px), win = (sm.px - d.e) * d.side >= 0;
      ctx.fillStyle = rgba(withA(win ? S.tpColor : S.slColor, S.posFill / 100)); ctx.fillRect(xE, Math.min(ye, yx), xX - xE, Math.abs(yx - ye));
      if (S.posPath) { ctx.save(); ctx.setLineDash([5, 4]); ctx.lineWidth = 1.5; ctx.strokeStyle = rgba(S.posPathColor); ctx.beginPath(); ctx.moveTo(xE, ye); ctx.lineTo(xX, yx); ctx.stroke(); ctx.restore();
      ctx.fillStyle = rgba(S.posPathColor); ctx.beginPath(); ctx.arc(xE, ye, 3, 0, 7); ctx.fill(); if (sm.res !== "open") { ctx.beginPath(); ctx.arc(xX, yx, 3, 0, 7); ctx.fill(); } }
    }
    ctx.font = `600 11.5px ${FONTF}`; ctx.textBaseline = "middle"; ctx.textAlign = "center";
    const tag = (txt, yy, col) => { const w = ctx.measureText(txt).width + 14; ctx.fillStyle = rgba(col); rr(L + Wd / 2 - w / 2, yy - 10, w, 20, 4); ctx.fill(); ctx.fillStyle = "#fff"; ctx.fillText(txt, L + Wd / 2, yy); };
    const showTxt = sel || creating || V.hov === d.id;              // the numbers only on hover / when selected - clean chart otherwise
    if (showTxt) tag(`Target ${c.rew.toFixed(2)} (${Math.round(c.rew / D.tick)}) · $${Math.round(c.reward)}`, yt + (d.side > 0 ? -14 : 14), S.tpColor);
    if (showTxt) tag(`Stop ${c.pts.toFixed(2)} (${Math.round(c.pts / D.tick)}) · $${Math.round(c.risk)}`, ys + (d.side > 0 ? 14 : -14), S.slColor);
    const pl = sm && sm.tE != null ? (sm.px - d.e) * d.side : null, plTxt = pl == null ? "" : ` · ${SIMTXT[sm.res]} ${pl >= 0 ? "+" : ""}${pl.toFixed(2)} (${usd(pl * c.n * c.pv)}, ${c.pts ? (pl / c.pts).toFixed(2) : "0"}R)`;
    if (showTxt) tag(`${d.side > 0 ? "Long" : "Short"} ${c.txt} · R:R ${c.rr.toFixed(2)}${sm && sm.res === "wait" ? " · Not filled" : plTxt}`, ye, pl == null ? "#2a2d36ee" : withA(pl >= 0 ? S.tpColor : S.slColor, 0.93));
    ctx.textAlign = "left"; H(L, ye, true); H(L + Wd, ye); H(L, yt); H(L, ys);
  }
  ctx.setLineDash([]); ctx.lineWidth = 1; ctx.lineCap = "butt";
}

// ------------------------------------------------------------------ legend, panel, drawing toolbar, clock
function legend(G) {
  const el = $("#legend"), j = V.mouse && V.mouse.mx < G.PX1 && V.mouse.mx > G.PX0 ? Math.round(G.ix(V.mouse.mx)) : G.N - 1, b = G.A[Math.max(0, Math.min(G.N - 1, j))];
  const col = rgba(b && b.c >= b.o ? S.legendUp : S.legendDn), lt = rgba(S.legendText);
  const dv = b ? fpOf(b).dl : 0;
  const v = (lab, val, c = col) => `<span>${lab}:</span><i style="color:${c}">${val}</i>`;
  const html = `<div style="color:${lt}">` + (S.stTitle ? `<div class="l1"><b>${D.sym}</b><span style="opacity:.6">· ${tfName(S.tf)} · ${D.src || "—"}</span></div>` : "")
    + (S.stValues && b ? `<div class="ohlc">${v("O", fmtP(b.o))}${v("H", fmtP(b.h))}${v("L", fmtP(b.l))}${v("C", fmtP(b.c))}${S.stChange ? v("%V", ((b.c - b.o) / b.o * 100).toFixed(2) + "%", lt) : ""}${v("ΣV", Math.round(b.v), lt)}${v("ΔV", Math.round(dv), rgba(dv >= 0 ? S.legendUp : S.legendDn))}</div>` : "")
    + (S.stInd ? [["avp", () => { const R = avpCompute(); return `μ ± kλσ̄ · AVP · ${R.n} trades${R.n ? ` · win ${Math.round(100 * R.w / R.n)}% · ${(R.sum / R.n).toFixed(2)}R avg · ${R.sum.toFixed(1)}R` : ""}`; }, "avp"], ["dvp", `Volume Profile (D) · ${S.dvpSess} · VA ${S.va}%`, "vp"], ["vwap", `VWAP · ${S.vwapSess}`, "vp"]].filter(([k]) => S[k]).map(([k, lab, tab]) => `<div class="ind">${typeof lab === "function" ? lab() : lab}<button data-eye="${k}" title="Hide">${ico("eye", 14)}</button><button data-gear="${tab}" title="Settings">${ico("gear", 14)}</button></div>`).join("")
      + (S.inds || []).map((d2, j) => `<div class="ind${d2.on === false ? " off" : ""}">${d2.name}${Object.keys(d2.params || {}).length ? ` <span style="opacity:.6">${Object.values(d2.params).join(" ")}</span>` : ""}<button data-ieye="${j}" title="Show / hide">${ico(d2.on === false ? "eyeoff" : "eye", 14)}</button><button data-ied="${j}" title="Edit script">${ico("code", 14)}</button></div>`).join("") : "") + "</div>";
  if (html !== el._h) { el._h = html; el.innerHTML = html; }
  const sm = $("#srcmark"), st = `Flow · ${D.src || "—"}`; if (sm._t !== st) { sm._t = st; sm.innerHTML = `${D.src === "NinjaTrader" ? '<img src="/img/brands/ninjatrader.png" alt="">' : ""}${st}`; }
  $("#golive").style.right = (S.panel ? 244 : 0) + (S.ladder && !S.panel ? LW : 0) + PS + 6 + "px"; $("#golive").style.bottom = (paneOn() ? CH : 0) + 62 + "px"; $("#srcmark").style.bottom = (paneOn() ? CH : 0) + 62 + (S.fp && S.fpDelta ? 34 : 0) + "px"; $("#golive").hidden = V.off === 0 && V.auto;
}
function selPos() { return DR.find((d) => d.id === V.sel && d.type === "pos") || [...DR].reverse().find((d) => d.type === "pos"); }
let panelKey = "";
const ICO = {
  acct: '<svg viewBox="0 0 24 24"><path d="M4 7.5h14.5a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5.5a2 2 0 0 1-2-2v-10a2 2 0 0 1 2-2H16"/><path d="M15.5 13.5h2.5"/></svg>',
  risk: '<svg viewBox="0 0 24 24"><path d="M12 3.2l7 2.8v5.2c0 4.6-3 7.9-7 9.6-4-1.7-7-5-7-9.6V6z"/><path d="M12 8v4.5"/><circle cx="12" cy="15.6" r=".6"/></svg>',
  stop: '<svg viewBox="0 0 24 24"><path d="M8.3 3.5h7.4l5.2 5.2v7.4l-5.2 5.2H8.3l-5.2-5.2V8.7z"/><path d="M8 12h8"/></svg>',
  loss: '<svg viewBox="0 0 24 24"><path d="M3.5 7l6 6 4-4 7 7"/><path d="M15 16h5.5v-5.5"/></svg>',
  flat: '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="8.5"/><path d="M9 9l6 6M15 9l-6 6"/></svg>',
  lad: '<svg viewBox="0 0 24 24"><path d="M5 5h14M5 9.7h10M5 14.3h14M5 19h8"/></svg>' };
function panel() {
  const tp = $("#tp"); tp.hidden = !S.panel; $("#tpsw").classList.toggle("on", S.panel); if (!S.panel) return;
  const d = selPos(), c = d ? posCalc(d) : null, F = family(), LB = liveBrs(), key = JSON.stringify([D.sym, S.tf, S.risk, S.exec, S.stopPts, S.rr, S.sym, d && [d.e, d.sl, d.tp, d.side], T.on, ARMED, S.tacct, T.accts, T.msg, Math.floor((performance.now() - T.msgT) / 15000), status, LB.map((b) => [b.id, b.st, b.e, b.sl, b.tp, b.qty, b.lmt]), [...T.pos.values()].map((p) => [p.sym, p.q, p.avg]), S.dayLoss, S.autoBE, LB.map((b) => [b.tr, b.be, b.rz]), (() => { const q = T.pnl.get(S.tacct); return q && [Math.round(q.r), q.lim, q.lock]; })()]);
  if (key === panelKey && tp.innerHTML) { livePnl(); return; } panelKey = key; const focus = document.activeElement?.dataset?.k;
  // the size you would trade right now, from the stop you typed (before a position is drawn)
  const pvNow = execPv(), nNow = S.stopPts > 0 ? Math.floor(S.risk / (S.stopPts * pvNow)) : 0, real = nNow * S.stopPts * pvNow;
  const ex = [["AUTO", "Auto"], [F.micro, F.micro], [F.mini, F.mini]];
  // 23 Dec 2026 clean panel: today's P&L big on top, then the account + ARM, risk / stop -> size, BUY / SELL, the open
  // trades, and one quiet row of extras. Planning text lives on the chart (the Long / Short tool, on hover).
  // 28 Dec 2026 panel: one style for every card (the P&L card's): today's P&L alone, max loss in its own card, account + ARM,
  // risk / stop with icons, Buy / Sell, how much of the size to use, the open trades, and the ladder in the space below.
  const pct = S.sizePct || 100, nUse = sizeN();
  tp.innerHTML = `${heroHtml()}${lossHtml()}${ordersHtml()}
    <div class="tpin"><label class="tf">${ICO.risk}<span>Risk</span><input data-k="risk" type="number" min="1" step="10" value="${S.risk}"><em>USD</em></label><label class="tf">${ICO.stop}<span>Stop</span><input data-k="stopPts" type="number" min="0.25" step="0.25" value="${S.stopPts}"><em>pts</em></label></div>
    <div class="tprow"><div class="tpseg" data-seg="exec">${ex.map(([v, t]) => `<button data-v="${v}" class="${S.exec === v ? "on" : ""}">${t}</button>`).join("")}</div>
      <div class="tpseg sm" data-seg="rr">${[1, 1.5, 2, 3].map((v) => `<button data-v="${v}" class="${S.rr === v ? "on" : ""}" title="Target, in times the stop">${v}R</button>`).join("")}</div></div>
    <div class="tpbig${ARMED ? " armed" : ""}${nUse ? "" : " zero"}"><button class="bt g" data-act="long" title="${nUse ? sizeTxt(nUse) : "Stop too wide for the risk"}">Buy</button><button class="bt p" data-act="short" title="${nUse ? sizeTxt(nUse) : "Stop too wide for the risk"}">Sell</button></div>
    <div class="tcard tsize${nUse ? "" : " zero"}"><div class="tsh"><span>${nUse ? "Size" : "Stop too wide for the risk"}</span><b>${sizeTxt(nUse)}</b></div><div class="tpseg pct" data-seg="sizePct">${[25, 50, 75, 100].map((v) => `<button data-v="${v}" class="${pct === v ? "on" : ""}">${v}%</button>`).join("")}</div></div>
    ${liveHtml(LB)}
    ${S.ladder ? `<div class="tlad"><div class="tlh">${ICO.lad}<span>Ladder</span><em>sold · price · bought</em></div><canvas id="tplad"></canvas></div>` : ""}`;
  livePnl();
  if (focus) { const f = tp.querySelector(`[data-k="${focus}"]`); if (f) { f.focus(); const v = f.value; f.value = ""; f.value = v; } }
}
function ordersHtml() {
  if (!T.on) return status === "on" ? `<div class="tord off">Orders off · NinjaTrader → FlowBridge settings → Orders → Trading enabled</div>` : "";
  const msg = T.msg && performance.now() - T.msgT < 15000 ? `<div class="tmsg${T.bad ? " bad" : ""}">${T.msg}</div>` : "";
  return `<div class="tord${ARMED ? " live" : ""}"><label class="tsel">${ICO.acct}<select data-tacct>${T.accts.map((a) => `<option${a === S.tacct ? " selected" : ""}>${a}</option>`).join("")}</select></label>
    <button class="arm${ARMED ? " on" : ""}" data-act="arm"${tLocked() ? " disabled" : ""}><i></i>${tLocked() ? "Locked" : ARMED ? "Armed" : "Arm"}</button><button class="flat" data-act="flat" title="Close everything on this account">${ICO.flat}Flatten</button></div>
    ${msg}`;
}
function heroHtml() {
  const q = T.pnl.get(S.tacct), tot = q ? q.r + q.u : null;
  const big = tot == null ? "—" : `${tot >= 0 ? "+" : "−"}$${Math.abs(tot).toLocaleString("en-US", { maximumFractionDigits: 0 })}`;
  return `<div class="hero${tot == null ? "" : tot >= 0 ? " up" : " dn"}${q?.lock ? " lock" : ""}"><div class="hl"><span>Today</span><span>${T.on ? S.tacct.split(" ")[0].slice(0, 18) : D.sym}</span></div><b data-day>${big}</b></div>`;
}
function lossHtml() {                                         // max loss: its own card under the P&L
  if (!T.on) return ""; const q = T.pnl.get(S.tacct), lim = q?.lim || 0, tot = q ? q.r + q.u : null, used = lim && tot != null ? Math.min(1, Math.max(0, -tot / lim)) : 0;
  return `<div class="tcard tloss${q?.lock ? " lock" : ""}"><div class="tlr">${ICO.loss}<span>Max loss</span><input data-k="dayLoss" type="number" min="0" step="50" value="${S.dayLoss}"><em>USD</em></div>${q?.lock ? `<b class="lk">Locked until 18:00 NY · raise the limit above today's loss to unlock</b>` : ""}
    <div class="tbar"><i data-daybar style="width:${(used * 100).toFixed(1)}%"></i></div><div class="tls"><span>${lim ? `limit $${lim}` : "no limit"}</span><span data-left>${lim && tot != null ? `$${Math.max(0, lim + Math.min(0, tot)).toFixed(0)} left` : ""}</span></div></div>`;
}
function dayHtml() {
  const q = T.pnl.get(S.tacct), lim = q?.lim || 0, tot = q ? q.r + q.u : null, used = lim && tot != null ? Math.min(1, Math.max(0, -tot / lim)) : 0;
  return `<div class="tday${q?.lock ? " lock" : ""}"><div class="tdr"><span>Today</span><b data-day class="${tot == null ? "" : tot >= 0 ? "up" : "dn"}">${tot == null ? "—" : (tot >= 0 ? "+" : "-") + "$" + Math.abs(tot).toFixed(0)}</b>
    <label>Max loss<input data-k="dayLoss" type="number" min="0" step="50" value="${S.dayLoss}"></label></div><div class="tbar"><i data-daybar style="width:${(used * 100).toFixed(1)}%"></i></div>
    <div class="tdr"><button class="tabe${S.autoBE ? " on" : ""}" data-act="abe">Auto BE 1R ${S.autoBE ? "ON" : "off"}</button><em>${q?.lock ? "LOCKED until 18:00 NY" : lim ? `limit $${lim}${S.dayLoss > 0 && lim < S.dayLoss ? " (bridge)" : ""}` : "no limit"}</em></div></div>`;
}
function liveHtml(LB) {
  const rows = LB.filter((b) => b.acct === S.tacct).map((b) => `<div class="tlive ${b.side > 0 ? "lg" : "sh"}"><b>${b.side > 0 ? "LONG" : "SHORT"} ${b.qty} ${b.sym}</b><span>${b.st === "pending" ? (b.lmt ? "limit " + fmtP(b.lmt) : "sending…") : "@ " + fmtP(b.e)}</span><i data-pnl="${b.id}"></i><button data-close="${b.id}">${b.st === "pending" ? "Cancel" : "Close"}</button>${b.st === "open" ? `<div class="tmg"><button data-tact="be" data-id="${b.id}"${b.be ? ' class="on"' : ""}>BE</button><button data-tact="trail" data-id="${b.id}"${b.tr > 0 ? ' class="on"' : ""}>${b.tr > 0 ? `Trail ${b.tr}` : "Trail"}</button><button data-tact="part" data-id="${b.id}"${b.qty < 2 ? " disabled" : ""}>½ out</button>${b.rz ? `<em>banked ${b.rz >= 0 ? "+" : "-"}$${Math.abs(b.rz).toFixed(0)}</em>` : ""}</div>` : ""}</div>`);
  const own = new Set(LB.filter((b) => b.st === "open" && b.acct === S.tacct).map((b) => b.sym));
  for (const p of T.pos.values()) if (p.acct === S.tacct && p.q && !own.has(p.sym)) rows.push(`<div class="tlive ${p.q > 0 ? "lg" : "sh"}"><b>POSITION ${p.q > 0 ? "+" : ""}${p.q} ${p.sym}</b><span>@ ${fmtP(p.avg)}</span><i data-ppnl="${p.sym}"></i></div>`);
  return rows.length ? `<div class="tlives">${rows.join("")}</div>` : "";
}
const brPnl = (b) => (b.st === "open" && D.last != null ? (D.last - b.e) * b.side * b.qty * (PV[b.sym] || 1) : null);
function livePnl() {
  const q = T.pnl.get(S.tacct), dEl = document.querySelector("[data-day]"); if (q && dEl) { const tot = q.r + q.u; dEl.textContent = `${tot >= 0 ? "+" : "−"}$${Math.abs(tot).toLocaleString("en-US", { maximumFractionDigits: 0 })}`; const hb = dEl.closest(".hero"); if (hb) { hb.classList.toggle("up", tot >= 0); hb.classList.toggle("dn", tot < 0); } const bar = document.querySelector("[data-daybar]"); if (bar && q.lim) bar.style.width = (Math.min(1, Math.max(0, -tot / q.lim)) * 100).toFixed(1) + "%"; const lf = document.querySelector("[data-left]"); if (lf && q.lim) lf.textContent = `$${Math.max(0, q.lim + Math.min(0, tot)).toFixed(0)} left`; }
  for (const el of document.querySelectorAll("[data-pnl]")) { const b = T.brs.get(el.dataset.pnl), v = b && brPnl(b); el.textContent = v == null ? "" : `${v >= 0 ? "+" : "-"}$${Math.abs(v).toFixed(0)}`; el.className = v == null ? "" : v >= 0 ? "up" : "dn"; }
  for (const el of document.querySelectorAll("[data-ppnl]")) { const p = T.pos.get(S.tacct + "|" + el.dataset.ppnl), v = p && D.last != null ? (D.last - p.avg) * p.q * (PV[p.sym] || 1) : null; el.textContent = v == null ? "" : `${v >= 0 ? "+" : "-"}$${Math.abs(v).toFixed(0)}`; el.className = v == null ? "" : v >= 0 ? "up" : "dn"; }
}
// live trades on the chart: entry, stop and target as lines; stop / target (and a working limit entry) are dragged to move them
function liveLines() {
  const out = [], fam = family(); for (const b of liveBrs()) { if (b.acct !== S.tacct || (b.sym !== fam.mini && b.sym !== fam.micro)) continue;
    const pv = PV[b.sym] || 1, eP = b.st === "open" ? b.e : b.lmt || null, mv = (w, p) => (V.drag?.kind === "order" && V.drag.id === b.id && V.drag.w === w && V.drag.px != null ? V.drag.px : T.mv[b.id + w] ?? p);
    if (eP) out.push({ b, w: "e", p: mv("e", eP), drag: b.st === "pending" && !!b.lmt, col: "#d1d4dcff", txt: `${b.side > 0 ? "LONG" : "SHORT"} ${b.qty} ${b.sym}${b.st === "pending" ? " · LIMIT" : ""}` });
    if (b.sl) { const p = mv("sl", b.sl); out.push({ b, w: "sl", p, drag: true, col: S.slColor, txt: `SL ${fmtP(p)}${eP ? ` · ${(p - eP) * b.side >= 0 ? "+" : "-"}$${Math.abs((p - eP) * b.side * b.qty * pv).toFixed(0)}` : ""}` }); }
    if (b.tp) { const p = mv("tp", b.tp); out.push({ b, w: "tp", p, drag: true, col: S.tpColor, txt: `TP ${fmtP(p)}${eP ? ` · +$${Math.abs((p - eP) * b.qty * pv).toFixed(0)}` : ""}` }); } }
  // positions and working orders Flow did not open itself (or lost after a FlowBridge reload): drawn too, never hidden
  const own = new Set(liveBrs().filter((b) => b.acct === S.tacct).map((b) => b.id)), posOf = {};
  for (const q of T.pos.values()) { if (q.acct !== S.tacct || !q.q || (q.sym !== fam.mini && q.sym !== fam.micro)) continue; posOf[q.sym] = q;
    if (liveBrs().some((b) => b.acct === S.tacct && b.sym === q.sym && b.st === "open")) continue;
    out.push({ b: { id: "pos|" + q.sym, sym: q.sym, side: Math.sign(q.q), qty: Math.abs(q.q), st: "open", e: q.avg, pos: true }, w: "e", p: q.avg, drag: false, col: "#d1d4dcff" }); }
  for (const o of T.ords.get(S.tacct) || []) { if (o.br && own.has(o.br)) continue; if (o.sym !== fam.mini && o.sym !== fam.micro) continue;
    const q = posOf[o.sym], b = { id: "o|" + o.oid, oid: o.oid, sym: o.sym, side: q ? Math.sign(q.q) : -o.side, qty: o.qty, st: "open", e: q ? q.avg : 0, ordOnly: true }, w = o.type === "STP" ? "sl" : "tp";
    const p = V.drag?.kind === "order" && V.drag.id === b.id && V.drag.px != null ? V.drag.px : T.mv[b.id + w] ?? o.px; out.push({ b, w, p, drag: true, col: w === "sl" ? S.slColor : S.tpColor }); }
  return out;
}
// TradingView-style tags on the line: [signed size] [P&L in USD] [x] for the trade, [size] [SL / TP and its $] for the exits,
// plus a coloured price tag on the axis. The x closes the trade at market (the stop and target are cancelled with it).
// entry / exit arrows from the account's real fills: buy = arrow up under the price, sell = arrow down above it; each closed
// round trip gets a thin dashed line entry -> exit (green win, red loss) and its $ result beside the exit. Hover = details.
let exC = { v: -1, acct: "", trips: [], fills: [] };
function execTrips() {
  if (exC.v === T.exV && exC.acct === S.tacct && exC.sym === S.sym) return exC; const fam = family(), M = T.ex.get(S.tacct) || [...T.ex].find(([k]) => k.trim().toLowerCase() === String(S.tacct).split(" ")[0].trim().toLowerCase())?.[1], fills = M ? [...M.values()].filter((x) => x.sym === fam.mini || x.sym === fam.micro).sort((a, b) => a.ts - b.ts) : [];
  const trips = [], open = {};
  for (const f of fills) { const Q = open[f.sym] || (open[f.sym] = []); let q = f.q; const pv = PV[f.sym] || 1;
    while (q > 0 && Q.length && Q[0].side !== f.side) { const lot = Q[0], m = Math.min(q, lot.q); trips.push({ e: lot.f, x: f, q: m, pnl: (f.px - lot.f.px) * lot.side * m * pv }); lot.q -= m; q -= m; if (!lot.q) Q.shift(); }
    if (q > 0) Q.push({ f, side: f.side, q }); }
  exC = { v: T.exV, acct: S.tacct, sym: S.sym, trips, fills }; return exC;
}
window.__execs = () => ({ acct: S.tacct, accounts: [...T.ex.keys()], fills: [...T.ex.values()].reduce((s, m) => s + m.size, 0), onChart: execTrips().fills.length, show: !!S.execs });
function __noop() {
}
function bubR(g) { const cap = Math.max(S.filterMin + 1, S.btCap || 300), rMin = S.btMinR || 5, rMax = Math.max(rMin, S.btMaxR || 24); return rMin + (rMax - rMin) * Math.sqrt(Math.max(0, Math.min(1, (g.s - S.filterMin) / (cap - S.filterMin)))); }
function nearR(xFrom, tLive) {
  let r = 0; for (const b of BIGS_BASE) if (b[0] + b[2] >= xFrom) r = Math.max(r, b[2]);
  const Bg = D.bigs; for (let j = Bg.length - 1; j >= 0 && Bg[j].ts >= tLive; j--) { const g = Bg[j]; if (g.s >= S.filterMin && (!S.filterMax || g.s <= S.filterMax)) r = Math.max(r, bubR(g)); }
  return r;
}
let EXH = [], exNear = false;
function drawExecs(G) {
  if (!S.execs || !T.ex.size || !G.N) return; const { trips, fills } = execTrips(); if (!fills.length) return;
  const t0 = G.tOf(G.i0) - G.tfms, t1 = G.tOf(G.i1) + 2 * G.tfms, X = (ts) => G.x(Math.floor(G.iOf(ts) + 1e-9)), BUY = "#3d8bffff", SELL = "#ff4d6dff";
  ctx.save(); ctx.lineWidth = 1.5; ctx.setLineDash([4, 3]);
  const byExit = new Map();
  for (const t of trips) { if (t.x.ts < t0 && t.e.ts < t0) continue; if (t.e.ts > t1) continue; ctx.strokeStyle = rgba(withA(t.pnl >= 0 ? "#22c55eff" : "#ff5c5cff", 0.85)); line(X(t.e.ts), G.y(t.e.px), X(t.x.ts), G.y(t.x.px)); byExit.set(t.x.id, (byExit.get(t.x.id) || 0) + t.pnl); }
  ctx.setLineDash([]); let hov = null; EXH = [];
  for (const f of fills) { if (f.ts < t0 || f.ts > t1) continue; const x = X(f.ts), y = G.y(f.px), up = f.side > 0, col = up ? BUY : SELL, s = 8, d = up ? 1 : -1;
    ctx.save(); ctx.shadowColor = rgba(withA(col, 0.7)); ctx.shadowBlur = S.perf ? 0 : 8; ctx.fillStyle = rgba(col); ctx.strokeStyle = "#ffffff"; ctx.lineWidth = 1.5; ctx.lineJoin = "round"; ctx.beginPath();
    ctx.moveTo(x, y + d * 3); ctx.lineTo(x - s, y + d * (3 + s * 1.4)); ctx.lineTo(x - s * 0.35, y + d * (3 + s * 1.4)); ctx.lineTo(x - s * 0.35, y + d * (3 + s * 2.2)); ctx.lineTo(x + s * 0.35, y + d * (3 + s * 2.2)); ctx.lineTo(x + s * 0.35, y + d * (3 + s * 1.4)); ctx.lineTo(x + s, y + d * (3 + s * 1.4));
    ctx.closePath(); ctx.fill(); ctx.shadowBlur = 0; ctx.stroke(); ctx.restore();
    const r = byExit.get(f.id); if (r != null) { const txt = `${r >= 0 ? "+" : "−"}$${Math.abs(r).toFixed(0)}`; ctx.font = `700 12px Inter, ${FONTF}`; const w = ctx.measureText(txt).width + 12, yy = y + d * (3 + s * 1.2);
      ctx.fillStyle = rgba(r >= 0 ? "#0a7a5cf2" : "#a3202df2"); rr(x + s + 6, yy - 10, w, 20, 10); ctx.fill(); ctx.fillStyle = "#fff"; ctx.textAlign = "left"; ctx.textBaseline = "middle"; ctx.fillText(txt, x + s + 12, yy + 0.5); }
    EXH.push([x, y + d * 14]); if (V.mouse && Math.hypot(V.mouse.mx - x, V.mouse.my - (y + d * 14)) < 12) hov = { f, x, y: y + d * 14 }; }
  if (hov) { const f = hov.f, NYT = new Intl.DateTimeFormat("en-US", { timeZone: "America/New_York", hour: "2-digit", minute: "2-digit", second: "2-digit", hour12: false });
    const txt = `${f.side > 0 ? "Buy" : "Sell"} ${f.q} ${f.sym} @ ${fmtP(f.px)} · ${NYT.format(f.ts)}`; ctx.font = `600 11.5px Inter, ${FONTF}`; const w = ctx.measureText(txt).width + 16;
    ctx.fillStyle = "rgba(14,14,18,.94)"; rr(hov.x + 12, hov.y - 12, w, 24, 5); ctx.fill(); ctx.fillStyle = "#fff"; ctx.textAlign = "left"; ctx.textBaseline = "middle"; ctx.fillText(txt, hov.x + 20, hov.y); }
  ctx.restore(); ctx.textAlign = "left";
}
let LIVEX = [];
const usdT = (v) => `${v >= 0 ? "+" : "-"}${Math.abs(v).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })} USD`;
function drawLive(G) {
  LIVEX = []; const L = liveLines(); if (!L.length) return; ctx.save(); ctx.textBaseline = "middle";
  const LONG = "#089981ff", SHORT = "#f23645ff", DARK = "#131722f2";
  for (const l of L) {
    const y0 = Math.round(G.y(l.p)) + 0.5, off = y0 < G.PY0 + 12 ? -1 : y0 > G.PY1 - 12 ? 1 : 0, yy = off < 0 ? G.PY0 + 14.5 : off > 0 ? G.PY1 - 14.5 : y0; const b = l.b, moving = T.mv[b.id + l.w] != null, pv = PV[b.sym] || 1, eP = b.st === "open" ? b.e || null : b.lmt;
    const lc = l.w === "e" ? (b.side > 0 ? LONG : SHORT) : l.w === "sl" ? SHORT : LONG;
    if (!off) { ctx.strokeStyle = rgba(lc); ctx.lineWidth = 2; ctx.setLineDash(b.st === "open" ? [] : [6, 4]); line(G.PX0, yy, G.PX1, yy); ctx.setLineDash([]); ctx.lineWidth = 1; }   // off screen: only the tag, pinned to the edge
    // segments: [text, background]
    let segs;
    if (l.w === "e") { const v = brPnl(b); segs = [[`${b.side > 0 ? "" : "−"}${b.qty}`, b.side > 0 ? LONG : SHORT], [b.st === "open" ? (v == null ? "—" : usdT(v)) : `${b.side > 0 ? "BUY" : "SELL"} LMT ${fmtP(l.p)}`, b.st === "open" ? (v >= 0 ? "#0a7a5cff" : "#a3202dff") : DARK], ["×", DARK]]; }
    else { const v = eP ? (l.p - eP) * b.side * b.qty * pv : null; segs = [[String(b.qty), "#2a2e39f2"], [`${off ? (off < 0 ? "↑ " : "↓ ") : ""}${b.ordOnly ? (l.w === "sl" ? "STOP" : "LIMIT") : l.w.toUpperCase()}${off ? " " + fmtP(l.p) : ""}${v == null ? "" : "  " + usdT(v)}${moving ? " · moving…" : ""}`, l.w === "sl" ? "#a3202dff" : "#0a7a5cff"]]; if (b.ordOnly) segs.push(["×", DARK]); }
    ctx.font = `700 13px ${FONTF}`; const pad = 10, h = 24, ws = segs.map(([t]) => ctx.measureText(t).width + pad * 2), W = ws.reduce((a, c) => a + c, 0);
    let X = Math.round(G.PX0 + (G.PX1 - G.PX0) * 0.62 - W / 2); X = Math.max(G.PX0 + 4, Math.min(X, G.PX1 - W - 6));
    ctx.save(); ctx.shadowColor = "rgba(0,0,0,.6)"; ctx.shadowBlur = S.perf ? 0 : 10; ctx.fillStyle = "#000"; rr(X, yy - h / 2, W, h, 4); ctx.fill(); ctx.restore();
    let x = X; segs.forEach(([t, bg], i) => { ctx.fillStyle = rgba(bg); ctx.fillRect(x, yy - h / 2, ws[i], h); ctx.fillStyle = "#ffffff"; ctx.textAlign = "center"; ctx.fillText(t, x + ws[i] / 2, yy + 0.5);
      if (t === "×") LIVEX.push({ x, y: yy - h / 2, w: ws[i], h, id: b.id }); x += ws[i]; });
    ctx.strokeStyle = rgba(lc); ctx.lineWidth = 1.5; ctx.strokeRect(X + 0.75, yy - h / 2 + 0.75, W - 1.5, h - 1.5); ctx.lineWidth = 1;
    // price tag on the axis
    if (!off) ctx.fillStyle = rgba(l.w === "e" ? (b.side > 0 ? LONG : SHORT) : l.col); if (off) continue; rr(G.PX1 + 1, yy - 9, PS - 3, 18, 3); ctx.fill(); ctx.fillStyle = "#fff"; ctx.textAlign = "left"; ctx.font = `${S.scaleSize}px ${FONTF}`; ctx.fillText(fmtP(l.p), G.PX1 + 8, yy);
  }
  ctx.restore(); ctx.textAlign = "left";
}
const liveHit = (G, mx, my) => (mx > G.PX0 && mx < G.PX1 ? liveLines().filter((l) => l.drag).find((l) => Math.abs(G.y(l.p) - my) <= 6) : null);
window.__orders = { trips: () => execTrips().trips.map((t) => [t.e.side, t.q, t.e.px, t.x.px, Math.round(t.pnl)]), T, armed: () => ARMED, lines: () => liveLines().map((l) => [l.b.id, l.w, l.p]), x: () => LIVEX };     // test hook
let dtbKey = "";
function dtb() {
  const el = $("#dtb"), d = DR.find((x) => x.id === V.sel);
  if (!d || S.hideDr || !S.tools[d.type]) { if (!el.hidden) { el.hidden = true; dtbKey = ""; } return; }
  const s = stOf(d), key = JSON.stringify([d.id, s, d.lock]); el.hidden = false; if (key === dtbKey) return; dtbKey = key;
  const has = (k) => k in S.tools[d.type];
  const sw = (k, v, t) => `<button data-c="${k}" title="${t}"><span class="swc" style="width:22px;height:22px;padding:2px;border-radius:5px"><i style="background:${rgba(v)}"></i></span></button>`;
  el.innerHTML = (has("color") ? sw("color", s.color, "Line colour") : "") + (has("fill") ? sw("fill", s.fill, "Fill") : "") + (has("textColor") ? sw("textColor", s.textColor, "Text colour") : "")
    + (has("width") ? `<div class="sep"></div><button data-w title="Line width"><span class="lw" style="height:${s.width}px"></span>${s.width}px</button>` : "")
    + (has("dash") ? `<button data-dash title="Line style">${{ solid: "────", dash: "‒ ‒ ‒", dot: "· · · ·", dashdot: "‒ · ‒" }[s.dash]}</button>` : "")
    + `<div class="sep"></div><button data-act="settings" title="Settings">${ico("gear")}</button><button data-act="clone" title="Clone">${ico("clone")}</button><button data-act="lock" title="${d.lock ? "Unlock" : "Lock"}">${ico(d.lock ? "lock" : "unlock")}</button><button data-act="del" title="Remove (Delete)">${ico("trash")}</button>`;
}
// health check (23 Dec 2026): tells WHO froze. "feed" = no data arrived from NinjaTrader for a while (NinjaTrader / FlowBridge
// side); "page" = this browser tab could not draw (browser side). Last pause of each is kept on screen for 60 s.
// delay check: (arrival - trade time) for every live trade. The smallest value over ~2 min is the normal offset (PC clock vs
// exchange + normal path); anything far above it means the trade happened but reached us late = a real delay upstream.
function lagNote(ts) {
  const now = Date.now(), lag = now - ts, b = Math.floor(now / 30000); if (HL.lb !== b) { HL.lb = b; HL.lags.push(Infinity); if (HL.lags.length > 4) HL.lags.shift(); }
  HL.lags[HL.lags.length - 1] = Math.min(HL.lags[HL.lags.length - 1], lag); const base = Math.min(...HL.lags), dl = lag - base; HL.net[HL.ni % 200] = dl; HL.raw[HL.ni++ % 200] = lag;
  if (dl > 1000 && dl > HL.delay - (performance.now() - HL.delayAt > 60000 ? 1e9 : 0)) { HL.delay = dl; HL.delayAt = performance.now(); }
}
const HL = { raw: new Float64Array(200).fill(NaN), net: new Float64Array(200).fill(NaN), ni: 0, ins: new Float64Array(200).fill(NaN), ii: 0, pend: 0, lags: [], lb: 0, delay: 0, delayAt: 0, conn: 0, lastMsg: 0, feedGap: 0, feedAt: 0, pageGap: 0, pageAt: 0, lastFrame: 0 };
const pct = (a, q) => { const v = Array.from(a).filter(Number.isFinite).sort((x, y) => x - y); return v.length ? v[Math.min(v.length - 1, Math.floor(q * v.length))] : NaN; };
function latTxt() {   // Flow's own delay: data arrived -> on screen (p95), and how much later than usual the data itself is arriving (median)
  const a = pct(HL.ins, 0.95), n = pct(HL.net, 0.5); if (!Number.isFinite(a)) return "";
  return `⚡ ${a < 1 ? "<1" : a.toFixed(0)} ms` + (Number.isFinite(n) && n >= 1 ? ` · feed +${n.toFixed(0)} ms` : "");
}
window.__lat = () => ({ flow95: pct(HL.ins, 0.95), flow50: pct(HL.ins, 0.5), feed50: pct(HL.net, 0.5), age50: pct(HL.raw, 0.5) });   // age50 = PC clock minus trade time (median): compare Rithmic servers with it
function healthTxt() {
  const now = performance.now(), parts = []; const lt = latTxt(); if (lt && status === "on") parts.push(lt);
  if (status === "on" && HL.lastMsg) { const g = now - HL.lastMsg; if (g > 3000) parts.push(`⚠ no data ${(g / 1000).toFixed(0)}s (NinjaTrader)`); }
  const late = HL.delayAt && now - HL.delayAt < 60000;
  if (late) parts.push(`⚠ trades arrived ${(HL.delay / 1000).toFixed(1)}s LATE (NinjaTrader / Rithmic delay)`);
  else if (HL.feedAt && now - HL.feedAt < 60000) parts.push(`last pause ${(HL.feedGap / 1000).toFixed(1)}s = no trades (quiet market, not a delay)`);
  if (HL.pageAt && now - HL.pageAt < 60000) parts.push(`last page freeze ${(HL.pageGap / 1000).toFixed(1)}s (browser)`);
  if (HL.conn > 1) parts.push(`reconnected ${HL.conn - 1}x`);
  return parts.length ? " · " + parts.join(" · ") : status === "on" ? " · feed ok" : "";
}
let clockT = 0; function clock() { const now = Date.now(); if (now - clockT < 500) return; clockT = now; const el = $("#clock"), h = healthTxt(); el.textContent = `${NYS.format(D.lastTs || now)} New York${h}`; el.style.color = /⚠|freeze/.test(h) ? "#ff9f43" : ""; }

// ------------------------------------------------------------------ feed
let ws = null, status = "wait", retry = null;
function setStatus(s, txt) { status = s; $("#dot").className = "dot " + s; $("#conn").textContent = txt; dirty = true; }
function connect() {
  clearTimeout(retry); if (S.demo) return demo(); setStatus("wait", "connecting…");
  try { ws = new WebSocket(S.url); } catch { setStatus("off", "bad address"); return; }
  ws.onopen = () => { HL.conn++; D.src = "NinjaTrader"; setStatus("on", "NinjaTrader"); };
  ws.onmessage = (e) => { const t = performance.now(); if (HL.lastMsg && t - HL.lastMsg > 3000 && !D.hist) { HL.feedGap = t - HL.lastMsg; HL.feedAt = t; } HL.lastMsg = t; if (!HL.pend) HL.pend = t; INQ.push(e.data); if (!fastQ) { fastQ = true; fastCh.port2.postMessage(0); } };          // handled by pump() in the draw loop, a slice per frame
  ws.onclose = () => { ARMED = false; T.on = false; panelKey = ""; setStatus("off", "NinjaTrader offline - retrying"); retry = setTimeout(connect, 3000); };
}
let demoT = null, faking = false;
function fakeBubbles(on) {
  D.bigs = D.bigs.filter((g) => !g.fake);
  if (on) { let seed = 11; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
    for (const k of D.keys) { const b = D.bars.get(k); if (b.o == null) continue; const n = rnd() < 0.45 ? 1 + Math.floor(rnd() * 2) : 0;
      for (let i = 0; i < n; i++) D.bigs.push({ ts: k + Math.floor(rnd() * 59000), p: b.l + (b.h - b.l) * rnd(), s: 30 + Math.floor(rnd() * rnd() * 260), a: rnd() < 0.5 ? 1 : -1, n: 1, fake: true }); }
    D.bigs.sort((x, y) => x.ts - y.ts); }
  S.fakeBt = on; sv(SKEY, S); dirty = true;
}
// "fake": fill the chart with made-up candles right now, just to look at it (no reload, nothing saved). Again = back to live.
function fake() {
  if (faking) return location.reload();
  faking = true; clearTimeout(retry); if (ws) { ws.onclose = null; try { ws.close(); } catch { /* already closed */ } ws = null; }
  resetData(); cache = { ver: -1, tf: 0, A: [] };
  demo(); D.src = "Fake"; D.sym = "NQ FAKE"; setStatus("wait", "fake candles"); V.off = 0; V.auto = true; dirty = true;
}
function demo() {
  clearInterval(demoT); D.src = "Demo"; D.sym = "NQ DEMO"; setStatus("wait", "demo data (random)");
  let p = 21500, seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const gen = (ts) => { const n = 1 + Math.floor(rnd() * 4), dr = (rnd() - 0.5) * 0.6; for (let i = 0; i < n; i++) { const a = rnd() < 0.5 + dr ? 1 : -1; p += a * (rnd() < 0.35 ? D.tick : 0); const big = rnd() < 0.0025; onMsgs([{ k: "t", ts, p, s: big ? 30 + Math.floor(rnd() * rnd() * 220) : 1 + Math.floor(-Math.log(rnd() + 1e-9) * 2.5), a }]); } };
  const now = Date.now(); for (let ts = now - 400 * 60000; ts < now; ts += 250) gen(ts); demoT = setInterval(() => gen(Date.now()), 120);
}

// ------------------------------------------------------------------ drawings: history, hit test, create, edit
const hist = []; const commit = () => sv(DKEY, DR); const snap = () => { hist.push(JSON.stringify(DR)); if (hist.length > 100) hist.shift(); };
function undo() { if (!hist.length) return; DR = JSON.parse(hist.pop()); V.sel = null; sv(DKEY, DR); dirty = true; }
const ONE_CLICK = ["hline", "vline", "text", "long", "short", "hray"];
function hit(G, mx, my) {
  if (S.hideDr) return null; const near = (a, b, r = 6) => Math.abs(a - b) < r;
  for (const d of [...DR].reverse()) {
    const s = stOf(d);
    if (d.type === "hline") { if (near(my, G.y(d.p))) return { d, part: "body" }; }
    else if (d.type === "hray") { if (near(my, G.y(d.p)) && mx > G.x(G.iOf(d.t1)) - 6) return { d, part: "body" }; }
    else if (d.type === "fib") { const ax = G.x(G.iOf(d.t1)), bx = G.x(G.iOf(d.t2)), ay = G.y(d.p1), by = G.y(d.p2), R = s.extR ? G.PX1 : Math.max(ax, bx);
      if (Math.hypot(mx - ax, my - ay) < 8) return { d, part: "a" }; if (Math.hypot(mx - bx, my - by) < 8) return { d, part: "b" };
      if (mx > Math.min(ax, bx) - 4 && mx < R + 4 && my > Math.min(ay, by) - 4 && my < Math.max(ay, by) + 4) return { d, part: "body" }; }
    else if (d.type === "vline") { if (near(mx, G.x(G.iOf(d.t1)))) return { d, part: "body" }; }
    else if (d.type === "text") { ctx.font = `${s.bold ? "600 " : ""}${s.fontSize}px ${FONTF}`; const xx = G.x(G.iOf(d.t1)), yy = G.y(d.p1), w = ctx.measureText(s.text || "Text").width; if (mx > xx - 6 && mx < xx + w + 6 && Math.abs(my - yy) < s.fontSize) return { d, part: "body" }; }
    else if (d.type === "vp") { const ax = G.x(G.iOf(d.t1)), bx = G.x(G.iOf(d.t2)), P = profileOf(d.t1, d.t2 + G.tfms - 1, false, 1), top = P ? G.y((P.lo + P.tot.length) * D.tick) : G.PY0, bot = P ? G.y(P.lo * D.tick - D.tick) : G.PY1;
      if (my > top - 8 && my < bot + 8) { if (near(mx, ax)) return { d, part: "a" }; if (near(mx, bx)) return { d, part: "b" }; if (mx > Math.min(ax, bx) && mx < Math.max(ax, bx)) return { d, part: "body" }; } }
    else if (d.type === "trend" || d.type === "rect" || d.type === "ray" || d.type === "arrow") {
      const s2 = d.type === "ray" ? { ...s, extR: true } : s; { const s = s2;
      const ax = G.x(G.iOf(d.t1)), bx = G.x(G.iOf(d.t2)), ay = G.y(d.p1), by = G.y(d.p2);
      if (Math.hypot(mx - ax, my - ay) < 8) return { d, part: "a" }; if (Math.hypot(mx - bx, my - by) < 8) return { d, part: "b" };
      if (d.type === "rect") { if (Math.hypot(mx - ax, my - by) < 8) return { d, part: "ab" }; if (Math.hypot(mx - bx, my - ay) < 8) return { d, part: "ba" }; const X1 = Math.min(ax, s.extR ? G.PX1 : bx), X2 = Math.max(ax, s.extR ? G.PX1 : bx); if (mx > X1 && mx < X2 && my > Math.min(ay, by) && my < Math.max(ay, by)) return { d, part: "body" }; }
      else { const L = Math.hypot(bx - ax, by - ay) || 1, t = ((mx - ax) * (bx - ax) + (my - ay) * (by - ay)) / (L * L); if ((t > 0 || s.extL) && (t < 1 || s.extR) && Math.abs((by - ay) * mx - (bx - ax) * my + bx * ay - by * ax) / L < 5) return { d, part: "body" }; } }
    } else if (d.type === "pos") {
      const ax = G.x(G.iOf(d.t1)), bx = G.x(G.iOf(d.t2)), L = Math.min(ax, bx), R = Math.max(ax, bx);
      if (mx < L - 6 || mx > R + 6) continue;
      if (near(my, G.y(d.tp))) return { d, part: "tp" }; if (near(my, G.y(d.sl))) return { d, part: "sl" }; if (near(mx, R) && near(my, G.y(d.e))) return { d, part: "w" };
      if (my > Math.min(G.y(d.tp), G.y(d.sl)) && my < Math.max(G.y(d.tp), G.y(d.sl))) return { d, part: "body" };
    }
  }
  return null;
}
function newPos(side, e, t1, t2) { const G = geo(), sl = snapP(e - side * S.stopPts), tp = snapP(e + side * S.rr * Math.abs(e - sl)); snap(); const d = { id: uid(), type: "pos", side, e: snapP(e), sl, tp, t1, t2: t2 ?? t1 + 25 * G.tfms }; DR.push(d); V.sel = d.id; commit(); dirty = true; return d; }
function straight(e, d) { if ((e.shiftKey || V.shift) && ["trend", "ray", "arrow"].includes(d.type)) d.p2 = d.p1; }
function finishCreate() {
  const c = V.create; V.create = null; if (!c) return; const d = c.d;
  if (d.type === "ruler") { V.ruler = d; if (!c.keepTool) setTool("cross"); return; }
  if (d.type === "vp" && d.t2 < d.t1) [d.t1, d.t2] = [d.t2, d.t1];
  if (d.t1 === d.t2 && d.p1 === d.p2 && d.type !== "vp") { setTool("cross"); return; }
  snap(); DR.push(d); V.sel = d.id; commit(); setTool("cross");
}
function textEditor(d) {
  const G = geo(), inp = document.createElement("input"); inp.className = "txtin"; inp.value = stOf(d).text || ""; inp.style.left = G.x(G.iOf(d.t1)) + "px"; inp.style.top = G.y(d.p1) - 16 + "px"; document.body.append(inp); inp.focus(); inp.select();
  let closed = false; const done = (ok) => { if (closed) return; closed = true; if (ok) { d.s = { ...(d.s || {}), text: inp.value || "Text" }; commit(); } inp.remove(); dirty = true; };
  inp.onkeydown = (e) => { if (e.key === "Enter") done(true); if (e.key === "Escape") done(false); e.stopPropagation(); }; inp.onblur = () => done(true);
}
cv.addEventListener("wheel", (e) => {
  e.preventDefault(); const G = geo(), r = cv.getBoundingClientRect(), mx = e.clientX - r.left;
  if (e.ctrlKey || e.metaKey || Math.abs(e.deltaX) < Math.abs(e.deltaY)) { const before = G.ix(mx), f = e.deltaY > 0 ? 0.9 : 1.1; V.barW = Math.max(1.5, Math.min(60, V.barW * f)); if (mx < G.PX1) { const G2 = geo(); V.off += G2.ix(mx) - before; } }
  else V.off += e.deltaX / V.barW;
  V.off = Math.max(-300, V.off); dirty = true;
}, { passive: false });
cv.addEventListener("mousedown", (e) => {
  closeMenus(); if (e.button !== 0) return; const G = geo(), r = cv.getBoundingClientRect(), mx = e.clientX - r.left, my = e.clientY - r.top, P = pointAt(G, mx, my, e);
  if (V.create) { if (!V.create.dragging) { const c = V.create.d; c.t2 = c.type === "vp" ? P.tc : P.t; c.p2 = P.p; straight(e, c); finishCreate(); } return; }   // second click finishes
  V.ruler = null;
  if (mx > G.PX1 && mx < G.PX1 + PS && my < G.PY1) { V.drag = { kind: "yscale", my, lo: G.py(G.PY1), hi: G.py(G.PY0) }; return; }
  if (my > G.PY1 && my < G.PY1 + TS) { V.drag = { kind: "xscale", mx, w: V.barW }; return; }
  const xb = LIVEX.find((r) => mx >= r.x && mx <= r.x + r.w && my >= r.y && my <= r.y + r.h); if (xb) { if (xb.id.startsWith("pos|")) { if (confirm(`Close the whole ${xb.id.slice(4)} position at market?`)) tsend({ cmd: "flatsym", acct: S.tacct, sym: xb.id.slice(4) }); } else if (xb.id.startsWith("o|")) tsend({ cmd: "cxo", acct: S.tacct, oid: xb.id.slice(2) }); else tsend({ cmd: "close", id: xb.id }); return; }   // x on a tag
  const lh = liveHit(G, mx, my); if (lh) { V.drag = { kind: "order", id: lh.b.id, w: lh.w, p0: lh.p, px: null }; return; }
  const tool = V.tool;
  if (ONE_CLICK.includes(tool)) {
    if ((tool === "long" || tool === "short") && ARMED && V.orderClick) { V.orderClick = false; sendBracket(tool === "long" ? 1 : -1, P.p); }   // only the panel's Buy / Sell @ click sends (a limit); the rail tool only draws
    else if (tool === "long" || tool === "short") newPos(tool === "long" ? 1 : -1, P.p, P.t);
    else { snap(); const d = { id: uid(), type: tool, t1: P.t, p1: P.p, p: P.p, s: {} }; DR.push(d); V.sel = d.id; commit(); if (tool === "text") textEditor(d); }
    setTool("cross"); return;
  }
  if (["trend", "rect", "vp", "ruler", "ray", "arrow", "fib"].includes(tool)) { const tt = tool === "vp" ? P.tc : P.t; V.create = { d: { id: uid(), type: tool, t1: tt, p1: P.p, t2: tt, p2: P.p, s: {}, ...(tool === "vp" ? { c: 1 } : {}) }, mx, my, dragging: false, down: true }; return; }
  if (e.shiftKey && (tool === "cross" || tool === "cursor")) { V.create = { d: { id: uid(), type: "ruler", t1: P.t, p1: P.p, t2: P.t, p2: P.p, s: {} }, mx, my, dragging: false, down: true, keepTool: true }; return; }   // TradingView: Shift + click = measure
  const h = hit(G, mx, my);
  if (h) { V.sel = h.d.id; if (e.altKey) { cloneDr(h.d, 0); } if (!h.d.lock) { snap(); V.drag = { kind: "edit", h: e.altKey ? { d: DR[DR.length - 1], part: "body" } : h, orig: structuredClone(e.altKey ? DR[DR.length - 1] : h.d), P0: P, my0: my }; } dirty = true; return; }
  V.sel = null; V.drag = { kind: "pan", mx, my, off: V.off, lo: G.py(G.PY1), hi: G.py(G.PY0) }; dirty = true;
});
window.addEventListener("mousemove", (e) => {
  const r = cv.getBoundingClientRect(), mx = e.clientX - r.left, my = e.clientY - r.top; V.mouse = { mx, my }; dirty = true;
  const G = geo(), P = pointAt(G, mx, my, e), c = V.create, d = V.drag;
  if (c) { if (c.down && Math.hypot(mx - c.mx, my - c.my) > 4) c.dragging = true; c.d.t2 = c.d.type === "vp" ? P.tc : P.t; c.d.p2 = P.p; straight(e, c.d); return; }
  if (!d && !c) { const hb = BIGS.slice().reverse().find(([x, y, r]) => Math.hypot(mx - x, my - y) <= r + 2); if (hb !== V.hb) { V.hb = hb || null; dirty = true; } }
  if (!d) { const hh = hit(G, mx, my), hid = hh && hh.d.type === "pos" ? hh.d.id : null; if (hid !== V.hov) { V.hov = hid; fullGen++; dirty = true; } }
  if (!d && LIVEX.some((r) => mx >= r.x && mx <= r.x + r.w && my >= r.y && my <= r.y + r.h)) { cv.style.cursor = "pointer"; return; }
  if (!d && liveHit(G, mx, my)) { cv.style.cursor = "ns-resize"; return; }
  if (!d) { cv.style.cursor = mx > G.PX1 && mx < G.PX1 + PS ? "ns-resize" : my > G.PY1 && my < G.PY1 + TS ? "ew-resize" : V.tool !== "cross" && V.tool !== "cursor" ? "crosshair" : hit(G, mx, my) ? "pointer" : V.tool === "cross" ? "crosshair" : "default"; return; }
  if (d.kind === "order") { d.px = snapP(G.py(my)); return; }
  if (d.kind === "pan") { V.off = d.off + (mx - d.mx) / V.barW; if (!V.auto || Math.abs(my - d.my) > 30) { V.auto = false; const dp = (my - d.my) / G.PH * (d.hi - d.lo); V.yLo = d.lo + dp; V.yHi = d.hi + dp; } }
  else if (d.kind === "yscale") { const f = Math.exp((my - d.my) / 150), cc = (d.lo + d.hi) / 2, h = (d.hi - d.lo) / 2 * f; V.auto = false; V.yLo = cc - h; V.yHi = cc + h; }
  else if (d.kind === "xscale") V.barW = Math.max(1.5, Math.min(60, d.w * Math.exp((mx - d.mx) / 150)));
  else if (d.kind === "edit") {
    const o = d.orig, x = d.h.d, part = d.h.part, dt = P.t - d.P0.t, dp = snapP(G.py(my) - G.py(d.my0));
    if (x.type === "hline") x.p = snapP(o.p + dp);
    else if (x.type === "hray") { x.p = snapP(o.p + dp); x.t1 = o.t1 + dt; }
    else if (x.type === "vline") x.t1 = o.t1 + dt;
    else if (x.type === "text") { x.t1 = o.t1 + dt; x.p1 = snapP(o.p1 + dp); }
    else if (x.type === "pos") { if (part === "tp") x.tp = P.p; else if (part === "sl") x.sl = P.p; else if (part === "w") x.t2 = Math.max(o.t1 + G.tfms, P.t); else { x.e = snapP(o.e + dp); x.sl = snapP(o.sl + dp); x.tp = snapP(o.tp + dp); x.t1 = o.t1 + dt; x.t2 = o.t2 + dt; } }
    else if (part === "a") { x.t1 = x.type === "vp" ? P.tc : P.t; if (x.type !== "vp") x.p1 = (e.shiftKey && x.type === "trend") ? x.p2 : P.p; }
    else if (part === "b") { x.t2 = x.type === "vp" ? P.tc : P.t; if (x.type !== "vp") x.p2 = (e.shiftKey && x.type === "trend") ? x.p1 : P.p; }
    else if (part === "ab") { x.t1 = P.t; x.p2 = P.p; } else if (part === "ba") { x.t2 = P.t; x.p1 = P.p; }
    else if (x.type === "vp") { const db = Math.round((P.t - d.P0.t) / G.tfms) * G.tfms; x.t1 = o.t1 + db; x.t2 = o.t2 + db; }
    else { x.t1 = o.t1 + dt; x.t2 = o.t2 + dt; if (o.p1 != null) { x.p1 = snapP(o.p1 + dp); x.p2 = snapP(o.p2 + dp); } }
  }
});
window.addEventListener("mouseup", () => {
  const c = V.create; if (c) { c.down = false; if (c.dragging) finishCreate(); return; }
  if (V.drag?.kind === "order") { const o = V.drag; if (o.px != null && o.px !== o.p0) { T.mv[o.id + o.w] = o.px; const msg = o.id.startsWith("o|") ? { cmd: "mvo", acct: S.tacct, oid: o.id.slice(2), px: o.px } : { cmd: "mv", id: o.id, w: o.w, px: o.px }; if (!tsend(msg)) T.mv = {}; } }
  if (V.drag?.kind === "edit") { if (JSON.stringify(V.drag.orig) === JSON.stringify(V.drag.h.d)) hist.pop(); commit(); }
  V.drag = null; dirty = true;
});
cv.addEventListener("dblclick", (e) => {
  const r = cv.getBoundingClientRect(), G = geo(), mx = e.clientX - r.left, my = e.clientY - r.top, h = hit(G, mx, my);
  if (h) { if (h.d.type === "text") textEditor(h.d); else openDrawSettings(h.d); return; }
  V.auto = true; if (mx < G.PX1 && my < G.PY1) V.off = 0; dirty = true;
});
cv.addEventListener("mouseleave", () => { if (!V.drag && !V.create) { V.mouse = null; dirty = true; } });
cv.addEventListener("contextmenu", (e) => { e.preventDefault(); if (V.create) { V.create = null; setTool("cross"); return; } const r = cv.getBoundingClientRect(), G = geo(), mx = e.clientX - r.left, my = e.clientY - r.top, h = hit(G, mx, my); if (h) V.sel = h.d.id; ctxMenu(e.clientX, e.clientY, G, mx, my, h?.d); dirty = true; });

let tfBox = null;
window.addEventListener("keydown", (e) => {
  if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") { e.preventDefault(); palette(); return; }
  if (e.key === "Shift") V.shift = true; if (e.key === "Control") { V.ctrl = true; dirty = true; }
  if (e.target.closest?.("input,select,textarea")) return;
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "z") { undo(); e.preventDefault(); return; }
  if (e.key === "Escape") { if (tfBox) { tfBox.remove(); tfBox = null; V.tfType = ""; } else { V.sel = null; V.create = null; V.ruler = null; setTool("cross"); closeMenus(); } dirty = true; return; }
  if ((e.key === "Delete" || (e.key === "Backspace" && !tfBox)) && V.sel) { snap(); DR = DR.filter((d) => d.id !== V.sel); V.sel = null; commit(); dirty = true; return; }
  if (e.altKey && e.key.toLowerCase() === "r") { V.auto = true; V.off = 0; dirty = true; return; }
  if (!e.altKey && !e.ctrlKey && !e.metaKey && !tfBox && (e.key.toLowerCase() === "c" || e.key.toLowerCase() === "l") && !e.target.closest?.("input,textarea,select")) { tg(e.key.toLowerCase() === "c" ? "cvd" : "ladder"); dirty = true; return; }
  if (!e.altKey && !e.ctrlKey && !e.metaKey && e.key.toLowerCase() === "f" && !tfBox) { tg("fp"); if (S.fp && V.barW < 60) { V.barW = 72; } dirty = true; return; }
  if (e.altKey && e.key.toLowerCase() === "t") { setTool("trend"); return; } if (e.altKey && e.key.toLowerCase() === "h") { setTool("hline"); return; }
  if (/^[0-9]$/.test(e.key) || (tfBox && /^[hmHM]$/.test(e.key))) {
    V.tfType += e.key.toLowerCase(); if (!tfBox) { tfBox = document.createElement("div"); tfBox.className = "tfbox glass"; document.body.append(tfBox); }
    tfBox.innerHTML = `<small>Change interval</small><div>${V.tfType}</div>`; e.preventDefault(); return;
  }
  if (tfBox && e.key === "Backspace") { V.tfType = V.tfType.slice(0, -1); tfBox.innerHTML = `<small>Change interval</small><div>${V.tfType}</div>`; return; }
  if (tfBox && e.key === "Enter") { const m = /^(\d+)(h|m)?$/.exec(V.tfType); if (m) setTf(+m[1] * (m[2] === "h" ? 60 : 1)); tfBox.remove(); tfBox = null; V.tfType = ""; }
});
window.addEventListener("keyup", (e) => { if (e.key === "Shift") V.shift = false; if (e.key === "Control") { V.ctrl = false; V.magPt = null; dirty = true; } });
window.addEventListener("blur", () => { V.ctrl = false; V.shift = false; V.magPt = null; });

// ------------------------------------------------------------------ menus
function closeMenus() { document.querySelectorAll(".menu,.cpop").forEach((m) => m.remove()); }
function menu(x, y, items) {
  closeMenus(); const m = document.createElement("div"); m.className = "menu";
  m.innerHTML = items.map((it, i) => it === "-" ? `<div class="msep"></div>` : it.h ? `<div class="mh">${it.h}</div>` : `<div class="mi ${it.dis ? "dis" : ""} ${it.red ? "red" : ""}" data-i="${i}">${it.ck !== undefined ? `<span class="ck">${it.ck ? "✓" : ""}</span>` : it.ic ? ico(it.ic, 16) : `<span class="ck"></span>`}<span>${it.t}</span>${it.k ? `<span class="k">${it.k}</span>` : ""}</div>`).join("");
  document.body.append(m); const R = m.getBoundingClientRect(); m.style.left = Math.max(6, Math.min(x, innerWidth - R.width - 6)) + "px"; m.style.top = Math.max(6, Math.min(y, innerHeight - R.height - 6)) + "px";
  m.onclick = (ev) => { const i = ev.target.closest(".mi")?.dataset.i; if (i == null) return; m.remove(); items[i].f?.(); dirty = true; };
  setTimeout(() => document.addEventListener("mousedown", function off(ev) { if (!m.contains(ev.target)) { m.remove(); document.removeEventListener("mousedown", off); } }), 0);
}
const NAMES = { long: "Long position", short: "Short position", ruler: "Measure", cross: "Crosshair", cursor: "Cursor", trend: "Trend line", hline: "Horizontal line", vline: "Vertical line", rect: "Rectangle", text: "Text", vp: "Volume profile", ray: "Ray", arrow: "Arrow", hray: "Horizontal ray", fib: "Fib retracement" };
function ctxMenu(cx, cy, G, mx, my, d) {
  const p = snapP(G.py(my)), t = G.tOf(Math.round(G.ix(mx)));
  if (d) return menu(cx, cy, [{ h: NAMES[d.type] || (d.side > 0 ? "Long position" : "Short position") }, { t: "Settings…", ic: "gear", f: () => openDrawSettings(d) },
    { t: "Clone", ic: "clone", k: "Alt+drag", f: () => cloneDr(d) }, { t: "Bring to front", ic: "front", f: () => { snap(); DR = DR.filter((x) => x !== d).concat(d); commit(); } }, { t: d.lock ? "Unlock" : "Lock", ic: d.lock ? "unlock" : "lock", f: () => { d.lock = !d.lock; commit(); } },
    ...(d.type === "vp" ? [{ t: "Extend VAH / VAL right", ck: (d.ext || S.vpExtend) !== "off", f: () => { snap(); d.ext = (d.ext || S.vpExtend) !== "off" ? "off" : (S.vpExtend === "all" ? "all" : "va"); commit(); } }] : []),
    ...(S.tools[d.type] ? [{ t: "Save style as default", ic: "palette", f: () => { S.tools[d.type] = stOf(d); sv(SKEY, S); } }] : []), "-", { t: "Remove", ic: "trash", k: "Del", red: true, f: () => { snap(); DR = DR.filter((x) => x !== d); V.sel = null; commit(); } }]);
  menu(cx, cy, [
    { t: "Reset chart view", ic: "reset", k: "Alt+R", f: () => { V.auto = true; V.off = 0; } }, "-",
    { t: `Horizontal line at ${fmtP(p)}`, ic: "hline", f: () => { snap(); DR.push({ id: uid(), type: "hline", p, s: {} }); commit(); } },
    { t: `Long position at ${fmtP(p)}`, ic: "long", f: () => newPos(1, p, t) }, { t: `Short position at ${fmtP(p)}`, ic: "short", f: () => newPos(-1, p, t) },
    { t: `Copy price ${fmtP(p)}`, ic: "copy", f: () => navigator.clipboard?.writeText(fmtP(p)) }, "-",
    { h: "Indicators" }, { t: "Footprint (bid x ask)", ck: S.fp, k: "F", f: () => tg("fp") }, { t: "CVD pane", ck: S.cvd, k: "C", f: () => tg("cvd") }, { t: "Price ladder (sold / bought)", ck: S.ladder, k: "L", f: () => tg("ladder") }, { t: "Big Trades", ck: S.bt, f: () => tg("bt") }, { t: "Session volume profile (D-VP)", ck: S.dvp, f: () => tg("dvp") }, { t: "VWAP", ck: S.vwap, f: () => tg("vwap") }, "-",
    { t: "Magnet", ck: S.magnet, k: "or hold Ctrl", f: () => { S.magnet = !S.magnet; sv(SKEY, S); syncTogs(); } }, { t: S.hideDr ? "Show drawings" : "Hide drawings", ic: S.hideDr ? "eye" : "eyeoff", f: () => { S.hideDr = !S.hideDr; sv(SKEY, S); syncTogs(); } },
    { t: "Undo", ic: "undo", k: "Ctrl+Z", dis: !hist.length, f: undo }, { t: "Remove all drawings", ic: "trash", red: true, dis: !DR.length, f: () => { snap(); DR = []; V.sel = null; commit(); } }, "-",
    { t: "Trading panel", ck: S.panel, f: () => { S.panel = !S.panel; sv(SKEY, S); panelKey = ""; } }, { t: "Settings…", ic: "gear", f: () => openSettings("symbol") },
  ]);
}
function cloneDr(d, shift = 3) { snap(); const c = structuredClone(d); c.id = uid(); const G = geo(); for (const k of ["t1", "t2"]) if (c[k] != null) c[k] += shift * G.tfms; DR.push(c); V.sel = c.id; commit(); return c; }
function tg(k) { S[k] = !S[k]; sv(SKEY, S); syncTogs(); }

// ------------------------------------------------------------------ colour popover: palette + custom + hex + opacity
function colorPop(anchor, value, onChange) {
  closeMenus(); let v = h8(value); const pop = document.createElement("div"); pop.className = "cpop";
  const paint = () => { pop.querySelector("[data-op]").value = Math.round(alphaOf(v) * 100); pop.querySelector("[data-opv]").textContent = Math.round(alphaOf(v) * 100) + "%"; pop.querySelector("[data-hex]").value = v.slice(0, 7); pop.querySelector("[data-pv]").style.background = rgba(v); };
  pop.innerHTML = `<div class="pal">${PALETTE.map((c) => `<span style="background:${c}" data-p="${c}"></span>`).join("")}</div>
    <div class="r2"><label class="cust" title="Custom colour">+<input type="color" data-cu value="${v.slice(0, 7)}"></label><input class="hex" data-hex maxlength="7"><span class="swc" style="width:26px;height:26px;padding:2px;margin-left:auto"><i data-pv></i></span></div>
    <div class="r2"><span>Opacity</span><input type="range" min="0" max="100" data-op><span data-opv style="width:36px;text-align:right"></span></div>`;
  document.body.append(pop); const R = anchor.getBoundingClientRect(), P = pop.getBoundingClientRect();
  pop.style.left = Math.max(8, Math.min(R.left, innerWidth - P.width - 8)) + "px"; pop.style.top = (R.bottom + P.height + 8 > innerHeight ? R.top - P.height - 6 : R.bottom + 6) + "px";
  const set = (nv) => { v = nv; paint(); onChange(v); };
  pop.addEventListener("click", (e) => { const c = e.target.dataset.p; if (c) set(c + v.slice(7)); });
  pop.addEventListener("input", (e) => { if (e.target.dataset.op !== undefined) set(withA(v, e.target.value / 100)); if (e.target.dataset.cu !== undefined) set(e.target.value + v.slice(7)); if (e.target.dataset.hex !== undefined && /^#[0-9a-f]{6}$/i.test(e.target.value)) set(e.target.value.toLowerCase() + v.slice(7)); });
  paint(); setTimeout(() => document.addEventListener("mousedown", function off(ev) { if (!pop.contains(ev.target) && !anchor.contains(ev.target)) { pop.remove(); document.removeEventListener("mousedown", off); } }), 0);
}

// ------------------------------------------------------------------ settings dialogs (chart + drawing)
const swatch = (k, v) => `<span class="swc" data-col="${k}"><i style="background:${rgba(v)}"></i></span>`;
function field(obj, [lab, type, a, b, c]) {
  const ck = (k) => `<input class="cb" type="checkbox" data-k="${k}" ${obj[k] ? "checked" : ""}>`;
  if (type === "pair") return `<div class="row"><label>${ck(a)}${lab}</label><div class="ctl">${swatch(b, obj[b])}${swatch(c, obj[c])}</div></div>`;
  if (type === "modes") return `<div class="modebtns">${Object.entries(MODES).map(([k, M]) => `<button class="pset ${S.mode === k ? "on" : ""}" data-modebtn="${k}"><b>${M.name}</b><small>${{ flow: "order flow, systematic", mira: "light and clean", flowplus: "pro order flow: footprint, profile, ladder" }[k]}</small></button>`).join("")}</div>`;
  if (type === "presets") return `<div class="presets">${Object.entries(PRESETS).map(([id, P]) => `<button class="pset ${obj.theme === id ? "on" : ""}" data-preset="${id}"><span class="strip"><i style="background:${rgba(withA(P.bg, 1))}"></i><i style="background:${rgba(P.accent)}"></i><i style="background:${rgba(P.longBtn)}"></i><i style="background:${rgba(P.shortBtn)}"></i></span><b>${P.name}</b><small>${P.sub}</small></button>`).join("")}</div>`;
  if (type === "integrations") { const on = status === "on" && D.src === "NinjaTrader";
    const I = [["ninjatrader.png", "NinjaTrader 8", on ? "connected" : "offline", on], ["tradovate.png", "Tradovate", "Lucid login, inside NinjaTrader", on], ["lucid.png", "Lucid Trading", "prop account", on], ["nasdaq.png", "Nasdaq-100", "NQ / MNQ futures", true],
      ["cme.png", "CME Group", "exchange (Globex)", true], ["tradingview.png", "TradingView", "charts + Pine scripts", true], ["claude.svg", "Claude Code", "research loop + Edge Lab", true], ["openai.svg", "ChatGPT", "not connected", false]];
    return `<div class="integ">${I.map(([img, nm, sub, ok]) => `<div class="icard"><img src="/img/brands/${img}" alt=""><div><b>${nm}</b><small>${sub}</small></div><span class="st ${ok ? "ok" : ""}"></span></div>`).join("")}</div>`; }
  if (type === "note") return `<div class="row note-row"><span>${lab}</span><span></span></div>`;
  if (type === "check") return `<div class="row"><label>${ck(a)}${lab}</label><span></span></div>`;
  if (type === "checkcolor") return `<div class="row"><label>${ck(a)}${lab}</label><div class="ctl">${swatch(b, obj[b])}</div></div>`;
  if (type === "color") return `<div class="row"><label>${lab}</label><div class="ctl">${swatch(a, obj[a])}</div></div>`;
  if (type === "colors") return `<div class="row"><label>${lab}</label><div class="ctl">${swatch(a, obj[a])}${swatch(b, obj[b])}</div></div>`;
  if (type === "colornum") return `<div class="row"><label>${lab}</label><div class="ctl">${swatch(a, obj[a])}<input class="inp" style="width:70px" type="number" data-k="${b}" value="${obj[b]}"></div></div>`;
  if (type === "num") return `<div class="row"><label>${lab}</label><input class="inp" type="number" step="any" data-k="${a}" value="${obj[a]}"></div>`;
  if (type === "range") return `<div class="row"><label>${lab}</label><div class="ctl"><input class="rng" type="range" min="${b ?? 0}" max="${c ?? 100}" data-k="${a}" value="${obj[a]}"><span style="width:34px;text-align:right;color:var(--text-2)" data-rv="${a}">${obj[a]}</span></div></div>`;
  if (type === "select") return `<div class="row"><label>${lab}</label><select class="sel" data-k="${a}">${b.map(([v, t]) => `<option value="${v}" ${String(obj[a]) === String(v) ? "selected" : ""}>${t}</option>`).join("")}</select></div>`;
  if (type === "linestyle") return `<div class="row"><label>${lab}</label><div class="ctl">${swatch(a, obj[a])}<select class="sel" style="width:80px" data-k="${b}">${[1, 2, 3, 4].map((w) => `<option value="${w}" ${+obj[b] === w ? "selected" : ""}>${w}px</option>`).join("")}</select><select class="sel" style="width:110px" data-k="${c}">${[["solid", "Solid"], ["dash", "Dashed"], ["dot", "Dotted"], ["dashdot", "Dash-dot"]].map(([v, t]) => `<option value="${v}" ${obj[c] === v ? "selected" : ""}>${t}</option>`).join("")}</select></div></div>`;
  return `<div class="row"><label>${lab}</label><input class="inp" style="width:240px" data-k="${a}" value="${obj[a] ?? ""}"></div>`;
}
const DASHES = [["solid", "Solid"], ["dash", "Dashed"], ["dot", "Dotted"]];
const TABS = [
  ["ui", "Theme", "palette", [["MODE (theme + layout in one click)", [["", "modes"]]], ["THEMES (interface, chart, candles and bubbles)", [["", "presets"]]], ["LOOK", [["Glass - see-through panels over glowing orbs (any theme)", "check", "glass"]]], ["GLOWING ORBS (behind the chart and the glass)", [["Show orbs", "check", "orbs"], ["Strength", "range", "orbPower", 0, 100], ["Slow motion", "check", "orbMove"], ["Orb 1 / orb 2", "colors", "orbA", "orbB"], ["Orb 3", "color", "orbC"]]],
    ["GLASS PANELS", [["Panels colour + transparency", "color", "uiGlass"], ["Blur", "range", "uiBlur", 0, 40], ["Borders", "color", "uiEdge"]]],
    ["TEXT & ACCENT", [["Text / secondary text", "colors", "uiText", "uiText2"], ["Accent (tools, switches, focus)", "color", "accent"], ["LONG / SHORT buttons", "colors", "longBtn", "shortBtn"]]],
    ["TIP", [["Orbs only show through a chart background with some transparency (Canvas tab) - the Aurora preset sets both.", "note"]]]]],
  ["symbol", "Symbol", "candles", [["CANDLES (colour + transparency each)", [["Body", "pair", "showBody", "bodyUp", "bodyDn"], ["Borders", "pair", "showBorder", "borderUp", "borderDn"], ["Wick", "pair", "showWick", "wickUp", "wickDn"]]], ["CHART LAYERS", [["Volume bars", "check", "volBars"], ["Volume bars opacity", "range", "volOp", 5, 100], ["Symbol watermark", "check", "watermark"], ["Session open markers (Globex 18:00 / RTH 09:30)", "check", "sessLines"], ["Live price dot", "check", "liveDot"]]]]],
  ["status", "Status line", "ind", [["INSTRUMENT", [["Title", "check", "stTitle"], ["Chart values", "check", "stValues"], ["Bar change values", "check", "stChange"], ["Volume", "check", "stVolume"]]], ["INDICATORS", [["Titles", "check", "stInd"]]], ["TEXT", [["Text colour", "color", "legendText"], ["Values up / down", "colors", "legendUp", "legendDn"]]]]],
  ["scales", "Scales and lines", "ruler", [["PRICE LABELS & LINES", [["Last price line", "check", "lastLine"], ["Countdown to bar close", "check", "countdown"], ["Last price label up / down", "colors", "upLabel", "dnLabel"]]], ["SCALES", [["Text colour + size", "colornum", "scaleText", "scaleSize"], ["Scale border", "color", "scaleLine"], ["Crosshair label / its text", "colors", "crossLabel", "crossLabelText"]]]]],
  ["canvas", "Canvas", "rect", [["CHART BASIC STYLES", [["Background", "color", "bg"], ["Vertical grid lines", "checkcolor", "vgrid", "gridColor"], ["Horizontal grid lines", "checkcolor", "hgrid", "gridColor"], ["Cursor lines", "color", "cross"], ["Cursor line style", "select", "crossDash", DASHES]]], ["MARGINS", [["Top %", "num", "mTop"], ["Bottom %", "num", "mBot"], ["Right (bars)", "num", "mRight"]]]]],
  ["bt", "Big Trades", "eye", [["DATA SETTINGS", [["Show", "check", "bt"], ["Input data", "select", "aggMode", [["ts", "Aggregate trades (same time + side)"], ["100ms", "Aggregate within 100 ms"], ["none", "Single prints (no aggregation)"]]], ["Filter min", "num", "filterMin"], ["Filter max (0 = none)", "num", "filterMax"]]], ["PLOT SETTINGS", [["Bubble style", "select", "btStyle", [["solid", "Solid disc, number outside"], ["ring", "Ring, number inside"], ["fill", "Soft fill"]]], ["Centre on the candle (off = at the time of the trade)", "check", "btCenter"], ["Show text", "check", "showText"], ["Text colour (ring / fill)", "color", "btText"], ["Smallest bubble (px radius)", "num", "btMinR"], ["Biggest bubble (px radius)", "num", "btMaxR"], ["Contracts for the biggest bubble", "num", "btCap"], ["SIZES NEVER CHANGE WITH ZOOM: a bubble\u2019s size comes only from its contracts", "note"], ["Minimum opacity", "range", "minOp"], ["Maximum opacity", "range", "maxOp"], ["Ask / Bid colour", "colors", "askColor", "bidColor"]]]]],
  ["vp", "Volume Profile", "vp", [["SESSION PROFILE (D-VP)", [["Show", "check", "dvp"], ["Session", "select", "dvpSess", [["ETH", "Full session (from 18:00)"], ["RTH", "RTH only (09:30-16:00)"]]]]], ["DRAWN PROFILE", [["Profile width (% of the range)", "range", "vpWidth", 10, 100], ["Range box", "color", "vpBox"], ["Value area labels", "select", "vpLabelMode", [["full", "Full - Value Area High / Low + POC prices"], ["simple", "Simple - small Shorts (VAH) / Longs (VAL)"], ["off", "Off"]]]]], ["VALUE AREA", [["% Value area", "num", "va"], ["Inside / outside", "colors", "inColor", "outColor"], ["VAH / VAL lines", "color", "vaLine"], ["Extend right (drawn profiles, follows the chart)", "select", "vpExtend", [["off", "Off"], ["va", "VAH / VAL"], ["all", "VAH / VAL + POC"]]]]], ["POINT OF CONTROL", [["Colour", "color", "pocColor"]]], ["PEAK AND VALLEY", [["Valleys (LVN)", "checkcolor", "valleys", "valleyColor"], ["Sensitivity", "range", "sens", 5, 80], ["Max valleys", "num", "maxValleys"]]], ["VWAP / DELTA", [["VWAP line on chart", "check", "vwap"], ["VWAP session", "select", "vwapSess", [["ETH", "Full session (from 18:00)"], ["RTH", "RTH (from 09:30)"]]], ["VWAP colour", "color", "vwapColor"], ["VWAP bands (1 and 2 standard deviations)", "check", "vwapBands"], ["Delta + / −", "colors", "deltaPos", "deltaNeg"]]]]],
  ["avp", "AVP zones", "vp", [["AVP (your Pine indicator, built in)", [["Show", "check", "avp"], ["Days to show", "num", "avpDays"], ["Fill transparency %", "range", "avpTransp", 0, 100], ["Upper / lower zones", "colors", "avpUp", "avpDn"], ["Blue zone", "color", "avpBlue"], ["Zone labels", "check", "avpLbl"]]],
    ["MODEL", [["ε  blue half-height (share of price)", "num", "avpEps"], ["λ  ladder step (x mean σ)", "num", "avpLam"]]],
    ["10:00 PIERCE SIGNAL", [["Show signals + results", "check", "avpSig"], ["Stop (x ladder step S)", "num", "avpStop"], ["Target (x stop)", "num", "avpTgt"], ["Window 09:45-10:05 NY, pierce within 30 min, out after 90 min or 15:55, one a day. Trades and win % show in the status line.", "note"]]]]],
  ["fp", "Footprint", "candles", [["FOOTPRINT", [["Show", "check", "fp"], ["Style", "select", "fpMode", [["profile", "Bid / ask bars (strong rows stand out)"], ["bidask", "Volume heat + bid x ask"], ["delta", "Delta colour + bid x ask"]]], ["Imbalance ratio (diagonal)", "num", "fpImb"], ["Delta + volume row under each candle", "check", "fpDelta"], ["Heat colours (heat style)", "select", "fpRamp", [["thermal", "Thermal"], ["fire", "Fire"], ["aurora", "Aurora"], ["grey", "Grey"]]]]],
    ["HOW TO READ IT", [["Left = sold at bid, right = bought at ask, each against the biggest side in that candle. Bold = imbalance, side bar = 3+ stacked, box = POC, thin left line = 70 % value area. Numbers appear when you zoom in.", "note"]]]]],
  ["trading", "Trading", "long", [["POSITION TOOL", [["Target / stop", "colors", "tpColor", "slColor"], ["Zone opacity", "range", "posAlpha"], ["Simulate the fill (traded area + result)", "check", "posSim"], ["Traded area opacity", "range", "posFill"], ["Entry → exit line", "check", "posPath"], ["Line colour", "color", "posPathColor"], ["Default stop (ticks)", "num", "stopTicks"], ["Default R:R", "num", "rr"], ["Show trading panel", "check", "panel"]]]]],
  ["conn", "Connection", "full", [["INTEGRATIONS", [["", "integrations"]]], ["DATA", [["FlowBridge address", "text", "url"], ["Demo data (no NinjaTrader)", "check", "demo"], ["Fake bubbles - big trades on any candles, just to look", "check", "fakeBt"]]]]],
];
function dialog({ title, tabs, obj, small, onOk, onCancel, onLive, foot = "" }) {
  closeMenus(); const ov = document.createElement("div"); ov.className = "ov"; let cur = tabs[0][0];
  const render = () => { const T = tabs.find((x) => x[0] === cur) || tabs[0]; ov.innerHTML = `<div class="dlg ${small ? "small" : ""}"><h2>${title}<button data-x>×</button></h2><div class="tabs">${tabs.map(([id, nm, ic]) => `<div class="tab ${id === T[0] ? "on" : ""}" data-tab="${id}">${ic ? ico(ic) : ""}${nm}</div>`).join("")}</div><div class="pane">${T[3].map(([h, fs]) => `<h4>${h}</h4>${fs.map((f) => field(obj, f)).join("")}`).join("")}</div><div class="foot">${foot}<span class="sp"></span><button class="btn ghost" data-cancel>Cancel</button><button class="btn w" data-ok>Ok</button></div></div>`; };
  const api = { set tab(t) { cur = t; render(); }, render, el: ov };
  render(); document.body.append(ov);
  ov.addEventListener("input", (e) => { const k = e.target.dataset.k; if (!k) return; obj[k] = e.target.type === "checkbox" ? e.target.checked : e.target.type === "number" || e.target.type === "range" ? +e.target.value : e.target.value; const rv = ov.querySelector(`[data-rv="${k}"]`); if (rv) rv.textContent = e.target.value; onLive?.(); dirty = true; });
  ov.addEventListener("click", (e) => {
    const tb = e.target.closest("[data-tab]"); if (tb) { cur = tb.dataset.tab; render(); return; }
    const sw = e.target.closest("[data-col]"); if (sw) { const k = sw.dataset.col; colorPop(sw, obj[k], (v) => { obj[k] = v; sw.querySelector("i").style.background = rgba(v); onLive?.(); dirty = true; }); return; }
    if (e.target.closest("[data-ok]")) { onOk?.(); ov.remove(); dirty = true; }
    else if (e.target.closest("[data-cancel],[data-x]") || e.target === ov) { onCancel?.(); ov.remove(); dirty = true; }
  });
  return api;
}
function openSettings(tab = "ui") {
  const backup = structuredClone(S);
  const dl = dialog({ title: "Settings", tabs: TABS, obj: S, onLive: () => { applyUi(); syncTogs(); panelKey = ""; },
    onOk: () => { if (S.fakeBt !== backup.fakeBt) fakeBubbles(S.fakeBt); sv(SKEY, S); if (S.url !== backup.url || S.demo !== backup.demo) location.reload(); },
    onCancel: () => { Object.assign(S, backup); applyUi(); syncTogs(); panelKey = ""; },
    foot: `<button class="fakebtn" data-fake title="Fill the chart with fake candles, just to look (click again = back to live)">${faking ? "live" : "fake"}</button><button class="fakebtn" data-fakebt title="Fake big-trade bubbles on the candles, just to look">${S.fakeBt ? "no bubbles" : "fake bubbles"}</button><select class="sel" data-tpl><option value="">Template</option><option value="tv">My TradingView look</option><option value="video">Deepcharts video settings</option><option value="reset">Reset everything</option></select>` });
  dl.tab = tab;
  dl.el.addEventListener("click", (e) => {
    if (e.target.closest("[data-fake]")) { dl.el.remove(); fake(); return; }
    if (e.target.closest("[data-fakebt]")) { fakeBubbles(!S.fakeBt); e.target.closest("[data-fakebt]").textContent = S.fakeBt ? "no bubbles" : "fake bubbles"; return; }
    const mb = e.target.closest("[data-modebtn]"); if (mb) { dl.el.remove(); setMode(mb.dataset.modebtn); return; }
    const pr = e.target.closest("[data-preset]"); if (pr) { applyPreset(S, pr.dataset.preset); applyUi(); syncTogs(); panelKey = ""; dl.render(); dirty = true; }
  });
  dl.el.addEventListener("change", (e) => {
    if (e.target.dataset.tpl === undefined || !e.target.value) return; const tpl = e.target.value, keep = { url: S.url, demo: S.demo, tf: S.tf, risk: S.risk, exec: S.exec, tools: S.tools };
    const tv = ["showBody", "bodyUp", "bodyDn", "showBorder", "borderUp", "borderDn", "showWick", "wickUp", "wickDn", "bg", "vgrid", "hgrid", "cross", "scaleText", "scaleSize", "mTop", "mBot", "mRight"];
    const vid = ["bt", "filterMin", "filterMax", "stdDev", "minSize", "maxSize", "minOp", "maxOp", "showText", "askColor", "bidColor", "va", "pocColor", "outColor", "vaLine", "vwapColor", "valleys", "sens"];
    if (tpl === "tv") tv.forEach((k) => (S[k] = DEF[k])); if (tpl === "video") vid.forEach((k) => (S[k] = DEF[k])); if (tpl === "reset") Object.assign(S, structuredClone(DEF), keep);
    applyUi(); syncTogs(); panelKey = ""; dl.render(); dirty = true;
  });
}
function openDrawSettings(d) {
  if (d.type === "pos") return openSettings("trading"); if (d.type === "vp") return openSettings("vp");
  const base = S.tools[d.type]; if (!base) return;
  const obj = stOf(d), backup = structuredClone(d.s || {});
  const style = { trend: [["LINE", [["Line", "linestyle", "color", "width", "dash"], ["Extend left", "check", "extL"], ["Extend right", "check", "extR"], ["Arrow at the end", "check", "arrow"], ["Show stats (Δ, bars, angle)", "check", "info"]]]],
    hline: [["LINE", [["Line", "linestyle", "color", "width", "dash"], ["Price label on the scale", "check", "axis"]]]], vline: [["LINE", [["Line", "linestyle", "color", "width", "dash"]]]],
    rect: [["BORDER", [["Show border", "check", "border"], ["Border", "linestyle", "color", "width", "dash"]]], ["FILL", [["Background (colour + transparency)", "color", "fill"], ["Middle line", "check", "mid"], ["Extend right", "check", "extR"]]]],
    text: [["TEXT", [["Text", "text", "text"], ["Colour", "color", "textColor"], ["Size", "num", "fontSize"], ["Bold", "check", "bold"], ["Background", "color", "bg"]]]],
    ray: [["LINE", [["Line", "linestyle", "color", "width", "dash"], ["Extend left", "check", "extL"], ["Show stats (Δ, bars, angle)", "check", "info"]]]],
    arrow: [["LINE", [["Line", "linestyle", "color", "width", "dash"], ["Extend left", "check", "extL"], ["Extend right", "check", "extR"]]]],
    hray: [["LINE", [["Line", "linestyle", "color", "width", "dash"], ["Price label on the scale", "check", "axis"]]]],
    fib: [["LEVELS", [["Levels (comma separated)", "text", "levels"], ["Line", "linestyle", "color", "width", "dash"], ["Background between levels", "check", "bgFill"], ["Labels", "check", "labels"], ["Extend right", "check", "extR"]]]] }[d.type];
  const tabs = [["style", "Style", "palette", style]];
  if ("text" in base && d.type !== "text") tabs.push(["text", "Text", "text", [["TEXT", [["Text", "text", "text"], ["Colour", "color", "textColor"], ["Size", "num", "fontSize"]]]]]);
  dialog({ title: NAMES[d.type], tabs, obj, small: true, onLive: () => { d.s = { ...obj }; }, onOk: () => { d.s = { ...obj }; commit(); }, onCancel: () => { d.s = backup; },
    foot: `<button class="btn ghost" data-def>Save as default</button>` }).el.addEventListener("click", (e) => { if (e.target.closest("[data-def]")) { S.tools[d.type] = { ...obj }; sv(SKEY, S); e.target.textContent = "Saved ✓"; } });
}

// ------------------------------------------------------------------ favorites bar (draggable) and modes
function favBar() {
  const el = $("#favbar"); el.hidden = !S.favOn; $("#favbtn").classList.toggle("on", !!S.favOn); if (!S.favOn) return;
  const W = innerWidth, H = innerHeight; S.favPos = { x: Math.max(48, Math.min(W - 80, S.favPos?.x ?? 64)), y: Math.max(42, Math.min(H - 60, S.favPos?.y ?? 58)) };
  el.style.left = S.favPos.x + "px"; el.style.top = S.favPos.y + "px";
  el.innerHTML = `<span class="grip" title="Drag to move">${"<i></i>".repeat(6)}</span>` + (S.favs || []).map((k) => `<button class="tool" data-tool="${k}" title="${NAMES[k] || k}">${ico(k, 18)}</button>`).join("") + (S.favs?.length ? "" : `<span class="favhint">Right-click a tool on the left to pin it here</span>`);
  el.querySelectorAll(".tool[data-tool]").forEach((b) => { b.onclick = () => { V.create = null; setTool(V.tool === b.dataset.tool && b.dataset.tool !== "cross" ? "cross" : b.dataset.tool); }; b.classList.toggle("on", b.dataset.tool === V.tool); });
  el.querySelector(".grip").onmousedown = (e) => { e.preventDefault(); const sx = e.clientX - S.favPos.x, sy = e.clientY - S.favPos.y;
    const mv = (ev) => { S.favPos = { x: ev.clientX - sx, y: ev.clientY - sy }; el.style.left = S.favPos.x + "px"; el.style.top = S.favPos.y + "px"; };
    const up = () => { removeEventListener("mousemove", mv); removeEventListener("mouseup", up); favBar(); sv(SKEY, S); }; addEventListener("mousemove", mv); addEventListener("mouseup", up); };
}
const MODES = {
  flow: { name: "Flow", theme: "pulse", set: { bt: true, ladder: true, fp: false, dvp: false, vwap: false, volBars: false, panel: true } },
  mira: { name: "Mira", theme: "mira", set: { bt: true, ladder: false, fp: false, dvp: false, vwap: true, volBars: true, panel: true } },
  flowplus: { name: "Flow+", theme: "flowplus", set: { bt: true, ladder: true, fp: true, dvp: true, vwap: true, volBars: false, panel: true } },
};
function modeSeg() { const el = $("#modeseg"); if (!el) return; el.innerHTML = Object.entries(MODES).map(([k, M]) => `<button data-mode="${k}" class="${S.mode === k ? "on" : ""}">${M.name}</button>`).join(""); }
function setMode(m) {
  const M = MODES[m]; if (!M) return; document.querySelector(".modeload")?.remove();
  const ov = document.createElement("div"); ov.className = "modeload"; ov.innerHTML = `<div><span class="spin"></span>Loading ${M.name}…</div>`; document.body.append(ov);
  setTimeout(() => { applyPreset(S, M.theme); Object.assign(S, M.set); S.mode = m; sv(SKEY, S); applyUi(); syncTogs(); panelKey = ""; modeSeg(); dirty = true;
    requestAnimationFrame(() => setTimeout(() => ov.remove(), 220)); }, 380);
}

// ------------------------------------------------------------------ toolbar wiring
const tfName = (m) => (m < 60 ? `${m} Min` : `${m / 60} Hour`), tfShort = (m) => (m < 60 ? `${m}m` : `${m / 60}h`);
function setTf(m) { if (!(m > 0 && m <= 1440)) return; S.tf = m; sv(SKEY, S); V.off = 0; V.auto = true; const tb = $("#tfbtn"); if (tb) tb.textContent = tfShort(m); document.querySelectorAll(".tf").forEach((b) => b.classList.toggle("on", +b.dataset.tf === m)); dirty = true; }
function setTool(t) { V.tool = t; V.orderClick = false; if (t !== "cross" && t !== "cursor") V.sel = null; document.querySelectorAll(".tool[data-tool]").forEach((b) => b.classList.toggle("on", b.dataset.tool === t)); dirty = true; }
document.querySelectorAll(".left .tool[data-tool]").forEach((b) => b.addEventListener("contextmenu", (e) => { e.preventDefault(); const k = b.dataset.tool; S.favs = S.favs || []; const i = S.favs.indexOf(k); if (i >= 0) S.favs.splice(i, 1); else S.favs.push(k); S.favOn = true; sv(SKEY, S); favBar(); }));
$("#favbtn").onclick = () => { S.favOn = !S.favOn; sv(SKEY, S); favBar(); };
$("#modeseg").addEventListener("click", (e) => { const b = e.target.closest("[data-mode]"); if (b && b.dataset.mode !== S.mode) setMode(b.dataset.mode); });
function syncTogs() { document.querySelectorAll(".chip[data-tg]").forEach((c) => c.classList.toggle("on", !!S[c.dataset.tg])); $("#magbtn").classList.toggle("on", S.magnet); $("#hidebtn").classList.toggle("on", S.hideDr); $("#hidebtn").innerHTML = ico(S.hideDr ? "eyeoff" : "eye", 20); dirty = true; }
document.querySelectorAll(".tf").forEach((b) => (b.onclick = () => setTf(+b.dataset.tf)));
document.querySelectorAll(".tool[data-tool]").forEach((b) => (b.onclick = () => { V.create = null; setTool(V.tool === b.dataset.tool && b.dataset.tool !== "cross" ? "cross" : b.dataset.tool); }));
$("#magbtn").onclick = () => { S.magnet = !S.magnet; sv(SKEY, S); syncTogs(); };
$("#hidebtn").onclick = () => { S.hideDr = !S.hideDr; sv(SKEY, S); syncTogs(); };
$("#trash").onclick = () => { if (!DR.length) return; snap(); DR = []; V.sel = null; commit(); dirty = true; };
$("#undobtn").onclick = undo;
$("#fsbtn").onclick = () => (document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen());
document.querySelectorAll(".chip[data-tg]").forEach((c) => (c.onclick = () => tg(c.dataset.tg)));
$("#tpsw").onclick = () => { S.panel = !S.panel; sv(SKEY, S); panelKey = ""; dirty = true; };
$("#legend").addEventListener("click", (e) => { const eye = e.target.closest("[data-eye]"), g = e.target.closest("[data-gear]"), ie = e.target.closest("[data-ieye]"), ied = e.target.closest("[data-ied]"); if (eye) tg(eye.dataset.eye); if (g) openSettings(g.dataset.gear);
  if (ie) { const d2 = S.inds[+ie.dataset.ieye]; d2.on = d2.on === false; sv(SKEY, S); dirty = true; } if (ied) scriptEditor(S.inds[+ied.dataset.ied]); });
$("#tp").addEventListener("change", (e) => { if (e.target.matches("[data-tacct]")) { S.tacct = e.target.value; ARMED = false; sv(SKEY, S); panelKey = ""; dirty = true; } });
$("#tp").addEventListener("input", (e) => { const k = e.target.dataset.k; if (!k) return; S[k] = e.target.tagName === "SELECT" ? e.target.value : +e.target.value; sv(SKEY, S); const d = selPos(); if (d && k === "rr") { d.tp = snapP(d.e + d.side * S.rr * Math.abs(d.e - d.sl)); commit(); } if (k === "dayLoss" && T.on && ws?.readyState === 1) tsend({ cmd: "lim", acct: S.tacct, usd: +S.dayLoss || 0 }); panel(); dirty = true; });   // size line updates at once, not on the next frame
$("#tp").addEventListener("click", (e) => {
  const sg = e.target.closest("[data-seg] button"); if (sg) { const k = sg.closest("[data-seg]").dataset.seg; S[k] = k === "rr" || k === "sizePct" ? +sg.dataset.v : sg.dataset.v; sv(SKEY, S);
    const d = selPos(); if (d && k === "rr") { d.tp = snapP(d.e + d.side * S.rr * Math.abs(d.e - d.sl)); commit(); } panelKey = ""; panel(); dirty = true; return; }
  const cl = e.target.closest("[data-close]"); if (cl) { tsend({ cmd: "close", id: cl.dataset.close }); return; }
  const ta = e.target.closest("[data-tact]"); if (ta) { const b = T.brs.get(ta.dataset.id), k = ta.dataset.tact; if (!b) return;
    if (k === "be") tsend({ cmd: "be", id: b.id }); else if (k === "part") tsend({ cmd: "part", id: b.id }); else if (k === "trail") tsend({ cmd: "trail", id: b.id, pts: b.tr > 0 ? 0 : S.stopPts });
    return; }
  const a = e.target.closest("[data-act]")?.dataset.act; if (!a) return; const G = geo(), d = selPos(), lastT = G.N ? G.A[G.N - 1].t : Date.now();
  if (a === "abe") { S.autoBE = !S.autoBE; sv(SKEY, S); panelKey = ""; dirty = true; return; }
  if (a === "arm") { if (ARMED) ARMED = false; else if (tLocked()) tmsg("Daily loss limit hit - locked until 18:00 New York", true); else if (T.on && S.tacct && confirm(`ARM live orders on account "${S.tacct}"?\n\nBUY / SELL will send REAL orders through NinjaTrader with a stop of ${S.stopPts} pts and a target of ${(S.stopPts * S.rr).toFixed(2)} pts.\nDaily max loss: $${S.dayLoss || "none"}.`)) { ARMED = true; T.msg = ""; tsend({ cmd: "lim", acct: S.tacct, usd: +S.dayLoss || 0 }); } panelKey = ""; dirty = true; return; }
  if (a === "flat") { if (confirm(`Flatten everything on ${S.tacct}? (closes positions, cancels orders)`)) tsend({ cmd: "flat", acct: S.tacct }); return; }
  if ((a === "long" || a === "short") && ARMED) { sendBracket(a === "long" ? 1 : -1); panelKey = ""; dirty = true; return; }
  if ((a === "long" || a === "short") && D.last != null) newPos(a === "long" ? 1 : -1, D.last, lastT - 14 * G.tfms, lastT + Math.max(2, S.mRight - 2) * G.tfms);
  if (a === "longc") { setTool("long"); V.orderClick = ARMED; } if (a === "shortc") { setTool("short"); V.orderClick = ARMED; }
  if (a === "be" && d) { snap(); d.sl = d.e; commit(); } if (a === "flip" && d) { snap(); d.side = -d.side; [d.sl, d.tp] = [d.tp, d.sl]; commit(); }
  if (a === "clear") { snap(); DR = DR.filter((x) => x.type !== "pos"); commit(); }
  panelKey = ""; dirty = true;
});
$("#dtb").addEventListener("click", (e) => {
  const d = DR.find((x) => x.id === V.sel); if (!d) return; const b = e.target.closest("button"); if (!b) return;
  const setS = (k, v) => { d.s = { ...(d.s || {}), [k]: v }; commit(); dtbKey = ""; dirty = true; };
  if (b.dataset.c) return colorPop(b, stOf(d)[b.dataset.c], (v) => setS(b.dataset.c, v));
  if (b.dataset.w !== undefined) { const r = b.getBoundingClientRect(); return menu(r.left, r.bottom + 4, [1, 2, 3, 4].map((w) => ({ t: `${w}px`, ck: stOf(d).width === w, f: () => setS("width", w) }))); }
  if (b.dataset.dash !== undefined) { const r = b.getBoundingClientRect(); return menu(r.left, r.bottom + 4, [["solid", "Solid ────"], ["dash", "Dashed ‒ ‒ ‒"], ["dot", "Dotted · · · ·"], ["dashdot", "Dash-dot ‒ · ‒"]].map(([v, t]) => ({ t, ck: stOf(d).dash === v, f: () => setS("dash", v) }))); }
  const act = b.dataset.act;
  if (act === "settings") openDrawSettings(d); if (act === "clone") cloneDr(d); if (act === "lock") { d.lock = !d.lock; commit(); dtbKey = ""; }
  if (act === "del") { snap(); DR = DR.filter((x) => x !== d); V.sel = null; commit(); }
  dirty = true;
});
$("#indbtn").onclick = () => openIndicators();
// Symbols: one FlowBridge per NinjaTrader chart, each on its own port (NQ 8765, MNQ 8766, ES 8767, MES 8768).
const SYMPORT = { NQ: 8765, MNQ: 8766, ES: 8767, MES: 8768 };
function symChip() { const el = $("#sym"); if (!el) return; const F = family(); el.innerHTML = `<img src="/img/markets/${F.logo}.png" alt=""><b>${S.sym}1!</b>`; }
function setSym(sy) { if (!SYMPORT[sy]) return; S.sym = sy; const F = family(); if (S.exec !== "AUTO" && !PV[S.exec]) S.exec = "AUTO"; if (S.exec !== "AUTO" && ![F.mini, F.micro].includes(S.exec)) S.exec = F.micro;
  S.url = S.url.replace(/:(\d+)(\/?)$/, `:${SYMPORT[sy]}$2`); sv(SKEY, S); symChip(); panelKey = ""; location.reload(); }
$("#sym").onclick = (e) => { const r = e.currentTarget.getBoundingClientRect(); menu(r.left, r.bottom + 4, [...Object.keys(SYMPORT).map((sy) => ({ t: `${sy}1!  ·  ${{ NQ: "E-mini Nasdaq-100", MNQ: "Micro E-mini Nasdaq-100", ES: "E-mini S&P 500", MES: "Micro E-mini S&P 500" }[sy]}  ·  port ${SYMPORT[sy]}`, ck: S.sym === sy, f: () => setSym(sy) })), "-", { t: "Connection settings…", f: () => openSettings("conn") }]); };
$("#setbtn").onclick = () => openSettings("ui");

// ------------------------------------------------------------------ command palette (Cmd / Ctrl + K): every action, typed
function paletteItems() {
  const tog = (k, t) => ({ g: "Toggle", t: `${t}`, k: S[k] ? "on" : "off", f: () => tg(k) });
  return [
    ...[1, 2, 3, 5, 15, 30, 60, 240].map((m) => ({ g: "Timeframe", t: `Timeframe ${m < 60 ? m + "m" : m / 60 + "h"}`, k: S.tf === m ? "current" : "", f: () => setTf(m) })),
    ...[["cross", "Crosshair"], ["cursor", "Cursor"], ["trend", "Trend line"], ["ray", "Ray"], ["arrow", "Arrow"], ["hray", "Horizontal ray"], ["fib", "Fib retracement"], ["hline", "Horizontal line"], ["vline", "Vertical line"], ["rect", "Rectangle"], ["text", "Text"], ["vp", "Fixed-range volume profile"], ["long", "Long position"], ["short", "Short position"], ["ruler", "Measure"]].map(([k, t]) => ({ g: "Tool", t, f: () => setTool(k) })),
    tog("glass", "Glass look"), tog("fp", "Footprint (bid x ask per price)"), tog("ladder", "Price ladder: sold / bought per price"), tog("caption", "Panel caption line"), tog("fpDelta", "Footprint delta row"),
    ...[["profile", "bid / ask bars (strong rows stand out)"], ["bidask", "volume heat + bid x ask"], ["delta", "delta colour + bid x ask"]].map(([m, t]) => ({ g: "Footprint", t: `Footprint: ${t}`, k: S.fpMode === m ? "current" : "", f: () => { S.fpMode = m; sv(SKEY, S); dirty = true; } })),
    ...Object.keys(FP_RAMPS).map((r) => ({ g: "Footprint", t: `Footprint heat: ${r}`, k: S.fpRamp === r ? "current" : "", f: () => { S.fpRamp = r; sv(SKEY, S); dirty = true; } })),
    ...[2, 3, 4].map((r) => ({ g: "Footprint", t: `Footprint imbalance ${r}:1`, k: S.fpImb === r ? "current" : "", f: () => { S.fpImb = r; sv(SKEY, S); dirty = true; } })),
    tog("bt", "Big Trades"), tog("dvp", "Session volume profile (D-VP)"), tog("vwap", "VWAP"), tog("volBars", "Volume bars"), tog("watermark", "Symbol watermark"), tog("sessLines", "Session open markers"), tog("liveDot", "Live price dot"), tog("magnet", "Magnet"), tog("hideDr", "Hide drawings"),
    { g: "Toggle", t: "Trading panel", k: S.panel ? "on" : "off", f: () => { S.panel = !S.panel; sv(SKEY, S); panelKey = ""; } },
    ...Object.entries(MODES).map(([k, M]) => ({ g: "Mode", t: `Mode: ${M.name}`, k: S.mode === k ? "current" : "", f: () => setMode(k) })),
    { g: "Indicators", t: "Indicators and scripts…", f: openIndicators },
    ...Object.entries(PRESETS).map(([id, P]) => ({ g: "Theme", t: `Theme: ${P.name}`, k: S.theme === id ? "current" : P.sub, f: () => { applyPreset(S, id); sv(SKEY, S); applyUi(); syncTogs(); panelKey = ""; } })),
    ...TABS.map(([id, nm]) => ({ g: "Settings", t: `Settings: ${nm}`, f: () => openSettings(id) })),
    { g: "Chart", t: faking ? "Back to live data" : "Fake candles (just to look)", f: fake },
    { g: "Chart", t: S.fakeBt ? "Remove fake bubbles" : "Fake bubbles (just to look)", f: () => fakeBubbles(!S.fakeBt) },
    { g: "Chart", t: "Reset view", k: "Alt R", f: () => { V.auto = true; V.off = 0; } },
    { g: "Chart", t: "Undo", k: "Ctrl Z", f: undo },
    { g: "Chart", t: "Remove all drawings", f: () => { if (!DR.length) return; snap(); DR = []; V.sel = null; commit(); } },
    { g: "Chart", t: "Fullscreen", f: () => (document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen()) },
  ];
}
function palette() {
  closeMenus(); document.querySelector(".cmdov")?.remove();
  const ov = document.createElement("div"); ov.className = "cmdov";
  ov.innerHTML = `<div class="cmdk"><div class="cmdin"><svg viewBox="0 0 24 24"><circle cx="11" cy="11" r="6"/><path d="M20 20l-4.5-4.5"/></svg><input placeholder="Type a command - timeframe, tool, theme, indicator…" spellcheck="false"><kbd>esc</kbd></div><div class="cmdl"></div></div>`;
  document.body.append(ov); const inp = ov.querySelector("input"), list = ov.querySelector(".cmdl"); let sel = 0, shown = [];
  const all = paletteItems(), score = (it, q) => { const t = (it.g + " " + it.t).toLowerCase(); if (!q) return 1; let j = 0; for (const ch of q) { j = t.indexOf(ch, j); if (j < 0) return 0; j++; } return t.includes(q) ? 3 : 1; };
  const paint = () => {
    const q = inp.value.trim().toLowerCase(); shown = all.map((it) => [score(it, q), it]).filter(([sc]) => sc).sort((a, b) => b[0] - a[0]).map(([, it]) => it).slice(0, 60); sel = Math.min(sel, Math.max(0, shown.length - 1));
    let g = ""; list.innerHTML = shown.map((it, i) => { const h = !q && it.g !== g ? `<div class="cmdg">${(g = it.g)}</div>` : ""; return `${h}<div class="cmdi ${i === sel ? "on" : ""}" data-i="${i}"><span>${it.t}</span>${it.k ? `<em>${it.k}</em>` : ""}</div>`; }).join("") || `<div class="cmde">Nothing matches</div>`;
    list.querySelector(".cmdi.on")?.scrollIntoView({ block: "nearest" });
  };
  const run = (i) => { const it = shown[i]; ov.remove(); if (it) { it.f(); dirty = true; } };
  inp.addEventListener("input", () => { sel = 0; paint(); });
  inp.addEventListener("keydown", (e) => { e.stopPropagation();
    if (e.key === "ArrowDown") { sel = Math.min(shown.length - 1, sel + 1); paint(); e.preventDefault(); } else if (e.key === "ArrowUp") { sel = Math.max(0, sel - 1); paint(); e.preventDefault(); }
    else if (e.key === "Enter") run(sel); else if (e.key === "Escape") ov.remove(); });
  list.addEventListener("mousemove", (e) => { const r = e.target.closest("[data-i]"); if (r && +r.dataset.i !== sel) { sel = +r.dataset.i; list.querySelectorAll(".cmdi").forEach((x) => x.classList.toggle("on", +x.dataset.i === sel)); } });
  list.addEventListener("click", (e) => { const r = e.target.closest("[data-i]"); if (r) run(+r.dataset.i); });
  ov.addEventListener("mousedown", (e) => { if (e.target === ov) ov.remove(); });
  paint(); inp.focus();
}
$("#cmdbtn").onclick = palette;
$("#tfbtn").onclick = (e) => { const r = e.currentTarget.getBoundingClientRect(); menu(r.left, r.bottom + 4, [1, 2, 3, 5, 15, 30, 60, 240].map((m) => ({ t: tfName(m), ck: S.tf === m, f: () => setTf(m) }))); };
if ($("#barbtn")) $("#barbtn").onclick = (e) => { const r = e.currentTarget.getBoundingClientRect(); menu(r.left, r.bottom + 4, [{ t: "Time bars", ck: true, f: () => {} }, { t: "Volume / range bars - coming", f: () => {} }]); };
$("#volbtn").onclick = () => tg("volBars");
const perfUi = () => { document.body.classList.toggle("perf", !!S.perf); $("#perfbtn")?.classList.toggle("on", !!S.perf); };
$("#perfbtn").onclick = () => { S.perf = !S.perf; sv(SKEY, S); perfUi(); fullGen++; dirty = true; };
perfUi();
$("#tpbtn").onclick = () => { S.panel = !S.panel; sv(SKEY, S); panelKey = ""; dirty = true; };
$("#sqbtn").onclick = () => openSettings("ui"); $("#tplbtn").onclick = () => openSettings("ui");
$("#golive").onclick = () => { V.off = 0; V.auto = true; dirty = true; };

// ------------------------------------------------------------------ start
applyUi(); setTf(S.tf); setTool("cross"); syncTogs(); symChip(); favBar(); modeSeg();
addEventListener("resize", () => favBar());
new ResizeObserver(() => (dirty = true)).observe(document.body);
setInterval(() => { if (D.agg && (D.lastTs ?? 0) - D.agg.ts > 1000) flushAgg(); if (document.hidden && busy()) pump(60); dirty = true; }, 500);
// Each frame: handle queued data for a few ms (more while a history loads), move the slow version at most 4x a second
// (every 1.5 s while loading), and redraw only when something changed (at most 4x a second while loading).
let hvT = 0, drawT = 0;
// Fast path: when a live message arrives, handle it and draw right away (the canvas is low-latency, so the frame shows
// without waiting for the next screen refresh). At most one draw per 4 ms (240 Hz); the frame loop below catches the rest.
let fastQ = false, fastDrawT = 0; const fastCh = new MessageChannel();
function recLat() { if (HL.pend && !busy()) { HL.ins[HL.ii++ % 200] = performance.now() - HL.pend; HL.pend = 0; } }
fastCh.port1.onmessage = () => {
  fastQ = false; if (D.hist || INQ.length > 2 || document.hidden) return;
  const now = performance.now(); if (now - fastDrawT < 4) return;   // max one trade draw per 4 ms (240 Hz); a mouse or frame draw never makes a trade wait; rAF catches the rest
  pump(6); if (D.hv !== D.ver && now - hvT >= 250) { D.hv = D.ver; hvT = now; dirty = true; }
  if (dirty) { dirty = false; drawT = fastDrawT = now; draw(); recLat(); }
};
setInterval(() => { if (busy()) pump(8); }, 100);
document.addEventListener("visibilitychange", () => { HL.lastFrame = 0; });         // keeps handling data even when the window is covered (no frames)
(function loop() {
  const now = performance.now();
  if (HL.lastFrame && now - HL.lastFrame > 1000 && !document.hidden) { HL.pageGap = now - HL.lastFrame; HL.pageAt = now; } HL.lastFrame = now;
  if (busy()) pump(D.hist || INQ.length > 2 ? 40 : 14);
  const loading = !!D.hist || INQ.length > 2;
  if (D.hist && !busy() && now - D.hist.t0 > 600000) D.hist = null;     // a bridge that never sent the end marker
  if (D.hv !== D.ver && now - hvT >= (loading ? 1500 : 250)) { D.hv = D.ver; hvT = now; dirty = true; }
  if (dirty && (!loading || now - drawT > 250)) { dirty = false; drawT = now; draw(); if (!loading) recLat(); }
  else if (uiPend && now - uiT >= 16) { uiT = now; uiPend = false; legend(geo()); panel(); dtb(); clock(); }
  requestAnimationFrame(loop);
})();
connect();
if (S.fakeBt) setTimeout(() => fakeBubbles(true), 2500);
