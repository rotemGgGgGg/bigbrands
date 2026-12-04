// AVP Pierce: the same fund-style page as The Algo, for the AVP pierce-and-reverse strategy. Every number comes from
// research/lab/avp.json, written by research/prop/avp_engine2.py (run it to refresh). 2023-2026 only.
import { api } from "../api.js";
import { esc } from "../util.js";
import { state } from "../state.js";
import { surface, lineChart, hist, fan, heat, kpis, logo, pill } from "./algo.js";

const num = (v, d = 2) => (v == null || Number.isNaN(v) ? "—" : Number(v).toFixed(d));
const sg = (v, d = 1) => (v == null ? "—" : `${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(v).toFixed(d)}`);
const usd = (v) => (v == null ? "—" : `${v < 0 ? "−" : ""}$${Math.abs(Math.round(v)).toLocaleString("en-US")}`);
const q = (arr, p) => { const s = [...arr].sort((a, b) => a - b); return s[Math.min(s.length - 1, Math.max(0, Math.round(p * (s.length - 1))))]; };
const T = (d) => new Date(d).getTime();
const DOW = ["Mon", "Tue", "Wed", "Thu", "Fri"];

// one year = 252 trading days; each day trades with probability n_year / 252, the trade drawn from the real ones
function mc(trades, nYear, runs = 2000, horizon = 252) {
  let seed = 11; const rnd = () => { seed = (seed * 1664525 + 1013904223) % 4294967296; return seed / 4294967296; };
  const p = Math.min(1, nYear / horizon), ends = [], dds = [], paths = Array.from({ length: horizon + 1 }, () => []);
  for (let s = 0; s < runs; s++) {
    let eq = 0, pk = 0, dd = 0; paths[0].push(0);
    for (let d = 0; d < horizon; d++) { if (rnd() < p) eq += trades[Math.floor(rnd() * trades.length)]; pk = Math.max(pk, eq); dd = Math.min(dd, eq - pk); paths[d + 1].push(eq); }
    ends.push(eq); dds.push(dd);
  }
  const band = (x) => paths.map((a, i) => [i, q(a, x)]);
  return { ends, dds, paths, bands: { p5: band(0.05), p25: band(0.25), p50: band(0.5), p75: band(0.75), p95: band(0.95) } };
}

const ok = (b) => `<span class="${b ? "pos-g" : "neg"}">${b ? "✓" : "✗"}</span>`;
const bar = (v, max = 100) => `<span class="avp-bar"><i style="width:${Math.max(0, Math.min(100, (v / max) * 100))}%"></i></span>`;

