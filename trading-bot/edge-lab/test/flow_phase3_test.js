// Run: cd trading-bot/edge-lab/public && python3 -m http.server 8811   then   node test/flow_phase3_test.js <folder for screenshots>
const { chromium } = require('playwright');
const OUT = process.argv[2]; const res = []; const ok = (n, p, i = '') => res.push([p ? 'PASS' : 'FAIL', n, i]);
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1600, height: 900 } });
  const errs = []; p.on('pageerror', e => errs.push(String(e) + ' @ ' + (e.stack||'').split('\n').slice(1,3).join(' '))); p.on('console', m => { if (m.type() === 'error' && !/favicon/.test(m.text())) errs.push(m.text()); });
  await p.goto((process.env.FLOW_BASE || 'http://localhost:8811') + '/flow/index.html?demo=1'); await p.evaluate(() => localStorage.clear()); await p.reload(); await p.waitForTimeout(2500);
  const nDr = () => p.evaluate(() => JSON.parse(localStorage.getItem('flow.v3.drawings') || '[]').map(d => d.type));
  // 1 drawing tools
  for (const [tool, pts] of [['trend', [[300, 300], [500, 250]]], ['ray', [[320, 500], [450, 450]]], ['arrow', [[600, 600], [700, 500]]], ['fib', [[700, 300], [850, 600]]], ['rect', [[900, 300], [1000, 400]]], ['hray', [[400, 700]]], ['hline', [[200, 650]]]]) {
    await p.click(`.left .tool[data-tool="${tool}"]`); for (const [x, y] of pts) { await p.mouse.click(x, y); await p.waitForTimeout(80); }
  }
  const types = await nDr(); ok('every drawing tool creates its shape', ['trend', 'ray', 'arrow', 'fib', 'rect', 'hray', 'hline'].every(t => types.includes(t)), types.join(','));
  await p.mouse.click(775, 450); await p.waitForTimeout(150); const sel = await p.isVisible('#dtb'); ok('clicking a Fib selects it (toolbar shows)', sel);
  await p.screenshot({ path: OUT + '/p3_draw.png' });
  // 2 favorites bar
  ok('favorites bar shows by default', await p.isVisible('#favbar'));
  await p.click('.left .tool[data-tool="vline"]', { button: 'right' }); await p.waitForTimeout(100);
  ok('right-click pins a tool to favorites', await p.isVisible('#favbar .tool[data-tool="vline"]'));
  const g = await p.locator('#favbar .grip').boundingBox(); await p.mouse.move(g.x + 5, g.y + 10); await p.mouse.down(); await p.mouse.move(g.x + 305, g.y + 210, { steps: 6 }); await p.mouse.up();
  const g2 = await p.locator('#favbar').boundingBox(); ok('favorites bar drags', Math.abs(g2.x - (g.x + 300)) < 30 && Math.abs(g2.y - (g.y + 200)) < 30, `${Math.round(g2.x)},${Math.round(g2.y)}`);
  // 3 indicators: EMA value equals an independent calculation
  await p.click('#indbtn'); await p.waitForTimeout(150); await p.click('[data-add="ema"]'); await p.click('[data-add="bb"]'); await p.click('[data-add="rsi"]'); await p.click('.indov [data-x]');
  await p.waitForTimeout(400);
  const chk = await p.evaluate(() => { const A = window.__flow.bars(), c = A.map(b => b.c), L = 20; let e = NaN, seed = 0; const E = []; for (let i = 0; i < c.length; i++) { if (i < L) { seed += c[i]; if (i === L - 1) e = seed / L; E.push(i === L - 1 ? e : NaN); continue; } e = (2 / (L + 1)) * c[i] + (1 - 2 / (L + 1)) * e; E.push(e); } return { n: A.length, last: E[E.length - 1] }; });
  const got = await p.evaluate(() => { const S = window.__flow.S; return S.inds.map(d => d.name); });
  ok('three indicators added (EMA, Bollinger, RSI)', got.length === 3, got.join(', '));
  const emaShown = await p.evaluate((want) => { const sc = document.createElement('div'); return want; }, chk.last);
  const eng = await p.evaluate(() => { const R = window.__flow.inds(); const e = R.find(x => x.r && x.r.name === 'EMA'); const s = e.r.plots[0].s; return s[s.length - 1]; }); ok('EMA(20) engine = independent calculation', Math.abs(eng - chk.last) < 1e-6, eng.toFixed(4) + ' vs ' + chk.last.toFixed(4));
  const pane = await p.evaluate(() => window.__flow.geo().PY1); ok('RSI opens a pane under the chart', pane < 900 - 34 - 26 - 90, `chart bottom ${pane}`);
  await p.screenshot({ path: OUT + '/p3_inds.png' });
  // 4 script editor: error then fix
  await p.click('#indbtn'); await p.click('[data-new]'); await p.waitForTimeout(200);
  await p.fill('.scrdlg textarea', 'indicator("T", overlay=true)\nplot(ta.ema(close, 9) +, "x")'); await p.waitForTimeout(100);
  const e1 = await p.textContent('.screrr'); ok('script error is reported, not crashing', /Error/.test(e1), e1);
  await p.fill('.scrdlg textarea', 'indicator("Mid", overlay=true)\nlen = input(10, "Len")\nm = (ta.highest(high, len) + ta.lowest(low, len)) / 2\nplot(m, "mid", color.new(color.aqua, 20), linewidth=2)\nplot(close > m ? m : na, "above", color.lime)'); await p.waitForTimeout(100);
  const e2 = await p.textContent('.screrr'); ok('valid script compiles (inputs, ternary, na, color.new)', /^OK/.test(e2), e2);
  await p.click('.scrov [data-ok]'); await p.waitForTimeout(150);          // save + close the editor (it covers the toolbar)
  // 5 modes
  await p.click('#modeseg [data-mode="mira"]'); await p.waitForTimeout(900); const m1 = await p.evaluate(() => [window.__flow.S.theme, window.__flow.S.mode]);
  ok('Mira mode switches theme + layout', m1[0] === 'mira' && m1[1] === 'mira', m1.join('/')); await p.screenshot({ path: OUT + '/p3_mira.png' });
  await p.click('#modeseg [data-mode="flowplus"]'); await p.waitForTimeout(900); const m2 = await p.evaluate(() => [window.__flow.S.theme, window.__flow.S.fp, window.__flow.S.dvp]);
  ok('Flow+ mode turns on footprint + profile', m2[0] === 'flowplus' && m2[1] && m2[2], JSON.stringify(m2)); await p.screenshot({ path: OUT + '/p3_flowplus.png' });
  ok('no JavaScript errors in phase 3', errs.length === 0, errs.slice(0, 3).join(' | '));
  for (const r of res) console.log(r.join('  ')); console.log(res.some(r => r[0] === 'FAIL') ? 'SOME FAILED' : 'ALL PASS'); await b.close();
})();
