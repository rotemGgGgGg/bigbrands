// Run: cd trading-bot/edge-lab/public && python3 -m http.server 8811   then   node test/flow_profile_test.js
// Drawn volume profile over older minutes (30 Dec 2026). A fake FlowBridge sends plain candles, "p" messages (volume per price
// of an older minute) and trades. Checks: full range, partly covered range (warning + VWAP only from the counted minutes),
// a range with no data, a hole in the middle, and a minute that has a candle, a "p" and trades. Then the load time with and
// without 3 days of "p" next to one real-size day of trades.
const { chromium } = require('playwright'); const res = []; const ok = (n, pass, info = '') => res.push([pass ? 'PASS' : 'FAIL', n, info]);
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1600, height: 900 } }); const errs = []; p.on('pageerror', (e) => errs.push(String(e)));
  await p.addInitScript(() => { window.WebSocket = class { constructor() { window.__ws = this; setTimeout(() => this.onopen && this.onopen(), 5); } send() {} close() {} }; });
  await p.goto((process.env.FLOW_BASE || 'http://localhost:8811') + '/flow/index.html'); await p.evaluate(() => localStorage.clear()); await p.reload(); await p.waitForTimeout(600);
  const T0 = Date.UTC(2026, 11, 28, 8, 0), M = 60000, at = (m) => T0 + m * M;                    // 03:00 New York
  const feed = (a) => p.evaluate((x) => window.__ws.onmessage({ data: JSON.stringify(x) }), a);
  // 0-59 candle only, 60-119 candle + p, 120-179 trades (120 also has a candle and a p), 180 candle only (a hole), 181-200 trades
  const C = [], P = [], T = [], base = 100000;                                                   // base tick = 25000.00
  for (let m = 0; m <= 180; m++) { const px = 25000 - (m < 60 ? 100 : 0); C.push({ k: 'b', t: at(m), o: px, h: px + 1, l: px - 1, c: px, v: 100 }); }
  for (let m = 60; m <= 120; m++) P.push({ k: 'p', t: at(m), l: m === 120 ? [base, 500, 500] : [base - 4, 10, 20, 4, 40, 20, 4, 5, 5] });
  for (let m = 120; m <= 200; m++) if (m !== 180) for (let i = 0; i < 10; i++) T.push([at(m) + i * 1000, 25002, 2, i % 2 ? 1 : -1]);
  const info = { k: 'i', sym: 'MNQ 03-27', tick: 0.25, pv: 2, nb: C.length + P.length, nt: T.length };
  await feed([info]); await feed(C); await feed(P); await feed(T); await feed([{ k: 'e' }]); await p.waitForTimeout(500);
  const prof = (a, z) => p.evaluate(([x, y]) => { const r = window.__flow.profileOf(x, y, false, 1); return r && { all: r.all, poc: (r.lo + r.poc) / 4, lo: r.lo / 4, vwap: r.vwap, miss: r.miss, from: r.from, late: r.late, del: r.del.reduce((s, v) => s + v, 0) }; }, [at(a), at(z)]);
  const full = await prof(60, 119); ok('full range from summed minutes: volume, POC, low, delta', full.all === 6000 && full.poc === 25000 && full.lo === 24999 && full.del === -600 && full.miss === 0, JSON.stringify(full));
  ok('its VWAP is the exact one', Math.abs(full.vwap - (30 * 24999 + 60 * 25000 + 10 * 25001) / 100) < 1e-6, full.vwap);
  const part = await prof(0, 119); ok('partly covered: counts the covered part and says from when', part.all === 6000 && part.miss === 60 && part.from === at(60) && !part.late, JSON.stringify(part));
  ok('partly covered: VWAP ignores the minutes that are not counted', part.vwap === full.vwap, part.vwap);
  ok('no data: no profile', (await prof(0, 59)) === null);
  const mix = await prof(120, 120); ok('minute with candle + p + trades: the trades win', mix.all === 20 && mix.poc === 25002, JSON.stringify(mix));
  const hole = await prof(150, 200); ok('hole in the middle is found', hole.miss === 1 && hole.late, JSON.stringify(hole));
  await feed([{ k: 'p', t: at(130), l: [base, 9, 9] }, { k: 'p', t: at(60), l: [] }, { k: 'p', t: at(900), l: [base, 1, 1] }]);
  ok('a late, empty or unknown p changes nothing', (await prof(130, 130)).all === 20 && (await prof(60, 119)).all === 6000);
  // the warning text of a drawn profile
  const warn = async (a, z, tf = 5) => { await p.evaluate(([x, y]) => localStorage.setItem('flow.v3.drawings', JSON.stringify([{ id: 'v', type: 'vp', t1: x, t2: y, p1: 0, p2: 0, s: {}, c: 1 }])), [at(a), at(z)]); await p.reload(); await p.waitForTimeout(400); await p.evaluate((x) => { window.__flow.S.tf = x; }, tf); await feed([info]); await feed(C); await feed(P); await feed(T); await feed([{ k: 'e' }]); await p.waitForTimeout(700); return p.evaluate(() => [...new Set(window.__vpWarn || [])].pop() || ''); };
  const w1 = await warn(0, 100), w2 = await warn(0, 40), w3 = await warn(150, 200), w4 = await warn(60, 119);
  ok('warning: partly covered', /^Volume only from Dec 28 04:00$/.test(w1), w1); ok('warning: no data', w2 === 'No volume data for this range', w2); ok('warning: hole', w3 === 'Volume missing for 1 min of this range', w3); ok('no warning when all is there', w4 === '', w4); const w5 = await warn(0, 40, 1); ok('no warning for a range off the screen', w5 === '', w5);
  // load time: 1.2M trades, 5 days of candles, with and without 3 days of p
  await p.evaluate(() => localStorage.clear());
  const load = async (withP) => { await p.reload(); await p.waitForTimeout(500); return p.evaluate(async (wp) => {
    const end = Math.floor(Date.now() / 60000) * 60000, day0 = end - 86400000; let px = 100000, seed = 5; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647; const C = [], P = [], T = [];
    for (let t = day0 - 4 * 86400000; t < day0; t += 60000) { px += Math.round((rnd() - 0.5) * 20); C.push(`{"k":"b","t":${t},"o":${px / 4},"h":${px / 4 + 8},"l":${px / 4 - 8},"c":${px / 4},"v":1300}`); if (wp && t >= day0 - 3 * 86400000) { const l = [px - 32, 9, 11]; for (let i = 1; i < 64; i++) l.push(1, 1 + Math.floor(rnd() * 20), 1 + Math.floor(rnd() * 20)); P.push(`{"k":"p","t":${t},"l":[${l}]}`); } }
    for (let i = 0; i < 1200000; i++) { if (rnd() < 0.3) px += rnd() < 0.5 ? 1 : -1; T.push(`[${day0 + i * 72},${px / 4},${1 + Math.floor(rnd() * 3)},${rnd() < 0.5 ? 1 : -1}]`); }
    const F = [`[{"k":"i","sym":"MNQ 03-27","tick":0.25,"pv":2,"nb":${C.length + P.length},"nt":${T.length}}]`]; for (const [A, n] of [[C, 20000], [P, 1000], [T, 50000]]) for (let i = 0; i < A.length; i += n) F.push('[' + A.slice(i, i + n).join(',') + ']'); F.push('[{"k":"e"}]');
    const t0 = performance.now(); for (const f of F) window.__ws.onmessage({ data: f }); while (window.__flow.D.hist || performance.now() - t0 < 50) await new Promise((r) => setTimeout(r, 10)); return performance.now() - t0; }, withP); };
  await load(true); const a = [], z = []; for (let i = 0; i < 3; i++) { a.push(await load(false)); z.push(await load(true)); } const med = (x) => x.sort((m, n) => m - n)[1];
  ok('3 days of volume per price add less than 30 % to the load', med(z) < med(a) * 1.3, `${Math.round(med(a))} ms -> ${Math.round(med(z))} ms`);
  ok('no JavaScript errors', !errs.length, errs.slice(0, 3).join(' | '));
  for (const r of res) console.log(r.join('  ')); console.log(`${res.filter((r) => r[0] === 'PASS').length}/${res.length}`); await b.close(); process.exit(res.some((r) => r[0] === 'FAIL') ? 1 : 0);
})();
