"""ASIA 3 - can the NQ Asia hold (long 18:00 -> 03:00 NY, disaster stop 1.5 x the 20-day Asia range) be TRADED?
Round 60: passed placebo windows / stop plateau / Lucid vs 20 coins, FAILED on ES. Fixed BEFORE the run:
A. YEAR BY YEAR (pts per NQ, win %, t) - how many losing years, and is it all 2020+?
B. EXECUTION: entry 18:00 / 18:01 / 18:05 / 18:15 (the reopen minute is thin) x cost 0.5 / 1.0 / 2.0 / 3.0 pts per NQ
   round trip -> where does t fall under 2? Pass = t >= 2 with entry 18:05 AND cost 2.0.
C. NQ vs ES: long NQ / short ES (dollar-neutral) 18:00 -> 03:00, bp per night. Positive with t >= 2 = the effect is
   NQ beating ES at night (tech), not 'the market rises in Asia'.
D. LUCID PRO + FLEX 1 MNQ with the realistic execution (entry 18:05, cost 2.0 pts) vs 20 coin twins (95th pct).
    python prop\\asia3.py     (~10-20 min) -> prop\\asia3_results.txt
"""
import os, sys, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
import asia_lab as AL, asia2 as A2
J, OUT, say, hold, report = AL.J, AL.OUT, AL.say, AL.hold, AL.report
B03 = J(3, 0)


def run(S, a=0, cost=0.5, side=1, rng=None):
    A = A2.asr_of(S); out = []
    for i in range(21, len(S)):
        sd = side if rng is None else (1 if rng.random() < 0.5 else -1)
        p, w, e = hold(S[i], a, B03, side=sd, stop=1.5 * A[i - 20:i].mean()); out.append((S[i]["d"].year, i, p + 0.5 - cost, w - (cost - 0.5), e))
    return out


if __name__ == "__main__":
    import dfr_zones, propbook as PB, accounts as A
    S = [s for s in dfr_zones.load() if s["d"].year >= 2010]; N = len(S); yr = np.array([s["d"].year for s in S])
    say(f"ASIA 3 - NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} (long 18:00 -> 03:00, stop 1.5x; pts per NQ after cost)\n")
    say("A. YEAR BY YEAR")
    R = run(S); neg = 0
    for y in sorted(set(r[0] for r in R)):
        p = np.array([r[2] for r in R if r[0] == y]); r_ = np.array([r[2] / r[4] for r in R if r[0] == y]); t = r_.mean() / r_.std(ddof=1) * np.sqrt(len(r_)); neg += p.sum() < 0
        say(f"  {y}  n {len(p):3d}  avg {p.mean():+6.2f} pts (MNQ ${2 * p.mean():+6.2f})  year {p.sum():+7.0f} pts  win {100 * np.mean(p > 0):3.0f}%  t {t:+5.2f}")
    say(f"  losing years: {neg}")
    say("\nB. EXECUTION - t by entry minute x cost (pts per NQ round trip)")
    for mm in (0, 1, 5, 15):
        say(f"  entry 18:{mm:02d}  " + " | ".join(f"cost {c}: t {A2.tval(run(S, J(18, mm), c)):+5.2f}" for c in (0.5, 1.0, 2.0, 3.0)))
    tt = A2.tval(run(S, J(18, 5), 2.0)); say(f"  18:05 + cost 2.0: t {tt:+.2f} -> {'PASS' if tt >= 2 else 'FAIL'}")
    say("\nC. NQ vs ES (long NQ / short ES, dollar-neutral, 18:00 -> 03:00, 1 bp cost)")
    dfr_zones.SYMBOL = "ES"; SE = {s["d"]: s for s in dfr_zones.load() if s["d"].year >= 2010}; dfr_zones.SYMBOL = "NQ"
    sp = [(s["d"].year, (s["o"][B03] / s["o"][0] - SE[s["d"]]["o"][B03] / SE[s["d"]]["o"][0]) * 1e4 - 1) for s in S[21:] if s["d"] in SE]
    y = np.array([a for a, _ in sp]); v = np.array([b for _, b in sp]); t = v.mean() / v.std(ddof=1) * np.sqrt(len(v))
    say(f"  n {len(v)}  avg {v.mean():+.2f} bp  t {t:+.2f} | " + " | ".join(f"{b0}-{str(b1)[2:]} {v[(y >= b0) & (y <= b1)].mean():+.2f}" for b0, b1 in AL.BLOCKS))
    say("\nD. LUCID 1 MNQ, entry 18:05, cost 2.0 pts (coin = 20 twins, mean / 95th)")
    Rr = run(S, J(18, 5), 2.0)
    for an in ("Pro", "Flex"):
        acc = A.ACC[an]; days = [[] for _ in range(N)]
        for _, i, p, w, e in Rr: days[i].append((p * 2, w * 2))
        rng = np.random.default_rng(12); coins = []
        for _ in range(20):
            c = [[] for _ in range(N)]
            for _, i, p, w, e in run(S, J(18, 5), 2.0, rng=rng): c[i].append((p * 2, w * 2))
            coins.append(c)
        row = []; beat = 0
        for y0, y1 in ((2020, 2022), (2023, 2024), (2025, 2025)):
            st = [i for i in range(N) if y0 <= yr[i] <= y1]; r1 = PB.study(days, st, acc); cn = np.array([PB.study(c, st, acc)["net"] for c in coins])
            p95 = np.percentile(cn, 95); beat += r1["net"] > p95
            row.append(f"{y0}-{str(y1)[2:]} {r1['net']:+5.0f}$ (pay {r1['payout']:.0%}) coin {cn.mean():+4.0f}/{p95:+4.0f}")
        say(f"  {an:4} 1 MNQ | " + " | ".join(row) + f" | beats coin 95th {beat}/3 -> {'PASS' if beat >= 2 else 'no'}")
    open(os.path.join(H, "asia3_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
