// Prop Hunt: the search for a prop-firm strategy - a high win rate where one loss costs at most ~4 wins, with a real edge.
// Numbers come from js/prop/results.js, written by trading-bot/research/prop/hunt.py (run it on the PC to refresh).
import R from "../prop/results.js";
import { esc, fmt } from "../util.js";
import { icon } from "../icons.js";
import { state } from "../state.js";

// Already measured elsewhere (botnq/fp_hist_results.txt, 2011-26, 4,810 trades each): the BOT NQ style, for reference.
const KNOWN = [
  { id: "BOT NQ (Eliav) · stop 1× target", L: 1, wr: 0.465, avg: -0.211, t: -14.81, n: 4810 },
  { id: "BOT NQ (Eliav) · stop 2× target", L: 2, wr: 0.613, avg: -0.224, t: -11.19, n: 4810 },
  { id: "BOT NQ (Eliav) · stop 4× target", L: 4, wr: 0.713, avg: -0.215, t: -8.02, n: 4810 },
];
const GOAL = { wr: 0.85, L: 4 };
const VERD = { pass: ["live", "Edge"], close: ["watch", "Close"], fail: ["dead", "No edge"] };

function map(cards) {
  const W = 760, Hh = 380, l = 52, r = 20, t = 18, b = 44;
  const x = (L) => l + (L - 0.5) / 4.5 * (W - l - r), y = (w) => t + (1 - (w - 0.4) / 0.6) * (Hh - t - b);
  const coin = Array.from({ length: 46 }, (_, i) => 0.5 + i * 0.1).map((L) => `${x(L).toFixed(1)},${y(L / (L + 1)).toFixed(1)}`).join(" ");
  const zone = `${x(1)},${y(1)} ${x(GOAL.L)},${y(1)} ` + Array.from({ length: 31 }, (_, i) => 4 - i * 0.1).map((L) => `${x(L).toFixed(1)},${y(Math.max(GOAL.wr, L / (L + 1) + 0.02)).toFixed(1)}`).join(" ");
  const dot = (L, w, cls, lab) => `<g class="ph-dot ${cls}"><circle cx="${x(L).toFixed(1)}" cy="${y(Math.max(0.4, w)).toFixed(1)}" r="6"><title>${esc(lab)} · win ${(w * 100).toFixed(1)}% · loss = ${L} wins</title></circle></g>`;
  const jit = (c, j) => c.L + (j % 3 - 1) * 0.08;
  return `<svg viewBox="0 0 ${W} ${Hh}" class="ph-map" role="img" aria-label="Win rate against loss size, with the coin-flip line and the target zone">
    ${[0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1].map((w) => `<line x1="${l}" x2="${W - r}" y1="${y(w)}" y2="${y(w)}" class="ph-grid"/><text x="${l - 8}" y="${y(w) + 4}" text-anchor="end" class="ph-ax">${w * 100}%</text>`).join("")}
    ${[1, 2, 3, 4, 5].map((L) => `<text x="${x(L)}" y="${Hh - 22}" text-anchor="middle" class="ph-ax">${L}</text>`).join("")}
    <text x="${(l + W - r) / 2}" y="${Hh - 4}" text-anchor="middle" class="ph-ax">one loss = how many wins (stop ÷ target)</text>
    <polygon points="${zone}" class="ph-zone"/><text x="${x(1) + 8}" y="${y(1) + 16}" class="ph-zone-t">target zone</text>
    <polyline points="${coin}" class="ph-coin"/><text x="${x(2.6)}" y="${y(2.6 / 3.6) + 22}" class="ph-coin-t">coin flip = no edge</text>
    ${KNOWN.map((k) => dot(k.L, k.wr, "known", k.id)).join("")}
    ${cards.map((c, j) => dot(jit(c, j), c.oos.wr, c.verdict, c.id)).join("")}
  </svg>`;
}

