"""ASIA LAB - round 58 found the NQ drift in the Asia session (18:00 -> 03:00 NY, t +3.76). Fixed BEFORE the run. NQ 2011-26.
A. HOUR MAP: the average move of every NY hour of the session (long, before cost) per block - where exactly is the drift?
B. ASIA HOLDS (long, one a day, 0.5 pt cost; KEEP = all four blocks positive and t >= 2):
   18:00->00:00 | 18:00->02:00 | 18:00->03:00 (round 58) | 20:00->03:00 | 18:00->03:00 after a red RTH day |
   18:00->03:00 when yesterday's RTH close > its 20-day average | 18:00->03:00 with a disaster stop at 1.5 x the 20-day
   average Asia range below the entry
C. BOOK: The Algo (RDM + Gotobi) + the 18:00->03:00 hold as a third leg (risk parity, 10 % vol) - must beat the Algo in
   2012-22, 2023-24 AND 2025-26 to join. Also CORE (+ noise band) + Asia.
D. LUCID PRO 25K with 18:00->03:00 (+ disaster stop): 1 / 2 / 3 / 5 MNQ vs the coin-flip side, start years 2020-22 | 2023-24 | 2025.
    python prop\\asia_lab.py     (~5-15 min) -> prop\\asia_lab_results.txt
"""
import os, sys, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
sys.path.insert(0, os.path.join(H, "..", "lab"))
J = lambda hh, mm: (hh * 60 + mm - 18 * 60) % 1440
O930, C1559 = J(9, 30), J(15, 59)
BLOCKS = ((2011, 2016), (2017, 2022), (2023, 2024), (2025, 2026))
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)


def hold(s, a, b, side=1, stop=None):
    e = s["o"][a]; x = s["o"][b]; lo, hi = s["l"][a:b], s["h"][a:b]
    if stop is not None:
        hit = np.nonzero((lo <= e - stop) if side == 1 else (hi >= e + stop))[0]
        if len(hit): return -stop - 0.5, -stop, e
    worst = (lo.min() - e) if side == 1 else (e - hi.max())
    return (x - e) * side - 0.5, worst, e


def report(name, rows):
    a = np.array([r[2:] for r in rows], float); y = np.array([r[0] for r in rows]); p, w, px = a[:, 0], a[:, 1], a[:, 2]; r = p / px
    tt = r.mean() / r.std(ddof=1) * np.sqrt(len(r)); blk = [(p[(y >= b0) & (y <= b1)].mean(), r[(y >= b0) & (y <= b1)].mean(), 100 * np.mean(p[(y >= b0) & (y <= b1)] > 0)) for b0, b1 in BLOCKS]
    eq = np.cumsum(r * 20000); dd = (eq - np.maximum.accumulate(eq)).min(); ok = all(b[1] > 0 for b in blk) and tt >= 2
    say(f"  {name:28} n {len(p):5d} t {tt:+5.2f} | " + " | ".join(f"{b0}-{str(b1)[2:]} {pt:+6.2f} ({wr:.0f}%)" for (b0, b1), (pt, _, wr) in zip(BLOCKS, blk))
        + f" | worst {w.min():+.0f} | DD {dd:+.0f}@20k -> {'KEEP' if ok else 'no'}")


def series(S, rows):
    r = pd.Series(0.0, index=pd.DatetimeIndex([pd.Timestamp(s["d"].date()) for s in S]))
    for y, i, p, w, e in rows: r.iloc[i] += p / e
    return r


