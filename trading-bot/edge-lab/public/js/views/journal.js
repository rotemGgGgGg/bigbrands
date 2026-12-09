// Journal: the funded account, day by day. Every number is computed from public/data/journal.json - edit only that file.
import { icon, logo } from "../icons.js";

const usd = (v, sign = false) => (sign && v > 0 ? "+" : v < 0 ? "−" : "") + "$" + Math.abs(Math.round(v)).toLocaleString("en-US");
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const dmy = (d) => { const [y, m, x] = d.split("-"); return `${x}.${m}.${y}`; };

const CSS = `
.jn{max-width:1080px;margin:0 auto;padding:48px 32px 140px;color:var(--fg,#ededef);overflow-x:clip}
.jn *{box-sizing:border-box}
.jn-eye{display:flex;align-items:center;gap:10px;font:500 12px/1 "Geist Mono",ui-monospace,monospace;letter-spacing:.2em;color:var(--accent);text-transform:uppercase}
.jn-eye img{width:18px;height:18px;border-radius:5px}
.jn-hero{position:relative;display:flex;justify-content:space-between;align-items:flex-end;gap:24px;flex-wrap:wrap;margin-top:18px}
.jn-hero:before{content:"";position:absolute;right:-80px;top:-120px;width:420px;height:420px;border-radius:50%;background:radial-gradient(circle,rgba(var(--accent-rgb),.16),transparent 65%);pointer-events:none}
.jn h1{font-size:clamp(44px,7vw,72px);font-weight:600;letter-spacing:-.045em;margin:0;line-height:1}
.jn-bal{text-align:right}
.jn-bal b{display:block;font:600 clamp(34px,5vw,52px)/1 "Geist",Inter,system-ui,sans-serif;letter-spacing:-.03em}
.jn-bal span{font:13px "Geist Mono",ui-monospace,monospace;color:#8b8b95}
.jn-sec{margin-top:44px}
.jn-h{font:500 12px/1 "Geist Mono",ui-monospace,monospace;letter-spacing:.18em;color:#8b8b95;text-transform:uppercase;margin:0 0 14px}
.jn-card{background:rgba(255,255,255,.025);border:1px solid rgba(255,255,255,.07);border-radius:18px;padding:22px}
.jn-bar{position:relative;height:10px;border-radius:6px;background:#1a1a20;margin:26px 0 10px;overflow:visible}
.jn-bar i{position:absolute;left:0;top:0;bottom:0;border-radius:6px;background:linear-gradient(90deg,var(--accent-2),var(--accent));box-shadow:0 0 18px rgba(var(--accent-rgb),.45)}
.jn-bar u{position:absolute;top:-6px;bottom:-6px;width:2px;background:#3a3a44;text-decoration:none}
.jn-bar u em{position:absolute;top:-20px;transform:translateX(-50%);font:11px "Geist Mono",ui-monospace,monospace;color:#8b8b95;font-style:normal;white-space:nowrap}
.jn-ends{display:flex;justify-content:space-between;font:12px "Geist Mono",ui-monospace,monospace;color:#8b8b95}
.jn-need{margin-top:16px;font-size:15px;color:#c9c9cf}.jn-need b{color:#fff}
.jn-checks{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-top:18px}
.jn-ck{display:flex;gap:10px;align-items:flex-start;padding:14px;border-radius:14px;background:rgba(255,255,255,.02);border:1px solid rgba(255,255,255,.06);font-size:13px;color:#a1a1aa;line-height:1.4}
.jn-ck b{display:block;color:#ededef;font-weight:500;font-size:14px;margin-bottom:2px}
.jn-ck .d{flex:none;width:22px;height:22px;border-radius:50%;display:grid;place-items:center;border:1px solid #3a3a44;color:#6b6b73}
.jn-ck.ok .d{border-color:rgba(95,211,154,.5);color:var(--pos-green);background:rgba(95,211,154,.08)}
.jn-kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:12px}
.jn-k{padding:18px}.jn-k b{display:block;font:600 26px/1.1 "Geist",Inter,system-ui,sans-serif;letter-spacing:-.02em}.jn-k span{display:block;margin-top:6px;font-size:12.5px;color:#8b8b95}
.jn-pos{color:var(--pos-green)}.jn-neg{color:var(--neg)}
.jn-chart svg{display:block;width:100%;height:auto}
.jn-legend{display:flex;gap:18px;font:12px "Geist Mono",ui-monospace,monospace;color:#8b8b95;margin-top:10px}
.jn-legend i{display:inline-block;width:14px;height:2px;vertical-align:middle;margin-right:6px}
.jn-log{width:100%;border-collapse:collapse;font-size:14px}
.jn-log th{font:500 11px "Geist Mono",ui-monospace,monospace;letter-spacing:.14em;text-transform:uppercase;color:#6b6b73;text-align:left;padding:0 10px 10px;border-bottom:1px solid rgba(255,255,255,.07)}
.jn-log td{padding:14px 10px;border-bottom:1px solid rgba(255,255,255,.05);font-family:"Geist Mono",ui-monospace,monospace;white-space:nowrap}
.jn-log td.n{font-family:inherit;white-space:normal;color:#a1a1aa}
.jn-log .r{text-align:right}
.jn-rules{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}
.jn-rule{display:flex;gap:12px;align-items:center;padding:16px 18px}
.jn-rule .ic{width:34px;height:34px;border-radius:10px;display:grid;place-items:center;background:rgba(var(--accent-rgb),.08);color:var(--accent);flex:none}
.jn-rule b{display:block;font:600 18px "Geist",Inter,system-ui,sans-serif}.jn-rule span{font-size:12.5px;color:#8b8b95}
.jn-foot{margin-top:40px;display:flex;justify-content:center;align-items:center;gap:8px;flex-wrap:wrap;text-align:center;font:12px "Geist Mono",ui-monospace,monospace;color:#55555d}
@media (max-width:760px){.jn{padding:28px 16px 140px}.jn-checks,.jn-kpis{grid-template-columns:1fr 1fr}.jn-rules{grid-template-columns:1fr}.jn-bal{text-align:left}.jn-log th:nth-child(4),.jn-log td:nth-child(4){display:none}}
`;

