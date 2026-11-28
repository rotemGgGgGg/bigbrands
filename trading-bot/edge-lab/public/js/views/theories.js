// Theory Board (local only): pre-registered high-R:R ideas with schematic charts, before any backtest is run.
import { esc } from "../util.js";
import { state } from "../state.js";
import { THEORIES, RULES, DEFS, chart } from "../theories/content.js";

export default async function theories(main) {
  const fams = [...new Set(THEORIES.map((t) => t.family))].filter((f) => f !== "Blue touch");
  main.innerHTML = `
  <div class="page wide" dir="rtl">
    <div class="page-head fade-in"><div><h1>Theory Board</h1><p>${THEORIES.length} רעיונות High R:R, מהם ${THEORIES.filter((t) => t.blue).length} שמתחילים בנגיעה בכחול. נכתבו לפני ההרצה — אף אחד עוד לא נבדק.</p></div></div>
    <div class="grid fade-in d1" style="grid-template-columns:repeat(auto-fit,minmax(320px,1fr));margin-bottom:20px">
      <div class="card"><div class="card-head"><span class="card-title">חוקי המשחק</span></div><div class="card-body"><ol class="th-list">${RULES.map((r) => `<li>${esc(r)}</li>`).join("")}</ol></div></div>
      <div class="card"><div class="card-head"><span class="card-title">מילון</span></div><div class="card-body"><dl class="th-defs">${DEFS.map(([k, v]) => `<dt>${esc(k)}</dt><dd>${esc(v)}</dd>`).join("")}</dl></div></div>
    </div>
    <div class="th-chips fade-in d1"><button class="chip on" data-f="">הכל</button><button class="chip" data-f="blue">נגיעה בכחול</button>${fams.map((f) => `<button class="chip" data-f="${esc(f)}">${esc(f)}</button>`).join("")}</div>
    <div class="th-grid fade-in d2" id="thg">${THEORIES.map(card).join("")}</div>
  </div>`;
  main.querySelectorAll(".chip").forEach((b) => b.addEventListener("click", () => {
    main.querySelectorAll(".chip").forEach((x) => x.classList.toggle("on", x === b));
    main.querySelectorAll(".th-card").forEach((c) => { const f = b.dataset.f; c.hidden = !!f && (f === "blue" ? c.dataset.blue !== "1" : c.dataset.f !== f); });
  }));
  state.context = "Theory Board: 34 pre-registered high R:R ideas (ICT concepts x allo's blue zones), not run yet.";
}

const card = (t) => `
  <article class="card th-card" data-f="${esc(t.family)}" data-blue="${t.blue ? 1 : 0}">
    <div class="card-head"><span class="kbd">${t.id}</span><span class="card-title">${esc(t.name)}</span>
      <div class="right">${t.blue ? `<span class="pill th-blue">נגיעה בכחול</span>` : ""}<span class="pill draft">רעיון · לא הורץ</span></div></div>
    <div class="card-body">
      <div class="th-chart">${chart(t.d)}</div>
      <p class="th-idea">${esc(t.idea)}</p>
      <dl class="th-rules"><dt>כניסה</dt><dd>${esc(t.entry)}</dd><dt>סטופ</dt><dd>${esc(t.stop)}</dd><dt>יעד</dt><dd>${esc(t.target)}</dd><dt>מה יהרוג</dt><dd>${esc(t.kill)}</dd></dl>
      <div class="th-foot"><span>${esc(t.family)}</span><span>נתונים: ${esc(t.data)}</span></div>
    </div>
  </article>`;
