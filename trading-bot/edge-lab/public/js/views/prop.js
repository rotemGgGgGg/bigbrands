// Prop Hunt: the search for a prop-firm strategy. Every strategy tried, alive or dead, from js/prop/strategies.js
// (source: trading-bot/research/prop/RESULTS.md). Numbers: a = 2023-24, b = 2025-26, c = 2020-22 (never seen).
import { GOAL, STRATS, ACCOUNTS } from "../prop/strategies.js";
import { esc } from "../util.js";
import { state } from "../state.js";
import { icon } from "../icons.js";
import { api } from "../api.js";
import { mountRules } from "../prop/rules.js";

const ST = { lead: ["live", "Lead"], weak: ["watch", "Weak"], info: ["reviewed", "Info"], dead: ["dead", "Dead"] };
const pct = (v) => (v == null ? "—" : `${v.toFixed(1)}%`);
const pts = (v, u = "pts") => (v == null ? "—" : `${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(v).toFixed(2)}${u === "TP" ? " TP" : ""}`);
const cls = (v) => (v == null ? "" : v > 0 ? "pos-g" : "neg");
const BRAND = {
  nq: ["img/markets/nasdaq.png", "Nasdaq-100"],
  es: ["img/markets/sp500.png", "S&P 500"],
  lucid: ["img/brands/lucid.png", "Lucid Trading"],
  tv: ["img/brands/tradingview.png", "TradingView"],
};
const brand = (key, cls = "") => { const [src, alt] = BRAND[key]; return `<span class="ph-logo ${key} ${cls}"><img src="${src}" alt="${alt}"></span>`; };
const details = (label, body) => `<details class="ph-details"><summary>${label}${icon("chevDown", 14)}</summary><div class="ph-details-body">${body}</div></details>`;

function map(list) {
  const W = 720, Hh = 360, l = 50, r = 18, t = 16, b = 44;
  const x = (L) => l + (L - 0.5) / 12 * (W - l - r), y = (w) => t + (1 - (w - 50) / 50) * (Hh - t - b);
  const coin = Array.from({ length: 116 }, (_, i) => 0.5 + i * 0.1).map((L) => `${x(L).toFixed(1)},${y(100 * L / (L + 1)).toFixed(1)}`).join(" ");
  const dots = list.filter((s) => s.loss && (s.win.b ?? s.win.all) != null).map((s) => {
    const w = s.win.b ?? s.win.all;
    return `<g class="ph-dot ${s.status}"><circle cx="${x(s.loss).toFixed(1)}" cy="${y(w).toFixed(1)}" r="${s.status === "lead" ? 7 : 5.5}"><title>${esc(s.name)} · win ${w}% · 1 loss = ${s.loss} wins</title></circle></g>`;
  }).join("");
  return `<svg viewBox="0 0 ${W} ${Hh}" class="ph-map" role="img" aria-label="Win rate against how many wins one loss erases">
    ${[50, 60, 70, 80, 90, 100].map((w) => `<line x1="${l}" x2="${W - r}" y1="${y(w)}" y2="${y(w)}" class="ph-grid"/><text x="${l - 8}" y="${y(w) + 4}" text-anchor="end" class="ph-ax">${w}%</text>`).join("")}
    ${[1, 2, 3, 4, 5, 6, 8, 10, 12].map((L) => `<text x="${x(L)}" y="${Hh - 24}" text-anchor="middle" class="ph-ax">${L}</text>`).join("")}
    <text x="${(l + W - r) / 2}" y="${Hh - 4}" text-anchor="middle" class="ph-ax">one loss erases how many wins</text>
    <rect x="${x(1)}" y="${y(100)}" width="${x(GOAL.loss) - x(1)}" height="${y(75) - y(100)}" class="ph-zone"/><text x="${x(1) + 6}" y="${y(100) + 14}" class="ph-zone-t">target</text>
    <polyline points="${coin}" class="ph-coin"/><text x="${x(11.8)}" y="${y(100 * 11.8 / 12.8) - 12}" text-anchor="end" class="ph-coin-t">coin flip = no edge</text>${dots}</svg>`;
}

function lead(s) {
  const periods = [["2023–24", "a"], ["2025–26", "b"], ["2020–22 · unseen", "c"]].filter(([, k]) => s.win[k] != null);
  return `<article class="al-card ph-lead">
    <div class="ph-lead-head"><span class="ph-rank">#${s.rank}</span>${brand("nq", "lg")}<div><h3>${esc(s.name)}</h3><span>${esc(s.freq || "Nasdaq-100")}</span></div><span class="pill live">Lead</span></div>
    <div class="ph-lead-score"><div><b>${pct(s.win.b)}</b><span>2025–26 win rate</span></div><div><b>${s.loss}</b><span>wins erased by one loss</span></div></div>
    <div class="al-mini ph-periods">${periods.map(([lab, k]) => `<div><b>${pct(s.win[k])}</b><span>${lab}</span></div>`).join("")}</div>
    ${details("Frozen rules & validation", `<ol class="ph-rules">${s.rules.map((r) => `<li>${esc(r)}</li>`).join("")}</ol><p class="ph-tests">${esc(s.tests)}</p><p class="caption mono">${esc(s.file)}</p>`)}
  </article>`;
}