export function compute(J) {
  const A = J.account, rows = [];
  let bal = A.start, peak = A.start, mll = A.start - A.mll;
  for (const [date, pnl, note] of J.days) {
    bal += pnl; peak = Math.max(peak, bal);
    mll = Math.min(Math.max(mll, peak - A.mll), A.lock);                 // end-of-day trailing, locks at start + $100
    rows.push({ date, pnl, note, bal, mll });
  }
  const profit = bal - A.start, best = Math.max(0, ...J.days.map((d) => d[1]));
  const target = A.buffer + A.minPayout;
  const checks = [
    ["Balance", `${usd(bal)} of ${usd(target)}`, bal >= target],
    ["Trading days", `${J.days.length} of ${A.minDays}`, J.days.length >= A.minDays],
    ["Consistency", profit > 0 ? `best day ${Math.round((100 * best) / profit)}% · max ${Math.round(100 * A.consistency)}%` : `best day must stay ≤ ${Math.round(100 * A.consistency)}%`, profit > 0 && best <= A.consistency * profit],
    ["Cycle profit", `${usd(Math.max(profit, 0))} of ${usd(A.minCycle)}`, profit >= A.minCycle],
  ];
  return { rows, bal, mll, profit, best, target, checks, ready: checks.every((c) => c[2]), room: bal - mll,
           withdrawable: Math.max(0, bal - A.buffer), today: rows.length ? rows[rows.length - 1] : null };
}