export default async function prop(main) {
  const cards = (R.cards || []).slice().sort((a, b) => b.oos.edge - a.oos.edge);
  const best = cards[0], pass = cards.filter((c) => c.verdict === "pass").length;
  const pct = (v) => (v == null ? "—" : `${(v * 100).toFixed(1)}%`), pp = (v) => `${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(v * 100).toFixed(1)}`;
  main.innerHTML = `
  <div class="page wide ph">
    <div class="page-head fade-in"><div><h1>Prop Hunt</h1><p>A high win rate, losses that cost at most ~4 wins, and an edge that survives 2020–26.</p></div>
      <div class="actions"><span class="caption mono">${R.updated ? `updated ${esc(R.updated)} · ${esc(R.span || "")} · ${fmt.n(R.sessions)} sessions` : "not run yet"}</span></div></div>

    <div class="kpis fade-in d1" style="--n:4">
      <div class="kpi"><div class="kpi-label">Win rate target</div><div class="kpi-value">≥ ${GOAL.wr * 100}%</div><div class="kpi-sub">on 2020–26 only</div></div>
      <div class="kpi"><div class="kpi-label">One loss costs</div><div class="kpi-value">≤ ${GOAL.L} wins</div><div class="kpi-sub">stop ≤ 4 × target</div></div>
      <div class="kpi"><div class="kpi-label">Setups tested</div><div class="kpi-value">${cards.length + 1}</div><div class="kpi-sub">${pass} with an edge</div></div>
      <div class="kpi"><div class="kpi-label">Best edge over coin</div><div class="kpi-value ${best && best.oos.edge > 0 ? "pos-g" : "neg"}">${best ? pp(best.oos.edge) + " pts" : "—"}</div><div class="kpi-sub">${best ? esc(best.id) : "run hunt.py"}</div></div>
    </div>

    <div class="grid g-21" style="margin-top:16px">
      <div class="card fade-in d2"><div class="card-head"><span class="card-title">Where every setup lands</span><span class="card-sub">2020–26, the years nobody tuned on</span></div>
        <div class="card-body ph-map-wrap">${map(cards)}
          <div class="ph-legend"><span><i class="known"></i>BOT NQ style</span><span><i class="pass"></i>edge</span><span><i class="close"></i>close</span><span><i class="fail"></i>no edge</span></div></div></div>
      <div class="card fade-in d3"><div class="card-head"><span class="card-title">The bar</span></div>
        <div class="card-body ph-bar">
          <p>A coin already wins often when the stop is far: with a stop 4× the target it wins <b>80%</b> of the time and earns nothing.</p>
          <p>So the win rate alone means nothing. The edge is the part <b>above the coin line</b>, and above the same minutes traded with a random side.</p>
          <div class="ph-eq mono">needed win rate = L ÷ (L + 1)<br>L = 2 → 66.7% · L = 3 → 75% · L = 4 → 80%</div>
          <p>A setup passes when, on 2020–26: edge over coin ≥ 2 pts, t ≥ 2, and it beats the random side. Its target and stop are chosen on 2011–19 only.</p>
        </div></div>
    </div>

    <div class="section-title fade-in d3" style="margin-top:26px">Setups <span class="caption">best target / stop chosen on 2011–19, judged once on 2020–26</span></div>
    <div class="table-wrap fade-in d3"><table class="data"><thead><tr>
      <th class="l">Setup</th><th>Target</th><th>Loss = wins</th><th>Trades</th><th>Win rate</th><th>Coin</th><th>Random side</th><th>Edge</th><th>Avg (targets)</th><th>t</th><th class="l">Verdict</th></tr></thead><tbody>
      ${cards.map((c) => { const o = c.oos, v = VERD[c.verdict]; return `<tr><td class="l"><b class="ph-name">${esc(c.id)}</b><div class="ph-desc">${esc(c.desc)}</div></td>
        <td>${c.tp} pts</td><td>${c.L}</td><td>${fmt.n(o.n)}</td><td>${pct(o.wr)}</td><td>${pct(o.coin)}</td><td>${pct(o.wr_rand)}</td>
        <td class="${o.edge > 0 ? "pos-g" : "neg"}">${pp(o.edge)}</td><td class="${o.avg > 0 ? "pos-g" : "neg"}">${fmt.r(o.avg, 3)}</td><td>${fmt.t(o.t)}</td>
        <td class="l"><span class="pill ${v[0]}">${v[1]}</span></td></tr>`; }).join("")}
      ${KNOWN.map((k) => `<tr class="ph-known"><td class="l"><b class="ph-name">${esc(k.id)}</b><div class="ph-desc">2m break with the trend, his two windows · 2011–26</div></td>
        <td>15 pts</td><td>${k.L}</td><td>${fmt.n(k.n)}</td><td>${pct(k.wr)}</td><td>${pct(k.L / (k.L + 1))}</td><td>—</td>
        <td class="neg">${pp(k.wr - k.L / (k.L + 1))}</td><td class="neg">${fmt.r(k.avg, 3)}</td><td>${fmt.t(k.t)}</td><td class="l"><span class="pill dead">No edge</span></td></tr>`).join("")}
      </tbody></table></div>
    ${cards.length ? "" : `<p class="caption" style="margin-top:12px">${icon("terminal", 13)} The setups table fills after <span class="mono">python prop\\hunt.py</span> runs on the PC.</p>`}
  </div>`;
  state.context = `Prop Hunt page: ${cards.length} setups scored against the coin-flip bar; ${pass} pass.`;
}
