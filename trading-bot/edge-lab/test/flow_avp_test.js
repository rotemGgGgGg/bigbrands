// Run: cd trading-bot/edge-lab/public && python3 -m http.server 8811   then   node test/flow_avp_test.js <folder>
const { chromium } = require('playwright');
const res = []; const ok = (n, p, i = '') => res.push([p ? 'PASS' : 'FAIL', n, i]);
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1600, height: 900 } });
  const errs = []; p.on('pageerror', e => errs.push(String(e)));
  await p.goto('http://localhost:8811/flow/index.html?demo=1'); await p.evaluate(() => localStorage.clear()); await p.reload(); await p.waitForTimeout(1500);
  // 8 days of synthetic 1-minute NQ with a random walk; stop the demo feed first
  const info = await p.evaluate(() => {
    const { D } = window.__flow; for (let i = 0; i < 99999; i++) clearInterval(i);
    D.bars = new Map(); D.keys = []; D.bigs = []; let seed = 7; const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647;
    const start = Date.UTC(2026, 11, 7, 23, 0) ; let p = 21000;                 // 18:00 NY on Mon 7 Dec (EST = UTC-5)
    for (let m = 0; m < 8 * 1440; m++) { const t = start + m * 60000, d = new Date(t - 5 * 3600000), wd = d.getUTCDay(), hm = d.getUTCHours() * 60 + d.getUTCMinutes(); if (wd === 6 || (wd === 0 && hm < 1080) || (wd === 5 && hm >= 1020) || (hm >= 1020 && hm < 1080)) continue;
      const o = p, steps = 6; let h = o, l = o; const lv = new Map(); let v = 0, pv = 0;
      for (let s = 0; s < steps; s++) { p = Math.round((p + (rnd() - 0.5) * 6) * 4) / 4; h = Math.max(h, p); l = Math.min(l, p); const q = 1 + Math.floor(rnd() * 20), tk = Math.round(p / 0.25); const L = lv.get(tk) || [0, 0]; L[rnd() < 0.5 ? 0 : 1] += q; lv.set(tk, L); v += q; pv += q * p; }
      D.bars.set(t, { t, o, h, l, c: p, v, lv, pv }); D.keys.push(t); }
    D.last = p; D.lastTs = D.keys[D.keys.length - 1]; D.ver++;
    const R = window.__flow.avp(); return { sess: R.sess.length, sigs: R.sigs.length, n: R.n, sess0: R.sess[0], sig: R.sigs.slice(0, 5) };
  });
  ok('AVP zones built for each session after 3 sessions of history', info.sess >= 3, `${info.sess} sessions`);
  const z = info.sess0; ok('ladder: S > 0, blue zone around the last close, L1+ above μ above L1−', z && z.S > 0 && z.B[0] < z.C && z.C < z.B[1] && z.M + z.S > z.M, z ? `μ ${z.M.toFixed(2)} S ${z.S.toFixed(2)} C ${z.C}` : 'none');
  const sigOk = info.sig.every(s => Math.abs(Math.abs(s.tp - s.e) - 1.5 * Math.abs(s.e - s.sl)) < 1e-6 && (s.side > 0 ? s.sl < s.e && s.tp > s.e : s.sl > s.e && s.tp < s.e));
  ok('signals: stop / target on the right sides, target = 1.5 x stop', sigOk, `${info.sigs} signals`);
  const win = await p.evaluate(() => window.__flow.avp().sigs.every(s => { const f = new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hour: '2-digit', minute: '2-digit', hour12: false }).format(s.t).split(':').map(Number); const m = (f[0] % 24) * 60 + f[1]; return m >= 585 && m < 635; }));
  ok('every signal fills between 09:45 and 10:35 NY', win);
  const perDay = await p.evaluate(() => { const S2 = window.__flow.avp().sigs.map(s => new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York' }).format(s.t)); return S2.length === new Set(S2).size; });
  ok('at most one signal a day', perDay);
  await p.evaluate(() => { const S = window.__flow.S; S.avp = true; }); await p.mouse.move(800, 400); for (let i = 0; i < 6; i++) { await p.mouse.wheel(0, 300); await p.waitForTimeout(50); }
  await p.waitForTimeout(500); await p.screenshot({ path: process.argv[2] + '/avp.png' });
  // script editor: Pine program message + cancel removes the new script
  await p.click('#indbtn'); await p.click('[data-new]'); await p.waitForTimeout(150);
  await p.fill('.scrdlg textarea', '//@version=6\nindicator("x", overlay = true)\nvar float a = 0.0\nif close > open\n    a := 1');
  const msg = await p.textContent('.screrr'); ok('full Pine program gets a clear message', /full Pine program/.test(msg), msg.slice(0, 60));
  await p.click('.scrdlg [data-x]'); await p.waitForTimeout(150); const left = await p.evaluate(() => window.__flow.S.inds.length);
  ok('closing a new script without saving leaves nothing on the chart', left === 0, `${left} left`);
  ok('no JavaScript errors', errs.length === 0, errs.slice(0, 2).join(' | '));
  for (const r of res) console.log(r.join('  ')); console.log(res.some(r => r[0] === 'FAIL') ? 'SOME FAILED' : 'ALL PASS'); await b.close();
})();