export default async function prop(main) {
  const leads = STRATS.filter((s) => s.status === "lead").sort((a, b) => a.rank - b.rank);
  const best = [...leads].sort((a, b) => b.win.b - a.win.b)[0];
  const dead = STRATS.filter((s) => s.status === "dead").length;
  main.innerHTML = `
  <div class="al ph">
    <section class="al-hero ph-hero">
      <div class="al-glow" aria-hidden="true"></div>
      <h1>Prop Hunt.</h1>
      <p class="al-lede">Two research leads. No reliable improvement in rounds 19–30.</p>
      <div class="avp-warning ph-stopped">${icon("stop", 16)}<div><b>Direction stopped · 04 Dec 2026.</b><span>The prop search closed at the coin line. AVP Pierce continues as a separate research track.</span></div></div>
      <div class="ph-hero-board al-card">
        <div class="ph-hero-node">${brand("nq", "xl")}<div><small>MARKET</small><b>Nasdaq-100</b></div></div>
        <div class="ph-hero-link"><i></i><span>${STRATS.length} tests</span><i></i></div>
        <div class="ph-hero-node">${brand("lucid", "xl")}<div><small>ACCOUNT</small><b>Lucid 25K</b></div></div>
        <div class="ph-hero-link"><i></i><span>${leads.length} leads</span><i></i></div>
        <div class="ph-hero-node">${brand("tv", "xl")}<div><small>EXECUTION</small><b>TradingView</b></div></div>
      </div>
      <div class="al-kpis al-kpis4 al-hero-kpis">
        <div><b>${STRATS.length}</b><span>strategies tested</span></div><div><b class="pos-g">${leads.length}</b><span>research leads</span></div>
        <div><b>${pct(best.win.b)}</b><span>best 2025–26 win rate</span></div><div><b>${dead}</b><span>dead ends recorded</span></div>
      </div>
    </section>

    <section class="al-sec">
      <span class="al-pill">THE ACCOUNT</span><h2>Four accounts. One target.</h2>
      <div class="ph-accs">${ACCOUNTS.map((a, j) => `<article class="al-card ph-acc ${a.back >= 1 ? "" : "bad"}">
        <div class="ph-acc-head"><div>${brand("lucid", "lg")}<h3>${esc(a.name)}</h3></div><span class="ph-price">$${a.price.toFixed(0)}</span>${j === 0 ? `<span class="pill live">Best</span>` : a.back < 1 ? `<span class="pill dead">Loses</span>` : ""}</div>
        <div class="ph-back"><b class="${a.back >= 1 ? "pos-g" : "neg"}">$${a.back.toFixed(2)}</b><span>back per $1</span></div>
        <div class="ph-mini"><span>funded <b>${a.funded}%</b></span><span>payout <b>${a.payout}%</b></span><span>net <b class="${cls(a.netB)}">${a.netB > 0 ? "+" : "−"}$${Math.abs(a.netB)}</b></span></div>
        ${details("Rules & best test", `<p>${esc(a.best)}</p><p>${esc(a.rules)}</p>`)}
      </article>`).join("")}</div>
      <p class="al-note">Simulated random entries · 2025–26 · not a payout promise.</p>
    </section>

    <section class="al-sec" id="ph-rules" hidden></section>

    <section class="al-sec">
      <span class="al-pill">THE LEADS</span><h2>Two setups survived.</h2>
      <div class="ph-leads">${leads.map(lead).join("")}</div>
    </section>

    <section class="al-sec">
      <span class="al-pill">THE SEARCH</span><h2>Beat the coin line.</h2>
      <div class="ph-search">
        <div class="al-card"><div class="al-cap">WIN RATE VS. LOSS SIZE</div><div class="ph-map-wrap">${map(STRATS)}<div class="ph-legend"><span><i class="lead"></i>lead</span><span><i class="weak"></i>weak</span><span><i class="dead"></i>dead</span></div></div></div>
        <div class="al-card ph-lesson"><div class="al-cap">THE ONE RULE</div><h3>High win rate is not edge.</h3>
          <div class="ph-rule"><b>L ÷ (L + 1)</b><span>break-even win rate</span></div>
          <div class="ph-rule"><b>80%</b><span>coin-flip wins with a 4× stop</span></div>
          <div class="ph-rule"><b>72–91%</b><span>random accounts never pay out</span></div>
          <p class="al-note">Only results above the coin line count.</p>
        </div>
      </div>
    </section>

    <section class="al-sec">
      <span class="al-pill">THE RECORD</span><h2>Every test. No repeats.</h2>
      <div class="al-card ph-record"><div class="al-scroll"><table class="al-table ph-table"><thead><tr>
        <th>STRATEGY</th><th>STATUS</th><th>WIN A</th><th>WIN B</th><th>WIN C</th><th>1 LOSS =</th><th>AVG B</th></tr></thead><tbody>
        ${STRATS.map((s) => { const v = ST[s.status]; return `<tr><td><div class="ph-row-name">${brand("nq")}<b>${esc(s.name)}</b></div></td>
          <td><span class="pill ${v[0]}">${v[1]}</span></td><td>${pct(s.win.a ?? s.win.all)}</td><td class="strong">${pct(s.win.b)}</td><td>${pct(s.win.c)}</td>
          <td>${s.loss ? s.loss + " wins" : "—"}</td><td class="${cls(s.avg.b)}">${s.usd ? esc(s.usd) : pts(s.avg.b)}</td></tr>`; }).join("")}
        </tbody></table></div><p class="al-note">a = 2023–24 · b = 2025–26 · c = 2020–22 unseen</p></div>
    </section>
  </div>`;
  api.propRules().then((d) => { const el = main.querySelector("#ph-rules"); if (el && d?.profiles) mountRules(el, d); }).catch(() => { /* server without the rules file: the section stays hidden */ });
  state.context = `Prop Hunt page: ${STRATS.length} strategies, ${leads.length} research leads. Direction stopped 04 Dec 2026 after rounds 19–30.`;
}