function chart(J, C) {
  const W = 1000, H = 260, L = 64, R = 16, T = 16, B = 30, A = J.account;
  const pts = [{ bal: A.start, mll: A.start - A.mll }, ...C.rows];
  const lo = Math.min(...pts.map((p) => p.mll)) - 150, hi = Math.max(C.target, ...pts.map((p) => p.bal)) + 150;
  const x = (i) => L + (pts.length < 2 ? 0 : (i * (W - L - R)) / (pts.length - 1)), y = (v) => T + ((hi - v) * (H - T - B)) / (hi - lo);
  const line = (k) => pts.map((p, i) => `${i ? "L" : "M"}${x(i).toFixed(1)} ${y(p[k]).toFixed(1)}`).join(" ");
  const hl = (v, c, t) => `<line x1="${L}" x2="${W - R}" y1="${y(v)}" y2="${y(v)}" stroke="${c}" stroke-dasharray="4 6" stroke-width="1"/><text x="${L - 8}" y="${y(v) + 4}" text-anchor="end" font-size="11" fill="#6b6b73" font-family="ui-monospace,monospace">${t}</text>`;
  const area = `${line("bal")} L${x(pts.length - 1)} ${H - B} L${x(0)} ${H - B} Z`;
  return `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Balance after each day, with the max-loss line and the payout line">
    <defs><linearGradient id="jnA" x1="0" x2="0" y1="0" y2="1"><stop offset="0" style="stop-color:var(--accent)" stop-opacity=".22"/><stop offset="1" style="stop-color:var(--accent)" stop-opacity="0"/></linearGradient></defs>
    ${hl(C.target, "var(--pos-green)", "$" + (C.target / 1000).toFixed(1) + "k")}${hl(A.start, "#3a3a44", "$" + (A.start / 1000).toFixed(1) + "k")}
    <path d="${area}" fill="url(#jnA)"/>
    <path d="${line("mll")}" fill="none" stroke="#8b8b95" stroke-width="1.5" stroke-dasharray="2 4"/>
    <path d="${line("bal")}" fill="none" style="stroke:var(--accent)" stroke-width="2.4" stroke-linejoin="round"/>
    ${pts.map((p, i) => `<circle cx="${x(i)}" cy="${y(p.bal)}" r="${i === pts.length - 1 ? 5 : 3}" style="fill:${i === pts.length - 1 ? "var(--accent)" : "var(--fg)"}"/>`).join("")}
  </svg>`;
}

