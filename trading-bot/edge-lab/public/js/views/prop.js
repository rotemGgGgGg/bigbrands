// Prop Hunt: the search for a prop-firm strategy. Every strategy tried, alive or dead, from js/prop/strategies.js
// (source: trading-bot/research/prop/RESULTS.md). Numbers: a = 2023-24, b = 2025-26, c = 2020-22 (never seen).
import { GOAL, STRATS, ACCOUNTS } from "../prop/strategies.js";
import { esc } from "../util.js";
import { state } from "../state.js";

const ST = { lead: ["live", "Lead"], weak: ["watch", "Weak"], info: ["reviewed", "Info"], dead: ["dead", "Dead"] };
const pct = (v) => (v == null ? "—" : `${v.toFixed(1)}%`);
const pts = (v, u = "pts") => (v == null ? "—" : `${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(v).toFixed(2)}${u === "TP" ? " TP" : ""}`);
const cls = (v) => (v == null ? "" : v > 0 ? "pos-g" : "neg");

function map(list) {
  const W = 720, Hh = 360, l = 50, r = 18, t = 16, b = 44;
  const x = (L) => l + (L - 0.5) / 12 * (W - l - r), y = (w) => t + (1 - (w - 50) / 50) * (Hh - t - b);
  const coin = Array.from({ length: 116 }, (_, i) => 0.5 + i * 0.1).map((L) => `${x(L).toFixed(1)},${y(100 * L / (L + 1)).toFixed(1)}`).join(" ");
  const dots = list.filter((s) => s.loss && (s.win.b ?? s.win.all) != null).map((s) => {
    const w = s.win.b ?? s.win.all;
    return `<g class="ph-dot ${s.status}"><circle cx="${x(s.loss).toFixed(1)}" cy="${y(w).toFixed(1)}" r="${s.status === "lead" ? 7 : 5.5}"><title>${esc(s.name)} · win ${w}% · 1 loss = ${s.loss} wins</title></circle>
      ${s.status === "lead" ? `<text x="${x(s.loss) + 10}" y="${y(w) + 4}" class="ph-lab">${esc(s.name)}</text>` : ""}</g>`;
  }).join("");
  return `<svg viewBox="0 0 ${W} ${Hh}" class="ph-map" role="img" aria-label="Win rate against how many wins one loss erases">
    ${[50, 60, 70, 80, 90, 100].map((w) => `<line x1="${l}" x2="${W - r}" y1="${y(w)}" y2="${y(w)}" class="ph-grid"/><text x="${l - 8}" y="${y(w) + 4}" text-anchor="end" class="ph-ax">${w}%</text>`).join("")}
    ${[1, 2, 3, 4, 5, 6, 8, 10, 12].map((L) => `<text x="${x(L)}" y="${Hh - 24}" text-anchor="middle" class="ph-ax">${L}</text>`).join("")}
    <text x="${(l + W - r) / 2}" y="${Hh - 4}" text-anchor="middle" class="ph-ax">one loss erases how many wins</text>
    <rect x="${x(1)}" y="${y(100)}" width="${x(GOAL.loss) - x(1)}" height="${y(75) - y(100)}" class="ph-zone"/><text x="${x(1) + 6}" y="${y(100) + 14}" class="ph-zone-t">target</text>
    <polyline points="${coin}" class="ph-coin"/><text x="${x(7)}" y="${y(100 * 7 / 8) + 18}" class="ph-coin-t">coin flip = no edge</text>${dots}</svg>`;
}

function lead(s) {
  const per = [["2023–24", "a"], ["2025–26", "b"], ["2020–22 · unseen", "c"]].filter(([, k]) => s.win[k] != null);
  return `<div class="card ph-lead fade-in d2"><div class="card-head"><span class="ph-rank">#${s.rank}</span><span class="card-title">${esc(s.name)}</span>
      <span class="pill live">Lead</span><div class="right"><span class="caption mono">${esc(s.freq || "")}</span></div></div>
    <div class="card-body">
      <div class="ph-nums">${per.map(([lab, k]) => `<div><i>${lab}</i><b>${pct(s.win[k])}</b><span class="${cls(s.avg[k])}">${pts(s.avg[k])}/trade</span></div>`).join("")}
        <div><i>one loss erases</i><b>${s.loss} wins</b><span class="caption">break-even ${(100 * s.loss / (s.loss + 1)).toFixed(1)}%</span></div></div>
      <ol class="ph-rules">${s.rules.map((r) => `<li>${esc(r)}</li>`).join("")}</ol>
      <p class="ph-tests">${esc(s.tests)}</p><p class="caption mono">${esc(s.file)}</p></div></div>`;
}

