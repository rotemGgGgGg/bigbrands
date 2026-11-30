// The Algo: our own intraday strategy, presented like a fund page. Every number comes from research/lab/algo.json
// (lab/algo_build.py). Paper / live days come from algo.live.days once paper trading starts.
import { api } from "../api.js";
import { esc } from "../util.js";
import { state } from "../state.js";

const usd = (v, sign = false) => (v == null ? "—" : `${v < 0 ? "−" : sign && v > 0 ? "+" : ""}$${Math.abs(Math.round(v)).toLocaleString("en-US")}`);
const k = (v) => (v == null ? "" : `${v < 0 ? "−" : "+"}$${Math.abs(v) < 1000 ? Math.round(Math.abs(v)) : (Math.abs(v) / 1000).toFixed(Math.abs(v) >= 100000 ? 0 : 1) + "k"}`);
const nice = (a, b, n) => { const raw = (b - a) / n, mag = Math.pow(10, Math.floor(Math.log10(raw || 1))), st = [1, 2, 2.5, 5, 10].map((m) => m * mag).find((x) => x >= raw) || raw; const out = []; for (let v = Math.ceil(a / st) * st; v <= b + 1e-9; v += st) out.push(v); return out; };
const num = (v, d = 2) => (v == null ? "—" : Number(v).toFixed(d));
const pct = (v) => (v == null ? "—" : `${Number(v).toFixed(1)}%`);
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

function yearBars(years) {
  const W = 1000, H = 250, top = 34, bot = 26, pmax = Math.max(0, ...years.map((y) => y.net)), nmax = Math.max(0, ...years.map((y) => -y.net));
  const plot = H - top - bot - 22, max = Math.max(pmax + nmax, 1), base = top + (pmax / max) * plot, bw = W / years.length;
  const bars = years.map((y, i) => {
    const h = Math.max(2, (Math.abs(y.net) / max) * plot), x = i * bw + bw * 0.28, w = bw * 0.44, up = y.net >= 0;
    const cls = y.net < 0 ? "al-bar neg" : y.data === "In-sample" ? "al-bar is" : "al-bar oos";
    return `<rect class="${cls}" x="${x}" y="${up ? base - h : base}" width="${w}" height="${h}" rx="5"/>
      <text class="al-bar-v" x="${x + w / 2}" y="${up ? base - h - 9 : base + h + 16}" text-anchor="middle">${k(y.net)}</text>
      <text class="al-bar-y" x="${x + w / 2}" y="${H - 8}" text-anchor="middle">${y.year}</text>`;
  }).join("");
  return `<svg viewBox="0 0 ${W} ${H}" class="al-svg" role="img" aria-label="Net profit by year"><line x1="0" x2="${W}" y1="${base}" y2="${base}" class="al-axis"/>${bars}</svg>`;
}

