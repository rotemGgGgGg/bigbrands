// AVP Pierce: frozen research summary, validation evidence and an interactive risk model.
import { esc, fmt, signCls, skeleton } from "../util.js";
import { icon } from "../icons.js";
import { state } from "../state.js";
import { simulate } from "../engine/montecarlo.mjs";
import { fanChart } from "../charts.js";

const sg = (v, d = 2, unit = "") => `${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(v).toFixed(d)}${unit}`;
const pill = (text) => `<span class="al-pill">${esc(text)}</span>`;
const kpis = (items, cls = "al-kpis4") => `<div class="al-kpis ${cls}">${items.map(([value, label, itemCls]) => `<div><b class="${itemCls || ""}">${value}</b><span>${esc(label)}</span></div>`).join("")}</div>`;
const market = () => `<span class="al-logo lg"><img src="img/markets/nasdaq.png" alt="Nasdaq-100"></span>`;

function schematic() {
  return `<div class="avp-schematic">
    <div class="avp-schematic-top"><span class="al-cap">THE REVERSAL, SCHEMATIC</span><span class="mono">09:45–10:05 NY</span></div>
    <svg viewBox="0 0 760 270" role="img" aria-label="Price pierces an AVP zone, then reverses to a limit at its far edge">
      <line x1="42" x2="718" y1="58" y2="58" class="avp-level target"/><text x="716" y="46" text-anchor="end" class="avp-svg-label">TARGET · 1.5×</text>
      <rect x="42" y="105" width="676" height="67" rx="8" class="avp-zone"/><text x="58" y="132" class="avp-svg-label zone">AVP ZONE</text><text x="58" y="153" class="avp-svg-sub">first touch → pierce → reversal</text>
      <line x1="42" x2="718" y1="218" y2="218" class="avp-level stop"/><text x="716" y="240" text-anchor="end" class="avp-svg-label stop">STOP · 0.4S</text>
      <path d="M48 74 C92 67 124 68 151 81 S214 112 249 116 S293 124 321 113 S361 140 391 166 S422 207 451 198 S477 157 502 142 S544 139 572 124 S619 88 650 72 S694 57 716 57" class="avp-price"/>
      <circle cx="391" cy="166" r="6" class="avp-point pierce"/><text x="392" y="194" text-anchor="middle" class="avp-svg-label">PIERCE</text>
      <circle cx="502" cy="142" r="6" class="avp-point entry"/><text x="506" y="119" text-anchor="middle" class="avp-svg-label entry">LIMIT · FAR EDGE</text>
    </svg>
    <div class="avp-schematic-foot"><span>cost 0.5 pt</span><span>maximum 90 minutes</span><span>NQ only</span></div>
  </div>`;
}