export default async function prop(main) {
  const leads = STRATS.filter((s) => s.status === "lead").sort((a, b) => a.rank - b.rank);
  const dead = STRATS.filter((s) => s.status === "dead").length, weak = STRATS.filter((s) => s.status === "weak").length;
  main.innerHTML = `
  <div class="page wide ph">
    <div class="page-head fade-in"><div><h1>Prop Hunt</h1><p>${esc(GOAL.text)}</p></div>
      <div class="actions"><span class="caption mono">research/prop/RESULTS.md · 2023–26 data, chosen on 2023–24, judged on 2025–26</span></div></div>
    <div class="kpis fade-in d1" style="--n:4">
      <div class="kpi"><div class="kpi-label">Strategies tried</div><div class="kpi-value">${STRATS.length}</div><div class="kpi-sub">plus thousands of variants</div></div>
      <div class="kpi"><div class="kpi-label">Leads</div><div class="kpi-value pos-g">${leads.length}</div><div class="kpi-sub">survived the kill tests</div></div>
      <div class="kpi"><div class="kpi-label">Weak / dead</div><div class="kpi-value">${weak} / ${dead}</div><div class="kpi-sub">kept on record so we never redo them</div></div>
      <div class="kpi"><div class="kpi-label">Best lead</div><div class="kpi-value">${pct(leads[0].win.b)}</div><div class="kpi-sub">${esc(leads[0].name)} · loss = ${leads[0].loss} wins</div></div>
    </div>

    <div class="section-title fade-in d2" style="margin-top:26px">Which Lucid 25K account <span class="caption">zero-edge entries on real NQ paths · chosen on 2023–24, judged on 2025</span></div>
    <div class="ph-accs fade-in d2">${ACCOUNTS.map((a, j) => `<div class="card ph-acc ${a.back >= 1 ? "" : "bad"}">
      <div class="card-head"><span class="card-title">${esc(a.name)}</span><span class="caption mono">$${a.price.toFixed(0)}</span>${j === 0 ? `<span class="pill live">Best</span>` : a.back < 1 ? `<span class="pill dead">Loses</span>` : ""}</div>
      <div class="card-body"><div class="ph-back"><b class="${a.back >= 1 ? "pos-g" : "neg"}">$${a.back.toFixed(2)}</b><span>back per $1 (2025)</span></div>
        <div class="ph-mini mono"><span>funded <b>${a.funded}%</b></span><span>payout <b>${a.payout}%</b></span><span>net <b class="${cls(a.netB)}">${a.netB > 0 ? "+" : "−"}$${Math.abs(a.netB)}</b></span></div>
        <p class="ph-desc" style="max-width:none">${esc(a.best)}</p><p class="ph-desc" style="max-width:none;color:var(--muted)">${esc(a.rules)}</p></div></div>`).join("")}</div>
    <p class="caption" style="margin-top:8px">With no market edge the account rules alone pay on average - but like a lottery: 72–91% of accounts bought never pay out. One small trade a day with a big target is the common shape.</p>
    <div class="section-title fade-in d2" style="margin-top:26px">Leads <span class="caption">the frozen rules, as tested</span></div>
    <div class="grid ph-leads">${leads.map(lead).join("")}</div>
    <div class="grid g-21" style="margin-top:16px">
      <div class="card fade-in d3"><div class="card-head"><span class="card-title">Where every strategy lands</span><span class="card-sub">2025–26 win rate</span></div>
        <div class="card-body ph-map-wrap">${map(STRATS)}
          <div class="ph-legend"><span><i class="lead"></i>lead</span><span><i class="weak"></i>weak</span><span><i class="dead"></i>dead</span></div></div></div>
      <div class="card fade-in d3"><div class="card-head"><span class="card-title">What we learned</span></div>
        <div class="card-body ph-bar">
          <p>A high win rate is bought with a far stop. With a stop 4× the target a coin already wins <b>80%</b>.</p>
          <p>The edge is only the part <b>above the coin line</b> - and it has to show on years it was not picked on.</p>
          <div class="ph-eq mono">break-even win rate = L ÷ (L + 1)<br>L 3.1 → 75.6% · L 4 → 80% · L 5.2 → 83.9%</div>
          <p>On Lucid's rules even random entries pay a little on average (+$63..+$91 per $81), but like a lottery: most accounts die.</p>
        </div></div>
    </div>
    <div class="section-title fade-in d3" style="margin-top:26px">Every strategy <span class="caption">a = 2023–24 · b = 2025–26 · c = 2020–22</span></div>
    <div class="table-wrap fade-in d3"><table class="data"><thead><tr>
      <th class="l">Strategy</th><th class="l">Status</th><th>Win a</th><th>Win b</th><th>Win c</th><th>1 loss =</th><th>Avg a</th><th>Avg b</th><th class="l">Why</th></tr></thead><tbody>
      ${STRATS.map((s) => { const v = ST[s.status]; return `<tr><td class="l"><b class="ph-name">${esc(s.name)}</b><div class="ph-desc">${esc(s.rules[0])}</div></td>
        <td class="l"><span class="pill ${v[0]}">${v[1]}</span></td><td>${pct(s.win.a ?? s.win.all)}</td><td>${pct(s.win.b)}</td><td>${pct(s.win.c)}</td>
        <td>${s.loss ? s.loss + " wins" : "—"}</td><td class="${cls(s.avg.a ?? s.avg.all)}">${s.usd ? "" : pts(s.avg.a ?? s.avg.all, s.unit)}</td><td class="${cls(s.avg.b)}">${s.usd ? esc(s.usd) : pts(s.avg.b)}</td>
        <td class="l"><div class="ph-desc">${esc(s.tests)}</div></td></tr>`; }).join("")}
      </tbody></table></div>
  </div>`;
  state.context = `Prop Hunt page: ${STRATS.length} strategies, ${leads.length} leads (${leads.map((s) => s.name).join(", ")}).`;
}
