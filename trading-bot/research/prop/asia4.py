"""ASIA 4 - round 61: the Asia hold dies at 2 pts round-trip cost (t +0.42); break-even for t 2 is ~1.3 pts.
Can a passive (limit) entry save the spread without losing the good nights? Fixed BEFORE the run.
Rule: at 18:05 NY place a BUY LIMIT at (18:05 open - offset); valid until 18:30 or 19:30; filled only when the 1-min low
trades THROUGH the limit by 1 tick (0.25 pt) - a touch is not a fill. Unfilled = no trade that night.
Exit 03:00 at market. Disaster stop 1.5 x the 20-day Asia range below the FILL. Cost = 1.0 pt per NQ round trip
(commission + exit slippage; the entry pays no spread).
Offsets 0 / 1 / 2 / 4 pts x valid 18:30 / 19:30 = 8 variants. MAIN (named before the run): offset 2, valid 19:30.
Pass = MAIN t >= 2 and positive in all four blocks. Shown for every variant: fill %, the average of the MISSED nights
(adverse selection: are the nights we miss the big up nights?), and Lucid Pro 1 MNQ vs 20 coin twins for MAIN.
    python prop\\asia4.py     (~10-20 min) -> prop\\asia4_results.txt
"""
import os, sys, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
import asia_lab as AL, asia2 as A2
J, OUT, say, report = AL.J, AL.OUT, AL.say, AL.report
E0, B03, COST = J(18, 5), J(3, 0), 1.0


def night(s, off, until, k, side=1):
    """-> (pts after cost, worst, fill price) or None if not filled; also the market-entry result for missed nights"""
    L = s["o"][E0] - off; lo = s["l"][E0:until]; f = np.nonzero(lo <= L - 0.25)[0]
    if not len(f): return None
    m = E0 + int(f[0]); lw, hi = s["l"][m:B03], s["h"][m:B03]; st = k
    if side == 1:
        if (lw <= L - st).any(): return -st - COST, -st, L
        return s["o"][B03] - L - COST, lw.min() - L, L
    if (hi >= L + st).any(): return -st - COST, -st, L
    return L - s["o"][B03] - COST, L - hi.max(), L


if __name__ == "__main__":
    import dfr_zones, propbook as PB, accounts as A
    S = [s for s in dfr_zones.load() if s["d"].year >= 2010]; N = len(S); yr = np.array([s["d"].year for s in S]); Ar = A2.asr_of(S)
    say(f"ASIA 4 - NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} (limit entry at 18:05 open - offset, exit 03:00, stop 1.5x, cost 1.0 pt)\n")
    MAIN = None
    for until, un in ((J(18, 30), "18:30"), (J(19, 30), "19:30")):
        for off in (0, 1, 2, 4):
            rows, miss = [], []
            for i in range(21, N):
                k = 1.5 * Ar[i - 20:i].mean(); r = night(S[i], off, until, k)
                if r is None: miss.append(S[i]["o"][B03] - S[i]["o"][E0])
                else: rows.append((S[i]["d"].year, i, *r))
            say(f"  offset {off} pts, valid to {un}: filled {100 * len(rows) / (N - 21):.0f}% | missed nights avg {np.mean(miss) if miss else 0:+.2f} pts (market long)")
            report(f"  limit -{off} / {un}", rows)
            if off == 2 and un == "19:30": MAIN = rows
    a = np.array([r[2] / r[4] for r in MAIN]); y = np.array([r[0] for r in MAIN]); t = a.mean() / a.std(ddof=1) * np.sqrt(len(a))
    ok = t >= 2 and all(a[(y >= b0) & (y <= b1)].mean() > 0 for b0, b1 in AL.BLOCKS)
    say(f"\nMAIN (offset 2, valid 19:30): t {t:+.2f} -> {'PASS' if ok else 'FAIL'}")
    say("\nLUCID 1 MNQ, MAIN rule (coin = same fills, coin-flip side, 20 twins: mean / 95th)")
    for an in ("Pro", "Flex"):
        acc = A.ACC[an]; days = [[] for _ in range(N)]
        for _, i, p, w, e in MAIN: days[i].append((p * 2, w * 2))
        rng = np.random.default_rng(13); coins = []
        for _ in range(20):
            c = [[] for _ in range(N)]
            for i in range(21, N):
                r = night(S[i], 2, J(19, 30), 1.5 * Ar[i - 20:i].mean(), side=1 if rng.random() < 0.5 else -1)
                if r is not None: c[i].append((r[0] * 2, r[1] * 2))
            coins.append(c)
        row = []; beat = 0
        for y0, y1 in ((2020, 2022), (2023, 2024), (2025, 2025)):
            st = [i for i in range(N) if y0 <= yr[i] <= y1]; r1 = PB.study(days, st, acc); cn = np.array([PB.study(c, st, acc)["net"] for c in coins])
            p95 = np.percentile(cn, 95); beat += r1["net"] > p95
            row.append(f"{y0}-{str(y1)[2:]} {r1['net']:+5.0f}$ (pay {r1['payout']:.0%}) coin {cn.mean():+4.0f}/{p95:+4.0f}")
        say(f"  {an:4} 1 MNQ | " + " | ".join(row) + f" | beats coin 95th {beat}/3 -> {'PASS' if beat >= 2 else 'no'}")
    say("\n(coin twins reuse the same buy-limit fills with a random side: they test the side, not the entry)")
    open(os.path.join(H, "asia4_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
