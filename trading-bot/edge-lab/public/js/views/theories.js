// Theory Board: the 34 pre-registered ICT x zones ideas, as one compact list. A row opens its chart and rules.
// Everything that was tested and failed (OTE, DFR, 369 bias, allo, AVP zones) is in the Graveyard.
import { esc } from "../util.js";
import { state } from "../state.js";
import { THEORIES, chart } from "../theories/content.js";
import { BOTTOM_LINE, RESULTS, NOT_RUN } from "../theories/findings.js";

const sgn = (v, d = 2) => `${v > 0 ? "+" : ""}${v.toFixed(d)}`;

export default async function theories(main) {
  const fams = [...new Set(THEORIES.map((t) => t.family))];
  const tested = Object.keys(RESULTS).length, pos = Object.values(RESULTS).filter((r) => r[2] > 0).length;
  main.innerHTML = `
  <div class="page tb2" dir="rtl">
    <div class="page-head fade-in"><div><h1>Theory Board</h1><p>34 רעיונות ICT × אזורים שנכתבו לפני ההרצה. אף אחד לא עבר.</p></div></div>

    <div class="tb2-kpis fade-in d1">
      <div><b>34</b><span>רעיונות</span></div><div><b>${tested}</b><span>נבדקו</span></div>
      <div><b>${pos}</b><span>חיוביים ב־2020–26</span></div><div><b class="neg">0</b><span>עברו את השערים</span></div>
    </div>

    <p class="tb2-line fade-in d1">${esc(BOTTOM_LINE[0].text)} <a href="#graveyard">Graveyard ←</a></p>

    <div class="tb2-chips fade-in d2"><button class="chip on" data-f="">הכל</button>${fams.map((f) => `<button class="chip" data-f="${esc(f)}">${esc(f)}</button>`).join("")}</div>
    <div class="tb2-list fade-in d2">${THEORIES.map(row).join("")}</div>
  </div>`;
  main.querySelectorAll(".chip").forEach((b) => b.addEventListener("click", () => {
    main.querySelectorAll(".chip").forEach((x) => x.classList.toggle("on", x === b));
    main.querySelectorAll(".tb2-row").forEach((c) => { c.hidden = !!b.dataset.f && c.dataset.f !== b.dataset.f; });
  }));
  state.context = "Theory Board: 34 pre-registered ICT x zone ideas, 0 passed. OTE, DFR, 369 bias, allo and AVP zones are dead (Graveyard).";
}

const row = (t) => {
  const r = RESULTS[t.id], nr = NOT_RUN[t.id];
  const res = r ? `<b class="${r[2] > 0 ? "pos-g" : "neg"}">${sgn(r[2])}R</b>` : `<i>לא נבדק</i>`;
  return `<details class="tb2-row" data-f="${esc(t.family)}">
    <summary><span class="kbd">${t.id}</span><span class="tb2-name">${esc(t.name)}</span><span class="tb2-fam">${esc(t.family)}</span><span class="tb2-res">${res}</span></summary>
    <div class="tb2-body">
      <div class="th-chart">${chart(t.d)}</div>
      <div><p class="th-idea">${esc(t.idea)}</p>
        <dl class="th-rules"><dt>כניסה</dt><dd>${esc(t.entry)}</dd><dt>סטופ</dt><dd>${esc(t.stop)}</dd><dt>יעד</dt><dd>${esc(t.target)}</dd></dl>
        ${r ? `<p class="caption mono" dir="ltr">2011–19 ${sgn(r[0], 3)}R · t ${r[1].toFixed(2)}  |  2020–26 ${sgn(r[2], 3)}R · t ${r[3].toFixed(2)}</p>` : `<p class="caption">${esc(nr || "")}</p>`}</div>
    </div></details>`;
};
