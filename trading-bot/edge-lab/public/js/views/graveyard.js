// Graveyard: every rejected strategy and rejected experiment, with the reason and the numbers that killed it.
import { api } from "../api.js";
import { $, esc, fmt, signCls, skeleton, emptyState, debounce } from "../util.js";
import { icon } from "../icons.js";
import { marketIcons, parseMarket, assetIcon } from "../markets.js";

export default async function graveyard(main) {
  main.innerHTML = skeleton([60, 400]);
  const [strats, exps] = await Promise.all([api.strategies(), api.experiments()]);
  const dead = strats.filter((s) => s.status === "DEAD"), rej = exps.filter((x) => x.status === "rejected");
  const mk = new Map();
  for (const s of dead) for (const a of parseMarket(s.market)) mk.set(a.key, { ...a, n: (mk.get(a.key)?.n || 0) + 1 });
  const chips = [...mk.values()].sort((a, b) => b.n - a.n);
  main.innerHTML = `
  <div class="page wide">
    <div class="page-head fade-in"><div><h1>Graveyard</h1><p>${dead.length} strategies and ${rej.length} experiments were tested, priced, compared to random, and buried.</p></div>
      <div class="actions"><div class="search" style="width:260px"><label class="sr-only" for="gq">Search the graveyard</label>${icon("search", 14)}<input id="gq" class="input" placeholder="Search…"></div></div></div>
    <div class="gy-filter fade-in d1" role="group" aria-label="Filter by market">
      <button class="gy-chip on" data-mk="">All <b>${dead.length + rej.length}</b></button>
      ${chips.map((c) => `<button class="gy-chip" data-mk="${esc(c.key)}"><span class="mk-stack" style="--mk:16px">${assetIcon(c, 16)}</span>${esc(c.label)} <b>${c.n}</b></button>`).join("")}
    </div>
    <div class="grave-grid fade-in d1" id="gg"></div>
  </div>`;
  let mkSel = "";
  const stat = (k, v, cls = "") => `<span class="gs"><i>${k}</i><b class="${cls}">${v}</b></span>`;
  const paint = (q = "") => {
    const card = (s) => `<a class="grave" href="#strategies/${s.id}">
      <div class="grave-top"><span class="grave-mark" aria-hidden="true">${icon("grave", 16)}</span>
        <div class="grave-title"><h4>${esc(s.name)}</h4><span>${esc(s.family)}</span></div>${marketIcons(s.market, 22)}</div>
      <p class="grave-rule">${esc(s.rule)}</p>
      <div class="reason"><span>Cause of death</span>${esc(s.note)}</div>
      <div class="foot">${s.hasTrades ? stat("2020–26", fmt.rr(s.oosAvg, 3), signCls(s.oosAvg)) + stat("Trades", fmt.n(s.n)) : ""}${stat("p vs random", esc(s.pRandom ?? "—"))}${s.rr ? stat("R:R", "1:" + s.rr) : ""}<span class="gs-mk">${esc(s.market)}</span></div></a>`;
    const ecard = (x) => `<a class="grave" href="#experiments/${x.id}">
      <div class="grave-top"><span class="grave-mark exp" aria-hidden="true">${icon("flask", 16)}</span>
        <div class="grave-title"><h4>${esc(x.name)}</h4><span>experiment${x.baseName ? ` · from ${esc(x.baseName)}` : ""}</span></div></div>
      <p class="grave-rule">${esc(x.hypothesis || "")}</p>
      <div class="reason"><span>Rejected</span>${esc(x.notes || x.history.at(-1)?.note || "Rejected after review")}</div>
      <div class="foot">${x.result?.metrics?.oos_avg_r != null ? stat("2020–26", fmt.rr(x.result.metrics.oos_avg_r, 3)) : ""}${stat("Date", fmt.date(x.history.at(-1)?.at))}</div></a>`;
    const m = (t) => !q || t.toLowerCase().includes(q);
    const inMk = (s) => !mkSel || parseMarket(s.market).some((a) => a.key === mkSel);
    const html = [...dead.filter((s) => inMk(s) && m(`${s.name} ${s.rule} ${s.note} ${s.family} ${s.market}`)).map(card), ...(mkSel ? [] : rej.filter((x) => m(`${x.name} ${x.hypothesis} ${x.notes}`)).map(ecard))].join("");
    $("#gg", main).innerHTML = html || emptyState(icon("grave"), "Nothing matches", "Try another word.");
  };
  main.querySelectorAll(".gy-chip").forEach((b) => b.addEventListener("click", () => {
    mkSel = b.dataset.mk; main.querySelectorAll(".gy-chip").forEach((x) => x.classList.toggle("on", x === b)); paint($("#gq", main).value.toLowerCase());
  }));
  $("#gq", main).addEventListener("input", debounce((e) => paint(e.target.value.toLowerCase()), 120));
  paint();
}
