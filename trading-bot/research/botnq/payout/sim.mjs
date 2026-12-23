// Prop life-cycle simulator: buy an evaluation, pass, trade the funded account, withdraw until it breaks, buy again.
// The measure is money withdrawn (after the split) minus all evaluation costs, per month and per account slot.
//   node sim.mjs search   selection on bars, 23 Oct 2023 - 15 Dec 2025. Writes picks.json (frozen before the tick year is opened)
//   node sim.mjs judge    the frozen picks on ticks, 16 Dec 2025 - 11 Dec 2026, with sensitivities. Writes results.json + results.md
// Rules: rules_mffu.json, corrected by rules_user.json (written by the dashboard).
// Choices: $1.34 per MNQ round trip; one position at a time (hedging is banned); an open loss that reaches the floor breaks the
// account; inside a losing trade the best open profit comes first (it lifts an intraday floor), inside a winner the open loss does;
// funded trades that touch a Tier 1 news window are skipped; pass and payout are decided at the end of the day.
import fs from "node:fs"; import path from "node:path"; import { fileURLToPath } from "node:url"; import { Worker, isMainThread, parentPort, workerData } from "node:worker_threads";
const H = path.dirname(fileURLToPath(import.meta.url)), TMP = process.env.BT_TMP;
const COMM = 0.67, MONTH = 21, SF = [.1, .2, .35, .5, .75, 1], MT = [99, 2, 1];
const TPS = [2, 3, 4, 6, 10, 20, 40], SLS = [20, 30, 40, 60, 80], TXS = [0, 30];
const E_DIM = [6, 3, 3, 2], F_DIM = [6, 3, 3, 3, 3], NE = 108, NF = 486;               // size, day stop, trades a day, fit | size, day stop, trades a day, payout policy, cut
const dec = (i, dim) => { const o = []; for (let k = dim.length - 1; k >= 0; k--) { o[k] = i % dim[k]; i = Math.floor(i / dim[k]); } return o; };
const enc = (a, dim) => a.reduce((s, x, k) => s * dim[k] + x, 0);

export function loadRules() {
  const J = JSON.parse(fs.readFileSync(path.join(H, "rules_mffu.json"), "utf8")), f = path.join(H, "rules_user.json"), U = fs.existsSync(f) ? JSON.parse(fs.readFileSync(f, "utf8")) : {}, out = {};
  for (const [k, p] of Object.entries(J.profiles)) { out[k] = { name: p.name }; for (const [q, v] of Object.entries(p)) if (q !== "name") out[k][q] = U[k]?.[q] && "value" in U[k][q] ? U[k][q].value : v.value; }
  return out;
}
export function loadData(nm) {
  const M = JSON.parse(fs.readFileSync(path.join(TMP, `pay_${nm}.json`), "utf8")), b = fs.readFileSync(path.join(TMP, `pay_${nm}.bin`)), X = new Float32Array(b.buffer.slice(b.byteOffset, b.byteOffset + b.length)), D = M.days.length, sets = new Map();
  for (const s of M.sets) { const at = new Int32Array(D + 1); let i = s.a; for (let d = 0; d < D; d++) { at[d] = i; while (i < s.b && X[i * 9] === d) i++; } at[D] = i; if (i !== s.b) throw Error("day index"); sets.set(`${s.kind}|${s.seed}|${s.tp}|${s.sl}|${s.tx}`, { at, sl: s.sl }); }
  return { X, D, cal: M.days.map((x) => Date.parse(x) / 864e5), days: M.days, sets };
}
const micros = (frac, ml, sl, cap) => Math.min(cap, Math.max(1, Math.floor(frac * ml * .98 / (2 * (sl + COMM)))));   // at 1, one full stop still leaves the account alive

