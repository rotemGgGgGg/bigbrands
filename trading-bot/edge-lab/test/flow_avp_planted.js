// Planted 10:00 pierce: the AVP signal must SELL at the zone top, stop 0.4 S above, and book +1.5R.
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(); const p = await b.newPage();
  await p.goto('http://localhost:8811/flow/index.html?demo=1'); await p.evaluate(() => localStorage.clear()); await p.reload(); await p.waitForTimeout(1200);
  const out = await p.evaluate(() => {
    const { D } = window.__flow; for (let i = 0; i < 99999; i++) clearInterval(i);
    D.bars = new Map(); D.keys = []; const start = Date.UTC(2026, 11, 7, 23, 0); let seed = 3; const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647; let px = 21000;
    const put = (t, o, h, l, c) => { const lv = new Map([[Math.round(c / 0.25), [5, 5]]]); D.bars.set(t, { t, o, h, l, c, v: 10, lv, pv: 10 * c }); if (!D.keys.includes(t)) D.keys.push(t); };
    for (let m = 0; m < 5 * 1440; m++) { const t = start + m * 60000, hm = new Date(t - 5 * 3600000).getUTCHours() * 60 + new Date(t - 5 * 3600000).getUTCMinutes(); if (hm >= 1020 && hm < 1080) continue; const o = px; px = Math.round((px + (rnd() - 0.5) * 8) * 4) / 4; put(t, o, Math.max(o, px) + 1, Math.min(o, px) - 1, px); }
    D.keys.sort((a, b) => a - b); D.ver++;
    const R0 = window.__flow.avp(); const z = R0.sess[R0.sess.length - 1]; const upLo = z.M + 0.9 * z.S, upHi = z.M + 1.1 * z.S, sl = 0.4 * z.S;
    const t930 = z.t0 + 15.5 * 3600000, base = z.M;                         // 09:30 of that session's day
    for (let m = 0; m < 120; m++) { const t = t930 + m * 60000; let o = base, c = base, h = base + 1, l = base - 1;
      if (m === 20) { o = base; c = upLo - 1; h = upLo + 0.25; l = base - 1; }            // 09:50 first touch from below
      if (m === 21) { o = upLo - 1; c = upHi + 2; h = upHi + 3; l = upLo - 2; }           // 09:51 pierces the whole zone -> SELL at upHi
      if (m > 21) { o = c = h = l = upHi - 2 * 1.5 * sl; h += 1; l -= 1; }                // then falls well past the target
      put(t, o, h, l, c); }
    D.keys.sort((a, b) => a - b); D.ver++;
    const R = window.__flow.avp(); const s = R.sigs[R.sigs.length - 1];
    return { upHi, sl, s, n: R.n, w: R.w };
  });
  console.log(JSON.stringify(out));
  const s = out.s; const pass = s && s.side === -1 && Math.abs(s.e - out.upHi) < 1e-9 && Math.abs(s.sl - (out.upHi + out.sl)) < 1e-9 && s.r === 1.5;
  console.log(pass ? 'PASS planted pierce: SELL at the zone top, stop 0.4 S above, target hit = +1.5R' : 'FAIL planted pierce');
  await b.close();
})();
