// Grind: what the edges cost - the hours. Every number here is computed from data/grind.json.
import { esc } from "../util.js";

const pad = (n) => String(n).padStart(2, "0");
const parseDate = (s) => { const [d, m, y] = String(s).split(".").map(Number); return new Date(y, m - 1, d); };
const keyOf = (dt) => `${pad(dt.getDate())}.${pad(dt.getMonth() + 1)}.${dt.getFullYear()}`;
const dayIndex = (dt) => Math.round(dt.getTime() / 86400000);
const minsOf = (s) => { const [h, m] = String(s).split(":").map(Number); return h * 60 + m; };
const short = (s) => String(s).slice(0, 5);

// minutes of a session that fall inside 22:00-06:00, walking the clock across midnight
const DARK = [[1320, 1440], [0, 360]];
function darkMinutes(startMin, span) {
  let out = 0;
  for (const [a, b] of DARK) for (let d = -1; d <= 1; d++) {
    const lo = Math.max(startMin, a + d * 1440), hi = Math.min(startMin + span, b + d * 1440);
    if (hi > lo) out += hi - lo;
  }
  return out;
}

export default async function grind(main) {
  const data = await fetch("data/grind.json").then((r) => r.json());
  const S = (Array.isArray(data.sessions) ? data.sessions : [])
    .filter((r) => Array.isArray(r) && r.length >= 4)
    .map(([date, from, to, hours, note]) => {
      const a = minsOf(from); let b = minsOf(to); if (b <= a) b += 1440;
      const span = Math.max(0, b - a);
      return { date, from, to, hours: Number(hours) || 0, note: note ? String(note) : "", a, span, frac: span ? darkMinutes(a, span) / span : 0, dt: parseDate(date) };
    });
  if (!S.length) { main.innerHTML = `<div class="page"><div class="caption">No sessions logged yet.</div></div>`; return; }

  const total = S.reduce((x, s) => x + s.hours, 0);
  const dayHours = new Map(), dayCount = new Map();
  for (const s of S) { dayHours.set(s.date, (dayHours.get(s.date) || 0) + s.hours); dayCount.set(s.date, (dayCount.get(s.date) || 0) + 1); }
  const days = [...dayHours.keys()];
  const edges = Number(data.edges) || 0;
  const longest = S.reduce((m, s) => (s.hours > m.hours ? s : m), S[0]);
  const darkPct = total ? (S.reduce((x, s) => x + s.hours * s.frac, 0) / total) * 100 : 0;
  const idx = [...new Set(days.map((d) => dayIndex(parseDate(d))))].sort((a, b) => a - b);
  let best = 1, run = 1;
  for (let i = 1; i < idx.length; i++) { run = idx[i] - idx[i - 1] === 1 ? run + 1 : 1; best = Math.max(best, run); }
  const first = S.reduce((m, s) => (s.dt < m ? s.dt : m), S[0].dt);
  const last = S.reduce((m, s) => (s.dt > m ? s.dt : m), S[0].dt);

  // calendar: one square per day, weeks as columns, Sun-Sat rows
  const today = new Date(); today.setHours(0, 0, 0, 0);
  const gridStart = new Date(first); gridStart.setDate(gridStart.getDate() - gridStart.getDay());
  const cells = [];
  for (const d = new Date(gridStart); d <= today; d.setDate(d.getDate() + 1)) {
    const k = keyOf(d), h = dayHours.get(k) || 0, n = dayCount.get(k) || 0, blank = d < first;
    const lvl = h <= 0 ? 0 : h < 1 ? 1 : h < 2.5 ? 2 : h < 5 ? 3 : 4;
    const tip = `${short(k)} · ${h ? `${h.toFixed(1)}h · ${n} ${n === 1 ? "session" : "sessions"}` : "no session"}`;
    cells.push(`<i class="gr-c ${blank ? "off" : `l${lvl}`}" data-t="${esc(tip)}" title="${esc(tip)}"></i>`);
  }

  // log: sessions grouped by day, newest first
  const byDay = new Map();
  for (const s of S) { if (!byDay.has(s.date)) byDay.set(s.date, []); byDay.get(s.date).push(s); }
  const log = [...byDay.keys()].sort((a, b) => parseDate(b) - parseDate(a)).map((d) => {
    const list = byDay.get(d), tot = dayHours.get(d);
    return `<div class="gr-day">${list.map((s, i) => `<div class="gr-row">
      <span class="gr-d mono">${esc(short(s.date))}</span>
      <span class="gr-t mono">${esc(s.from)}–${esc(s.to)}</span>
      <span class="gr-bar"><i style="width:${((s.hours / longest.hours) * 100).toFixed(1)}%"></i></span>
      <span class="gr-h mono">${s.hours.toFixed(1)}</span>
      <span class="gr-tot mono">${i === 0 && list.length > 1 ? `${tot.toFixed(1)}h` : ""}</span>
    </div>${s.note ? `<div class="gr-note">${esc(s.note)}</div>` : ""}`).join("")}</div>`;
  }).join("");

  main.innerHTML = `
  <div class="gr">
    <header class="gr-hero">
      <div class="gr-eyebrow mono">The grind · since ${esc(keyOf(first))}</div>
      <div class="gr-total mono"><span id="gr-n">0.0</span><em>hours</em></div>
      <div class="gr-sub">${S.length} sessions · ${days.length} days · ${edges} live edges</div>
      <div class="gr-tag">Edge isn't found. It's ground out.</div>
    </header>

    <div class="gr-stats">
      <div class="gr-stat"><b class="mono">${longest.hours.toFixed(1)}</b><i>longest session · ${esc(short(longest.date))}</i></div>
      <div class="gr-stat"><b class="mono">${edges ? (total / edges).toFixed(1) : "—"}</b><i>hours per edge</i></div>
      <div class="gr-stat"><b class="mono">${Math.round(darkPct)}%</b><i>after dark · 22:00–06:00</i></div>
      <div class="gr-stat"><b class="mono">${best}</b><i>best streak · days in a row</i></div>
    </div>

    <section class="gr-sec">
      <h2>The calendar</h2>
      <div class="gr-cal" id="gr-cal">${cells.join("")}</div>
      <div class="gr-cal-foot">
        <span class="gr-cal-tip mono" id="gr-tip">hover a day</span>
        <span class="gr-legend mono">less ${[1, 2, 3, 4].map((l) => `<i class="gr-c l${l}"></i>`).join("")} more</span>
      </div>
    </section>

    <section class="gr-sec">
      <h2>The log</h2>
      <div class="gr-log">${log}</div>
    </section>

    <div class="gr-foot mono">Updated ${esc(keyOf(last))}.</div>
  </div>`;

  const nEl = main.querySelector("#gr-n");
  let raf = 0;
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) nEl.textContent = total.toFixed(1);
  else {
    const t0 = performance.now();
    const step = (t) => { const p = Math.min(1, (t - t0) / 1200); nEl.textContent = (total * (1 - Math.pow(1 - p, 3))).toFixed(1); if (p < 1) raf = requestAnimationFrame(step); };
    raf = requestAnimationFrame(step);
  }

  const cal = main.querySelector("#gr-cal"), tip = main.querySelector("#gr-tip");
  const show = (e) => { const c = e.target.closest(".gr-c[data-t]"); if (c) tip.textContent = c.dataset.t; };
  cal.addEventListener("mouseover", show);
  cal.addEventListener("click", show);
  return () => cancelAnimationFrame(raf);
}
