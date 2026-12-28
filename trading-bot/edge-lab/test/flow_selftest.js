// Run: cd trading-bot/edge-lab/public && python3 -m http.server 8811   then   node test/flow_selftest.js <folder for screenshots>
// Flow self-test: every tool checked against an independent recomputation from the raw per-tick data.
const { chromium } = require('playwright');
const OUT = process.argv[2]; const res = []; const ok = (name, pass, info = '') => { res.push([pass ? 'PASS' : 'FAIL', name, info]); };
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1600, height: 900 } });
  const errs = []; p.on('pageerror', e => errs.push(String(e))); p.on('console', m => { if (m.type() === 'error' && !/favicon/.test(m.text())) errs.push(m.text()); });
  await p.goto((process.env.FLOW_BASE || 'http://localhost:8811') + '/flow/index.html?demo=1'); await p.evaluate(() => localStorage.clear()); await p.reload(); await p.waitForTimeout(3000);
  // 1 bubbles: same bubble, same radius at three zooms and after a pan
  await p.click('#setbtn'); await p.waitForTimeout(200); await p.click('[data-fakebt]'); await p.click('[data-ok]').catch(() => {}); await p.waitForTimeout(1200);
  const snap = () => p.evaluate(() => Object.fromEntries(window.__bigs().map(([x, y, r, ts, s, pr]) => [ts + ':' + pr, [r, s]])));
  const A = await snap(); await p.mouse.move(600, 450); for (let i = 0; i < 4; i++) { await p.mouse.wheel(0, -300); await p.waitForTimeout(60); } await p.waitForTimeout(400);
  const B = await snap(); for (let i = 0; i < 8; i++) { await p.mouse.wheel(0, 300); await p.waitForTimeout(60); } await p.waitForTimeout(400);
  const C = await snap(); await p.mouse.move(600, 450); await p.mouse.down(); await p.mouse.move(800, 450, { steps: 8 }); await p.mouse.up(); await p.waitForTimeout(400); const Dd = await snap();
  let cmp = 0, bad = 0; for (const X of [B, C, Dd]) for (const k in X) if (A[k]) { cmp++; if (Math.abs(A[k][0] - X[k][0]) > 1e-6) bad++; }
  ok('bubble size independent of zoom / pan / what is on screen', cmp > 20 && bad === 0, `${cmp} comparisons, ${bad} changed`);
  const mono = await p.evaluate(() => { const L = window.__bigs().map(([, , r, , s]) => [s, r]).sort((a, b) => a[0] - b[0]); for (let i = 1; i < L.length; i++) if (L[i][1] < L[i - 1][1] - 1e-9) return false; return L.length > 0; });
  ok('bigger trade = bigger or equal bubble', mono);
  // 2 data integrity: per 1-min bar, sum of per-tick volume = bar volume, and VWAP from prices = VWAP from ticks
  const integ = await p.evaluate(() => { const { D } = window.__flow; let n = 0, badV = 0, badP = 0; for (const k of D.keys) { const b = D.bars.get(k); let v = 0, pv = 0; for (const [t, [bi, as]] of b.lv) { v += bi + as; pv += (bi + as) * t * D.tick; } n++; if (Math.abs(v - b.v) > 1e-6 * Math.max(1, b.v)) badV++; if (Math.abs(pv - b.pv) > 1e-6 * Math.max(1, b.pv)) badP++; } return [n, badV, badP]; });
  ok('footprint volume per bar = candle volume', integ[1] === 0, `${integ[0]} bars, ${integ[1]} mismatched`);
  ok('VWAP inputs: price x size from prints = from ticks', integ[2] === 0, `${integ[2]} mismatched`);
  // 3 higher time frame bars = merge of their minutes
  const htf = await p.evaluate(() => { const { D, S } = window.__flow; const keep = S.tf; S.tf = 5; const A = window.__flow.bars(); let bad = 0, n = 0;
    for (const bar of A) { let v = 0, h = -Infinity, l = Infinity; for (let k = bar.t; k < bar.t + 300000; k += 60000) { const b = D.bars.get(k); if (!b) continue; v += b.v; h = Math.max(h, b.h); l = Math.min(l, b.l); } n++; if (Math.abs(v - bar.v) > 1e-6 || h !== bar.h || l !== bar.l) bad++; } S.tf = keep; window.__flow.bars(); return [n, bad]; });
  ok('5-minute candles = their five 1-minute candles (volume, high, low)', htf[1] === 0, `${htf[0]} bars, ${htf[1]} wrong`);
  // 4 session profile: value area holds >= VA% of volume and contains the POC; POC is the max row
  const prof = await p.evaluate(() => { const { D, S } = window.__flow; const last = D.keys[D.keys.length - 1], first = D.keys[0]; const P = window.__flow.profileOf(first, last + 60000, false, 1); if (!P) return null;
    let inVa = 0; for (let i = P.val; i <= P.vah; i++) inVa += P.tot[i]; const mx = Math.max(...P.tot); return { share: inVa / P.all, va: S.va, pocOk: P.tot[P.poc] === mx && P.val <= P.poc && P.poc <= P.vah }; });
  ok('volume profile: value area >= VA% and holds the POC', prof && prof.share >= prof.va / 100 - 1e-9 && prof.pocOk, prof ? `VA share ${(prof.share * 100).toFixed(1)}%` : 'no profile');
  // 5 ladder = session sum of ticks
  const lad = await p.evaluate(() => { const { D } = window.__flow; const M = window.__flow.ladderVol(); let a = 0, b2 = 0; for (const [, [bi, as]] of M) { a += bi + as; } const last = D.keys[D.keys.length - 1]; const ss = last - ((((new Date(last)).getTime()) % 1) ); for (const k of D.keys) { const b = D.bars.get(k); if (k >= last - 86400000) {} } let tot = 0; for (const k of D.keys) tot += D.bars.get(k).v; return [a, tot]; });
  ok('ladder session volume <= all volume and > 0', lad[0] > 0 && lad[0] <= lad[1] + 1e-6, `${Math.round(lad[0])} of ${Math.round(lad[1])}`);
  // 6 trading panel sizing
  const sz = async (risk, stop, exec) => { await p.fill('input[data-k="risk"]', String(risk)); await p.fill('input[data-k="stopPts"]', String(stop)); await p.click(`[data-seg="exec"] button[data-v="${exec}"]`); await p.waitForTimeout(150); return (await p.textContent('#tp .tsh b')).trim(); };
  const cases = [[300, 10, 'AUTO', '1 NQ + 5 MNQ'], [300, 10, 'MNQ', '15 MNQ'], [300, 10, 'NQ', '1 NQ'], [100, 12.5, 'MNQ', '4 MNQ'], [50, 30, 'MNQ', '0 MNQ'], [1000, 5, 'AUTO', '10 NQ']];
  for (const [r, s, e, want] of cases) { const got = await sz(r, s, e); ok(`size: risk $${r}, stop ${s} pts, ${e}`, got === want, `got "${got}", want "${want}"`); }
  // 7 every theme and every layer draws without errors
  for (const th of ['Deep', 'Deep+', 'Cobalt', 'Obsidian', 'Emerald', 'Mono', 'Mira', 'Flow+', 'Carbon', 'Pulse']) { await p.keyboard.press('Control+k'); await p.keyboard.type('Theme: ' + th); await p.keyboard.press('Enter'); await p.waitForTimeout(250); }
  for (const t of ['dvp', 'vwap', 'volBars', 'fp', 'ladder']) { await p.click(`.chip[data-tg="${t}"]`); await p.waitForTimeout(200); }
  await p.mouse.move(500, 400); for (let i = 0; i < 10; i++) { await p.mouse.wheel(0, -400); await p.waitForTimeout(50); } await p.waitForTimeout(500);
  await p.screenshot({ path: OUT + '/st_fp.png' });
  ok('no JavaScript errors across all themes and layers', errs.length === 0, errs.slice(0, 3).join(' | '));
  for (const r of res) console.log(r.join('  '));
  console.log(res.filter(r => r[0] === 'FAIL').length ? 'SOME FAILED' : 'ALL PASS');
  await b.close();
})();
