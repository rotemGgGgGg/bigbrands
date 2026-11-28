// Theory Board (local only): the research summary, the OTE candidate with a real trade, the journey, and every idea.
import { esc } from "../util.js";
import { state } from "../state.js";
import { THEORIES, RULES, DEFS, chart } from "../theories/content.js";
import { KPIS, BOTTOM_LINE, OPEN, JOURNEY, OTE, RESULTS, NOT_RUN } from "../theories/findings.js";
import { tradeChart, tradeStory, yearBars, hourBars } from "../theories/tradechart.js";

const tag = (t) => `<span class="tb-tag ${t === "ודאי" ? "sure" : t === "סביר" ? "likely" : "guess"}">${t}</span>`;
const sgn = (v, d = 3) => `${v > 0 ? "+" : ""}${v.toFixed(d)}`;

// schematic OTE trade (shown until ote_example.py has exported real trades)
const OTE_SCHEMA = { c: [42, 40, 44, 49, 55, 61, 66, 70, 67, 62, 57, 52, 49.5, 53, 58, 64, 70, 76, 80.5], x: { 1: [43.2, 38.8], 7: [71.2, 64.8], 12: [53.2, 48.2] },
  z: [{ a: 45.6, b: 51.1, k: "fvg", l: "OTE 0.62–0.79", f: 7 }], h: [{ y: 71.2, l: "B" }, { y: 38.8, l: "A" }],
  p: { i: 12, e: 48.4, s: 38.3, t: 79.9 }, ann: [{ i: 1, y: 36, l: "A" }, { i: 7, y: 74, l: "B" }] };

