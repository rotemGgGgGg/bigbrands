// Theory Board: the 34 pre-registered ICT x zones ideas with their results, plus the short summary and what is still open.
// Everything that was tested and failed (OTE, DFR, 369 bias, allo, AVP zones) is in the Graveyard.
import { esc } from "../util.js";
import { state } from "../state.js";
import { THEORIES, RULES, chart } from "../theories/content.js";
import { KPIS, BOTTOM_LINE, OPEN, RESULTS, NOT_RUN } from "../theories/findings.js";

const tag = (t) => `<span class="tb-tag ${t === "ודאי" ? "sure" : t === "סביר" ? "likely" : "guess"}">${t}</span>`;
const sgn = (v, d = 3) => `${v > 0 ? "+" : ""}${v.toFixed(d)}`;
const list = (xs) => `<ul class="tb-bl">${xs.map((b) => `<li>${tag(b.tag)}<span>${esc(b.text)}</span></li>`).join("")}</ul>`;

export default async function theories(main) {
  const fams = [...new Set(THEORIES.map((t) => t.family))].filter((f) => f !== "Blue touch");
  const failed = Object.keys(RESULTS).length;
  main.innerHTML = `
  <div class="page wide tb" dir="rtl">
    <div class="page-head fade-in"><div><h1>Theory Board</h1><p>34 רעיונות ICT × אזורים, נכתבו לפני ההרצה. ${failed} נבדקו · 0 עברו. כל השאר — ב-<a href="#graveyard">Graveyard</a>.</p></div></div>

    <div class="tb-kpis fade-in d1">${KPIS.map(([v, l, s]) => `<div class="tb-kpi"><b>${v}</b><span>${l}</span><small>${s}</small></div>`).join("")}</div>

    <div class="tb-grid2 fade-in d1" style="margin-bottom:20px">
      <section class="card"><div class="card-head"><span class="card-title">השורה התחתונה</span></div><div class="card-body">${list(BOTTOM_LINE)}</div></section>
      <section class="card"><div class="card-head"><span class="card-title">מה נשאר פתוח</span></div><div class="card-body">${list(OPEN)}</div></section>
    </div>

    <details class="card tb-sec fade-in d2"><summary class="card-head" style="cursor:pointer"><span class="card-title">חוקי המשחק</span></summary>
      <div class="card-body"><ol class="th-list">${RULES.map((r) => `<li>${esc(r)}</li>`).join("")}</ol></div></details>

    <div class="th-chips"><button class="chip on" data-f="">הכל</button><button class="chip" data-f="blue">נגיעה בכחול</button>${fams.map((f) => `<button class="chip" data-f="${esc(f)}">${esc(f)}</button>`).join("")}</div>
    <div class="th-grid" id="thg">${THEORIES.map(card).join("")}</div>
  </div>`;
  main.querySelectorAll(".chip").forEach((b) => b.addEventListener("click", () => {
    main.querySelectorAll(".chip").forEach((x) => x.classList.toggle("on", x === b));
    main.querySelectorAll(".th-card").forEach((c) => { const f = b.dataset.f; c.hidden = !!f && (f === "blue" ? c.dataset.blue !== "1" : c.dataset.f !== f); });
  }));
  state.context = "Theory Board: 34 pre-registered ICT x zone ideas, 0 of 32 passed. OTE, DFR, 369 bias, allo and AVP zones are dead (Graveyard). Alive: Noise Band, RDM. Next: audit them, ES/YM holdout.";
}

const card = (t) => {
  const r = RESULTS[t.id], nr = NOT_RUN[t.id];
  const res = r ? `<div class="th-res"><span>2011–19 <b class="${r[0] > 0 ? "pos-g" : "neg"}">${sgn(r[0])}R</b> t ${r[1].toFixed(2)}</span><span>2020–26 <b class="${r[2] > 0 ? "pos-g" : "neg"}">${sgn(r[2])}R</b> t ${r[3].toFixed(2)}</span></div>`
    : `<div class="th-res"><span>${esc(nr || "")}</span></div>`;
  return `
  <article class="card th-card" data-f="${esc(t.family)}" data-blue="${t.blue ? 1 : 0}">
    <div class="card-head"><span class="kbd">${t.id}</span><span class="card-title">${esc(t.name)}</span>
      <div class="right">${t.blue ? `<span class="pill th-blue">נגיעה בכחול</span>` : ""}<span class="pill ${r ? "dead" : "draft"}">${r ? "נכשל" : "לא נבדק"}</span></div></div>
    <div class="card-body">
      ${res}
      <div class="th-chart">${chart(t.d)}</div>
      <p class="th-idea">${esc(t.idea)}</p>
      <details><summary class="muted" style="cursor:pointer;font-size:12.5px">החוקים</summary>
      <dl class="th-rules"><dt>כניסה</dt><dd>${esc(t.entry)}</dd><dt>סטופ</dt><dd>${esc(t.stop)}</dd><dt>יעד</dt><dd>${esc(t.target)}</dd><dt>מה יהרוג</dt><dd>${esc(t.kill)}</dd></dl></details>
      <div class="th-foot"><span>${esc(t.family)}</span><span>נתונים: ${esc(t.data)}</span></div>
    </div>
  </article>`;
};
