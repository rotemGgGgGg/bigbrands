// The frozen +4 / 60 pick with limit-order entries (limit_fill.py), through the same account simulation. Nothing is chosen here.
// mix = the 38-month estimate (12 draws); best / worst = what the 1-minute bars allow; ticks = the tick year.
import fs from "node:fs"; import { loadRules, loadData, report, boot } from "./sim.mjs";
const P = JSON.parse(fs.readFileSync(new URL("./picks.json", import.meta.url))), RU = loadRules(), $ = (x) => x.toFixed(0);
for (const nm of ["mix", "best", "worst", "ticks"]) for (const mode of ["follow", "fade"]) for (const b of [0, 1, 2]) {
  const W = loadData(`lim_${nm}_${mode}_${b}`);
  for (const prof of ["rapid50", "rapid150", "pro50"]) {
    const p = P.picks_his[prof], r = report(W, RU[prof], nm === "mix" ? "random" : "bot", p), q = nm === "ticks" ? boot(W, RU[prof], p, 200) : null;
    const extra = q ? ` | reshuffled $${$(q.lo)} to $${$(q.hi)}, above zero ${$(q.pos * 100)}%` : nm === "mix" ? ` (draws $${$(r.seedMin)} to $${$(r.seedMax)})` : "";
    console.log(`${nm.padEnd(5)} ${mode.padEnd(6)} ${b} ticks ${prof.padEnd(8)} pass ${$(r.pass * 100)}% | first payout ${$(r.first * 100)}% | paid per account $${$(r.payMean)} | net a month $${$(r.net)}${extra} | worst run ${r.worst}`);
  }
}
