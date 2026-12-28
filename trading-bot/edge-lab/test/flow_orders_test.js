// Run: cd trading-bot/edge-lab/public && python3 -m http.server 8811   then   node test/flow_orders_test.js <shots folder>
// Live orders (23 Dec 2026) against a fake FlowBridge that acts like NinjaTrader: checks exactly what Flow sends (size from
// risk / stop, stop + target as points, symbol split in Auto, the bridge limit, nothing when not armed), that the live lines
// sit on the bridge's prices, that dragging the stop sends a move to the dropped price, Close, and disarm on disconnect.
const { chromium } = require('playwright');
const OUT = process.argv[2] || '.'; const res = []; const ok = (n, pass, info = '') => res.push([pass ? 'PASS' : 'FAIL', n, info]);
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1600, height: 900 } });
  const errs = []; p.on('pageerror', (e) => errs.push(String(e))); p.on('dialog', (d) => d.accept());
  await p.addInitScript(() => {
    window.__sent = []; window.WebSocket = class { constructor() { window.__ws = this; this.readyState = 1; setTimeout(() => this.onopen && this.onopen(), 5); } send(t) { window.__sent.push(JSON.parse(t)); } close() { this.readyState = 3; this.onclose && this.onclose(); } };
  });
  await p.goto((process.env.FLOW_BASE || 'http://localhost:8811') + '/flow/index.html'); await p.evaluate(() => localStorage.clear()); await p.reload(); await p.waitForTimeout(800);
  const feed = (arr) => p.evaluate((a) => window.__ws.onmessage({ data: JSON.stringify(a) }), arr);
  const t0 = Date.UTC(2026, 11, 22, 15, 0); const ticks = []; let px = 21500; for (let i = 0; i < 3000; i++) { px += (i % 7 < 3 ? 0.25 : -0.25) * (i % 2 ? 1 : 0); ticks.push([t0 + i * 400, px, 1, i % 2 ? 1 : -1]); }
  await feed([{ k: 'i', sym: 'NQ 03-27', tick: 0.25, pv: 20, nb: 0, nt: 3000, trade: false, accts: [], max: 0 }]); await feed(ticks); await feed([{ k: 'e' }]);
  await p.evaluate(() => { const S = window.__flow.S; S.panel = true; S.risk = 30; S.stopPts = 10; S.rr = 2; S.exec = 'MNQ'; }); await p.waitForTimeout(600);
  // 1 trading off: no orders block, BUY only draws
  ok('bridge with trading off: panel says Orders off', /Orders off/.test(await p.textContent('#tp')));
  await p.click('#tp [data-act="long"]'); await p.waitForTimeout(150); ok('trading off: BUY sends nothing', (await p.evaluate(() => window.__sent.length)) === 0);
  // 2 trading on
  await feed([{ k: 'i', sym: 'NQ 03-27', tick: 0.25, pv: 20, trade: true, accts: ['Sim101'], max: 10 }]); await feed(ticks.slice(-50)); await p.waitForTimeout(400);
  await p.click('#tp [data-act="long"]'); await p.waitForTimeout(150); ok('not armed: BUY sends nothing', (await p.evaluate(() => window.__sent.length)) === 0);
  await p.click('#tp [data-act="arm"]'); await p.waitForTimeout(200); ok('ARM (after confirm) arms', await p.evaluate(() => window.__orders.armed()));
  await p.click('#tp [data-act="long"]'); await p.waitForTimeout(150);
  const s1 = await p.evaluate(() => window.__sent.filter((x) => x.cmd === 'br'));
  ok('BUY armed: one bracket, 1 MNQ ($30 / (10 pts x $2)), stop 10 / target 20 pts, market, Sim101', s1.length === 1 && s1[0].cmd === 'br' && s1[0].sym === 'MNQ' && s1[0].qty === 1 && s1[0].side === 1 && s1[0].sl === 10 && s1[0].tp === 20 && s1[0].type === 'MKT' && s1[0].acct === 'Sim101', JSON.stringify(s1[0]));
  // bridge: fill at last, stop / target from the fill
  const last = await p.evaluate(() => window.__flow.D.last); const id = s1[0].id;
  await feed([{ k: 'br', id, acct: 'Sim101', sym: 'MNQ', side: 1, qty: 1, st: 'open', e: last, sl: last - 10, tp: last + 20, x: 0, why: '', err: '', lmt: 0 }]); await p.waitForTimeout(400);
  const L = await p.evaluate(() => window.__orders.lines());
  ok('live lines = bridge prices (entry, stop, target)', L.length === 3 && L.find((l) => l[1] === 'sl')[2] === last - 10 && L.find((l) => l[1] === 'tp')[2] === last + 20, JSON.stringify(L));
  ok('open trade listed in the panel with Close', /LONG 1 MNQ/.test(await p.textContent('#tp')) && (await p.$('#tp [data-close]')) != null);
  await p.screenshot({ path: OUT + '/orders_open.png' });
  // drag the stop 5 points lower
  const yy = await p.evaluate((v) => { const G = window.__flow.geo(); const r = document.querySelector('#cv, canvas').getBoundingClientRect(); return [r.left + G.PX0 + 200, r.top + G.y(v), r.top + G.y(v - 5)]; }, last - 10);
  await p.mouse.move(yy[0], yy[1]); await p.mouse.down(); await p.mouse.move(yy[0], yy[2], { steps: 6 }); await p.mouse.up(); await p.waitForTimeout(200);
  const mv = await p.evaluate(() => window.__sent.filter((x) => x.cmd === 'mv'));
  ok('dragging the stop sends one move to the dropped price (snapped)', mv.length === 1 && mv[0].w === 'sl' && Math.abs(mv[0].px - (last - 15)) <= 0.5 && mv[0].px % 0.25 === 0, JSON.stringify(mv));
  ok('while moving, the line stays where it was dropped', await p.evaluate((v) => window.__orders.lines().find((l) => l[1] === 'sl')[2] === v, mv[0] && mv[0].px));
  await feed([{ k: 'br', id, acct: 'Sim101', sym: 'MNQ', side: 1, qty: 1, st: 'open', e: last, sl: mv[0].px, tp: last + 20, x: 0, why: '', err: '', lmt: 0 }]);
  // the target cannot be dragged through: the bridge refuses, Flow shows the message and snaps back
  await feed([{ k: 'err', id, err: 'target must stay above the price' }]); await p.waitForTimeout(300); ok('bridge refusal shown in the panel', /target must stay above/.test(await p.textContent('#tp')));
  // the x on the trade tag (TradingView style) closes it
  await p.evaluate(() => { window.__sent.length = 0; }); await p.waitForTimeout(150);
  const xr = await p.evaluate(() => { const r = document.querySelector('#cv').getBoundingClientRect(); const L = window.__orders.lines(); return L.length ? null : null; });
  const hasX = await p.evaluate(() => typeof window.__orders.x === 'function' ? window.__orders.x() : null);
  if (hasX && hasX.length) { const r = await p.evaluate(() => document.querySelector('#cv').getBoundingClientRect().toJSON()); await p.mouse.click(r.left + hasX[0].x + hasX[0].w / 2, r.top + hasX[0].y + hasX[0].h / 2); await p.waitForTimeout(120); }
  ok('the x on the trade tag sends close', await p.evaluate((i) => window.__sent.some((x) => x.cmd === 'close' && x.id === i), id), JSON.stringify(hasX));
  await p.evaluate(() => { window.__sent.length = 0; });
  // close
  await p.click('#tp [data-close]'); await p.waitForTimeout(100); ok('Close sends close for that trade', await p.evaluate((i) => window.__sent.some((x) => x.cmd === 'close' && x.id === i), id));
  await feed([{ k: 'br', id, acct: 'Sim101', sym: 'MNQ', side: 1, qty: 1, st: 'closed', e: last, sl: last - 15, tp: last + 20, x: last + 1, why: 'manual', err: '', lmt: 0 }]); await p.waitForTimeout(300);
  ok('closed trade: lines gone', (await p.evaluate(() => window.__orders.lines().length)) === 0);
  // Auto split + bridge limit
  await p.evaluate(() => { window.__sent.length = 0; const S = window.__flow.S; S.exec = 'AUTO'; S.risk = 300; S.stopPts = 10; }); await p.waitForTimeout(300);
  await p.click('#tp [data-act="short"]'); await p.waitForTimeout(150);
  const s2 = await p.evaluate(() => window.__sent.slice()); ok('Auto $300 / 10 pts = 1 NQ + 5 MNQ: two short brackets', s2.length === 2 && s2.some((x) => x.sym === 'NQ' && x.qty === 1 && x.side === -1) && s2.some((x) => x.sym === 'MNQ' && x.qty === 5 && x.side === -1), JSON.stringify(s2.map((x) => [x.sym, x.qty, x.side])));
  await p.evaluate(() => { window.__sent.length = 0; const S = window.__flow.S; S.exec = 'MNQ'; S.risk = 1000; S.stopPts = 5; }); await p.waitForTimeout(300);
  await p.click('#tp [data-act="long"]'); await p.waitForTimeout(150); ok('100 MNQ over the bridge limit (10): nothing sent, told why', (await p.evaluate(() => window.__sent.length)) === 0 && /over the bridge limit/.test(await p.textContent('#tp')));
  // @ click armed = limit ("Buy @ click" left the panel on 28 Dec; the action still exists, so the test calls it directly)
  await p.evaluate(() => { window.__sent.length = 0; const S = window.__flow.S; S.risk = 30; S.stopPts = 10; }); await p.evaluate(() => { const b = document.createElement('button'); b.dataset.act = 'longc'; document.querySelector('#tp').append(b); b.click(); }); await p.mouse.click(700, 600); await p.waitForTimeout(150);
  const s3 = await p.evaluate(() => window.__sent.slice()); ok('Buy @ click while armed: one LIMIT bracket at the clicked price', s3.length === 1 && s3[0].type === 'LMT' && s3[0].px > 0 && s3[0].px % 0.25 === 0, JSON.stringify(s3[0]));
  // trade management: BE, Trail on/off, half out (needs 2+), auto BE flag, daily loss lock
  await p.evaluate(() => { window.__sent.length = 0; const S = window.__flow.S; S.exec = 'MNQ'; S.risk = 60; S.stopPts = 10; S.autoBE = true; }); await p.waitForTimeout(300);
  await p.click('#tp [data-act="long"]'); await p.waitForTimeout(150); const s4 = await p.evaluate(() => window.__sent.slice());
  ok('Auto BE on: the bracket asks the bridge for it (abe=1), 3 MNQ for $60 / 10 pts', s4.length === 1 && s4[0].abe === 1 && s4[0].qty === 3, JSON.stringify(s4[0]));
  const id2 = s4[0].id, l2 = await p.evaluate(() => window.__flow.D.last);
  await feed([{ k: 'br', id: id2, acct: 'Sim101', sym: 'MNQ', side: 1, qty: 3, st: 'open', e: l2, sl: l2 - 10, tp: l2 + 20, x: 0, why: '', err: '', lmt: 0, tr: 0, abe: 1, be: 0, rz: 0 }]); await p.waitForTimeout(300);
  await p.evaluate(() => { window.__sent.length = 0; });
  await p.click(`#tp [data-tact="be"][data-id="${id2}"]`); await p.click(`#tp [data-tact="trail"][data-id="${id2}"]`); await p.click(`#tp [data-tact="part"][data-id="${id2}"]`); await p.waitForTimeout(100);
  const s5 = await p.evaluate(() => window.__sent.slice());
  ok('BE / Trail / ½ out send be, trail (pts = stop 10), part for that trade', s5.length === 3 && s5[0].cmd === 'be' && s5[1].cmd === 'trail' && s5[1].pts === 10 && s5[2].cmd === 'part' && s5.every((x) => x.id === id2), JSON.stringify(s5));
  await feed([{ k: 'br', id: id2, acct: 'Sim101', sym: 'MNQ', side: 1, qty: 1, st: 'open', e: l2, sl: l2, tp: l2 + 20, x: 0, why: '', err: '', lmt: 0, tr: 10, abe: 1, be: 1, rz: 24 }]); await p.waitForTimeout(300);
  ok('after the bridge answers: Trail shows ON, ½ out disabled at 1 contract, banked $ shown', await p.evaluate((i) => { const t = document.querySelector(`#tp [data-tact="trail"][data-id="${i}"]`), h = document.querySelector(`#tp [data-tact="part"][data-id="${i}"]`); return t.classList.contains('on') && /Trail 10/.test(t.textContent) && h.disabled && /banked \+\$24/.test(document.querySelector('#tp').textContent); }, id2));
  await p.evaluate(() => { window.__sent.length = 0; }); await p.click(`#tp [data-tact="trail"][data-id="${id2}"]`); await p.waitForTimeout(80);
  ok('Trail again = off (pts 0)', await p.evaluate(() => window.__sent[0]?.cmd === 'trail' && window.__sent[0]?.pts === 0));
  await feed([{ k: 'pnl', acct: 'Sim101', r: -180, u: -40, lim: 300, lock: false }]); await p.waitForTimeout(300);
  ok('Today P&L shown (-$220 of $300)', /[-−]\$220/.test(await p.textContent('#tp')));
  await feed([{ k: 'pnl', acct: 'Sim101', r: -310, u: 0, lim: 300, lock: true }]); await p.waitForTimeout(300);
  ok('loss limit hit: disarmed, ARM shows LOCKED and is disabled', !(await p.evaluate(() => window.__orders.armed())) && await p.evaluate(() => { const b = document.querySelector('#tp [data-act="arm"]'); return b.disabled && /locked/i.test(b.textContent); }));
  await p.evaluate(() => { window.__sent.length = 0; }); await p.click('#tp [data-act="long"]'); await p.waitForTimeout(100);
  ok('locked: BUY sends nothing', (await p.evaluate(() => window.__sent.filter((x) => x.cmd === 'br').length)) === 0);
  await feed([{ k: 'pnl', acct: 'Sim101', r: 0, u: 0, lim: 300, lock: false }]); await p.waitForTimeout(300);
  await p.evaluate(() => { window.__sent.length = 0; }); await p.click('#tp [data-act="arm"]'); await p.waitForTimeout(150);
  ok('ARM sends the daily max loss to the bridge', await p.evaluate(() => window.__sent.some((x) => x.cmd === 'lim' && x.acct === 'Sim101' && x.usd === 300)));
  await p.screenshot({ path: OUT + '/orders_manage.png' });
  // delay check: trades that happened 3 s before they arrived -> LATE; a gap with fresh trades -> quiet market
  await p.evaluate(() => { const now = Date.now(), a = []; for (let i = 0; i < 20; i++) a.push([now - 50, window.__flow.D.last, 1, 1]); window.__ws.onmessage({ data: JSON.stringify(a) }); }); await p.waitForTimeout(150);
  await p.evaluate(() => { const now = Date.now(); window.__ws.onmessage({ data: JSON.stringify([[now - 3200, window.__flow.D.last, 1, 1]]) }); }); await p.waitForTimeout(700);
  ok('trade 3 s old on arrival -> footer says LATE (real delay)', /LATE/.test(await p.textContent('#clock')), await p.textContent('#clock'));
  // the left-rail Long / Short tool only draws, even when armed
  await p.evaluate(() => { window.__sent.length = 0; }); const nDr = await p.evaluate(() => JSON.parse(localStorage.getItem(Object.keys(localStorage).find((k) => /draw/i.test(k)) || 'null') || '[]').length);
  await p.click('.left .tool[data-tool="short"]').catch(async () => { await p.evaluate(() => document.querySelector('.tool[data-tool="short"]').click()); }); await p.mouse.click(650, 500); await p.waitForTimeout(150);
  ok('armed + left-rail Short tool: nothing sent (only draws)', (await p.evaluate(() => window.__sent.filter((x) => x.cmd === 'br').length)) === 0);
  // a position + stop Flow did not open (or lost after a bridge reload) is still drawn, draggable and cancellable
  await p.evaluate(() => { for (const b of window.__orders.T.brs.values()) b.st = 'closed'; });
  const l3 = await p.evaluate(() => window.__flow.D.last);
  await feed([{ k: 'pos', acct: 'Sim101', sym: 'MNQ', q: -6, avg: l3 + 5 }, { k: 'ords', acct: 'Sim101', list: [{ oid: 'NT77', sym: 'MNQ', side: 1, qty: 6, type: 'STP', px: l3 + 12, br: '' }] }]); await p.waitForTimeout(400);
  const L3 = await p.evaluate(() => window.__orders.lines().filter((l) => /^pos\||^o\|/.test(l[0])));
  ok('foreign position + its stop drawn as lines', L3.length === 2 && L3.some((l) => l[0] === 'pos|MNQ' && l[2] === l3 + 5) && L3.some((l) => l[0] === 'o|NT77' && l[2] === l3 + 12), JSON.stringify(L3));
  await p.evaluate(() => { window.__sent.length = 0; });
  const ys = await p.evaluate((v) => { const G = window.__flow.geo(); const r = document.querySelector('#cv').getBoundingClientRect(); return [r.left + G.PX0 + 150, r.top + G.y(v), r.top + G.y(v + 3)]; }, l3 + 12);
  await p.mouse.move(ys[0], ys[1]); await p.mouse.down(); await p.mouse.move(ys[0], ys[2], { steps: 5 }); await p.mouse.up(); await p.waitForTimeout(150);
  ok('dragging a foreign stop sends mvo for that NinjaTrader order', await p.evaluate(() => window.__sent.some((x) => x.cmd === 'mvo' && x.oid === 'NT77' && x.acct === 'Sim101')), JSON.stringify(await p.evaluate(() => window.__sent)));
  const xs = await p.evaluate(() => window.__orders.x().find((r) => r.id === 'o|NT77')); const rc = await p.evaluate(() => document.querySelector('#cv').getBoundingClientRect().toJSON());
  if (xs) { await p.evaluate(() => { window.__sent.length = 0; }); await p.mouse.click(rc.left + xs.x + xs.w / 2, rc.top + xs.y + xs.h / 2); await p.waitForTimeout(120); }
  ok('x on a foreign order cancels it (cxo)', await p.evaluate(() => window.__sent.some((x) => x.cmd === 'cxo' && x.oid === 'NT77')));
  // entry / exit arrows from fills: FIFO round trips with $ result
  const l4 = await p.evaluate(() => window.__flow.D.last), T4 = await p.evaluate(() => { const K = window.__flow.D.keys; return K[K.length - 30]; });
  await feed([{ k: 'ex', acct: 'Sim101', list: [{ id: 'x1', sym: 'MNQ', side: 1, q: 2, px: l4 - 20, ts: T4 + 1000 }, { id: 'x2', sym: 'MNQ', side: -1, q: 2, px: l4 - 10, ts: T4 + 600000 },
    { id: 'x3', sym: 'MNQ', side: -1, q: 1, px: l4 - 5, ts: T4 + 900000 }, { id: 'x4', sym: 'MNQ', side: 1, q: 1, px: l4, ts: T4 + 1200000 }] }]); await p.waitForTimeout(400);
  const tr = await p.evaluate(() => window.__orders.trips());
  ok('fills -> round trips: long 2 +10 pts = +$40, short 1 -5 pts = -$10', tr.length === 2 && tr[0][4] === 40 && tr[1][4] === -10, JSON.stringify(tr));
  await p.screenshot({ path: OUT + '/orders_execs.png' });
  // disconnect disarms
  await p.evaluate(() => window.__ws.close()); await p.waitForTimeout(200); ok('disconnect disarms', !(await p.evaluate(() => window.__orders.armed())));
  ok('no JavaScript errors', errs.length === 0, errs.slice(0, 3).join(' | '));
  for (const r of res) console.log(r.join('  ')); console.log(res.every((r) => r[0] === 'PASS') ? 'ALL PASS' : 'SOME FAILED'); await b.close();
})();