function equity(curve, oosStart) {
  const W = 1000, H = 420, L = 64, R = 12, T = 30, eqH = 230, gap = 26, ddH = 110;
  const xs = curve.map((c) => new Date(c[0]).getTime()), x0 = xs[0], x1 = xs[xs.length - 1];
  const X = (t) => L + ((t - x0) / (x1 - x0)) * (W - L - R);
  const eMax = Math.max(...curve.map((c) => c[1])), eMin = Math.min(0, ...curve.map((c) => c[1])), dMin = Math.min(...curve.map((c) => c[2]), -1);
  const Y = (v) => T + (1 - (v - eMin) / (eMax - eMin || 1)) * eqH, D0 = T + eqH + gap, YD = (v) => D0 + (v / dMin) * ddH;
  const line = curve.map((c, i) => `${i ? "L" : "M"}${X(xs[i]).toFixed(1)},${Y(c[1]).toFixed(1)}`).join("");
  const dd = `M${X(x0)},${D0}` + curve.map((c, i) => `L${X(xs[i]).toFixed(1)},${YD(c[2]).toFixed(1)}`).join("") + `L${X(x1)},${D0}Z`;
  const ox = X(new Date(oosStart).getTime());
  const ticks = (a, b, n) => Array.from({ length: n + 1 }, (_, i) => a + ((b - a) * i) / n);
  const eqT = nice(eMin, eMax, 4).map((v) => `<line x1="${L}" x2="${W - R}" y1="${Y(v)}" y2="${Y(v)}" class="al-grid"/><text x="${L - 8}" y="${Y(v) + 4}" text-anchor="end" class="al-tick">${v === 0 ? "$0" : k(v).replace("+", "")}</text>`).join("");
  const ddT = nice(dMin, 0, 2).map((v) => `<text x="${L - 8}" y="${YD(v) + 4}" text-anchor="end" class="al-tick">${v === 0 ? "$0" : k(v)}</text>`).join("");
  const y0 = new Date(x0).getFullYear(), y1 = new Date(x1).getFullYear();
  const yT = Array.from({ length: y1 - y0 + 1 }, (_, i) => y0 + i).filter((y) => (y - y0) % 2 === 0).map((y) => { const t = new Date(`${y}-01-01`).getTime(); return t < x0 ? "" : `<text x="${X(t)}" y="${H - 4}" class="al-tick" text-anchor="middle">${y}</text>`; }).join("");
  return `<svg viewBox="0 0 ${W} ${H}" class="al-svg" role="img" aria-label="Equity and drawdown">
    <rect x="${ox}" y="${T - 18}" width="${W - R - ox}" height="${D0 + ddH - T + 18}" class="al-oos-shade"/>
    <text x="${L + 8}" y="${T - 6}" class="al-zone">2012–2019 · IN-SAMPLE</text><text x="${ox + 8}" y="${T - 6}" class="al-zone">2020–2026 · SHOWN, NOT BLIND</text>
    ${eqT}<path d="${line}" class="al-eq"/><circle cx="${X(x1)}" cy="${Y(curve[curve.length - 1][1])}" r="4" class="al-dot"/>
    <text x="${L + 8}" y="${D0 - 8}" class="al-zone">DRAWDOWN FROM THE LAST HIGH</text><line x1="${L}" x2="${W - R}" y1="${D0}" y2="${D0}" class="al-axis"/>
    <path d="${dd}" class="al-dd"/>${ddT}${yT}</svg>`;
}

function monthGrid(months) {
  const ys = Object.keys(months).sort(), all = ys.flatMap((y) => months[y]).filter((v) => v != null), m = Math.max(...all.map(Math.abs), 1);
  const cell = (v) => {
    if (v == null) return `<td class="al-mc empty"></td>`;
    const a = Math.min(1, Math.abs(v) / m) * 0.55 + 0.08;
    return `<td class="al-mc ${v >= 0 ? "pos" : "neg"}" style="--a:${a.toFixed(2)}">${k(v)}</td>`;
  };
  return `<div class="al-scroll"><table class="al-mgrid"><thead><tr><th></th>${MONTHS.map((x) => `<th>${x}</th>`).join("")}<th>Year</th></tr></thead><tbody>
    ${ys.map((y) => { const t = months[y].reduce((a, v) => a + (v || 0), 0); return `<tr><th>${y}</th>${months[y].map(cell).join("")}<td class="al-ytot ${t >= 0 ? "pos" : "neg"}">${k(t)}</td></tr>`; }).join("")}
  </tbody></table></div>`;
}

function calendar(live) {
  const now = new Date(), y = now.getFullYear(), mo = now.getMonth(), first = new Date(y, mo, 1), days = new Date(y, mo + 1, 0).getDate();
  const byDay = Object.fromEntries((live.days || []).map((d) => [d.day, d]));
  const cells = [];
  let lead = (first.getDay() + 6) % 7; if (lead > 4) lead = 0;
  for (let i = 0; i < lead; i++) cells.push(`<div class="al-day blank"></div>`);
  for (let d = 1; d <= days; d++) {
    const dt = new Date(y, mo, d), wd = dt.getDay(); if (wd === 0 || wd === 6) continue;
    const key = `${y}-${String(mo + 1).padStart(2, "0")}-${String(d).padStart(2, "0")}`, r = byDay[key];
    cells.push(`<div class="al-day ${r ? (r.usd >= 0 ? "win" : "loss") : ""} ${d === now.getDate() ? "today" : ""}"><span>${d}</span>${r ? `<b>${usd(r.usd, true)}</b><small>${r.trades || 1} trade${(r.trades || 1) > 1 ? "s" : ""}</small>` : ""}</div>`);
  }
  return `<div class="al-cal-head"><b>${now.toLocaleString("en-US", { month: "long" })} ${y}</b><span class="mono">${(live.days || []).length ? "" : "no paper days yet"}</span></div>
    <div class="al-cal"><div class="al-wd">MON</div><div class="al-wd">TUE</div><div class="al-wd">WED</div><div class="al-wd">THU</div><div class="al-wd">FRI</div>${cells.join("")}</div>`;
}

