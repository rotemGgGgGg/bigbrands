"""NB PROP 2 - round 64: the noise band PASSED the prop gate (Pro + Flex, plain + hard 40) but every Pro account started in
2025 failed (payout 0 %) while Flex 2025 made money. Fixed BEFORE the run:
A. WHY 2025: for Pro / Flex 1-2 MNQ hard 40 by start year: funded %, payout %, net. (Hypothesis: Pro's 40 % per-cycle
   consistency rule blocks payouts for a trend rule whose wins are few and large; Flex has no funded consistency rule.)
B. START YEAR BY YEAR 2018 .. 2025 (Flex 1 MNQ and Flex 2 MNQ, hard 40) vs 20 coin twins (mean / 95th):
   pass = net > coin mean in >= 6 of 8 years.
C. PLATEAU on Flex 1 MNQ, start periods 2020-22 | 2023-24 | 2025: hard stop 30 / 40 / 60 / 80 at cost 1.0, and hard 40 at
   cost 2.0 -> pass = >= 2/3 periods above the coin's 95th for hard 40-80 and for cost 2.0.
    python prop\\nb_prop2.py     (~20-40 min) -> prop\\nb_prop2_results.txt
"""
import os, sys, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
import noise_improve as NI, nb_prop as NP
OUT = NP.OUT; say = NP.say


def trades(S, D, idx, hard, cost, rng=None):
    NP.COST = cost; return {idx[d["d"]]: NP.nb_trades(d, S[idx[d["d"]]], hard, rng) for d in D if d["d"] in idx}


def book(TT, N, mnq):
    dd = [[] for _ in range(N)]
    for i, L in TT.items(): dd[i] = [(p * 2 * mnq, w * 2 * mnq) for p, w in L]
    return dd


def vs_coin(PB, acc, real, coins, st):
    r1 = PB.study(real, st, acc); cn = np.array([PB.study(c, st, acc)["net"] for c in coins]); return r1, cn.mean(), np.percentile(cn, 95)


if __name__ == "__main__":
    import dfr_zones, propbook as PB, accounts as A
    S = dfr_zones.load(); D = NI.prep(S); idx = {s["d"]: i for i, s in enumerate(S)}; N = len(S); yr = np.array([s["d"].year for s in S])
    say(f"NB PROP 2 - NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} | noise band final rule\n")
    T40 = trades(S, D, idx, 40, 1.0); rng = np.random.default_rng(16); C40 = [trades(S, D, idx, 40, 1.0, rng) for _ in range(20)]
    YRS = list(range(2018, 2026))
    say("A. WHY 2025 - hard 40, cost 1.0: funded % / payout % / net per account, by start year")
    for an in ("Pro", "Flex"):
        for mnq in (1, 2):
            days = book(T40, N, mnq); row = []
            for y in YRS:
                r = PB.study(days, [i for i in range(N) if yr[i] == y], A.ACC[an]); row.append(f"{str(y)[2:]}: {r['funded']:.0%}/{r['payout']:.0%}/{r['net']:+.0f}")
            say(f"  {an:4} {mnq} MNQ  " + "  ".join(row))
    say("\nB. START YEAR BY YEAR vs coin (net | coin mean / 95th; ties count as no)")
    for mnq in (1, 2):
        days = book(T40, N, mnq); coins = [book(c, N, mnq) for c in C40]; above = 0; row = []
        for y in YRS:
            r1, cm, c95 = vs_coin(PB, A.ACC["Flex"], days, coins, [i for i in range(N) if yr[i] == y]); above += r1["net"] > cm + 1
            row.append(f"{str(y)[2:]}: {r1['net']:+5.0f} ({cm:+4.0f}/{c95:+4.0f})")
        say(f"  Flex {mnq} MNQ  " + " ".join(row) + f" | above coin mean {above}/8 -> {'PASS' if above >= 6 else 'no'}")
    say("\nC. PLATEAU - Flex 1 MNQ (start 2020-22 | 2023-24 | 2025; net | coin 95th)")
    PER = ((2020, 2022), (2023, 2024), (2025, 2025))
    for hard, cost in ((30, 1.0), (40, 1.0), (60, 1.0), (80, 1.0), (40, 2.0)):
        T = T40 if (hard, cost) == (40, 1.0) else trades(S, D, idx, hard, cost)
        C = C40 if (hard, cost) == (40, 1.0) else [trades(S, D, idx, hard, cost, np.random.default_rng(100 + k)) for k in range(20)]
        days = book(T, N, 1); coins = [book(c, N, 1) for c in C]; beat = 0; row = []
        for y0, y1 in PER:
            r1, cm, c95 = vs_coin(PB, A.ACC["Flex"], days, coins, [i for i in range(N) if y0 <= yr[i] <= y1]); beat += r1["net"] > c95 + 1
            row.append(f"{y0}-{str(y1)[2:]} {r1['net']:+5.0f} ({c95:+4.0f})")
        say(f"  hard {hard:2d} cost {cost}  " + " | ".join(row) + f" | beats 95th {beat}/3 -> {'PASS' if beat >= 2 else 'no'}")
    open(os.path.join(H, "nb_prop2_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