export function evalLife(W, S, R, c, d0, o, slip = 0) {                                // o: end day, result (1 pass, 0 bust, -1 data over)
  const { X, D } = W, N = micros(SF[c[0]], R.eval_max_loss, S.sl, R.eval_max_micros), ds = [Infinity, 1e-9, R.eval_target / 2][c[1]], mt = MT[c[2]], ML = R.eval_max_loss, lock = R.eval_lock ?? Infinity, intra = R.eval_loss_type === "intraday", stat = R.eval_loss_type === "static";
  let bal = 0, hi = 0, fl = -ML, best = 0, nd = 0;
  for (let d = d0; d < D; d++) {
    let day = 0, tr = 0, last = -1;
    for (let i = S.at[d]; i < S.at[d + 1]; i++) {
      const j = i * 9; if (X[j + 1] < last) continue; if (tr >= mt || day >= ds) break;
      if (bal >= R.eval_target && nd + (tr > 0) >= R.eval_min_days && Math.max(best, day) <= R.eval_consistency * bal) break;
      let n = N; if (c[3]) n = Math.max(1, Math.min(n, Math.floor((bal - fl) * .98 / (2 * (S.sl + COMM)))));
      const u = 2 * n, w = X[j + 7]; if (intra && !w) { hi = Math.max(hi, bal + u * X[j + 4]); fl = Math.max(fl, Math.min(lock, hi - ML)); }
      if (bal - u * (X[j + 5] + COMM + slip) <= fl) { o[0] = d; o[1] = 0; return; }
      const g = u * (X[j + 3] - COMM - slip); bal += g; day += g; tr++; last = X[j + 2]; if (intra) { hi = Math.max(hi, bal); fl = Math.max(fl, Math.min(lock, hi - ML)); } if (bal <= fl) { o[0] = d; o[1] = 0; return; }
    }
    if (tr) nd++; if (day > best) best = day;
    if (!intra && !stat) { hi = Math.max(hi, bal); fl = Math.max(fl, Math.min(lock, hi - ML)); }
    if (bal >= R.eval_target && nd >= R.eval_min_days && best <= R.eval_consistency * bal) { o[0] = d; o[1] = 1; return; }
  }
  o[0] = D - 1; o[1] = -1;
}
export function fundLife(W, S, R, c, d0, o, slip = 0, log = null) {                    // o: end day, paid to the trader, payouts, first payout day (-1), result (0 bust, 1 finished, -1 data over)
  const { X, D, cal } = W, ML = R.fund_max_loss, N = micros(SF[c[0]], ML, S.sl, R.fund_max_micros), ds = [Infinity, 1e-9, R.payout_min][c[1]], mt = MT[c[2]], intra = R.fund_loss_type === "intraday", stat = R.fund_loss_type === "static", cap = R.payout_cap ?? Infinity, mp = R.max_payouts ?? Infinity;
  let lock = R.fund_lock ?? Infinity, bal = 0, hi = 0, fl = -ML, paid = 0, np = 0, first = -1, t0 = -1, green = 0; const end = (d, r) => { o[0] = d; o[1] = paid; o[2] = np; o[3] = first; o[4] = r; };
  for (let d = d0; d < D; d++) {
    let day = 0, tr = 0, last = -1;
    for (let i = S.at[d]; i < S.at[d + 1]; i++) {
      const j = i * 9; if (X[j + 6] || X[j + 1] < last) continue; if (tr >= mt || day >= ds) break;
      let n = N; if (c[4] === 1) n = Math.max(1, Math.min(n, Math.floor((bal - fl) * .98 / (2 * (S.sl + COMM))))); else if (c[4] === 2 && np) n = Math.max(1, n >> 1);
      const u = 2 * n, w = X[j + 7]; if (intra && !w) { hi = Math.max(hi, bal + u * X[j + 4]); fl = Math.max(fl, Math.min(lock, hi - ML)); }
      if (bal - u * (X[j + 5] + COMM + slip) <= fl) return end(d, 0);
      const g = u * (X[j + 3] - COMM - slip); bal += g; day += g; tr++; last = X[j + 2]; if (intra) { hi = Math.max(hi, bal, w ? bal - g + u * X[j + 4] : 0); fl = Math.max(fl, Math.min(lock, hi - ML)); } if (bal <= fl) return end(d, 0);
    }
    if (tr && t0 < 0) t0 = cal[d]; if (day > 0 && day >= R.green_day_min) green++;
    if (!intra && !stat) { hi = Math.max(hi, bal); fl = Math.max(fl, Math.min(lock, hi - ML)); }
    const keep = (R.above_buffer_only ? R.buffer : 0) + (c[3] === 2 ? ML / 2 : 0), need = c[3] === 1 ? Math.max(R.payout_min, ML / 2) : R.payout_min, a = Math.min(cap, bal - keep), live = R.name.includes("Rapid") && day >= 10000;
    if (t0 >= 0 && cal[d] - t0 >= R.payout_every_days && green >= R.green_days && bal >= R.buffer && a >= need) {
      bal -= a; paid += a * R.split; np++; t0 = cal[d]; green = 0; if (first < 0) first = d; if (lock === Infinity) { lock = 100; fl = Math.max(fl > 100 ? 100 : fl, 100); } if (log) log.push([d, a * R.split]); if (np >= mp || bal <= fl) return end(d, 1);
    }
    if (live) return end(d, 1);
  }
  end(D - 1, -1);
}
const seedsOf = (kind) => (kind === "bot" ? [0] : [...Array(12).keys()]);
function sweep(W, R, kind, tp, sl, tx) {                                                // sums over start days: days used, passes / dollars paid
  const E = new Float64Array(NE * 3), F = new Float64Array(NF * 3), o = new Float64Array(5), st = kind === "bot" ? 1 : 5;
  for (const sd of seedsOf(kind)) { const S = W.sets.get(`${kind}|${sd}|${tp}|${sl}|${tx}`);
    for (let e = 0; e < NE; e++) { const c = dec(e, E_DIM); for (let d = kind === "bot" ? 0 : sd % 5; d < W.D; d += st) { evalLife(W, S, R, c, d, o); E[e * 3] += o[0] - d + 1; E[e * 3 + 1] += o[1] === 1; E[e * 3 + 2]++; } }
    for (let f = 0; f < NF; f++) { const c = dec(f, F_DIM); for (let d = kind === "bot" ? 0 : sd % 5; d < W.D; d += st) { fundLife(W, S, R, c, d, o); F[f * 3] += o[0] - d + 1; F[f * 3 + 1] += o[1]; F[f * 3 + 2]++; } } }
  return { E, F };
}
if (!isMainThread) { const W = loadData(workerData.nm), RU = loadRules(); parentPort.on("message", (t) => parentPort.postMessage({ id: t.id, ...sweep(W, RU[t.prof], t.kind, t.tp, t.sl, t.tx) })); }

