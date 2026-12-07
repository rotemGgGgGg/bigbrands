// Home: the clean screen after "Open workspace" - one line of numbers and one bar to pick where to go.
import { icon, logo } from "../icons.js";
import { api } from "../api.js";
import { state } from "../state.js";

const DEST = [
  ["flow", "Flow", "compare", "the live order-flow chart"],
  ["algo", "The Algo", "gauge", "the book, live numbers"],
  ["journal", "Journal", "edit", "your trading days"],
  ["strategies", "Strategies", "strategies", "every strategy and its card"],
  ["portfolio", "Portfolio", "layers", "mix the legs"],
  ["montecarlo", "Monte Carlo", "dice", "simulate the future"],
  ["graveyard", "Graveyard", "grave", "what died and why"],
  ["learn", "Learn", "book", "the lessons"],
  ["research/new", "Ask", "sparkle", "talk to the research agent"],
];

export default async function home(main) {
  let s = null; try { const r = await fetch("data/algo3.json"), A = r.ok ? await r.json() : null, last = Object.entries(A?.periods || {}).pop(); s = A?.stats ? { sh: A.stats.sharpe, yp: `${A.stats.years_up}/${A.stats.years}`, pk: last?.[0], pv: last?.[1] } : null; } catch { s = null; }
  main.innerHTML = `
  <div class="hm">
    <div class="hm-mark">${logo(88)}</div>
    <h1>Where to?</h1>
    ${s ? `<div class="hm-line mono"><span><b>${s.sh == null ? "-" : s.sh.toFixed(2)}</b> Sharpe</span><i></i><span><b>${s.yp}</b> years up</span>${s.pk ? `<i></i><span><b>${s.pv == null ? "-" : s.pv.toFixed(2)}</b> Sharpe ${s.pk.replace("-", "–")}</span>` : ""}</div>` : ""}
    <nav class="hm-bar" role="tablist" aria-label="Choose a page">
      ${DEST.map(([r, l, ic, sub], j) => `<a class="hm-opt${j === 0 ? " on" : ""}" role="tab" href="#${r}" data-sub="${sub}">${icon(ic, 18)}<span>${l}</span></a>`).join("")}
    </nav>
    <div class="hm-sub" id="hm-sub">${DEST[0][3]}</div>
    <div class="hm-keys mono">← → to choose · enter to open</div>
  </div>`;
  const opts = [...main.querySelectorAll(".hm-opt")]; let k = 0;
  const pick = (j) => { k = (j + opts.length) % opts.length; opts.forEach((o, i) => o.classList.toggle("on", i === k)); main.querySelector("#hm-sub").textContent = opts[k].dataset.sub; };
  opts.forEach((o, j) => o.addEventListener("mouseenter", () => pick(j)));
  const key = (e) => {
    if (e.target.closest("input, textarea")) return;
    if (e.key === "ArrowRight") pick(k + 1); else if (e.key === "ArrowLeft") pick(k - 1); else if (e.key === "Enter") location.hash = opts[k].getAttribute("href");
  };
  addEventListener("keydown", key);
  state.context = "Home launcher.";
  return () => removeEventListener("keydown", key);
}
