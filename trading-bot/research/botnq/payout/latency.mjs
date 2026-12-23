// The frozen +4 / 60 pick with delayed fills (latency.py), through the same account simulation. Nothing is chosen here.
import fs from "node:fs"; import { loadRules, loadData, report, boot } from "./sim.mjs";
const P = JSON.parse(fs.readFileSync(new URL("./picks.json", import.meta.url))), RU = loadRules();
for (const dl of [0, 10, 20, 50, 100, 250, 500, 1000]) {
  const W = loadData(`lat${dl}`);
  for (const prof of Object.keys(RU)) {
    const p = P.picks_his[prof], r = report(W, RU[prof], "bot", p), b = boot(W, RU[prof], p, 200);
    console.log(`${String(dl).padStart(4)} ms ${prof.padEnd(8)} pass ${(r.pass * 100).toFixed(0)}% | first payout ${(r.first * 100).toFixed(0)}% | paid per account $${r.payMean.toFixed(0)} | net a month $${r.net.toFixed(0)} | reshuffled $${b.lo.toFixed(0)} to $${b.hi.toFixed(0)}, above zero ${(b.pos * 100).toFixed(0)}% | worst run ${r.worst}`);
  }
}