const pill = (t) => `<span class="al-pill">${t}</span>`;

function bookChart(B) {
  const C = B.curve, W = 1000, H = 300, L = 54, R = 120, T = 16, Bt = 26;
  const xs = C.map((c) => new Date(c[0]).getTime()), x0 = xs[0], x1 = xs[xs.length - 1];
  const all = C.flatMap((c) => c.slice(1)), mx = Math.max(...all), mn = Math.min(0, ...all);
  const X = (t) => L + ((t - x0) / (x1 - x0)) * (W - L - R), Y = (v) => T + (1 - (v - mn) / (mx - mn || 1)) * (H - T - Bt);
  const cls = ["al-bk-book", "al-bk-rdm", "al-bk-gt"], names = ["The Book", ...B.legs.map((l) => l.name)];
  const ends = [0, 1, 2].map((j) => ({ j, y: Y(C[C.length - 1][j + 1]) + 4 })).sort((p, q) => p.y - q.y);
  for (let q = 1; q < ends.length; q++) if (ends[q].y - ends[q - 1].y < 16) ends[q].y = ends[q - 1].y + 16;      // keep labels apart
  const ly = Object.fromEntries(ends.map((e) => [e.j, e.y]));
  const lines = [0, 1, 2].map((j) => `<path class="${cls[j]}" d="${C.map((c, i) => `${i ? "L" : "M"}${X(xs[i]).toFixed(1)},${Y(c[j + 1]).toFixed(1)}`).join("")}"/>
      <text class="al-bk-lbl ${cls[j]}-t" x="${W - R + 8}" y="${ly[j]}">${names[j]}</text>`).join("");
  const grid = nice(mn, mx, 4).map((v) => `<line x1="${L}" x2="${W - R}" y1="${Y(v)}" y2="${Y(v)}" class="al-grid"/><text x="${L - 8}" y="${Y(v) + 4}" text-anchor="end" class="al-tick">${Math.round(v)}R</text>`).join("");
  const y0 = new Date(x0).getFullYear(), y1 = new Date(x1).getFullYear();
  const yT = Array.from({ length: y1 - y0 + 1 }, (_, i) => y0 + i).filter((y) => (y - y0) % 2 === 0).map((y) => { const t = new Date(`${y}-01-01`).getTime(); return t < x0 ? "" : `<text x="${X(t)}" y="${H - 6}" class="al-tick" text-anchor="middle">${y}</text>`; }).join("");
  return `<svg viewBox="0 0 ${W} ${H}" class="al-svg" role="img" aria-label="The Book and its legs">${grid}${lines}${yT}</svg>`;
}