export default async function journal(main) {
  let J;
  try { J = await (await fetch("data/journal.json", { cache: "no-store" })).json(); }
  catch { main.innerHTML = `<div class="jn"><p>Could not load data/journal.json</p></div>`; return; }
  const A = J.account, C = compute(J), lo = A.start - A.mll, span = C.target - lo;
  const pct = (v) => Math.max(0, Math.min(100, ((v - lo) / span) * 100));
  const need = C.target - C.bal;
  const st = document.createElement("style"); st.textContent = CSS; document.head.append(st);
  main.innerHTML = `
  <div class="jn">
    <div class="jn-eye"><img src="img/markets/nasdaq.png" alt="Nasdaq-100">${esc(A.plan)} · ${esc(A.market)}</div>
    <div class="jn-hero">
      <div><h1>Journal.</h1><p style="margin:12px 0 0;color:#8b8b95;font-size:15px">${esc(A.firm)} funded account · day ${J.days.length}</p></div>
      <div class="jn-bal"><b>${usd(C.bal)}</b><span class="${C.profit >= 0 ? "jn-pos" : "jn-neg"}">${usd(C.profit, true)} since funded</span></div>
    </div>

    <div class="jn-sec"><p class="jn-h">Road to the first payout</p>
      <div class="jn-card">
        <div class="jn-bar" role="img" aria-label="Balance ${usd(C.bal)} between max loss ${usd(lo)} and payout line ${usd(C.target)}"><i style="width:${pct(C.bal)}%"></i>
          <u style="left:${pct(A.start)}%"><em>start</em></u><u style="left:${pct(A.buffer)}%"><em>buffer ${usd(A.buffer)}</em></u></div>
        <div class="jn-ends"><span>max loss ${usd(lo)}</span><span>payout ${usd(C.target)}</span></div>
        <p class="jn-need">${C.ready ? `<b>Payout ready.</b> You can request up to ${usd(C.withdrawable)}.` : need > 0 ? `<b>${usd(need)}</b> to go before you can request the minimum ${usd(A.minPayout)} (you keep ${Math.round(100 * A.split)}%: ${usd(A.minPayout * A.split)}).` : `Balance is there; finish the checks below.`}</p>
        <div class="jn-checks">${C.checks.map(([t, d, ok]) => `<div class="jn-ck ${ok ? "ok" : ""}"><span class="d">${ok ? icon("check", 13, 2.2) : ""}</span><div><b>${t}</b>${d}</div></div>`).join("")}</div>
      </div>
    </div>

    <div class="jn-sec"><p class="jn-h">Risk now</p>
      <div class="jn-kpis">
        <div class="jn-card jn-k"><b>${usd(C.room)}</b><span>room to max loss</span></div>
        <div class="jn-card jn-k"><b>${usd(C.mll)}</b><span>max-loss line${C.mll >= A.lock ? " · locked" : " · trails end of day"}</span></div>
        <div class="jn-card jn-k"><b class="${C.today && C.today.pnl < 0 ? "jn-neg" : "jn-pos"}">${C.today ? usd(C.today.pnl, true) : "—"}</b><span>last day${C.today ? " · " + dmy(C.today.date) : ""}</span></div>
        <div class="jn-card jn-k"><b>${Math.floor(C.room / A.rules.dailyStop)}</b><span>stopped-out days you can afford</span></div>
      </div>
    </div>

    <div class="jn-sec"><p class="jn-h">Balance</p>
      <div class="jn-card jn-chart">${chart(J, C)}
        <div class="jn-legend"><span><i style="background:var(--accent)"></i>balance</span><span><i style="background:#8b8b95"></i>max loss</span><span><i style="background:var(--pos-green)"></i>payout line</span></div></div>
    </div>

    <div class="jn-sec"><p class="jn-h">Daily rules</p>
      <div class="jn-rules">
        <div class="jn-card jn-rule"><span class="ic">${icon("shield", 17)}</span><div><b>${usd(A.rules.riskPerTrade)}</b><span>risk per trade</span></div></div>
        <div class="jn-card jn-rule"><span class="ic">${icon("stop", 17)}</span><div><b>−${usd(A.rules.dailyStop)}</b><span>daily stop · close the screen</span></div></div>
        <div class="jn-card jn-rule"><span class="ic">${icon("check", 17)}</span><div><b>+${usd(A.rules.dailyMax)}</b><span>daily max · protects the ${Math.round(100 * A.consistency)}% rule</span></div></div>
      </div>
    </div>

    <div class="jn-sec"><p class="jn-h">Log</p>
      <div class="jn-card" style="padding:12px 12px 4px;overflow-x:auto">
        <table class="jn-log"><thead><tr><th>Date</th><th class="r">P&amp;L</th><th class="r">Balance</th><th class="r">Max loss</th><th>Note</th></tr></thead>
        <tbody>${C.rows.slice().reverse().map((r) => `<tr><td>${dmy(r.date)}</td><td class="r ${r.pnl >= 0 ? "jn-pos" : "jn-neg"}">${usd(r.pnl, true)}</td><td class="r">${usd(r.bal)}</td><td class="r">${usd(r.mll)}</td><td class="n">${esc(r.note)}</td></tr>`).join("")}</tbody></table>
      </div>
    </div>
    <p class="jn-foot">${logo(14)} Updated ${C.today ? dmy(C.today.date) : "—"} · rules from the ${esc(A.firm)} help center, check them before each payout</p>
  </div>`;
  return () => st.remove();
}
