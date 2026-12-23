"""The cents of his results: net = gross - fees. MNQ gross is a multiple of $0.50 (NQ: $5), so fees mod $0.50 are known for each day.
    python botnq/cents.py -> botnq/cents.md"""
import os, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); OUT = []
def say(s=""): print(s); OUT.append(s)
D = {"24.11": 52556, "25.11": 29056, "30.11": 33630, "01.12": 21778, "02.12": 26778}                        # one MFFU account, 2 trades a day
bal = np.cumsum(list(D.values())); say(f"MFFU balances shown 525.56 816.12 1152.42 1370.20 1637.98 | sum of the days {', '.join(f'{b/100:.2f}' for b in bal)} -> all five are the same account")
say("No cents at all (gross shown, or no fee): 246.00 124.50 394.00 640.00 (150K), 224.50 and 271.50 (2.12). They say nothing about fees.")
res = {k: (-v) % 50 for k, v in D.items()}; say(f"fees mod 50 cents: {res}")
say("Same contracts every day at one fee -> the same remainder every day. There are 3 different ones, so the total contracts were NOT the same on all five days (MNQ only, one fee).")
def Ns(r, x, top=200): return [n for n in range(1, top + 1) if n * r % 50 == x]                               # r = round-trip fee per MNQ, cents
ok = [r for r in range(20, 301) if all(Ns(r, x) for x in res.values())]
say(f"\nround-trip fees from $0.20 to $3.00 that can give all five days: {len(ok)} of 281; ruled out e.g. " + ", ".join(f"${r/100:.2f}" for r in (50, 100, 190) if r not in ok))
say("contracts repeat every 25 (total of the day's trades), so the cents alone give N only mod 25:")
for r, nm in ((134, "published for MNQ at Topstep"), (188, "NinjaTrader's MES example"), (78, "2 x $0.39 commission only"), (152, "2 x (0.39 + 0.37)"), (156, "2 x (0.39 + 0.37 + 0.02)")):
    say(f"   ${r/100:.2f} ({nm}): " + (" | ".join(f"{k} N = {Ns(r, x, 75)}" for k, x in res.items()) if r in ok else "impossible"))
def best(R):                                                       # one target (points) for all days: worst relative miss of N, over all fees and targets
    b = (9, 0, 0)
    for r in ok:
        c = [np.array(Ns(r, x, 160)) for x in R.values()]
        for tp in np.arange(2.5, 15.01, .1):
            m = max(np.min(np.abs((D[k] / 100 + n * r / 100) / (2 * tp) / n - 1)) for (k, _), n in zip(R.items(), c)); b = min(b, (m, r, tp))
    return b
b = best(res); rng = np.random.default_rng(1); f = [best({k: int(2 * rng.integers(0, 25)) for k in D})[0] for _ in range(12)]
say(f"\none fee + one target for all days: best worst-day miss {b[0]:.1%} (fee ${b[1]/100:.2f}, target {b[2]:.1f}); random cents reach {np.median(f):.1%} (best {min(f):.1%}) -> " + ("informative" if b[0] < min(f) else "no information: random cents fit as well"))
open(os.path.join(H, "cents.md"), "w").write("\n".join(OUT) + "\n")
say("\n## NQ + MNQ mix: fee = a x r_NQ + b x r_MNQ (a, b = the day's contract totals); 16.12 (-3,515.18) adds a fee of 18 mod 50")
R2 = {**res, "16.12": 351518 % 50}
say("a constant mix also leaves a constant remainder, so the mix (or the size) still changed between days")
for rn, rm, nm in ((428, 134, "Topstep"), (350, 100, "Lucid, commission only"), (500, 50, "TPT")):
    c = {k: [(a, b) for a in range(0, 9) for b in range(0, 61) if a + b and (a * rn + b * rm) % 50 == x] for k, x in R2.items()}
    say(f"   NQ ${rn/100:.2f} + MNQ ${rm/100:.2f} ({nm}): solutions a day (of 548 mixes) " + ", ".join(f"{k} {len(v)}" for k, v in c.items()))
open(os.path.join(H, "cents.md"), "w").write("\n".join(OUT) + "\n")