if __name__ == "__main__":
    import dfr_zones, propbook as PB, accounts as A
    S = [s for s in dfr_zones.load() if s["d"].year >= 2010]; N = len(S); yr = np.array([s["d"].year for s in S])
    say(f"ASIA LAB - NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} (pts per NQ; MNQ $ = pts x 2)\n")
    say("A. HOUR MAP - average move of each NY hour, long, before cost, % x 100 (bp) | 2011-16 | 17-22 | 23-24 | 25-26")
    for hh in list(range(18, 24)) + list(range(0, 17)):
        a = J(hh, 0); b = a + 60 if hh != 16 else J(16, 59)
        v = [np.mean([(s["o"][min(b, 1379)] / s["o"][a] - 1) * 1e4 for s in S[21:] if b0 <= s["d"].year <= b1]) for b0, b1 in BLOCKS]
        say(f"  {hh:02d}:00  " + " | ".join(f"{x:+6.2f}" for x in v) + ("   <- all four up" if all(x > 0 for x in v) else ""))
    say("\nB. ASIA HOLDS (long)")
    asr = np.array([s["h"][0:J(3, 0)].max() - s["l"][0:J(3, 0)].min() for s in S])
    V = {"18:00->00:00": (0, J(0, 0), None), "18:00->02:00": (0, J(2, 0), None), "18:00->03:00": (0, J(3, 0), None), "20:00->03:00": (J(20, 0), J(3, 0), None)}
    R = {}
    for name, (a, b, f) in V.items(): R[name] = [(S[i]["d"].year, i, *hold(S[i], a, b)) for i in range(21, N)]
    R["18-03 after red day"] = [(S[i]["d"].year, i, *hold(S[i], 0, J(3, 0))) for i in range(21, N) if S[i - 1]["c"][C1559] < S[i - 1]["o"][O930]]
    R["18-03 above 20d avg"] = [(S[i]["d"].year, i, *hold(S[i], 0, J(3, 0))) for i in range(21, N) if S[i - 1]["c"][C1559] > np.mean([S[j]["c"][C1559] for j in range(i - 21, i - 1)])]
    R["18-03 disaster stop 1.5x"] = [(S[i]["d"].year, i, *hold(S[i], 0, J(3, 0), stop=1.5 * asr[i - 20:i].mean())) for i in range(21, N)]
    for k, v in R.items(): report(k, v)
    say("\nC. BOOK (risk parity, 10 % vol) - Sharpe 2012-22 | 2023-24 | 2025-26 | 2012-26")
    import algo_checks as AC, algo3 as A3, noise_improve as NI, portfolio as PF
    Sf = dfr_zones.load(); D = NI.prep(Sf)
    L = {"RDM-NQ": AC.rdm_series(Sf), "GOTOBI": A3.gotobi(), "NB-NQ": AC.nb_series(D, PF.NB_FINAL), "ASIA": series(S, R["18:00->03:00"])}
    F = A3.frame(L); sh = lambda r, a, b: A3.shp(r, a, b)
    BK = {"ALGO (RDM+Gotobi)": ["RDM-NQ", "GOTOBI"], "ALGO + ASIA": ["RDM-NQ", "GOTOBI", "ASIA"], "CORE (+NB)": ["RDM-NQ", "GOTOBI", "NB-NQ"], "CORE + ASIA": ["RDM-NQ", "GOTOBI", "NB-NQ", "ASIA"]}
    RB = {k: PF.combine(F, v) for k, v in BK.items()}
    for k, r in RB.items():
        st_ = PF.stats(r); say(f"  {k:20} " + " | ".join(f"{sh(r, a, b):+5.2f}" for a, b in ((2012, 2022), (2023, 2024), (2025, 2026), (2012, 2026))) + f" | {100 * st_['ann']:+5.1f} %/yr | DD {100 * st_['dd']:5.1f} %")
    for k in ("ALGO + ASIA", "CORE + ASIA"):
        base = "ALGO (RDM+Gotobi)"; ok = all(sh(RB[k], a, b) > sh(RB[base], a, b) for a, b in ((2012, 2022), (2023, 2024), (2025, 2026)))
        say(f"  {k} beats the ALGO in all three periods: {ok}")
    say(f"  ASIA correlation with RDM {F['ASIA'].corr(F['RDM-NQ']):+.2f}, Gotobi {F['ASIA'].corr(F['GOTOBI']):+.2f}, NB {F['ASIA'].corr(F['NB-NQ']):+.2f}")
    say("\nD. LUCID PRO 25K (net per account bought; coin = same nights, coin-flip side)")
    acc = A.ACC["Pro"]; rng = np.random.default_rng(8)
    for name in ("18:00->03:00", "18-03 disaster stop 1.5x", "18-03 after red day"):
        for mnq in (1, 2, 3, 5):
            days = [[] for _ in range(N)]; coin = [[] for _ in range(N)]
            for y, i, p, w, e in R[name]:
                days[i].append((p * 2 * mnq, w * 2 * mnq)); sd = 1 if rng.random() < 0.5 else -1
                pp, ww, _ = hold(S[i], 0, J(3, 0), side=sd, stop=1.5 * asr[i - 20:i].mean() if "stop" in name else None); coin[i].append((pp * 2 * mnq, ww * 2 * mnq))
            row = []
            for y0, y1 in ((2020, 2022), (2023, 2024), (2025, 2025)):
                st = [i for i in range(N) if y0 <= yr[i] <= y1]; r1, r0 = PB.study(days, st, acc), PB.study(coin, st, acc)
                row.append(f"{y0}-{str(y1)[2:]} {r1['net']:+5.0f}$ (pay {r1['payout']:.0%}) coin {r0['net']:+5.0f}$")
            say(f"  {name:24} {mnq} MNQ | " + " | ".join(row))
    open(os.path.join(H, "asia_lab_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
