// Creative Lab (local only): 12 original time-based theories, their rules, nulls and the results of the one big run.
import { api } from "../api.js";
import { esc } from "../util.js";
import { state } from "../state.js";
import { IDEAS, FAMILIES, PROTOCOL } from "../creative/theories.js";

const n2 = (v, d = 2) => (v == null || Number.isNaN(v) ? "—" : `${v > 0 ? "+" : ""}${Number(v).toFixed(d)}`);
const cls = (v) => (v == null ? "" : v > 0 ? "pos" : v < 0 ? "neg" : "");

function status(r) {
  if (!r) return { k: "pending", t: "ממתין להרצה" };
  if (r.alive) return { k: "alive", t: "חיה" };
  if (!r.chosen) return { k: "dead", t: "מעט מדי עסקאות" };
  return { k: "dead", t: "לא עברה" };
}

function bars(years) {
  const ys = (years || []).filter((y) => y[2] != null);
  if (!ys.length) return "";
  const W = 300, H = 74, pad = 4, max = Math.max(...ys.map((y) => Math.abs(y[2])), 1), bw = (W - pad * 2) / ys.length;
  const mid = H / 2;
  const rects = ys.map((y, i) => {
    const h = Math.max(1, (Math.abs(y[2]) / max) * (mid - 6)), x = pad + i * bw, up = y[2] >= 0;
    return `<rect x="${(x + 1).toFixed(1)}" y="${(up ? mid - h : mid).toFixed(1)}" width="${(bw - 2).toFixed(1)}" height="${h.toFixed(1)}" rx="1.5" class="${up ? "cl-up" : "cl-dn"}${y[0] >= 2020 ? " oos" : ""}"><title>${y[0]}: ${n2(y[2])} bp (${y[1]} עסקאות)</title></rect>`;
  }).join("");
  const split = ys.findIndex((y) => y[0] >= 2020);
  const line = split > 0 ? `<line x1="${pad + split * bw}" x2="${pad + split * bw}" y1="2" y2="${H - 2}" class="cl-split"/>` : "";
  return `<div class="cl-years"><svg viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" role="img" aria-label="תוצאה לפי שנה">${line}<line x1="0" x2="${W}" y1="${mid}" y2="${mid}" class="cl-axis"/>${rects}</svg>
    <div class="cl-years-lbl"><span dir="rtl">${ys[0][0]}–2019 · בחירה</span><span dir="rtl">שיפוט · 2020–${ys[ys.length - 1][0]}</span></div></div>`;
}

function card(idea, r) {
  const s = status(r), c = r?.chosen;
  const nullT = r ? r.nulls.map((x) => x.chosen_oos_t).filter((x) => x != null) : [];
  const nums = c ? `
    <div class="cl-nums">
      <div><small>בחירה 2012-19</small><b class="${cls(c.is_bps)}">${n2(c.is_bps)} bp</b><span>t ${n2(c.is_t)} · ${c.n_is} עסקאות</span></div>
      <div><small>שיפוט 2020-26</small><b class="${cls(c.oos_bps)}">${n2(c.oos_bps)} bp</b><span>t ${n2(c.oos_t)} · ${c.n_oos} עסקאות</span></div>
      <div><small>נאל הכי טוב</small><b>${nullT.length ? `t ${n2(Math.max(...nullT))}` : "—"}</b><span>${nullT.length} ריצות</span></div>
    </div>
    <div class="cl-chosen">הגדרה שנבחרה: <code>${esc(c.key.join(" / "))}</code> · ${c.dir === "follow" ? "ללכת עם" : "נגד (פייד)"}</div>
    ${bars(c.years)}` : r ? `<div class="cl-empty">אין הגדרה עם 100 עסקאות ב-2012-19.</div>` : `<div class="cl-empty">עוד לא רץ. <code>python creative\\crazy_lab.py</code></div>`;
  const table = r ? `<details class="cl-more"><summary>כל ${r.combos.length} ההגדרות</summary><div class="tb-tablewrap"><table class="tb-table cl-table">
      <thead><tr><th>הגדרה</th><th>כיוון</th><th>n</th><th>bp</th><th>t</th><th>n</th><th>bp</th><th>t</th></tr>
      <tr class="cl-sub"><th></th><th></th><th colspan="3">2012-19</th><th colspan="3">2020-26</th></tr></thead><tbody>
      ${[...r.combos].sort((a, b) => (b.is_t ?? -99) - (a.is_t ?? -99)).map((x) => `<tr class="${c && x.key.join() === c.key.join() ? "on" : ""}"><td><code>${esc(x.key.join(" / "))}</code></td><td>${x.dir === "follow" ? "עם" : "נגד"}</td>
        <td class="num">${x.n_is}</td><td class="num ${cls(x.is_bps)}">${n2(x.is_bps)}</td><td class="num">${n2(x.is_t)}</td>
        <td class="num">${x.n_oos}</td><td class="num ${cls(x.oos_bps)}">${n2(x.oos_bps)}</td><td class="num">${n2(x.oos_t)}</td></tr>`).join("")}
      </tbody></table></div></details>` : "";
  return `<article class="card cl-card cl-${s.k}" data-s="${s.k}" data-f="${idea.family}">
    <div class="card-body">
      <div class="cl-head"><span class="cl-id">${esc(idea.id)}</span><span class="pill cl-pill-${s.k}">${s.t}</span></div>
      <h3>${esc(idea.name)}</h3>
      <p class="th-idea">${esc(idea.idea)}</p>
      ${nums}
      <details class="cl-more"><summary>החוק והנאל</summary><dl class="th-rules"><dt>חוק</dt><dd>${esc(idea.rule)}</dd><dt>נאל</dt><dd>${esc(idea.null)}</dd></dl></details>
      ${table}
      <div class="th-foot"><span>${esc(FAMILIES[idea.family])}</span>${r ? `<span>${r.seconds}s</span>` : ""}</div>
    </div></article>`;
}