export default async function avp(main) {
  main.innerHTML = skeleton([80, 360, 420]);
  const response = await fetch("data/avp.json");
  if (!response.ok) throw new Error("AVP Pierce data could not be loaded");
  const D = await response.json(), H = D.hero, clean = D.versions.find((v) => v.id === "clean");

  main.innerHTML = `<div class="al avp">
    <a class="crumb avp-crumb" href="#strategies">${icon("arrowLeft", 13)} Strategies</a>
    <section class="al-hero avp-hero">
      <div class="al-glow" aria-hidden="true"></div>
      <div class="avp-title-row"><div><h1>AVP Pierce.</h1><p class="al-lede">Pierce the zone. Fade the return. It works since 2023, and it is not proven before.</p></div>${market()}</div>
      <div class="avp-status"><span class="status-dot"></span>${esc(D.status)}<i></i><span>rounds 31–38 · 07 Dec 2026</span></div>
      ${kpis([[fmt.n(H.trades), "trades in v1"], [sg(H.avgR, 2, "R"), "average per trade", "pos-g"], [sg(H.totalR, 0, "R"), "total v1", "pos-g"], [`${H.positiveMonths}%`, "green months"]], "al-kpis4 al-hero-kpis")}
      ${schematic()}
      <div class="avp-warning">${icon("alert", 17)}<div><b>The warning stays on the page.</b><span>The proof run failed two of its three tests: from 2011 to 2022 the rule loses 0.13R a trade, and it only works at the exact ladder width. NQ only. Paper trading, no real money.</span></div></div>
    </section>

    <section class="al-sec">
      ${pill("THE FROZEN RULE")}<h2>Six conditions. Nothing retroactive.</h2>
      <div class="avp-rule-grid">${D.rule.map(([n, title, body]) => `<article class="al-card avp-rule"><span class="mono">${esc(n)}</span><h3>${esc(title)}</h3><p>${esc(body)}</p></article>`).join("")}</div>
    </section>

    <section class="al-sec">
      ${pill("THE EVIDENCE")}<h2>One rule. Two samples.</h2>
      <div class="al-two avp-versions">
        <article class="al-card avp-version"><div class="al-cap">CLEAN · STRICT SAMPLE</div><h3>${fmt.n(clean.trades)} trades</h3>
          ${kpis([[sg(clean.avgR, 2, "R"), "average", "pos-g"], [sg(clean.totalR, 1, "R"), "total", "pos-g"], [sg(clean.maxDdR, 1, "R"), "max drawdown"]], "avp-mini-kpis")}</article>
        <article class="al-card avp-version featured"><div class="al-cap">V1 · FULL FROZEN RULE</div><h3>${fmt.n(H.trades)} trades</h3>
          ${kpis([[sg(H.avgR, 2, "R"), "average", "pos-g"], [`t ${fmt.n(H.t, 1)}`, "signal to noise"], [sg(H.maxDdR, 1, "R"), "max drawdown"]], "avp-mini-kpis")}
          <p class="al-note">${fmt.n(H.tradesPerYear)} trades a year · ${H.positiveMonths}% green months · chosen on 2023–24, judged on 2025–26.</p></article>
      </div>
      <div class="avp-check-grid">${D.checks.map(([title, body]) => `<div class="avp-check">${icon("check", 15)}<div><b>${esc(title)}</b><span>${esc(body)}</span></div></div>`).join("")}</div>
      <details class="avp-rejected al-card"><summary>What did not improve it ${icon("chevDown", 15)}</summary><ul>${D.rejected.map((x) => `<li>${esc(x)}</li>`).join("")}</ul><p class="al-note">No extra filter was added just because it made the backtest prettier.</p></details>
    </section>

    <section class="al-sec" id="risk">
      ${pill("PLAY WITH RISK")}<h2>The same edge. Your drawdown.</h2>
      <p class="avp-risk-lede">Five thousand possible years, 138 trades in each. Move the risk and watch the outcome and the pain change together.</p>
      <div class="al-card avp-risk-card">
        <div class="avp-risk-controls">
          <label for="avp-risk">Risk per 1R</label><output id="avp-risk-value" for="avp-risk" class="mono">${D.risk.defaultPct.toFixed(2)}%</output>
          <input id="avp-risk" type="range" min="0.1" max="2" step="0.05" value="${D.risk.defaultPct}" aria-label="Risk per 1R as a percentage of capital">
          <div class="avp-risk-scale mono"><span>0.10%</span><span>2.00%</span></div>
        </div>
        <div id="avp-mc-kpis"></div>
        <div id="avp-fan" class="avp-fan"></div>
        <div class="avp-mc-foot"><span id="avp-mc-config" class="mono"></span><span>fixed risk · $25,000 starting capital</span></div>
      </div>
      <p class="al-note">Reported research Monte Carlo: ~+34% at 1%, ~+16% at 0.5%, and a bad drawdown of ~−15% at 1%. ${esc(D.model.note)} Independent draws do not preserve regime changes or losing streaks.</p>
    </section>

    <section class="al-sec">
      ${pill("02–07 DECEMBER")}<h2>The road to this one.</h2>
      <div class="avp-journey">${D.journey.map(([date, title, body], i) => `<article class="avp-journey-row"><div class="avp-journey-index mono">${String(i + 1).padStart(2, "0")}</div><div class="avp-journey-date mono">${esc(date)}</div><div><h3>${esc(title)}</h3><p>${esc(body)}</p></div></article>`).join("")}</div>
    </section>

    <section class="al-sec">
      ${pill("THE PROOF")}<h2>The criteria did not move. Two of them failed.</h2>
      <div class="avp-next-grid">${D.next.map(([n, title, body]) => `<article class="al-card avp-next"><span class="mono">${esc(n)}</span><h3>${esc(title)}</h3><p>${esc(body)}</p></article>`).join("")}</div>
      <div class="avp-artifacts al-card"><div><span class="al-cap">READY FOR REPLAY</span><h3>Pine v1 and alerts.</h3></div><div class="avp-artifact-list">${D.artifacts.map((x) => `<span>${icon("check", 13)}${esc(x)}</span>`).join("")}</div></div>
    </section>
  </div>`;

  const slider = main.querySelector("#avp-risk"), output = main.querySelector("#avp-risk-value");
  const pool = Array.from({ length: D.model.poolTrades }, (_, i) => i < D.model.wins ? D.model.winR : D.model.lossR);
  let raf = 0;
  const run = () => {
    raf = 0;
    const riskPct = Number(slider.value), capital = D.risk.capital;
    output.textContent = `${riskPct.toFixed(2)}%`;
    const mc = simulate(pool, { sims: D.model.sims, horizon: D.model.tradesPerYear, capital, riskPct, sizing: "fixed", ruinPct: 15, seed: D.model.seed, points: 60 });
    const m = mc.metrics, pctOf = (v) => 100 * (v - capital) / capital;
    main.querySelector("#avp-mc-kpis").innerHTML = kpis([
      [`${m.pPositive.toFixed(1)}%`, "positive years"],
      [sg(pctOf(m.median), 1, "%"), "typical year", signCls(m.median - capital)],
      [sg(pctOf(m.p5), 1, "%"), "bad year · 5th percentile", signCls(m.p5 - capital)],
      [`${m.dd95Pct.toFixed(1)}%`, "drawdown · 95th percentile"],
      [`${m.riskOfRuin.toFixed(2)}%`, "chance of a 15% loss"]
    ], "avp-risk-kpis");
    main.querySelector("#avp-mc-config").textContent = `${fmt.n(D.model.sims)} paths · ${D.model.tradesPerYear} trades · ${riskPct.toFixed(2)}% per R · seed ${D.model.seed}`;
    const pctMc = { ...mc,
      fan: mc.fan.map((f) => ({ ...f, q: f.q.map(pctOf) })),
      ending: { ...mc.ending, edges: mc.ending.edges.map(pctOf) },
    };
    fanChart(main.querySelector("#avp-fan"), pctMc, { height: 340, start: 0, xLabel: "trades", yFmt: (v) => sg(v, 0, "%") });
    state.context = `AVP Pierce: ${H.trades} trades, ${H.avgR}R per trade, ${H.totalR}R total. Risk model ${riskPct}% per R; median year ${pctOf(m.median).toFixed(1)}%, p95 drawdown ${m.dd95Pct.toFixed(1)}%.`;
  };
  slider.addEventListener("input", () => { output.textContent = `${Number(slider.value).toFixed(2)}%`; if (!raf) raf = requestAnimationFrame(run); });
  run();
  return () => cancelAnimationFrame(raf);
}