export default async function theories(main) {
  let examples = [];
  try { examples = (await import("../theories/ote_examples.js")).default || []; } catch { /* not generated yet */ }
  const fams = [...new Set(THEORIES.map((t) => t.family))].filter((f) => f !== "Blue touch");
  const failed = Object.keys(RESULTS).length;
  main.innerHTML = `
  <div class="page wide tb" dir="rtl">
    <div class="page-head fade-in"><div><h1>Theory Board</h1><p>כל מה שבדקנו על AVP ו-ICT, מה נכשל, ומה שרד. נכתב לפני ההרצות, עודכן אחריהן.</p></div></div>

    <div class="tb-kpis fade-in d1">${KPIS.map(([v, l, s]) => `<div class="tb-kpi"><b>${v}</b><span>${l}</span><small>${s}</small></div>`).join("")}</div>

    <section class="card tb-sec fade-in d1"><div class="card-head"><span class="card-title">השורה התחתונה</span></div>
      <div class="card-body"><ul class="tb-bl">${BOTTOM_LINE.map((b) => `<li>${tag(b.tag)}<span>${esc(b.text)}</span></li>`).join("")}</ul></div></section>
    <section class="card tb-sec fade-in d1"><div class="card-head"><span class="card-title">מה נשאר פתוח · הצעדים הבאים</span></div>
      <div class="card-body"><ul class="tb-bl">${OPEN.map((b) => `<li>${tag(b.tag)}<span>${esc(b.text)}</span></li>`).join("")}</ul></div></section>

    <section class="tb-cand fade-in d2">
      <div class="tb-cand-head"><span class="pill dead">נפסל אחרי בדיקת קוד</span><h2>OTE בשעות ניו יורק</h2>
        <div class="tb-next" style="border-color:rgba(231,71,71,.35);margin:10px 0"><b>שימו לב</b><span>${esc(OTE.status)}</span></div>
        <p>כניסה בתיקון של 0.705 בתוך תנועה של לפחות 0.25%, בכיוון התנועה. ~30% הצלחה, מנצחת ≈ 3.3R.</p></div>
      <div class="tb-grid1">
        <div class="card"><div class="card-head"><span class="card-title">החוקים (נעולים)</span></div><div class="card-body">
          <dl class="th-rules">${OTE.rules.map(([k, v]) => `<dt>${k}</dt><dd>${esc(v)}</dd>`).join("")}</dl></div></div>
        <div class="card"><div class="card-head"><span class="card-title">התוצאות · פוזיציה אחת בכל רגע</span><span class="card-sub">2020–23 בחירה · 2024–26 שיפוט</span></div>
          <div class="card-body tb-tablewrap"><table class="tb-table">
            <thead><tr><th>חלון</th><th>יעד</th><th colspan="4">2020–23</th><th colspan="4">2024–26</th></tr>
              <tr class="sub"><th></th><th></th><th>ליום</th><th>הצלחה</th><th>R</th><th>t</th><th>ליום</th><th>הצלחה</th><th>R</th><th>t</th></tr></thead>
            <tbody>${OTE.table.map((r) => `<tr class="${r.best ? "best" : ""}"><td>${r.win}</td><td>${r.tgt}</td>${[...r.a, ...r.b].map((v, i) => `<td class="num ${i % 4 === 2 ? (v > 0 ? "pos-g" : "neg") : ""}">${i % 4 === 1 ? v.toFixed(1) + "%" : i % 4 === 2 ? sgn(v) : v.toFixed(i % 4 === 3 ? 2 : 1)}</td>`).join("")}</tr>`).join("")}</tbody>
          </table><p class="tb-note">מילוי רק אם המחיר עבר את הכניסה ב-2 טיקים · עמלה נק' לעסקה · t מחושב על סכום יומי.</p></div></div>
      </div>

      <div class="card tb-sec"><div class="card-head"><span class="card-title">דוגמת עסקה ${examples.length ? "· אמיתית, מהנתונים שלך" : "· סכמטית"}</span>
        ${examples.length ? `<div class="right"><span class="card-sub">גרף ${examples[0].tf} דק' · NQ</span></div>` : ""}</div>
        <div class="card-body">${examples.length ? examples.map(exampleBlock).join("") : schematicBlock()}</div></div>

      <div class="tb-grid2">
        <div class="card"><div class="card-head"><span class="card-title">R ליום לפי שעה</span><span class="card-sub">לבן 2020–23 · ירוק 2024–26</span></div>
          <div class="card-body">${hourBars(OTE.hours)}<p class="tb-note">בלילה וב-London אין כלום. כל היתרון בשעות ניו יורק — לכן החלון 09:30–15:45.</p></div></div>
        <div class="card"><div class="card-head"><span class="card-title">סך R לפי שנה</span><span class="card-sub">NY AM · יעד ‎−0.27</span></div>
          <div class="card-body">${yearBars(OTE.years)}<p class="tb-note">5 שנים חיוביות מ-7. 2023 הייתה שנה רעה: ‎−137R.</p></div></div>
      </div>

      <div class="card tb-sec"><div class="card-head"><span class="card-title">למה זה עוד לא אסטרטגיה</span></div>
        <div class="card-body"><ul class="tb-bl">${OTE.risks.map((b) => `<li>${tag(b.tag)}<span>${esc(b.text)}</span></li>`).join("")}</ul>
        <div class="tb-next"><b>הצעד הבא</b><span>אותם חוקים בדיוק על ES ו-YM (2020–26) ← אם עובר: מסחר על נייר ב-MNQ חודשיים ← רק אז כסף.</span></div></div></div>
    </section>

    <section class="card tb-sec fade-in d2"><div class="card-head"><span class="card-title">המסע · מה נבדק ומה יצא</span></div>
      <div class="card-body"><ol class="tb-journey">${JOURNEY.map((j, i) => `<li class="${j.ok === true ? "ok" : j.ok === false ? "no" : "mid"}"><span class="n">${i + 1}</span>
        <div><b>${esc(j.step)}</b><p>${esc(j.what)}</p><em>${esc(j.res)}</em></div></li>`).join("")}</ol></div></section>

    <div class="page-head" style="margin-top:36px"><div><h2 class="tb-h2">34 הרעיונות</h2><p>${failed} נבדקו ונכשלו · ${Object.keys(NOT_RUN).length} לא הורצו או לא יכלו לייצר עסקאות · 0 עברו.</p></div></div>
    <div class="grid" style="grid-template-columns:repeat(auto-fit,minmax(320px,1fr));margin-bottom:20px">
      <div class="card"><div class="card-head"><span class="card-title">חוקי המשחק</span></div><div class="card-body"><ol class="th-list">${RULES.map((r) => `<li>${esc(r)}</li>`).join("")}</ol></div></div>
      <div class="card"><div class="card-head"><span class="card-title">מילון</span></div><div class="card-body"><dl class="th-defs">${DEFS.map(([k, v]) => `<dt>${esc(k)}</dt><dd>${esc(v)}</dd>`).join("")}</dl></div></div>
    </div>
    <div class="th-chips"><button class="chip on" data-f="">הכל</button><button class="chip" data-f="blue">נגיעה בכחול</button>${fams.map((f) => `<button class="chip" data-f="${esc(f)}">${esc(f)}</button>`).join("")}</div>
    <div class="th-grid" id="thg">${THEORIES.map(card).join("")}</div>
  </div>`;
  main.querySelectorAll(".chip").forEach((b) => b.addEventListener("click", () => {
    main.querySelectorAll(".chip").forEach((x) => x.classList.toggle("on", x === b));
    main.querySelectorAll(".th-card").forEach((c) => { const f = b.dataset.f; c.hidden = !!f && (f === "blue" ? c.dataset.blue !== "1" : c.dataset.f !== f); });
  }));
  state.context = "Theory Board: research summary. AVP zones add nothing; 0/32 ideas passed; OTE in NY hours (NQ, 2020-26) is the one candidate, pending ES/YM holdout.";
}

function exampleBlock(ex) {
  return `<div class="tb-ex"><div class="tb-ex-head"><span class="pill ${ex.r > 0 ? "tb-pass" : "dead"}">${ex.r > 0 ? "עסקה מנצחת" : "עסקה מפסידה"}</span>
      <b>${ex.date}</b><span class="muted">${ex.dir === 1 ? "לונג" : "שורט"} · ${ex.r > 0 ? "+" : ""}${ex.r.toFixed(2)}R</span></div>
    <div class="th-chart">${tradeChart(ex)}</div>
    <ol class="tb-story">${tradeStory(ex).map(([t, s]) => `<li><span class="t">${t || "&nbsp;"}</span><span>${esc(s)}</span></li>`).join("")}</ol></div>`;
}

function schematicBlock() {
  return `<div class="th-chart">${chart(OTE_SCHEMA)}</div>
    <ol class="tb-story">
      <li><span class="t">1</span><span>תנועה מ-A ל-B של לפחות 0.25% מהמחיר.</span></li>
      <li><span class="t">2</span><span>המחיר מתקן. כשהוא עובר את 0.705 ב-2 טיקים — כניסה בכיוון התנועה.</span></li>
      <li><span class="t">3</span><span>סטופ מעבר ל-A, יעד B + 27%. בערך 3R.</span></li></ol>
    <div class="tb-next"><b>רוצה עסקה אמיתית?</b><span>ב-cmd: <code>python dfr\\ote_example.py</code> מתוך התיקייה research, ואז רענן את הדף. הסקריפט מוציא עסקה מנצחת ועסקה מפסידה אמיתיות מ-2025–26.</span></div>`;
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
      <dl class="th-rules"><dt>כניסה</dt><dd>${esc(t.entry)}</dd><dt>סטופ</dt><dd>${esc(t.stop)}</dd><dt>יעד</dt><dd>${esc(t.target)}</dd><dt>מה יהרוג</dt><dd>${esc(t.kill)}</dd></dl>
      <div class="th-foot"><span>${esc(t.family)}</span><span>נתונים: ${esc(t.data)}</span></div>
    </div>
  </article>`;
};
