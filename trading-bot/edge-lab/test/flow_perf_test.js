// Run: cd trading-bot/edge-lab/public && python3 -m http.server 8811   then   node test/flow_perf_test.js [old]
// Flow load / speed test (22 Dec 2026). A fake WebSocket feeds exactly what FlowBridge sends on connect: instrument info,
// 20 days of 1-minute candles, one day of trades (~600k), the end marker - then live trades. Measures how long the history
// takes, the longest frozen moment while it loads, frame times live with every tool on, and checks that the incremental
// caches give the same numbers as a full rebuild. "old" = the pre-rework app (trades as JSON objects, no candles).
const { chromium } = require('playwright');
const OLD = process.argv[2] === 'old'; const res = []; const ok = (n, pass, info = '') => res.push([pass ? 'PASS' : 'FAIL', n, info]);
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1600, height: 900 } });
  const errs = []; p.on('pageerror', (e) => errs.push(String(e)));
  await p.addInitScript(() => {
    window.WebSocket = class { constructor() { window.__ws = this; setTimeout(() => this.onopen && this.onopen(), 5); } send() {} close() {} };
    window.__gaps = { max: 0, n: 0, sum: 0, last: 0, on: false };
    const f = (t) => { const g = window.__gaps; if (g.on && g.last) { const d = t - g.last; g.max = Math.max(g.max, d); g.n++; g.sum += d; } g.last = t; requestAnimationFrame(f); }; requestAnimationFrame(f);
  });
  await p.goto((process.env.FLOW_BASE || 'http://localhost:8811') + '/flow/index.html'); await p.evaluate(() => localStorage.clear()); await p.reload(); await p.waitForTimeout(1200);
  await p.evaluate(() => { const S = window.__flow.S; Object.assign(S, { demo: false, fp: true, vwap: true, vwapBands: true, dvp: true, ladder: true, bt: true, cvd: true, volBars: true }); });
  // ---- history
  const gen = await p.evaluate((OLD) => {
    const end = Date.UTC(2026, 11, 21, 21, 0), day0 = end - 23 * 3600000; let seed = 5; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
    const frames = []; let px = 21500;
    const C = []; for (let t = end - 21 * 86400000; t < day0; t += 60000) { const o = px; px += (rnd() - 0.5) * 6; const h = Math.max(o, px) + rnd() * 3, l = Math.min(o, px) - rnd() * 3; C.push(`{"k":"b","t":${t},"o":${o.toFixed(2)},"h":${h.toFixed(2)},"l":${l.toFixed(2)},"c":${px.toFixed(2)},"v":${200 + Math.floor(rnd() * 900)}}`); }
    const T = []; const N = 600000; for (let i = 0; i < N; i++) { const ts = day0 + Math.floor(i * (23 * 3600000 / N)); const a = rnd() < 0.5 ? 1 : -1; if (rnd() < 0.3) px += a * 0.25; const s = rnd() < 0.002 ? 20 + Math.floor(rnd() * 200) : 1 + Math.floor(rnd() * 3); const pr = Math.round(px * 4) / 4;
      T.push(OLD ? `{"k":"t","ts":${ts},"p":${pr},"s":${s},"a":${a},"h":1}` : `[${ts},${pr},${s},${a}]`); }
    frames.push(`[{"k":"i","sym":"NQ 03-27","tick":0.25,"pv":20${OLD ? "" : `,"nb":${C.length},"nt":${T.length}`}}]`);
    if (!OLD) for (let i = 0; i < C.length; i += 20000) frames.push("[" + C.slice(i, i + 20000).join(",") + "]");
    for (let i = 0; i < T.length; i += (OLD ? 20000 : 50000)) frames.push("[" + T.slice(i, i + (OLD ? 20000 : 50000)).join(",") + "]");
    if (!OLD) frames.push('[{"k":"e"}]');
    window.__frames = frames; window.__end = end; window.__px = px; return { frames: frames.length, mb: frames.reduce((s, f) => s + f.length, 0) / 1e6, candles: C.length, trades: T.length };
  }, OLD);
  const t0 = Date.now();
  await p.evaluate(() => { window.__gaps.on = true; window.__gaps.max = 0; for (const f of window.__frames) window.__ws.onmessage({ data: f }); });
  await p.waitForFunction(() => (window.__flow.busy ? !window.__flow.busy() && !window.__flow.D.hist : true), null, { timeout: 120000, polling: 100 });
  const loadMs = Date.now() - t0; const g1 = await p.evaluate(() => { const g = window.__gaps; const r = { max: Math.round(g.max) }; g.on = false; return r; });
  const st = await p.evaluate(() => { const D = window.__flow.D; let v = 0; for (const k of D.keys) v += D.bars.get(k).v; return { keys: D.keys.length, bigs: D.bigs.length, vol: v }; });
  console.log(`history: ${gen.frames} frames, ${gen.mb.toFixed(1)} MB, ${gen.candles} candles + ${gen.trades} trades -> loaded in ${loadMs} ms, longest freeze ${g1.max} ms, ${st.keys} minutes, ${st.bigs} big trades`);
  if (!OLD) { ok('history loads in under 15 s', loadMs < 15000, `${loadMs} ms`); ok('page never freezes > 250 ms while loading', g1.max < 250, `${g1.max} ms`); ok('20 days of candles + 1 day of trades all there', st.keys >= 20 * 1380, `${st.keys} minutes`); }
  // ---- live: 20 frames a second for 6 s, every tool on
  await p.waitForTimeout(600);
  await p.evaluate(() => { const g = window.__gaps; g.on = true; g.max = 0; g.n = 0; g.sum = 0; let ts = window.__end, px = window.__px, seed = 9; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
    window.__live = setInterval(() => { const a = []; for (let i = 0; i < 8; i++) { ts += 6; const s = rnd() < 0.01 ? 40 : 1; if (rnd() < 0.3) px += (rnd() < 0.5 ? 1 : -1) * 0.25; a.push(window.__flow.feed ? `[${ts},${Math.round(px * 4) / 4},${s},${rnd() < 0.5 ? 1 : -1}]` : `{"k":"t","ts":${ts},"p":${Math.round(px * 4) / 4},"s":${s},"a":1}`); } window.__ws.onmessage({ data: "[" + a.join(",") + "]" }); }, 50); });
  await p.waitForTimeout(6000);
  const g2 = await p.evaluate(() => { clearInterval(window.__live); const g = window.__gaps; g.on = false; return { max: Math.round(g.max), avg: +(g.sum / Math.max(1, g.n)).toFixed(1), fps: Math.round(1000 / (g.sum / Math.max(1, g.n))) }; });
  console.log(`live, every tool on: ${g2.fps} fps, avg frame ${g2.avg} ms, worst ${g2.max} ms`);
  if (!OLD) ok('live: smooth (>= 40 fps, worst frame < 120 ms)', g2.fps >= 40 && g2.max < 120, `${g2.fps} fps, worst ${g2.max} ms`);
  if (!OLD) {
    // ---- incremental caches == full rebuild
    const eq = await p.evaluate(() => { const F = window.__flow, { D, S } = F, out = {};
      for (const tf of [1, 5, 15]) { S.tf = tf; const inc = F.bars().map((x) => [x.t, x.o, x.h, x.l, x.c, x.v].join()); const ver = D.ver; D.logBase = D.ver + 1; D.ver++; const full = F.bars().map((x) => [x.t, x.o, x.h, x.l, x.c, x.v].join()); D.logBase = 0;
        let bad = inc.length !== full.length ? 1 : 0; for (let i = 0; i < inc.length && !bad; i++) if (inc[i] !== full[i]) bad++; out['bars' + tf] = [inc.length, bad]; }
      S.tf = 1; return out; });
    for (const k of Object.keys(eq)) ok(`incremental ${k.replace('bars', '')}m candles = full rebuild`, eq[k][1] === 0, `${eq[k][0]} bars`);
    // live updates through the change log, then compare VWAP / CVD / footprints with values built from nothing
    const cmp = await p.evaluate(() => { const F = window.__flow, { D, S } = F; S.tf = 5; F.bars(); const v1 = F.vwap(); const c1 = F.cvd(); const A = F.bars();
      const vw = new Map([...v1.pts].map(([k, v]) => [k, v[0]])), bd = new Map([...v1.bd].map(([k, v]) => [k, v[1]])), cv = c1.slice(), fp = A.slice(-40).map((x) => F.fpOf(x).dl);
      D.logBase = D.ver + 1; D.ver++; const v2 = F.vwap(), c2 = F.cvd(), A2 = F.bars(), fp2 = A2.slice(-40).map((x) => F.fpOf(x).dl); D.logBase = 0;
      let bv = 0, bb = 0, bc = 0, bf = 0; for (const [k, v] of v2.pts) if (Math.abs((vw.get(k) ?? NaN) - v[0]) > 1e-6) bv++; for (const [k, v] of v2.bd) if (Math.abs((bd.get(k) ?? NaN) - v[1]) > 1e-6) bb++;
      for (let i = 0; i < c2.length; i++) if (cv[i] !== c2[i]) bc++; for (let i = 0; i < fp.length; i++) if (fp[i] !== fp2[i]) bf++; S.tf = 1;
      return { n: v2.pts.size, bv, bb, nc: c2.length, bc, bf }; });
    ok('VWAP after live updates = full rebuild', cmp.bv === 0, `${cmp.n} points, ${cmp.bv} differ`);
    ok('VWAP bands after live updates = full rebuild', cmp.bb === 0, `${cmp.bb} differ`);
    ok('CVD after live updates = full rebuild', cmp.bc === 0, `${cmp.nc} bars, ${cmp.bc} differ`);
    ok('footprint delta of the last 40 bars = full rebuild', cmp.bf === 0, `${cmp.bf} differ`);
    // a candle-only minute is replaced by the first real trade in it, and a trade minute is never overwritten by a candle
    const cb = await p.evaluate(() => { const F = window.__flow, { D } = F; const k = D.keys[100], b0 = D.bars.get(k); const wasC = !!b0.cb;
      const P = Math.round(D.last * 4) / 4; F.msgs([[k + 5000, P, 3, 1]]); const b1 = D.bars.get(k); const after = [b1.cb || 0, b1.v, b1.o === P ? 1 : 0, b1.lv.size];
      F.msgs([{ k: 'b', t: k, o: 1, h: 2, l: 1, c: 2, v: 999 }]); const b2 = D.bars.get(k); return { wasC, after, keep: [b2.v, b2.o === P ? 1 : 0] }; });
    ok('candle minute -> first trade replaces it with trade data', cb.wasC && cb.after[0] === 0 && cb.after[1] === 3 && cb.after[2] === 1 && cb.after[3] === 1, JSON.stringify(cb.after));
    ok('a late candle never overwrites trade data', cb.keep[0] === 3 && cb.keep[1] === 1, JSON.stringify(cb.keep));
    // reconnect: the bridge resends everything -> no double volume
    const rc = st.vol;
    await p.evaluate(() => { for (const f of window.__frames) window.__ws.onmessage({ data: f }); });
    await p.waitForFunction(() => !window.__flow.busy() && !window.__flow.D.hist, null, { timeout: 120000, polling: 100 });
    const rc2 = await p.evaluate(() => { const D = window.__flow.D; let v = 0; for (const k of D.keys) v += D.bars.get(k).v; return v; });
    ok('reconnect: history resent -> same volume as the first load, not double', Math.abs(rc2 - rc) < 1e-6, `${rc} -> ${rc2}`);
    ok('no JavaScript errors', errs.length === 0, errs.slice(0, 3).join(' | '));
    for (const r of res) console.log(r.join('  ')); console.log(res.every((r) => r[0] === 'PASS') ? 'ALL PASS' : 'SOME FAILED');
  }
  await b.close();
})();
