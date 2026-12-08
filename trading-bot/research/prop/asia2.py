"""ASIA 2 - robustness of the round-59 winner (long 18:00 -> 03:00 NY, disaster stop 1.5 x the 20-day Asia range).
Fixed BEFORE the run. Each check can kill it; nothing here is re-chosen.
A. PLACEBO WINDOWS: the same 9-hour long hold started at every hour 18:00 .. 07:00 NY. If 18:00 is special it should rank
   at / near the top by t; if every 9-hour window is as good, it is just 'NQ goes up' (beta), not an Asia effect.
B. STOP PLATEAU: disaster stop 1.0 / 1.25 / 1.5 / 2.0 / 2.5 / 3.0 x - pass = every multiple >= 1.25 is KEEP (no lucky point).
C. ES (a second market, never looked at): 18:00 -> 03:00 plain and with the 1.5 x stop, same four blocks.
D. WEEKDAY: by session open day (Sun-Thu evening) - is it one day carrying everything?
E. LUCID PRO + FLEX, 1 and 2 MNQ, stop 1.5 x: vs 20 coin-flip twins (mean and 95th pct) - real must beat the coin's 95th
   in at least 2 of the 3 start periods (2020-22 | 2023-24 | 2025).
    python prop\\asia2.py     (~10-25 min) -> prop\\asia2_results.txt
"""
import os, sys, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
import asia_lab as AL
J, BLOCKS, OUT = AL.J, AL.BLOCKS, AL.OUT
say, hold, report = AL.say, AL.hold, AL.report
DOW = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")


def asr_of(S): return np.array([s["h"][0:J(3, 0)].max() - s["l"][0:J(3, 0)].min() for s in S])


def asia(S, k=None, a=0, b=None):
    b = J(3, 0) if b is None else b; A = asr_of(S)
    return [(S[i]["d"].year, i, *hold(S[i], a, b, stop=None if k is None else k * A[i - 20:i].mean())) for i in range(21, len(S))]


def tval(rows):
    r = np.array([p / e for _, _, p, _, e in rows]); return r.mean() / r.std(ddof=1) * np.sqrt(len(r))


if __name__ == "__main__":
    import dfr_zones, propbook as PB, accounts as A
    S = [s for s in dfr_zones.load() if s["d"].year >= 2010]; N = len(S); yr = np.array([s["d"].year for s in S])
    say(f"ASIA 2 - NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} (pts per NQ after 0.5 cost)\n")
    say("A. PLACEBO WINDOWS - 9-hour long hold by start hour (NY)")
    res = []
    for hh in list(range(18, 24)) + list(range(0, 8)):
        a = J(hh, 0); b = min(a + 540, J(16, 59)); t = tval(asia(S, None, a, b)); res.append((hh, t))
    for hh, t in sorted(res, key=lambda x: -x[1]): say(f"  start {hh:02d}:00 -> +9h  t {t:+5.2f}" + ("   <- the Asia hold" if hh == 18 else ""))
    rk = [h for h, _ in sorted(res, key=lambda x: -x[1])].index(18) + 1
    say(f"  18:00 ranks {rk} of {len(res)}; median t of the others {np.median([t for h, t in res if h != 18]):+.2f}")
    say("\nB. STOP PLATEAU (18:00 -> 03:00)")
    for k in (1.0, 1.25, 1.5, 2.0, 2.5, 3.0): report(f"stop {k} x Asia range", asia(S, k))
    say("\nC. ES - second market")
    dfr_zones.SYMBOL = "ES"; SE = [s for s in dfr_zones.load() if s["d"].year >= 2010]; dfr_zones.SYMBOL = "NQ"
    report("ES 18->03 plain", asia(SE)); report("ES 18->03 stop 1.5x", asia(SE, 1.5))
    say("\nD. WEEKDAY (session opens the evening before the date shown; 18:00 -> 03:00, stop 1.5x)")
    R = asia(S, 1.5)
    for wd in range(7):
        sub = [r for r in R if S[r[1]]["d"].weekday() == wd]
        if len(sub) > 50: report(f"{DOW[wd]} session", sub)
    say("\nE. LUCID (net per account bought; coin = 20 coin-flip twins: mean / 95th pct)")
    Ar = asr_of(S); rng = np.random.default_rng(11)
    for an in ("Pro", "Flex"):
        acc = A.ACC[an]
        for mnq in (1, 2):
            days = [[] for _ in range(N)]
            for y, i, p, w, e in R: days[i].append((p * 2 * mnq, w * 2 * mnq))
            coins = []
            for _ in range(20):
                c = [[] for _ in range(N)]
                for y, i, p, w, e in R:
                    pp, ww, _ = hold(S[i], 0, J(3, 0), side=1 if rng.random() < 0.5 else -1, stop=1.5 * Ar[i - 20:i].mean()); c[i].append((pp * 2 * mnq, ww * 2 * mnq))
                coins.append(c)
            row = []; beat = 0
            for y0, y1 in ((2020, 2022), (2023, 2024), (2025, 2025)):
                st = [i for i in range(N) if y0 <= yr[i] <= y1]; r1 = PB.study(days, st, acc); cn = np.array([PB.study(c, st, acc)["net"] for c in coins])
                p95 = np.percentile(cn, 95); beat += r1["net"] > p95
                row.append(f"{y0}-{str(y1)[2:]} {r1['net']:+5.0f}$ (pay {r1['payout']:.0%}) coin {cn.mean():+4.0f}/{p95:+4.0f}")
            say(f"  {an:4} {mnq} MNQ | " + " | ".join(row) + f" | beats coin 95th {beat}/3 -> {'PASS' if beat >= 2 else 'no'}")
    open(os.path.join(H, "asia2_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