export default async function avp(main) {
  let A = {}; try { A = await api.avp(); } catch { A = {}; }
  if (!A.books) {
    main.innerHTML = `<div class="al"><section class="al-hero"><div class="al-kicker">AVP PIERCE</div><h1>AVP Pierce.</h1>
      <p class="al-lede">No data yet. Run <code>python prop\\avp_engine2.py</code> in <code>trading-bot\\research</code>, then reload.</p></section></div>`;
    return;
  }
  const [C, V] = A.books, ck = A.checks || {}, stop = A.stop_pts;
  const sim = mc(V.trades, V.mc.n_year), e = sim.ends, med = q(e, 0.5), p5 = q(e, 0.05), p95 = q(e, 0.95), pos = (100 * e.filter((x) => x > 0).length) / e.length, dd95 = q(sim.dds, 0.05);
  const r1 = V.mc.risk["0.01"];

  const bookCard = (b, cls) => `<div class="al-card al-leg"><div class="al-leg-h">${logo("nq", "lg")}<div><b>${esc(b.name)}</b><small>${num(b.trades_yr, 0)} trades a year · ${sg(b.R_yr)}R a year</small></div></div>
    ${lineChart([{ pts: b.curve.map((c) => [T(c[0]), c[1]]), cls }], { W: 520, H: 200, fmtY: (v) => `${Math.round(v)}R` })}
    <div class="al-mini"><div><b>${sg(b.R, 2)}R</b><span>avg trade</span></div><div><b>${num(b.win, 0)}%</b><span>win rate</span></div><div><b>${num(b.t, 1)}</b><span>t</span></div><div><b>${num(b.maxdd, 1)}R</b><span>max DD</span></div></div></div>`;

  main.innerHTML = `
  <div class="al">
    <section class="al-hero">
      <div class="al-glow" aria-hidden="true"></div>
      <div class="al-kicker">OUR EDGE · NASDAQ FUTURES · 10:00 NEW YORK · 2023–2026</div>
      <h1>AVP Pierce.</h1>
      <p class="al-lede">The level breaks. Then it comes back. We trade the comeback.</p>
      <div class="al-surface-wrap"><canvas class="al-surface" aria-label="The book's monthly R, 2023–2026, as a 3D surface"></canvas>
        <span class="al-surface-cap mono">monthly R 2023–2026 · height = profit</span></div>
      ${kpis([[`${sg(r1.median, 0)}%`, "typical year · 1% risk a trade"], [`${num(V.win, 0)}%`, "win rate · 1 : 1.5"], [`${num(V.months_up, 0)}%`, "months that end up"], [`${num(V.maxdd, 1)}R`, "deepest drawdown"]], "al-kpis4 al-hero-kpis")}
      <div class="al-markets"><span class="al-mkt on">${logo("nq")}Nasdaq-100</span><span class="al-mkt">${logo("es")}S&amp;P 500 (tested · no edge)</span><small>bright = traded · dim = researched</small></div>
    </section>

    <section class="al-sec">
      ${pill("THE BOOK")}<h2>Two versions. Same idea.</h2>
      <div class="al-legs">${bookCard(C, "al-l-rdm")}${bookCard(V, "al-l-book")}
        <div class="al-card al-leg al-corr"><div class="al-cap">TODAY'S STOP</div><div class="al-corr-n">${num(stop, 0)}</div><p>points = 0.4 of the AVP ladder step. Target 1.5 × stop.</p>
          <div class="al-mini"><div><b>${usd(stop * 2)}</b><span>1R · 1 MNQ</span></div><div><b>${usd(stop * 20)}</b><span>1R · 1 NQ</span></div></div></div>
      </div>
      <div class="al-card"><div class="al-cap">CUMULATIVE R</div>${lineChart([{ pts: V.curve.map((c) => [T(c[0]), c[1]]), cls: "al-l-book" }, { pts: C.curve.map((c) => [T(c[0]), c[1]]), cls: "al-l-rdm" }], { H: 300, fmtY: (v) => `${Math.round(v)}R`, labels: ["v1", "Clean"] })}
        <p class="al-note"><b>Clean</b> = L1 zones at 10:00 only, chosen on 2023–24 and judged on 2025–26. <b>v1</b> adds every AVP zone and the 11:00–13:00 window (picked after seeing 2025–26 — paper trading decides).</p></div>
    </section>

    <section class="al-sec">
      ${pill("SIMULATION")}<h2>The next 12 months, 2,000 times.</h2>
      ${kpis([[`${num(pos, 0)}%`, "years that end up"], [`${sg(med, 0)}R`, "typical year"], [`${sg(p5, 0)}R`, "bad year (5%)"], [`${sg(dd95, 0)}R`, "deep drawdown (95%)"]], "al-kpis4")}
      <div class="al-card" style="margin-top:22px"><div class="al-cap">EVERY PATH, ONE YEAR AHEAD · v1</div>${fan(sim, 1, "R")}</div>
      <div class="al-card"><div class="al-cap">WHERE A YEAR ENDS</div>${hist(e, [{ v: p5, label: "5%", cls: "al-mk-lo" }, { v: med, label: "typical", cls: "al-mk-mid" }, { v: p95, label: "95%", cls: "al-mk-hi" }], { fmt: (v) => `${sg(v, 0)}R` })}</div>
      <div class="al-card"><div class="al-scroll"><table class="al-table"><thead><tr><th>RISK A TRADE</th><th>TYPICAL YEAR</th><th>BAD YEAR (5%)</th><th>DEEP DRAWDOWN (5%)</th></tr></thead><tbody>
        ${[["0.005", "0.5%"], ["0.01", "1%"], ["0.02", "2%"]].map(([k2, l]) => { const x = V.mc.risk[k2]; return `<tr><td>${l}</td><td>${sg(x.median, 0)}%</td><td class="${x.p5 < 0 ? "neg" : ""}">${sg(x.p5, 0)}%</td><td class="neg">${num(x.dd5, 0)}%</td></tr>`; }).join("")}</tbody></table></div>
        <p class="al-note">Bootstrap of the real ${V.n} trades of v1, ${num(V.trades_yr, 0)} a year, compounding. Clean version: typical year ${sg(C.mc.risk["0.01"].median, 0)}% at 1%, losing year ${num(C.mc.p_losing, 0)}%.</p></div>
    </section>

    <section class="al-sec">
      ${pill("PLAY WITH RISK")}<h2>Your account, your risk.</h2>
      <div class="al-card avp-play">
        <div class="avp-ctl"><label>Risk a trade <b id="avp-rv">1.00%</b><input id="avp-risk" type="range" min="0.25" max="3" step="0.25" value="1"></label>
          <label>Account $<input id="avp-acct" type="number" min="1000" step="1000" value="50000"></label>
          <label>Book <select id="avp-book"><option value="v1">v1 · all zones 10:00 + 11-13</option><option value="clean">clean · L1 10:00</option></select></label></div>
        <div id="avp-out"></div>
        <p class="al-note">Same 2,000 simulated years, compounding: every trade wins or loses (its R) × your risk of the account. 1R = account × risk; MNQ = 1R ÷ (stop × $2).</p>
      </div>
    </section>

    <section class="al-sec">
      ${pill("RISK")}<h2>How deep it gets.</h2>
      ${(() => { const dd = (b) => { let pk = -1e9; return b.curve.map((c) => { pk = Math.max(pk, c[1]); return [T(c[0]), c[1] - pk]; }); };
        const roll = (b, n = 30) => b.curve.slice(n).map((c, j) => [T(c[0]), (c[1] - b.curve[j][1]) / n]);
        return `<div class="al-two">
          <div class="al-card"><div class="al-cap">DRAWDOWN FROM THE LAST HIGH · v1</div>${lineChart([{ pts: dd(V), cls: "al-l-dd" }], { W: 620, H: 300, fmtY: (v) => `${Math.round(v)}R`, area: { pts: dd(V), cls: "al-dd" } })}</div>
          <div class="al-card"><div class="al-cap">ROLLING 30-TRADE AVG R · v1</div>${lineChart([{ pts: roll(V), cls: "al-l-book" }], { W: 620, H: 300, fmtY: (v) => num(v, 2) })}</div></div>
          ${kpis([[`${V.streak}`, "longest losing streak"], [`${num(C.maxdd, 1)}R`, "deepest DD · clean"], [`${sg(V.costs["1.5"], 2)}R`, "avg trade at 1.5 pt costs"], [`${num(V.mc.p_losing, 0)}%`, "chance of a losing year"]], "al-kpis4")}`; })()}
    </section>

    <section class="al-sec">
      ${pill("EVERY MONTH")}<h2>Red ones included.</h2>
      <div class="al-card"><div class="al-cap">v1 · R A MONTH</div>${heat(V.months, (v) => `${sg(v, 0)}R`)}</div>
      <div class="al-card"><div class="al-cap">CLEAN · R A MONTH</div>${heat(C.months, (v) => `${sg(v, 0)}R`)}</div>
    </section>

    <section class="al-sec">
      ${pill("IN DOLLARS")}<h2>At today's stop.</h2>
      ${kpis([[usd(V.R_yr * stop * 2), "a year · v1 · 1 MNQ"], [usd(V.R_yr * stop * 20), "a year · v1 · 1 NQ"], [usd(C.R_yr * stop * 2), "a year · clean · 1 MNQ"], [usd(C.R_yr * stop * 20), "a year · clean · 1 NQ"]], "al-kpis4")}
      <div class="al-card" style="margin-top:22px"><div class="al-scroll"><table class="al-table"><thead><tr><th>YEAR</th><th>TRADES</th><th>R</th><th>WON</th><th>AVG</th><th>1 MNQ*</th></tr></thead><tbody>
        ${V.years.map((y) => `<tr><td>${y.year}</td><td>${y.n}</td><td class="${y.R < 0 ? "neg" : ""}">${sg(y.R)}R</td><td>${num(y.win, 0)}%</td><td>${sg(y.avg, 2)}R</td><td class="${y.R < 0 ? "neg" : ""}">${usd(y.R * stop * 2)}</td></tr>`).join("")}</tbody></table></div>
        <p class="al-note">* every year priced at today's stop (${num(stop, 0)} pts); older years had smaller stops. v1 book.</p></div>
    </section>

    <section class="al-sec">
      ${pill("THE TRADE")}<h2>Fast in, fast out.</h2>
      <div class="al-two">
        <div class="al-card"><div class="al-cap">THE RULES</div><ol class="avp-rules">
          <li>An AVP zone is touched for the <b>first time today</b> between <b>09:45 and 10:05</b> New York (v1 also 11:00–13:00), coming from outside.</li>
          <li>Within 30 minutes price trades <b>through the whole zone</b>.</li>
          <li><b>Limit</b> at the far edge, the other way: pierced up → sell, pierced down → buy.</li>
          <li>Stop <b>0.4 × ladder step</b> (~${num(stop, 0)} pts), target <b>1.5 × stop</b>, out after 90 minutes.</li></ol>
          <p class="al-note">Tested and rejected: stop inside the next zone, candle-close rule, trading the break, centre target, half-off, break-even, deeper entry, QT FVG, 15 filters.</p></div>
        <div class="al-card"><div class="al-cap">HOW FAR TRADES GO BEFORE THE STOP · v1</div>
          ${Object.entries(V.reach).map(([x, v]) => `<div class="avp-row"><span>${x}R</span>${bar(v)}<b>${num(v, 0)}%</b></div>`).join("")}
          <p class="al-note">${num(V.stopped, 0)}% of trades are stopped; ${num(V.stopped_half, 0)}% of those were +0.5R first. Median time: win ${num(V.min_win, 0)} min, loss ${num(V.min_loss, 0)} min.</p></div>
      </div>
      <div class="al-card"><div class="al-scroll"><table class="al-table"><thead><tr><th>v1 BY</th><th colspan="7"></th></tr></thead><tbody>
        ${["side", "zone", "dow"].map((c) => `<tr><td>${c === "dow" ? "weekday" : c}</td>${Object.entries(V.breakdown[c]).map(([k2, x]) => `<td>${c === "dow" ? DOW[+k2] : esc(k2)}<br><b class="${x.R < 0 ? "neg" : ""}">${sg(x.R, 2)}R</b><small> ${x.n}</small></td>`).join("")}</tr>`).join("")}</tbody></table></div>
        <p class="al-note">Costs: avg trade ${sg(V.costs["0.5"], 2)}R at 0.5 pt, ${sg(V.costs["1.0"], 2)}R at 1 pt, ${sg(V.costs["1.5"], 2)}R at 1.5 pts a trade.</p></div>
    </section>

    <section class="al-sec">
      ${pill("SELF-CHECKS")}<h2>The engine tests itself.</h2>
      <div class="al-card"><div class="al-scroll"><table class="al-table"><thead><tr><th>CHECK</th><th>RESULT</th><th></th></tr></thead><tbody>
        <tr><td>Reproduce the original backtest</td><td>${ck.A1 ? `${ck.A1.same} / ${ck.A1.ref} trades identical` : "—"}</td><td>${ok(ck.A1?.ok)}</td></tr>
        <tr><td>Look-ahead: future prices replaced by junk</td><td>${ck.A2 ? (ck.A2.ok ? `${ck.A2.tested} trades, nothing changed` : "leak: " + Object.keys(ck.A2.leaks).join(", ")) : "—"}</td><td>${ok(ck.A2?.ok)}</td></tr>
        ${Object.entries(ck.A3 || {}).map(([n, x]) => `<tr><td>Random-walk prices · ${esc(n)}</td><td>${sg(x.walk, 2)}R vs real ${sg(x.real, 2)}R</td><td>${ok(x.walk == null || x.walk <= 0)}</td></tr>`).join("")}
        ${Object.entries(ck.A4 || {}).map(([n, x]) => `<tr><td>Zones moved 0.3–0.7 S · ${esc(n)}</td><td>real ${sg(x.real, 2)}R beats ${num(x.beats * 100, 0)}% (moved ${sg(x.moved, 2)}R)</td><td>${ok(x.beats >= 0.9)}</td></tr>`).join("")}
        ${(ck.A5 || []).map((x) => `<tr><td>Same rule at ${esc(x.window)} · ${esc(x.zones)}</td><td>${x.R == null ? "too few trades" : `${x.n} trades ${sg(x.R, 2)}R`}</td><td class="muted">is 10:00 special?</td></tr>`).join("")}
      </tbody></table></div></div>
      <div class="al-card"><div class="al-scroll"><table class="al-table"><thead><tr><th>GROUP (NQ)</th><th>TRADES</th><th>WIN</th><th>AVG</th><th>t</th><th>TOTAL</th></tr></thead><tbody>
        ${(A.groups || []).map((g) => `<tr><td>${g.zones === "L1" ? "L1 zones" : "all zones"} · ${esc(g.window)}</td><td>${g.n}</td><td>${num(g.win, 0)}%</td><td class="${g.R < 0 ? "neg" : ""}">${sg(g.R, 2)}R</td><td>${num(g.t, 1)}</td><td>${sg(g.tot)}R</td></tr>`).join("")}</tbody></table></div>
        <p class="al-note">Only 2023–2026. Before 2023 the effect was ~0; ES has no edge. Data ${esc(A.generated)} · research/prop/avp_engine2.py.</p></div>
    </section>
  </div>`;

  const sims = { v1: sim, clean: mc(C.trades, C.mc.n_year) }, books = { v1: V, clean: C };
  const play = () => {
    const risk = +main.querySelector("#avp-risk").value / 100, acct = Math.max(1000, +main.querySelector("#avp-acct").value || 50000), key = main.querySelector("#avp-book").value;
    main.querySelector("#avp-rv").textContent = `${(risk * 100).toFixed(2)}%`;
    const paths = sims[key].paths, runs = paths[0].length, ends = [], dds = [];
    for (let r = 0; r < runs; r++) {
      let eq = 1, pk = 1, dd = 0;
      for (let d = 1; d < paths.length; d++) { const inc = paths[d][r] - paths[d - 1][r]; if (inc) { eq *= 1 + inc * risk; pk = Math.max(pk, eq); dd = Math.min(dd, eq / pk - 1); } }
      ends.push(eq - 1); dds.push(dd);
    }
    const oneR = acct * risk, mnq = oneR / (stop * 2), pc = (v) => `${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(v * 100).toFixed(0)}%`;
    main.querySelector("#avp-out").innerHTML = kpis([[pc(q(ends, 0.5)), `typical year · ${usd(q(ends, 0.5) * acct)}`], [pc(q(ends, 0.05)), `bad year (5%) · ${usd(q(ends, 0.05) * acct)}`],
      [pc(q(dds, 0.05)), `deep drawdown (5%) · ${usd(q(dds, 0.05) * acct)}`], [`${(100 * ends.filter((v) => v > 0).length / ends.length).toFixed(0)}%`, "years that end up"]], "al-kpis4")
      + `<p class="al-note">1R = ${usd(oneR)} → ${mnq >= 1 ? `${Math.floor(mnq)} MNQ` : "less than 1 MNQ"} a trade at today's ${num(stop, 0)}-pt stop${mnq >= 10 ? ` (= ${(mnq / 10).toFixed(1)} NQ)` : ""}. Best 5%: ${pc(q(ends, 0.95))}.</p>`;
  };
  for (const id of ["#avp-risk", "#avp-acct", "#avp-book"]) main.querySelector(id).addEventListener("input", play);
  play();

  const cv = main.querySelector(".al-surface"); const stopAnim = V.months && cv ? surface(cv, V.months) : null;
  state.context = `AVP Pierce page: v1 ${V.n} trades ${sg(V.R, 2)}R avg, ${V.R_yr}R/yr, max DD ${V.maxdd}R; clean ${C.n} trades ${sg(C.R, 2)}R.`;
  return () => stopAnim?.();
}
