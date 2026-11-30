// Home: the clean screen after "Open workspace" - one line of numbers and one bar to pick where to go.
import { icon, logo } from "../icons.js";
import { api } from "../api.js";
import { state } from "../state.js";

const DEST = [
  ["algo", "The Algo", "gauge", "the book, live numbers"],
  ["strategies", "Strategies", "strategies", "every strategy and its card"],
  ["portfolio", "Portfolio", "layers", "mix the legs"],
  ["montecarlo", "Monte Carlo", "dice", "simulate the future"],
  ["graveyard", "Graveyard", "grave", "what died and why"],
  ["learn", "Learn", "book", "the lessons"],
  ["research/new", "Ask", "sparkle", "talk to the research agent"],
];

export default async function home(main) {
  let s = null; try { const A = await api.algo(); s = A.book?.book?.all ? { sh: A.book.book.all.sharpe, yp: `${A.book.book.all.years_pos}/${A.book.book.all.years}`, c: A.book.corr } : null; } catch { /* numbers optional */ }
  main.innerHTML = `
  <div class="hm">
    <div class="hm-mark">${logo(30)}</div>
    <h1>Where to?</h1>
    ${s ? `<div class="hm-line mono"><span><b>${s.sh.toFixed(2)}</b> Sharpe</span><i></i><span><b>${s.yp}</b> years up</span><i></i><span><b>${s.c.toFixed(2)}</b> correlation</span></div>` : ""}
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
