// Run: cd trading-bot/edge-lab/public && python3 -m http.server 8811   then   node test/flow_layers_test.js
// Layered drawing + Performance mode (26 Dec 2026). History + live trades with every tool on, then checks:
// most live frames are partial (base reused), a partial frame looks the same as a full redraw, partial frames are much
// cheaper, Performance mode switches on/off and still draws, no JavaScript errors.
const { chromium } = require('playwright'); const res = []; const ok = (n, pass, info = '') => res.push([pass ? 'PASS' : 'FAIL', n, info]);
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1600, height: 900 } }); const errs = []; p.on('pageerror', (e) => errs.push(String(e)));
  await p.addInitScript(() => { window.WebSocket = class { constructor() { window.__ws = this; setTimeout(() => this.onopen && this.onopen(), 5); } send() {} close() {} }; });
  await p.goto((process.env.FLOW_BASE || 'http://localhost:8811') + '/flow/index.html'); await p.evaluate(() => localStorage.clear()); await p.reload(); await p.waitForTimeout(800);
  await p.evaluate(() => { Object.assign(window.__flow.S, { demo: false, fp: true, vwap: true, vwapBands: true, dvp: true, ladder: true, bt: true, volBars: true }); });
  await p.evaluate(() => { const end = Date.now(), t0 = end - 3 * 3600000; let px = 21500, seed = 3; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647; const T = [];
    for (let ts = t0; ts < end - 2000; ts += 150) { if (rnd() < 0.3) px += (rnd() < 0.5 ? 1 : -1) * 0.25; T.push(`[${ts},${px},${rnd() < 0.01 ? 60 : 1 + Math.floor(rnd() * 3)},${rnd() < 0.5 ? 1 : -1}]`); }
    window.__ws.onmessage({ data: '[{"k":"i","sym":"NQ 03-27","tick":0.25,"pv":20}]' }); for (let i = 0; i < T.length; i += 20000) window.__ws.onmessage({ data: '[' + T.slice(i, i + 20000).join(',') + ']' }); window.__ws.onmessage({ data: '[{"k":"e"}]' }); window.__px = px; });
  await p.waitForTimeout(2500);
  const s0 = await p.evaluate(() => window.__layers.stats());
  await p.evaluate(() => { let px = window.__px; window.__live = setInterval(() => { px += (Math.random() < 0.5 ? 1 : -1) * 0.25; window.__ws.onmessage({ data: `[[${Date.now()},${px},${Math.random() < 0.02 ? 50 : 1},${Math.random() < 0.5 ? 1 : -1}]]` }); }, 30); });
  await p.waitForTimeout(3000);
  const s1 = await p.evaluate(() => { clearInterval(window.__live); return window.__layers.stats(); });
  const full = s1.full - s0.full, part = s1.part - s0.part;
  ok('live frames reuse the base (partial > 3x full)', part > 3 * full, `${part} partial, ${full} full in 3 s`);
  // same picture: partial frame vs full redraw of the same state
  await p.evaluate(() => { window.__layers.time('full', 1); let px = window.__flow.D.last; for (let k = 0; k < 6; k++) { px += 0.5; window.__ws.onmessage({ data: `[[${Date.now()},${px},${k === 3 ? 80 : 2},1]]` }); } });   // trades AFTER the base was drawn
  await p.waitForTimeout(150);
  const diff = await p.evaluate(() => { const cv = document.querySelector('#cv'), g = cv.getContext('2d'); window.__layers.time('partial', 1); const bb = g.getImageData(0, 0, cv.width, cv.height).data;
    window.__layers.time('full', 1); const a = g.getImageData(0, 0, cv.width, cv.height).data; let n = 0; for (let i = 0; i < a.length; i += 4) if (Math.abs(a[i] - bb[i]) + Math.abs(a[i + 1] - bb[i + 1]) + Math.abs(a[i + 2] - bb[i + 2]) > 30) n++; return n / (a.length / 4); });
  ok('partial frame = full redraw (pixels differing < 0.5 %)', diff < 0.005, `${(diff * 100).toFixed(3)} %`);
  const tm = await p.evaluate(() => ({ full: window.__layers.time('full', 30), part: window.__layers.time('partial', 30) }));
  ok('partial frame at least 2x cheaper than a full one', tm.part * 2 < tm.full, `full ${tm.full.toFixed(2)} ms, partial ${tm.part.toFixed(2)} ms`);
  // performance mode
  await p.click('#perfbtn'); await p.waitForTimeout(300);
  const pf = await p.evaluate(() => ({ on: document.body.classList.contains('perf'), s: window.__flow.S.perf, bf: getComputedStyle(document.querySelector('#tp') || document.body).backdropFilter }));
  ok('Performance button switches the mode on', pf.on && pf.s === true, JSON.stringify(pf));
  const tp = await p.evaluate(() => ({ full: window.__layers.time('full', 30), part: window.__layers.time('partial', 30) }));
  ok('Performance mode still draws (full frame measured)', tp.full > 0, `full ${tp.full.toFixed(2)} ms, partial ${tp.part.toFixed(2)} ms`);
  await p.click('#perfbtn'); await p.waitForTimeout(200);
  ok('Performance button switches it off again', !(await p.evaluate(() => document.body.classList.contains('perf'))));
  ok('no JavaScript errors', errs.length === 0, errs.slice(0, 3).join(' | '));
  for (const r of res) console.log(r.join('  ')); console.log(res.every((r) => r[0] === 'PASS') ? 'ALL PASS' : 'SOME FAILED'); await b.close();
})();
