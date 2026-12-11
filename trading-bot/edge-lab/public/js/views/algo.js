// The Algo: the whole record of the book, on the viewer's own account. Glass over the sky, like Home.
//   the book     what a year pays: every year as a bar, and hanging under the same axis how far the account sat below its last high
//                (both drawn to one dollar scale, so the pain can be measured against the gain). Point at a year and the numbers read it out
//   every month  all of them, the red ones included
//   the side     the strategies inside (open one to read its rule), what stress does to the Sharpe, and the old book it has to beat
//   below        the years it was built on against the years it was tested on, a simulated year, and how it was made
// Every number comes from data/algo_book.json through js/book.js. The account and risk level chosen here are the ones Home uses.
import { icon } from "../icons.js";
import { esc } from "../util.js";
import { state } from "../state.js";
import { loadBook, sizing, bookFacts, usd, LEVELS, ACC_KEY, LVL_KEY, SPLIT } from "../book.js";
import { refract } from "../glass.js";
import { instrument } from "../marks.js";

const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const MONTH = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
const NIL = "–", DAY = 864e5;
const ok = (v) => v != null && Number.isFinite(v);
const dec = (v, d = 2) => (ok(v) ? v.toFixed(d) : NIL);
const pc = (v, d = 0) => (ok(v) ? `${v.toFixed(d)}%` : NIL);
// dollars without the sign of the currency, for the places where fifteen or a hundred and eighty of them stand side by side
const short = (v) => { if (!ok(v)) return NIL; const a = Math.abs(v), s = v < 0 ? "−" : ""; return a >= 999500 ? `${s}${(a / 1e6).toFixed(a >= 99.95e6 ? 0 : 1)}M` : a >= 999.5 ? `${s}${(a / 1000).toFixed(a >= 99950 ? 0 : 1)}k` : `${s}${Math.round(a)}`; };
const whole = (v) => (ok(v) ? `${Math.round(v) < 0 ? "−" : Math.round(v) > 0 ? "+" : ""}${Math.abs(Math.round(v)).toLocaleString("en-US")}` : NIL);
const span = (s) => String(s ?? "").replace(/(\d{4})-(\d{2,4})/g, "$1–$2");                    // 2012-22 reads 2012–22
const plain = (s) => String(s ?? "").replace(/\s*->\s*/g, " → ");
const save = (k, v) => { try { localStorage.setItem(k, String(v)); } catch { /* private mode: the choice lasts for this visit */ } };
const ddOf = (vals) => { let pk = -Infinity, m = 0; for (const v of vals) { pk = Math.max(pk, v); m = Math.min(m, v - pk); } return m; };
// "50,000", "$50k", "1.5m"
const parseMoney = (s) => { const m = /(\d[\d,]*\.?\d*)([km])?/i.exec(String(s).replace(/\s/g, "")); if (!m) return NaN; return Math.round(parseFloat(m[1].replace(/,/g, "")) * (m[2] ? (m[2].toLowerCase() === "k" ? 1e3 : 1e6) : 1)); };