export function chain(W, S, R, p, slip = 0, order = null) {                             // a full path from every start day to the end of the data
  const D = W.D, eo = Array(D), fo = Array(D), o = new Float64Array(5), ec = dec(p.e, E_DIM), fc = dec(p.f, F_DIM);
  const ev = (d) => { if (!eo[d]) { evalLife(W, S, R, ec, d, o, slip); eo[d] = [o[0], o[1]]; } return eo[d]; }, fu = (d) => { if (!fo[d]) { const log = []; fundLife(W, S, R, fc, d, o, slip, log); fo[d] = [o[0], o[1], o[2], o[3], o[4], log]; } return fo[d]; };
  const cost = R.price + R.activation, out = [], half = Math.floor(D / 2);
  for (let s = 0; s <= half; s++) {
    let d = s, buys = 0, paid = 0, net = 0, low = 0, run = 0, worst = 0, back = -1; const first = { pass: ev(s)[1] === 1, passDays: ev(s)[0] - s + 1, pay: 0, got: false };
    while (d < D) {
      buys++; net -= cost; low = Math.min(low, net); const e = ev(d); let got = false, fin = e[0];
      if (e[1] === 1 && e[0] + 1 < D) { const f = fu(e[0] + 1); fin = f[0]; for (const [q, a] of f[5]) { net += a; paid += a; got = true; if (back < 0 && net > 0) back = q - s + 1; } if (buys === 1) { first.pay = f[1]; first.got = f[2] > 0; } }
      if (got) run = 0; else if (e[1] !== -1) { run++; worst = Math.max(worst, run); }
      d = fin + 1;
    }
    out.push({ net: net / ((D - s) / MONTH), buys: buys / ((D - s) / MONTH), low, worst, back, ...first });
  }
  return out;
}
const mean = (a) => a.reduce((x, y) => x + y, 0) / Math.max(1, a.length), med = (a) => { const b = [...a].sort((x, y) => x - y); return b.length ? b[b.length >> 1] : null; };
export function report(W, R, kind, p, slip = 0) {
  const per = seedsOf(kind).map((sd) => chain(W, W.sets.get(`${kind}|${sd}|${p.tp}|${p.sl}|${p.tx}`), R, p, slip)), a = per.flat(), ps = a.filter((x) => x.pass), bk = a.map((x) => (x.back < 0 ? Infinity : x.back)).sort((x, y) => x - y), m = bk[bk.length >> 1];
  return { net: mean(a.map((x) => x.net)), pass: mean(a.map((x) => +x.pass)), passDays: med(ps.map((x) => x.passDays)), first: mean(a.map((x) => +x.got)), payMean: mean(a.map((x) => x.pay)), payMed: med(a.map((x) => x.pay)), worst: Math.max(...a.map((x) => x.worst)), cash: -Math.min(...a.map((x) => x.low)), recover: Number.isFinite(m) ? m / MONTH : null, buys: mean(a.map((x) => x.buys)), seedMin: Math.min(...per.map((q) => mean(q.map((x) => x.net)))), seedMax: Math.max(...per.map((q) => mean(q.map((x) => x.net)))) };
}
export function boot(W, R, p, reps = 400) {                                                    // 10-day blocks reshuffled: how wide one year is
  const S = W.sets.get(`bot|0|${p.tp}|${p.sl}|${p.tx}`), r = []; let s = 12345; const rnd = () => (s = (s * 1103515245 + 12345) % 2147483648) / 2147483648;
  for (let k = 0; k < reps; k++) {
    const src = []; while (src.length < W.D) { const b = Math.floor(rnd() * W.D); for (let q = 0; q < 10 && src.length < W.D; q++) src.push((b + q) % W.D); }
    const n = src.reduce((x, d) => x + S.at[d + 1] - S.at[d], 0), X = new Float32Array(n * 9), at = new Int32Array(W.D + 1); let i = 0; src.forEach((d, q) => { at[q] = i; X.set(W.X.subarray(S.at[d] * 9, S.at[d + 1] * 9), i * 9); i += S.at[d + 1] - S.at[d]; }); at[W.D] = i;
    r.push(mean(chain({ X, D: W.D, cal: W.cal }, { at, sl: S.sl }, R, p).filter((_, q) => q % 5 === 0).map((x) => x.net)));
  }
  r.sort((a, b) => a - b); return { lo: r[Math.floor(reps * .05)], hi: r[Math.floor(reps * .95)], pos: r.filter((x) => x > 0).length / reps };
}
export function describe(R, p) {
  const e = dec(p.e, E_DIM), f = dec(p.f, F_DIM);
  return { target: p.tp, stop: p.sl, timeExitMin: p.tx || null, evalMicros: micros(SF[e[0]], R.eval_max_loss, p.sl, R.eval_max_micros), evalDayStop: ["none", "first green", `$${R.eval_target / 2}`][e[1]], evalTrades: MT[e[2]], evalFit: !!e[3], fundMicros: micros(SF[f[0]], R.fund_max_loss, p.sl, R.fund_max_micros), fundDayStop: ["none", "first green", `$${R.payout_min}`][f[1]], fundTrades: MT[f[2]], payout: ["as early as possible", "wait for half the max loss", "keep half the max loss extra"][f[3]], cut: ["none", "one stop must fit", "half size after a payout"][f[4]] };
}
async function search() {
  const RU = loadRules(), profs = Object.keys(RU), kinds = ["bot", "random", "clock"], tasks = []; let id = 0; const t0 = Date.now();
  for (const kind of kinds) for (const prof of profs) for (const tp of TPS) for (const sl of SLS) for (const tx of TXS) tasks.push({ id: id++, kind, prof, tp, sl, tx });
  tasks.sort((a, b) => (a.kind === "bot") - (b.kind === "bot")); const res = Array(id); let q = 0, done = 0;
  await new Promise((ok, bad) => { for (let k = 0; k < 14; k++) { const w = new Worker(fileURLToPath(import.meta.url), { workerData: { nm: "bars" } }); w.on("error", bad); w.on("message", (m) => { res[m.id] = m; if (++done === id) ok(); if (q < id) w.postMessage(tasks[q++]); else w.terminate(); }); w.postMessage(tasks[q++]); } });
  const at = (kind, prof, x) => res[kinds.indexOf(kind) * profs.length * 70 + profs.indexOf(prof) * 70 + x], EX = []; for (const tp of TPS) for (const sl of SLS) for (const tx of TXS) EX.push({ tp, sl, tx });
  const val = (r, R, e, f) => { const n = r.E[e * 3 + 2], pp = r.E[e * 3 + 1] / n, m = r.F[f * 3 + 2]; return MONTH * (pp * r.F[f * 3 + 1] / m - R.price - R.activation) / (r.E[e * 3] / n + pp * r.F[f * 3] / m); };
  const picks = {}, picks_his = {}, near = {};
  const XD = [7, 5, 2];
  for (const kind of kinds) for (const prof of profs) {
    const R = RU[prof], all = new Float32Array(70 * NE * NF); let best = -1e9; for (let x = 0; x < 70; x++) { const r = at(kind, prof, x); for (let e = 0; e < NE; e++) for (let f = 0; f < NF; f++) { const v = val(r, R, e, f); all[(x * NE + e) * NF + f] = v; if (v > best) best = v; } }
    const pick = (ok) => { let top = []; for (let i = 0; i < all.length; i++) if (ok(Math.floor(i / NE / NF))) { if (top.length < 3000 || all[i] > top[top.length - 1][0]) { top.push([all[i], i]); if (top.length >= 6000) { top.sort((a, b) => b[0] - a[0]); top.length = 3000; } } } top.sort((a, b) => b[0] - a[0]); top.length = Math.min(3000, top.length); let bp = null;
      for (const [v, i] of top) { const f = i % NF, e = Math.floor(i / NF) % NE, x = Math.floor(i / NE / NF), dims = [[dec(x, XD), XD], [dec(e, E_DIM), E_DIM], [dec(f, F_DIM), F_DIM]]; let s = v, n = 1; dims.forEach(([a, dim], w) => a.forEach((z, k) => { for (const q of [z - 1, z + 1]) if (q >= 0 && q < dim[k]) { const b = [...a]; b[k] = q; const y = [x, e, f]; y[w] = enc(b, dim); s += all[(y[0] * NE + y[1]) * NF + y[2]]; n++; } })); if (!bp || s / n > bp.robust) bp = { ...EX[x], e, f, value: v, robust: s / n }; }
      return bp; };
    picks[`${kind}|${prof}`] = pick(() => true); if (kind === "bot") picks_his[prof] = pick((x) => [3, 4].includes(EX[x].tp) && EX[x].sl === 60 && !EX[x].tx);
    let c10 = 0, pos = 0; for (const v of all) { if (v >= best * .9 && best > 0) c10++; if (v > 0) pos++; } near[`${kind}|${prof}`] = { best, within10pct: c10, positive: pos / all.length, combos: all.length };
  }
  const W = loadData("bars"), ins = {}; for (const [k, p] of Object.entries(picks)) { const [kind, prof] = k.split("|"); ins[k] = report(W, RU[prof], kind, p); } for (const [prof, p] of Object.entries(picks_his)) ins[`his|${prof}`] = report(W, RU[prof], "bot", p);
  fs.writeFileSync(path.join(H, "picks.json"), JSON.stringify({ frozen: new Date().toISOString(), selection: `${W.days[0]} - ${W.days.at(-1)}, bars`, picks, picks_his, near, inSample: ins }, null, 1));
  for (const k of Object.keys(picks)) console.log(k, "best", near[k].best.toFixed(0), "robust pick", picks[k].value.toFixed(0), "/", picks[k].robust.toFixed(0), "within 10%:", near[k].within10pct, "positive", (near[k].positive * 100).toFixed(0) + "%", "chain", ins[k].net.toFixed(0), JSON.stringify(describe(RU[k.split("|")[1]], picks[k])));
  console.log("seconds", (Date.now() - t0) / 1000);
}
function judge() {
  const P = JSON.parse(fs.readFileSync(path.join(H, "picks.json"), "utf8")), RU = loadRules(), W = loadData("ticks"), out = {}, L = [], $ = (x) => (x < 0 ? "-$" : "$") + Math.abs(Math.round(x)).toLocaleString("en-US"), pc = (x) => (100 * x).toFixed(0) + "%";
  L.push("# Prop life cycle: the frozen picks on the tick year", "", `Chosen on ${P.selection}. Judged on ${W.days[0]} - ${W.days.at(-1)}, real MNQ ticks. Dollars after the split and all evaluation fees, one account at a time.`, "Same levers = the control trades with exactly the bot's pick. Own best = the control got its own search.", "");
  for (const prof of Object.keys(RU)) {
    const R = RU[prof], p = P.picks[`bot|${prof}`], h = P.picks_his[prof], rows = { "bot": report(W, R, "bot", p), "random, same levers": report(W, R, "random", p), "clock, same levers": report(W, R, "clock", p), "random, own best": report(W, R, "random", P.picks[`random|${prof}`]), "clock, own best": report(W, R, "clock", P.picks[`clock|${prof}`]), "his +3/+4, stop 60": report(W, R, "bot", h), "bot, entry 1 point worse": report(W, R, "bot", p, 1) };
    if (R.fund_loss_type === "intraday") rows["bot, floor locks only after a payout"] = report(W, { ...R, fund_lock: null }, "bot", p);
    const promo = { rapid50: 125, pro50: 159 }[prof]; if (promo) { const Q = { ...R, price: promo }; rows[`bot, promotion price $${promo}`] = report(W, Q, "bot", p); rows[`random, same levers, promotion price $${promo}`] = report(W, Q, "random", p); }
    const b = boot(W, R, p); out[prof] = { name: R.name, pick: describe(R, p), hisPick: describe(R, h), rows, boot: b, inSample: P.inSample[`bot|${prof}`], near: P.near[`bot|${prof}`] };
    L.push(`## ${R.name}`, "", "```", JSON.stringify(describe(R, p)), "his: " + JSON.stringify(describe(R, h)), "```", "", `Selection years: net ${$(P.inSample[`bot|${prof}`].net)} a month. Combinations within 10 % of the best: ${P.near[`bot|${prof}`].within10pct.toLocaleString("en-US")} of ${P.near[`bot|${prof}`].combos.toLocaleString("en-US")}. Tick year reshuffled in 10-day blocks: 90 % range ${$(b.lo)} to ${$(b.hi)} a month, above zero in ${pc(b.pos)}.`, "", "| version | pass | days to pass | first payout | mean paid per account | median | net a month | accounts a month | worst burn run | cash aside | months to recover |", "|---|---|---|---|---|---|---|---|---|---|---|");
    for (const [n, r] of Object.entries(rows)) L.push(`| ${n} | ${pc(r.pass)} | ${r.passDays ?? "-"} | ${pc(r.first)} | ${$(r.payMean)} | ${$(r.payMed)} | ${$(r.net)}${r.seedMin !== r.seedMax ? ` (${$(r.seedMin)} to ${$(r.seedMax)})` : ""} | ${r.buys.toFixed(1)} | ${r.worst} | ${$(r.cash)} | ${r.recover == null ? "not recovered" : r.recover.toFixed(1)} |`);
    L.push("");
  }
  fs.writeFileSync(path.join(H, "results.json"), JSON.stringify(out, null, 1)); fs.writeFileSync(path.join(H, "results.md"), L.join("\n")); console.log(L.join("\n"));
}
if (isMainThread && process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) { if (process.argv[2] === "judge") judge(); else await search(); }
