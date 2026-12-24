import fs from "node:fs"; import { stripTypeScriptTypes } from "node:module";
const [, , file, version] = process.argv; const src = fs.readFileSync("range_streak.wrun.ts", "utf8"); const buf = fs.readFileSync(file); const D = new Float64Array(buf.buffer, buf.byteOffset, buf.length / 8);
const outs = {}, params = {}; let cur = null, status = "";
const fmt = new Intl.DateTimeFormat("en-CA", { timeZone: "America/New_York", hourCycle: "h23", year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit" }); const cache = new Map();
class Clock { update(t) { const h = Math.floor(t / 3600); if (!cache.has(h)) { const p = Object.fromEntries(fmt.formatToParts(new Date(h * 3600e3)).map(x => [x.type, x.value])); cache.set(h, [Date.UTC(+p.year, +p.month - 1, +p.day) / 864e5, +p.hour]); } [this.d, this.h] = cache.get(h); this.m = Math.floor(t % 3600 / 60); } hour() { return this.h; } minute() { return this.m; } dayKey() { return this.d; } weekday() { return (this.d + 4) % 7; } }
const G = { Clock, StaticArray: class extends Float64Array {}, i32: Math.trunc, f64: Number, line: 0, shape: 0, none: 0, overlay: 0, lower: 0, page() {}, alert() {}, string() {}, render: { hud() {} }, tile: new Proxy({}, { get: () => () => 0 }),
  param: { choice(n, o, d) { params[n] = o.indexOf(d); }, number(n, d) { params[n] = d; }, int(n, d) { params[n] = d; } }, output(n) { G["out_" + n] = v => { outs[n] = v; }; return n; }, str_status: s => { status = s; }, bar: { time: () => cur[0], open: () => cur[1], high: () => cur[2], low: () => cur[3], close: () => cur[4] } };
for (const [, kind, n] of src.matchAll(/param\.(\w+)\("(\w+)"/g)) G["p_" + n] = () => params[n]; for (const [, n] of src.matchAll(/output\("(\w+)"/g)) G["out_" + n] = v => { outs[n] = v; };
const js = stripTypeScriptTypes(src) + "\n;return { onStart, onBar };"; const m = new Function(...Object.keys(G), js)(...Object.values(G)); params.version = +version; m.onStart();
const trades = []; let open = null, net = 0; const iso = d => new Date(d * 864e5).toISOString().slice(0, 10), hm = k => String(k.hour()).padStart(2, "0") + ":" + String(k.minute()).padStart(2, "0"); const ck = new Clock();
for (let i = 0; i < D.length; i += 6) { cur = D.subarray(i, i + 6); for (const k in outs) outs[k] = NaN; ck.update(cur[0]); m.onBar(); const t = { date: iso(ck.dayKey()), minute: hm(ck) };
  if (outs.is_long || outs.is_short) open = { ...t, side: outs.is_long ? "long" : "short" };
  if (outs.is_win || outs.is_loss) { trades.push({ ...open, exit: t.minute, pts: outs.net_points - net }); net = outs.net_points; } }
console.log(JSON.stringify({ trades, card: { wins: outs.wins, losses: outs.losses, best: outs.best_streak, now: outs.streak, rate: outs.win_rate, usd: outs.net_usd, status } }));