export default async function algo(main) {
  const J = await loadBook();
  const LIVE = await fetch("data/live.json").then((r) => (r.ok ? r.json() : null)).catch(() => null);   // the paper run (ninja/live_build.py)
  state.context = "The Algo: every year and month of the book, the strategies inside it and the tests it went through.";
  if (!J?.years?.length) { main.innerHTML = `<div class="gx ax"><div class="ax-err lg">The book's data file could not be loaded.</div></div>`; return; }

  const years = J.years, months = J.months || [], curve = J.curve || [], legs = J.legs || [];
  const S = J.stats || {}, MC = J.mc || {}, CK = J.checks || {}, V = CK.verdict || {}, CMP = J.compare || {}, F = bookFacts(J);
  const PCT = J.r_unit?.pct_of_account ?? 0.63, n = years.length, y0 = years[0].year, y1 = years[n - 1].year, yy = (y) => String(y).slice(2);
  const swing = Math.round(PCT * Math.sqrt(252));                                             // what "normal" risk means: the book's planned move in a year, per cent
  let Z = sizing(J);
  const money = (r) => (ok(r) ? r * Z.perR : null);                                           // R -> dollars on this account
  const ofAcc = (r) => (ok(r) ? r * PCT * Z.mult : null);                                     // R -> per cent of the account

  // the first year starts when the data does and the last one is still running: say so where a year is named
  const firstM = months.find((m) => m.y === y0)?.m ?? 1, lastM = months.filter((m) => m.y === y1).pop()?.m ?? 12;
  const running = (i) => i === n - 1 && n > 1 && lastM < 12, late = (i) => i === 0 && firstM > 1;
  const yearName = (i) => (running(i) ? `${years[i].year} so far` : late(i) ? `${years[i].year} from ${MONTH[firstM - 1]}` : String(years[i].year));
  const split = years.findIndex((y) => y.year >= SPLIT);                                       // the first year the book was tested on

  // built on the years before SPLIT, tested on the years from it
  const part = (keep, sharpe) => {
    const ys = years.filter((y) => keep(y.year)), ms = months.filter((m) => keep(m.y)), cs = curve.filter((c) => keep(+c[0].slice(0, 4))).map((c) => c[1]);
    return { avg: ys.length ? ys.reduce((a, y) => a + (y.R ?? 0), 0) / ys.length : null, sharpe, dd: cs.length ? ddOf(cs) : null,
      up: ms.length ? (ms.filter((m) => m.R > 0).length / ms.length) * 100 : null, best: ms.length ? Math.max(...ms.map((m) => m.R)) : null, worst: ms.length ? Math.min(...ms.map((m) => m.R)) : null };
  };
  const tKey = `s${SPLIT}_${yy(y1)}`;
  const BUILT = part((y) => y < SPLIT, J.periods?.[`${y0}-${yy(SPLIT - 1)}`] ?? null), TESTED = part((y) => y >= SPLIT, CMP.NEW?.[tKey] ?? null);

  // under water: every day's distance below the last high, placed on the same year columns as the bars
  let pk = 0, hiT = curve.length ? Date.parse(`${curve[0][0]}T00:00:00Z`) : null, wet = 0, deep = { v: 0, x: 0.5 }; const under = [];
  for (const [d, v] of curve) {
    const t = Date.parse(`${d}T00:00:00Z`), yr = +d.slice(0, 4), a = Date.UTC(yr, 0, 1), x = (yr - y0 + (t - a) / (Date.UTC(yr + 1, 0, 1) - a)) / n;
    if (v >= pk) { wet = Math.max(wet, t - hiT); pk = v; hiT = t; }
    const dd = v - pk; if (dd < deep.v) deep = { v: dd, x }; under.push([x, dd, t]);
  }
  if (under.length) wet = Math.max(wet, under[under.length - 1][2] - hiT);                      // the stretch still open today counts too
  const maxdd = S.maxdd_R ?? deep.v, down = Math.max(1e-9, -maxdd, -deep.v);
  // the bars stand on a zero line; a losing year would hang below it, inside the same box
  const top = Math.max(1e-9, ...years.map((y) => y.R ?? 0)), low = Math.min(0, ...years.map((y) => y.R ?? 0)), tall = top - low, zero = (-low / tall) * 100;
  const bar = (r) => `height:${((Math.abs(r) / tall) * 100).toFixed(2)}%;bottom:${(r < 0 ? zero - (Math.abs(r) / tall) * 100 : zero).toFixed(2)}%`;
  const dots = under.map(([x, dd]) => `${(x * 1000).toFixed(1)},${((dd / -down) * 100).toFixed(1)}`);
  const line = dots.length ? `M${dots.join("L")}` : "", area = dots.length ? `M${dots[0].split(",")[0]},0L${dots.join("L")}L${dots[dots.length - 1].split(",")[0]},0Z` : "";
  const wetDays = Math.round(wet / DAY);

  // the month grid's colour: a month as large as nine in ten of them is already full strength
  const mags = months.map((m) => Math.abs(m.R ?? 0)).sort((a, b) => a - b), cap = Math.max(1e-9, mags[Math.floor(mags.length * 0.9)] ?? 1);
  const monthAt = new Map(months.map((m, j) => [`${m.y}-${m.m}`, j]));

  const backtest = span(String(J.status || "").split(";")[0]);
  const NAMES = { NEW: "This book", OLD: "The old book" };
  const note = span(J.compare_note || "").replace(/\bNEW\b/g, "This book").replace(/\bOLD\b/g, "the old book");
  const stress = [["Choices made from the past only", CK.walk_forward, V.C1], ["Costs doubled", CK.costs_2x, V.C2], ["Every entry a minute late", CK.late_1min, V.C3],
    ["Days reshuffled, worst 5%", CK.bootstrap_p5, V.C4], ["Without its best year", CK.without_best_year, V.C4]].filter(([, v]) => ok(v));
  const yen = (l) => /JPY|GOTOBI|YEN/i.test(`${l.id} ${l.market} ${l.name}`);
  const lvlAt = () => Math.max(0, LEVELS.findIndex(([name]) => name === Z.level));

  main.innerHTML = `
  <div class="gx ax">
    <div class="ax-top">
      <section class="ax-hero lg" aria-label="What a year pays"><div class="ax-hero-in">
        <div class="ax-read">
          <div class="ax-big"><p class="ax-num num" id="ax-num"></p><p class="ax-cap" id="ax-cap"></p></div>
          <div class="ax-quad" id="ax-quad"></div>
          <div class="ax-ctl">
            <label class="ax-field"><span>Account</span><input id="ax-acc" type="text" inputmode="numeric" autocomplete="off" spellcheck="false" aria-label="Account size in dollars"></label>
            <div class="seg" id="ax-lvl" role="group" aria-label="Risk level" style="--n:${LEVELS.length};--i:${lvlAt()}"><i class="lg-chip"></i>${LEVELS.map(([name, m]) => `<button type="button" data-lvl="${name}" aria-pressed="${name === Z.level}" title="Sized to swing about ${Math.round(swing * m)}% a year">${name}</button>`).join("")}</div>
          </div>
        </div>
        <div class="ax-fig" id="ax-fig" tabindex="0" role="group" aria-label="Profit in each year from ${y0} to ${y1}, and under it how far the account sat below its last high. Left and right arrows pick a year, Escape lets go.">
          <div class="ax-plot" id="ax-plot" style="--n:${n};grid-template-rows:20px 20px ${tall.toFixed(2)}fr 26px minmax(34px,${down.toFixed(2)}fr) 22px">
            <i class="ax-band" id="ax-band"></i>
            ${split > 0 ? `<div class="ax-split${split / n < 0.5 ? " r" : ""}" style="left:${((split / n) * 100).toFixed(3)}%"><span>Built before ${SPLIT}, tested after</span></div>` : ""}
            <div class="ax-cols" id="ax-cols" style="--zero:${zero.toFixed(2)}%">${years.map((y, i) => `<div class="ax-yr${split >= 0 && i >= split ? " t" : ""}${running(i) ? " part" : ""}${y.R < 0 ? " dn" : ""}" style="--k:${i}"><span class="bar" style="${bar(y.R ?? 0)}"></span><b class="num" style="bottom:calc(${(zero + (Math.max(0, y.R ?? 0) / tall) * 100).toFixed(2)}% + 6px)"></b></div>`).join("")}</div>
            <div class="ax-xs" id="ax-xs">${years.map((y) => `<span><em>${String(y.year).slice(0, 2)}</em>${yy(y.year)}</span>`).join("")}</div>
            <div class="ax-under"><svg viewBox="0 0 1000 100" preserveAspectRatio="none" aria-hidden="true"><path class="a" d="${area}"/><path class="l" d="${line}"/></svg></div>
            <div class="ax-foot${deep.x < 0.5 ? " r" : ""}"><span>Below its last high${wetDays ? `<em>, ${wetDays.toLocaleString("en-US")} days at the longest</em>` : ""}</span><b class="num" id="ax-deep" style="left:${(Math.min(0.96, Math.max(0.04, deep.x)) * 100).toFixed(2)}%"></b></div>
          </div>
        </div>
        <p class="sr-only" id="ax-say" aria-live="polite"></p>
      </div></section>

      <section class="ax-months lg" aria-label="Every month">
        <div class="ax-mhead"><h2>Every month</h2><p class="ax-mread" id="ax-mread"></p></div>
        <table class="ax-heat" id="ax-heat"><thead><tr><th class="y0" scope="col"><span class="sr-only">Year</span></th>${MON.map((m) => `<th scope="col">${m[0]}<em>${m.slice(1)}</em></th>`).join("")}<th class="yt" scope="col">Year</th></tr></thead><tbody id="ax-heat-b"></tbody></table>
      </section>

      <aside class="ax-side lg" aria-label="What is inside, and what it was put through">
        <div class="ax-sec">
          <h2>Inside the book<small title="${esc(span(J.status || ""))} After costs, not compounded.">${esc(backtest)}</small></h2>
          <div class="ax-lhead" aria-hidden="true"><span></span><span class="c1">A year</span><span>Won</span><span>Risk : reward</span></div>
          <div class="ax-legs" id="ax-legs">${legs.map((l, i) => `<div class="ax-leg">
            <button class="ax-row" type="button" aria-expanded="false" aria-controls="ax-rule-${i}" aria-label="${esc(l.name)}: ${l.trades_yr ?? NIL} trades a year, won ${dec(l.win, 1)} per cent, risk to reward 1 to ${dec(l.rr)}. Its rule.">
              <span class="who">${instrument(yen(l) ? "tyo" : "chi")}<b>${esc(l.name)}</b></span><span class="num c1">${l.trades_yr ?? NIL}</span><span class="num">${pc(l.win, 1)}</span><span class="num">${ok(l.rr) ? `1 : ${l.rr.toFixed(2)}` : NIL}</span>
            </button>
            <p class="ax-rule" id="ax-rule-${i}" hidden>${esc(plain(l.rule))}</p></div>`).join("")}</div>
        </div>
        ${stress.length ? `<div class="ax-sec">
          <h2>Sharpe under stress<small>${dec(S.sharpe)} untouched</small></h2>
          <table class="ax-tab ax-stress"><tbody>${stress.map(([label, v, pass]) => `<tr${pass === false ? ' class="bad"' : ""}><th scope="row">${label}</th><td class="num k">${dec(v)}${pass == null ? "" : `${icon(pass ? "check" : "x", 14, 2.4)}<span class="sr-only">${pass ? "passed" : "failed"}</span>`}</td></tr>`).join("")}</tbody></table>
        </div>` : ""}
        ${CMP.NEW && CMP.OLD ? `<div class="ax-sec push">
          <h2>Sharpe against the old book</h2>
          <table class="ax-tab"><thead><tr><th></th><th scope="col">All years</th><th scope="col">From ${SPLIT}</th></tr></thead><tbody>
            ${["NEW", "OLD"].map((k) => `<tr><th scope="row">${NAMES[k]}<small>${(CMP[k].legs || []).length} strategies</small></th><td class="num${k === "NEW" ? " k" : ""}">${dec(CMP[k].sharpe)}</td><td class="num${k === "NEW" ? " k" : ""}">${dec(CMP[k][tKey])}</td></tr>`).join("")}
          </tbody></table>
          ${note ? `<p class="ax-note">${esc(note)}</p>` : ""}
        </div>` : ""}
      </aside>
    </div>

    ${LIVE ? (() => {
      const nm = (id) => esc(legs.find((l) => l.id === id)?.name || id), d0 = new Date(`${LIVE.started}T12:00:00Z`).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" });
      const cash = (v) => `<span class="num ${v > 0 ? "up" : v < 0 ? "dn" : ""}">${v < 0 ? "−" : ""}$${Math.abs(v).toLocaleString("en-US", { maximumFractionDigits: 0 })}</span>`;
      const rows = Object.entries(LIVE.legs || {}).sort((x, y) => y[1].usd - x[1].usd);
      return `<section class="ax-proof ax-live lg" aria-label="The book on paper">
      <div><h2>On paper since ${d0}<small>${esc(LIVE.account || "")}</small></h2>
        ${LIVE.trades ? `<p class="ax-live-num">${cash(LIVE.total)}</p><p class="ax-note">${LIVE.trades} trades over ${(LIVE.days || []).length} days. Updated ${esc(LIVE.updated)}.</p>`
                      : `<p class="ax-note">Running. The first trade shows here when it closes.</p>`}</div>
      <div><h2>By strategy</h2><table class="ax-tab"><thead><tr><th></th><th scope="col">Trades</th><th scope="col">Result</th></tr></thead><tbody>
        ${rows.length ? rows.map(([id, v]) => `<tr><th scope="row">${nm(id)}</th><td class="num">${v.trades}</td><td>${cash(v.usd)}</td></tr>`).join("") : `<tr><th scope="row">No trades yet</th><td></td><td></td></tr>`}
      </tbody></table></div>
      <div><h2>Latest trades</h2><table class="ax-tab"><thead><tr><th></th><th scope="col">Side</th><th scope="col">Result</th></tr></thead><tbody>
        ${(LIVE.list || []).slice(0, 8).map((t) => `<tr><th scope="row">${nm(t.leg)}${t.pair ? ` ${esc(t.pair)}` : ""}<small>${esc(String(t.t_out).slice(0, 10))}</small></th><td>${esc(t.side)}</td><td>${cash(t.usd)}</td></tr>`).join("") || `<tr><th scope="row">No trades yet</th><td></td><td></td></tr>`}
      </tbody></table></div>
    </section>`; })() : ""}

    <section class="ax-proof lg" aria-label="The years it was built on against the years it was tested on">
      <div><h2>Built, then tested</h2><table class="ax-tab" id="ax-bt"></table></div>
      ${MC.longrun && MC.recent ? `<div><h2>A year, simulated<small>${esc(MC.basis || "")}</small></h2><table class="ax-tab" id="ax-mc"></table></div>` : ""}
      <div class="ax-made"><h2>How it was made</h2>
        <p>Nasdaq-100 futures on one-minute bars and the yen fix, ${y0} to ${y1}.</p>
        <p>Every trade pays its costs: one point a round trip on the Nasdaq, the yen as recorded.</p>
        <p>The ${legs.length} strategies were picked out of 128 possible combinations on ${y0}–${SPLIT - 1}, then run once on ${SPLIT}–${y1}.</p>
        <p>Each one carries the same risk. At normal risk the book is sized to swing about ${swing}% a year. Profit is not compounded.</p>
      </div>
    </section>

    <footer class="ax-fine">
      <p>Backtested results are hypothetical. They were made with the benefit of hindsight, no money was traded, and they can't account for everything that affects real trading: real fills, outages, the pressure of real losses, or a market that changes. Expect live results to be weaker than this page. Past results don't predict future ones.</p>
      <p>Trading futures is risky and you can lose more than you put in. This is research, not financial advice. Data built ${esc(J.generated || NIL)}.</p>
    </footer>
  </div>`;

  const $ = (s) => main.querySelector(s), text = (el, html) => { if (el && el.innerHTML !== html) el.innerHTML = html; };
  const numEl = $("#ax-num"), capEl = $("#ax-cap"), quadEl = $("#ax-quad"), fig = $("#ax-fig"), plot = $("#ax-plot"), band = $("#ax-band"), colsEl = $("#ax-cols");
  const cols = [...colsEl.querySelectorAll(".ax-yr")], labels = cols.map((c) => c.querySelector("b")), xlab = [...$("#ax-xs").children], heat = $("#ax-heat"), heatB = $("#ax-heat-b"), seg = $("#ax-lvl"), acc = $("#ax-acc");
  let pin = null, hov = null, lit = false;                                                   // the year held by a click, the year under the pointer

  // ---- the number beside the chart says what the chart shows: the average year, or the year in hand
  const sentence = (i) => { const y = years[i]; return `${yearName(i)}: ${usd(money(y.R), true)}, ${dec(ofAcc(y.R), 1)} per cent of the account, deepest drawdown ${usd(money(y.maxdd))}, Sharpe ${dec(y.sharpe)}.`; };
  function read() {
    const i = hov ?? pin, y = i == null ? null : years[i], big = usd(money(y ? y.R : F.avgYear), true);
    const where = `on a ${usd(Z.account)} account${Z.level === "Normal" ? "" : `, ${Z.level.toLowerCase()} risk`}`;
    text(numEl, big); numEl.style.setProperty("--ch", String(Math.max(8, big.length)));
    text(capEl, y ? `${yearName(i)} ${where}` : `An average year ${where}`);
    const dd = y ? y.maxdd : F.maxdd, ms = y ? months.filter((m) => m.y === y.year) : months, ddUsd = usd(money(dd)), ddPct = ok(dd) ? `${Math.abs(ofAcc(dd)).toFixed(1)}%` : "", tight = ddUsd.length > 8;   // a long figure leaves no room beside it
    text(quadEl, `<div><b class="num">${pc(ofAcc(y ? y.R : F.avgYear), 1)}</b><span>${y ? "of the account" : "of the account a year"}</span></div>
      <div><b class="num neg">${ddUsd}${ddPct && !tight ? `<small>${ddPct}</small>` : ""}</b><span>deepest drawdown${ddPct && tight ? `, ${ddPct}` : ""}</span></div>
      <div><b class="num">${dec(y ? y.sharpe : F.sharpe)}</b><span>Sharpe</span></div>
      <div><b class="num">${ms.length ? `${ms.filter((m) => m.R > 0).length} of ${ms.length}` : NIL}</b><span>winning months</span></div>`);
  }
  function show() {
    const i = hov ?? pin, on = i != null;
    if (on && !lit) { band.style.transition = "none"; band.style.setProperty("--i", i); void band.offsetWidth; band.style.transition = ""; }   // it appears in place, then glides
    else if (on) band.style.setProperty("--i", i);
    lit = on; band.classList.toggle("on", on); plot.classList.toggle("has-on", on); heat.classList.toggle("has-on", on);
    cols.forEach((c, j) => c.classList.toggle("on", j === i)); xlab.forEach((c, j) => c.classList.toggle("on", j === i));
    [...heatB.rows].forEach((r, j) => r.classList.toggle("on", j === i));
    read();
  }
  const mread = (j) => { const m = j == null ? null : months[j]; text($("#ax-mread"), m ? `<b class="num${m.R < 0 ? " neg" : ""}">${usd(money(m.R), true)}</b> in ${MONTH[m.m - 1]} ${m.y}` : F.months ? `${F.monthsUp} of ${F.months} months made money` : ""); };

  // ---- everything that is counted in dollars, on the account and risk level in use
  function paint() {
    labels.forEach((b, i) => { b.textContent = short(money(years[i].R)); });
    text($("#ax-deep"), usd(money(maxdd)));
    heatB.innerHTML = years.map((y, i) => `<tr data-i="${i}"><th scope="row">${y.year}</th>${MON.map((_, k) => {
      const j = monthAt.get(`${y.year}-${k + 1}`); if (j == null) return "<td></td>";
      const v = months[j].R ?? 0, d = money(v);
      return `<td><span class="${v > 0 ? "p" : v < 0 ? "n" : "z"}" style="--a:${(0.1 + 0.5 * Math.min(1, Math.abs(v) / cap)).toFixed(2)}" data-j="${j}"><b class="num">${whole(d)}</b><i class="num">${short(d)}</i></span></td>`;
    }).join("")}<td class="yt num"><b>${usd(money(y.R), true)}</b><i>${short(money(y.R))}</i></td></tr>`).join("");
    const row = (label, a, b, cls = "") => `<tr><th scope="row">${label}</th><td class="num ${cls}">${a}</td><td class="num k ${cls}">${b}</td></tr>`;
    text($("#ax-bt"), `<thead><tr><th></th><th scope="col">Built on ${y0}–${yy(SPLIT - 1)}</th><th scope="col">Tested on ${SPLIT}–${yy(y1)}</th></tr></thead><tbody>
      ${row("Average year", usd(money(BUILT.avg), true), usd(money(TESTED.avg), true))}
      ${row("Sharpe", dec(BUILT.sharpe), dec(TESTED.sharpe))}
      ${row("Deepest drawdown", usd(money(BUILT.dd)), usd(money(TESTED.dd)), "neg")}
      ${row("Winning months", pc(BUILT.up), pc(TESTED.up))}
      ${row("Best month", usd(money(BUILT.best), true), usd(money(TESTED.best), true))}
      ${row("Worst month", usd(money(BUILT.worst), true), usd(money(TESTED.worst), true), "neg")}</tbody>`);
    const sim = (label, k, f, cls) => row(label, f(MC.longrun?.[k]), f(MC.recent?.[k]), cls), gain = (v) => usd(money(v), true), loss = (v) => usd(money(v));
    text($("#ax-mc"), `<thead><tr><th></th><th scope="col">Days of ${esc(span(MC.longrun?.days))}</th><th scope="col">Days of ${esc(span(MC.recent?.days))}</th></tr></thead><tbody>
      ${sim("Typical year", "median", gain)}${sim("A bad year, 1 in 20", "p5", gain)}${sim("A good year, 1 in 20", "p95", gain)}
      ${sim("Losing years", "losing_pct", (v) => pc(v, 1))}${sim("Typical drawdown", "dd_median", loss, "neg")}${sim("A bad drawdown, 1 in 20", "dd_p5", loss, "neg")}</tbody>`);
    mread(null); show();
  }

  // ---- the account and the risk level
  acc.value = usd(Z.account);
  const account = (v) => { save(ACC_KEY, v); Z = sizing(J); paint(); };
  acc.addEventListener("input", () => { const v = parseMoney(acc.value); if (v >= 1000 && v <= 1e9) account(v); });
  acc.addEventListener("focus", () => acc.select());
  acc.addEventListener("blur", () => { acc.value = usd(Z.account); });
  acc.addEventListener("keydown", (e) => {
    if (e.key === "Enter") return acc.blur();
    if (e.key !== "ArrowUp" && e.key !== "ArrowDown") return;
    e.preventDefault(); const st = Z.account < 10000 ? 1000 : Z.account < 100000 ? 5000 : 25000, v = Math.max(1000, Math.round((Z.account + (e.key === "ArrowUp" ? st : -st)) / st) * st);
    account(v); acc.value = usd(v);
  });
  seg.addEventListener("click", (e) => {
    const b = e.target.closest("button"); if (!b) return;
    save(LVL_KEY, b.dataset.lvl); Z = sizing(J); seg.style.setProperty("--i", lvlAt());
    seg.querySelectorAll("button").forEach((x) => x.setAttribute("aria-pressed", String(x.dataset.lvl === Z.level))); paint();
  });

  // ---- a year: under the pointer, held by a click, or walked with the arrow keys
  const at = (e) => { const r = colsEl.getBoundingClientRect(); return Math.max(0, Math.min(n - 1, Math.floor(((e.clientX - r.left) / r.width) * n))); };
  const hold = (i) => { pin = i; show(); text($("#ax-say"), i == null ? "" : esc(sentence(i))); };
  fig.addEventListener("pointermove", (e) => { const i = at(e); if (i !== hov) { hov = i; show(); } });
  fig.addEventListener("pointerleave", () => { if (hov != null) { hov = null; show(); } });
  fig.addEventListener("click", (e) => { const i = at(e); hold(pin === i ? null : i); });
  fig.addEventListener("keydown", (e) => {
    if (e.key === "ArrowLeft") hold(Math.max(0, (pin ?? n) - 1)); else if (e.key === "ArrowRight") hold(Math.min(n - 1, (pin ?? -1) + 1));
    else if (e.key === "Home") hold(0); else if (e.key === "End") hold(n - 1); else if (e.key === "Escape" && pin != null) hold(null); else return;
    e.preventDefault();
  });
  heat.addEventListener("pointerover", (e) => { const tr = e.target.closest("tbody tr"), cell = e.target.closest("span[data-j]"), i = tr ? +tr.dataset.i : null; if (i !== hov) { hov = i; show(); } mread(cell ? +cell.dataset.j : null); });
  heat.addEventListener("pointerleave", () => { hov = null; show(); mread(null); });
  heat.addEventListener("click", (e) => { const tr = e.target.closest("tbody tr"); if (tr) hold(pin === +tr.dataset.i ? null : +tr.dataset.i); });

  // ---- the strategies: one rule open at a time
  $("#ax-legs")?.addEventListener("click", (e) => {
    const b = e.target.closest(".ax-row"); if (!b) return;
    const leg = b.parentElement, open = !leg.classList.contains("open");
    main.querySelectorAll(".ax-leg.open").forEach((x) => { x.classList.remove("open", "lg-chip"); x.querySelector(".ax-row").setAttribute("aria-expanded", "false"); x.querySelector(".ax-rule").hidden = true; });
    if (open) { leg.classList.add("open", "lg-chip"); b.setAttribute("aria-expanded", "true"); leg.querySelector(".ax-rule").hidden = false; }
  });

  paint();
  state.context = `${J.name || "The Algo"}: ${legs.map((l) => l.name).join(" + ")}. Sharpe ${dec(S.sharpe)} on ${y0}–${y1}, ${dec(TESTED.sharpe)} on ${SPLIT}–${y1}; ${F.yearsUp} of ${F.years} years up; an average year is ${dec(F.avgYear * PCT, 1)}% of the account at normal risk, the deepest drawdown ${dec(Math.abs(maxdd) * PCT, 1)}%. ${span(J.status || "")}`;

  const off = [refract($(".ax-hero"), { bezel: 20, depth: 12 }), refract($(".ax-side"), { bezel: 20, depth: 12 })];
  return () => off.forEach((fn) => { try { fn(); } catch { /* already gone */ } });
}