export default async function creative(main) {
  let res = {};
  try { res = await api.creative(); } catch { res = {}; }
  const by = Object.fromEntries((res.theories || []).map((t) => [t.id, t]));
  const ran = Object.keys(by).length, alive = Object.values(by).filter((t) => t.alive).length;
  const best = Object.values(by).filter((t) => t.chosen?.oos_t != null).sort((a, b) => b.chosen.oos_t - a.chosen.oos_t)[0];
  main.innerHTML = `
  <div class="page wide tb cl" dir="rtl">
    <div class="page-head fade-in"><div><h1>Creative Lab</h1><p>סבב 1: 12 תאוריות מבוססות זמן שלא קיבלנו מאף אחד. סבב 2: ${IDEAS.filter((i) => i.round === 2).length} שאלות על המשפחה היחידה ששרדה. הכל נכתב לפני ההרצה, כל אחת מול נאל משלה. מקומי בלבד.</p></div></div>
    <div class="tb-kpis fade-in d1">
      <div class="tb-kpi"><b>${IDEAS.length}</b><span>תאוריות</span><small>סבב 1 + סבב 2</small></div>
      <div class="tb-kpi"><b>${ran}</b><span>רצו</span><small>${res.updated ? `עודכן ${esc(res.updated)}` : "עוד לא רץ"}</small></div>
      <div class="tb-kpi"><b class="${alive ? "cl-alive-n" : ""}">${alive}</b><span>חיות</span><small>עברו בחירה + שיפוט + נאל</small></div>
      <div class="tb-kpi"><b>${best ? `t ${n2(best.chosen.oos_t)}` : "—"}</b><span>הכי חזקה ב-2020-26</span><small>${best ? esc(best.id) : "—"}</small></div>
    </div>
    <div class="tb-grid2 fade-in d1" style="margin-bottom:20px">
      <section class="card"><div class="card-head"><span class="card-title">חוקי המשחק</span></div><div class="card-body"><ol class="th-list">${PROTOCOL.map((p) => `<li>${esc(p)}</li>`).join("")}</ol></div></section>
      <section class="card"><div class="card-head"><span class="card-title">הרצה</span></div><div class="card-body cl-run">
        <p>הכל במחשב שלך, פקודה אחת בכל שורה (10-40 דק', 20 נאלים לכל תאוריה):</p>
        <pre dir="ltr">cd C:\\Users\\User\\bigbrands\\trading-bot\\research
git pull
python creative\\test_crazy_lab.py
python creative\\crazy_lab.py --round 2</pre>
        <p class="cl-note">${res.nulls ? `ריצה אחרונה: ${res.sessions} ימי מסחר · ${res.nulls} נאלים לכל תאוריה · עמלה ${res.cost_pt} נק'` : "אחרי ההרצה הדף מתעדכן לבד (רענון)."}</p>
      </div></section>
    </div>
    <div class="th-chips"><button class="chip on" data-k="">הכל</button><button class="chip" data-k="alive">חיות</button><button class="chip" data-k="dead">לא עברו</button><button class="chip" data-k="pending">ממתינות</button>
      ${Object.entries(FAMILIES).map(([k, v]) => `<button class="chip" data-fam="${k}">${esc(v)}</button>`).join("")}</div>
    <div class="th-grid cl-grid">${IDEAS.map((i) => card(i, by[i.id])).join("")}</div>
  </div>`;
  main.querySelectorAll(".chip").forEach((b) => b.addEventListener("click", () => {
    main.querySelectorAll(".chip").forEach((x) => x.classList.toggle("on", x === b));
    main.querySelectorAll(".cl-card").forEach((c) => { c.hidden = (b.dataset.k && c.dataset.s !== b.dataset.k) || (b.dataset.fam && c.dataset.f !== b.dataset.fam); });
  }));
  state.context = `Creative Lab: 12 original time-based theories (research/creative/crazy_lab.py). Ran ${ran}, alive ${alive}.`;
}