function bookSection(B) {
  if (!B || !B.book) return "";
  const b = B.book, sh = (x) => num(x.sharpe);
  const legRows = B.legs.map((l) => { const s = B.leg_stats[l.id]; return `<tr><td>${esc(l.name)}</td><td>${Math.round(l.weight * 100)}%</td><td>${sh(s.is_)}</td><td class="strong">${sh(s.oos)}</td><td>${s.all.years_pos} of ${s.all.years}</td><td>${num(s.all.maxdd, 1)}R</td></tr>`; }).join("");
  const yrs = Object.entries(B.years);
  return `
    <section class="al-sec">
      ${pill("THE BOOK")}
      <h2>Everything that works, in one algo.</h2>
      <p class="al-p">Only strategies that are LIVE and passed their permutation tests: RDM on Nasdaq futures and the Gotobi fix flow on the yen. Each one carries the same risk. They almost never move together (correlation ${num(B.corr)}), so the book is smoother than either leg alone.</p>
      <div class="al-kpis al-kpis4">
        <div><b>${sh(b.all)}</b><span>Sharpe, 2012 – 2026</span></div>
        <div><b>${sh(b.oos)}</b><span>Sharpe, 2020 – 2026</span></div>
        <div><b>${b.all.years_pos}/${b.all.years}</b><span>profitable years</span></div>
        <div><b>${num(B.corr)}</b><span>correlation of the legs</span></div>
      </div>
      <div class="al-card" style="margin-top:22px"><div class="al-cap">THE BOOK AND ITS LEGS, CUMULATIVE</div>${bookChart(B)}
        <p class="al-note">Units: ${esc(B.units)}. Legs scaled to equal daily risk on 2012–2019, then kept.</p></div>
      <div class="al-card"><div class="al-scroll"><table class="al-table"><thead><tr><th>LEG</th><th>RISK SHARE</th><th>SHARPE 2012–19</th><th>SHARPE 2020–26</th><th>YEARS +</th><th>MAX DD</th></tr></thead><tbody>
        ${legRows}<tr class="al-bk-row"><td>The Book</td><td>100%</td><td>${sh(b.is_)}</td><td class="strong">${sh(b.oos)}</td><td>${b.all.years_pos} of ${b.all.years}</td><td>${num(b.all.maxdd, 1)}R</td></tr>
      </tbody></table></div></div>
      <div class="al-card"><div class="al-scroll"><table class="al-table"><thead><tr><th>YEAR</th>${B.legs.map((l) => `<th>${esc(l.name.toUpperCase())}</th>`).join("")}<th>THE BOOK</th></tr></thead><tbody>
        ${yrs.map(([y, v]) => `<tr><td>${y}</td>${B.legs.map((l) => `<td class="${v[l.id] < 0 ? "neg" : ""}">${v[l.id] > 0 ? "+" : ""}${num(v[l.id], 1)}R</td>`).join("")}<td class="strong ${v.book < 0 ? "neg" : ""}">${v.book > 0 ? "+" : ""}${num(v.book, 1)}R</td></tr>`).join("")}
      </tbody></table></div><p class="al-note">Left out on purpose: ${B.left_out.map(esc).join("; ")}.</p></div>
    </section>`;
}

export default async function algo(main) {
  let A = {};
  try { A = await api.algo(); } catch { A = {}; }
  const ok = !!A.all;
  const a = A.all || {}, i = A.is_ || {}, o = A.oos || {}, live = A.live || { days: [] };
  const metricRows = [["Net profit", (x) => usd(x.net)], ["Trades", (x) => (x.trades ?? "—").toLocaleString?.("en-US") ?? "—"], ["Profit factor", (x) => num(x.pf)],
    ["Win rate", (x) => pct(x.win)], ["Average trade", (x) => usd(x.avg)], ["Average win / loss", (x) => `${usd(x.avg_win)} / ${usd(x.avg_loss)}`], ["Payoff (win ÷ loss)", (x) => num(x.payoff)],
    ["Sharpe (daily, annualised)", (x) => num(x.sharpe)], ["Sortino (daily, annualised)", (x) => num(x.sortino)], ["t-statistic (per trade)", (x) => num(x.t)],
    ["Deepest drawdown", (x) => usd(x.maxdd)], ["Longest time under water", (x) => (x.underwater != null ? `${x.underwater} trading days` : "—")],
    ["Profitable months", (x) => (x.months_pos != null ? `${x.months_pos}%` : "—")], ["Best / worst month", (x) => `${usd(x.best_month, true)} / ${usd(x.worst_month)}`],
    ["Profitable years", (x) => (x.years ? `${x.years_pos} of ${x.years}` : "—")], ["Long / short net", (x) => `${k(x.long_net)} / ${k(x.short_net)}`],
    ["Emergency stops hit", (x) => (x.stops ?? "—")], ["Best / worst trade", (x) => `${usd(x.best_trade, true)} / ${usd(x.worst_trade)}`]];

  main.innerHTML = `
  <div class="al">
    <section class="al-hero">
      <div class="al-glow" aria-hidden="true"></div><div class="al-floor" aria-hidden="true"></div>
      <a class="al-chip" href="#strategies/rdm"><i></i><span>Paper trading next</span><b>See the strategy card</b>→</a>
      <div class="al-kicker">OUR ALGO · NQ FUTURES · INTRADAY</div>
      <h1>The Algo.</h1>
      <p class="al-lede">Our own intraday strategy on Nasdaq-100 futures: when the morning disagrees with yesterday, it goes with the morning and holds to the close. Here is how it did on ${ok ? `${a.years} years` : "fifteen years"} of minute data, and soon how it does on today's market, day by day.</p>
      <div class="al-kpis">
        <div><b>${ok ? usd(a.net) : "—"}</b><span>net profit, ${ok ? `${A.first.slice(0, 4)} – ${A.last.slice(0, 4)}` : "full test"}</span></div>
        <div><b>${ok ? num(o.pf) : "—"}</b><span>profit factor, 2020–2026</span></div>
        <div><b>${ok ? usd(o.maxdd) : "—"}</b><span>deepest drawdown, 2020–2026</span></div>
      </div>
      <p class="al-foot mono">${ok ? `Backtest, 1 NQ contract per trade, after ${esc(A.cost)}. Split: ${esc(A.split.is_)} / ${esc(A.split.oos)}. Not a blind test: see “How we tested it”.` : "Run  python lab\\algo_build.py  on your computer to fill this page."}</p>
    </section>

    ${bookSection(A.book)}

    <section class="al-sec">
      ${pill("PAPER")}
      <h2>Every paper trading day.</h2>
      <p class="al-p">A backtest is the past. The next step is the algo on today's market: every trading day added after the close, red days included. Nothing gets picked out. Real money comes after this test.</p>
      <div class="al-card">
        <div class="al-stats5">
          <div><small>PAPER SINCE</small><b>${live.since || "—"}</b></div><div><small>DAYS TRADED</small><b>${(live.days || []).length}</b></div>
          <div><small>TRADES</small><b>${(live.days || []).reduce((s, d) => s + (d.trades || 1), 0)}</b></div>
          <div><small>WON</small><b>—</b></div><div><small>NET</small><b>—</b></div>
        </div>
        ${calendar(live)}
        <p class="al-note">Paper trading has not started. Each day appears here after 15:45 New York: the side, the entry, the exit and the result.</p>
      </div>
    </section>

    ${ok ? `
    <section class="al-sec">
      ${pill("THE NQ LEG · IN DOLLARS")}
      <h2>Fifteen years, shown in two.</h2>
      <p class="al-p">The family was found by a factory of 2.48 million theories on 2012–2021 data. The 1% emergency stop was picked from a table that covered every year. So ${esc(A.split.oos)} is shown, but it was not a blind test. ${o.years ? `${o.years_pos} of ${o.years} years in 2020–2026 made money; ${a.years_pos} of ${a.years} overall.` : ""}</p>
      <div class="al-card">${yearBars(A.years)}<div class="al-legend"><span><i class="is"></i>In-sample, ${esc(A.split.is_)}</span><span><i class="oos"></i>${esc(A.split.oos)} (not a blind test)</span><span><i class="neg"></i>Losing year</span></div></div>
      <div class="al-card"><div class="al-cap">EQUITY AND DRAWDOWN, 1 NQ</div>${equity(A.curve, `${A.split.oos.slice(0, 4)}-01-01`)}
        <div class="al-legend"><span><i class="is"></i>2012–2019</span><span><i class="oos"></i>2020–2026</span><span><i class="neg"></i>Drawdown: how far below the last high</span></div></div>
      <div class="al-card"><div class="al-cap">EVERY MONTH, RED ONES INCLUDED</div>${monthGrid(A.months)}
        <p class="al-note">${Object.values(A.months).flat().filter((v) => v != null).length} months, ${Object.values(A.months).flat().filter((v) => v != null && v < 0).length} of them red. Net per month, 1 NQ, after costs.</p></div>
      <div class="al-card"><div class="al-scroll"><table class="al-table"><thead><tr><th>YEAR</th><th>DATA</th><th>TRADES</th><th>NET</th><th>WON</th><th>PROFIT FACTOR</th><th>DEEPEST DRAWDOWN</th></tr></thead><tbody>
        ${A.years.map((y) => `<tr><td>${y.year}</td><td class="muted">${y.data}</td><td>${y.trades}</td><td class="${y.net < 0 ? "neg" : ""}">${usd(y.net)}</td><td>${pct(y.win)}</td><td>${num(y.pf)}</td><td>${usd(y.maxdd)}</td></tr>`).join("")}
      </tbody></table></div></div>
      <div class="al-card"><div class="al-scroll"><table class="al-table al-metrics"><thead><tr><th>1 NQ, ALL COSTS</th><th>IN-SAMPLE ${esc(A.split.is_)}</th><th>${esc(A.split.oos)} (NOT BLIND)</th><th>ALL</th></tr></thead><tbody>
        ${metricRows.map(([n, f]) => `<tr><td>${n}</td><td class="muted">${f(i)}</td><td class="strong">${f(o)}</td><td class="muted">${f(a)}</td></tr>`).join("")}
      </tbody></table></div></div>
      <div class="al-card"><div class="al-cap">LATEST BACKTEST TRADES</div><div class="al-scroll"><table class="al-table"><thead><tr><th>DAY</th><th>SIDE</th><th>ENTRY</th><th>EXIT</th><th>RESULT</th></tr></thead><tbody>
        ${A.recent.map((t) => `<tr><td>${t.day}</td><td>${t.side}${t.stopped ? ' <span class="al-stop">stop</span>' : ""}</td><td>${t.entry.toLocaleString("en-US")}</td><td>${t.exit.toLocaleString("en-US")}</td><td class="${t.usd < 0 ? "neg" : "pos"}">${usd(t.usd, true)}</td></tr>`).join("")}
      </tbody></table></div><p class="al-note">1 NQ, after costs. Built ${esc(A.built)}.</p></div>
    </section>` : ""}

    <section class="al-sec">
      ${pill("HOW WE TESTED IT")}
      <h2>The strict version.</h2>
      <div class="al-two">
        <div class="al-card al-list"><ul>
          ${(A.rule || ["09:45 New York: today's move (09:44 close vs the 09:00 open) against yesterday's RTH candle.", "If they disagree: enter in today's direction. One trade a day.", "Emergency stop 1% from the entry. Otherwise flat at 15:45."]).map((r) => `<li>${esc(r)}</li>`).join("")}
          <li>NQ futures, Databento 1-minute bars with real CME volume, ${ok ? `${A.first.slice(0, 4)} to ${A.last.slice(0, 4)}` : "2012 to 2026"}. New York clock.</li>
          <li>${esc(A.cost || "1 NQ point per round trip ($20) + 1 tick on stop fills")}. No overnight positions.</li>
        </ul></div>
        <div class="al-card al-list"><ul>
          <li>Born in a factory of 2.48 million time × price theories: 142 survivors against 2 in a shuffled-day placebo. Almost all of them were this one family.</li>
          <li>The same trade on days when the morning AGREES with yesterday loses money. Shuffling 'yesterday' between days 1,000 times: p = 0.004.</li>
          <li>To be exact: 2020–2021 helped find the family, and the 1% stop was chosen on a table of all years. Nothing here is a blind out-of-sample test. The S&amp;P 500 shows the same sign but about a quarter of the size (p 0.06).</li><li>Dollars grow with the price of NQ (about 2,500 in 2012, 25,000+ in 2026), so the recent years weigh far more in dollars than in percent.</li>
          <li>That is why the next step is paper trading: the only test nobody can tune.</li>
        </ul></div>
      </div>
    </section>
  </div>`;
  state.context = ok ? `The Algo page: RDM + 1% emergency stop, 1 NQ. All ${usd(a.net)}, PF ${a.pf}, OOS PF ${o.pf}, OOS max DD ${usd(o.maxdd)}.` : "The Algo page (no algo.json yet).";
}
