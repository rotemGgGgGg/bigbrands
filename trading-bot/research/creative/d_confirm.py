"""Confirmation of the survivor, rule FROZEN (from crazy_lab round 2 / the 2.48M factory - nothing is chosen here):
    at 09:45 NY, if price vs the 09:00 open points the OPPOSITE way to yesterday's RTH candle (09:30 -> 16:00),
    trade in today's direction, exit 15:45.
Round 2 said: disagree days +8.7 bp (2012-19, t 3.8) / +7.0 bp (2020-26, t 1.9); the SAME trade on AGREE days ~0 / -3 bp.
So the question is not 'does the morning move continue' but 'does disagreement matter'. Tests:
  1. DISAGREE vs AGREE, same trade, every year: the gap must be positive in most years.
  2. PERMUTATION (1000x): yesterday's direction shuffled between days -> p = share of shuffles whose disagree-day mean
     is at least the real one. (The round-2 rule 'beat the BEST of 20 nulls' compares against a lucky max.)
  3. A MARKET IT HAS NEVER SEEN: the S&P 500 (HistData proxy, 2010-2025), same frozen rule, cost 0.5 pt.
PASS = NQ p <= 0.01, ES p <= 0.05 with a positive mean, disagree > agree in >= 2/3 of the years.

    python creative\\d_confirm.py
"""
import os, sys, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); sys.path.insert(0, os.path.join(H, "..", "dfr"))
import crazy_lab as L

NPERM = 1000


def legs(D):
    ys = L._ys(D); ts = L._ts(D, 945, "0900"); r = L._ret(D, 945, ts, L.EOD) - D.costb
    ok = (ts != 0) & (ys != 0) & np.isfinite(r)
    return ys, ts, r, ok


def report(name, D, cost_pt):
    D.costb = cost_pt / D.px * 1e4
    ys, ts, r, ok = legs(D); dis, agr = ok & (ts != ys), ok & (ts == ys)
    yrs = sorted(set(D.yr[ok]))
    print(f"\n{name}: {D.n} sessions {D.d[0].date()} .. {D.d[-1].date()}, cost {cost_pt} pt")
    print("  year   disagree: n   bp/trade |  agree: n   bp/trade |  gap")
    wins = 0
    for y in yrs:
        a, b = r[dis & (D.yr == y)], r[agr & (D.yr == y)]
        g = a.mean() - b.mean() if len(a) and len(b) else np.nan; wins += g > 0
        print(f"  {y}   {len(a):5d} {a.mean():+9.2f}   | {len(b):5d} {b.mean():+9.2f}   | {g:+7.2f}")
    a, b = r[dis], r[agr]
    t = a.mean() / a.std(ddof=1) * np.sqrt(len(a))
    rng = np.random.default_rng(5); real = a.mean(); hits = 0
    for _ in range(NPERM):
        yp = ys[rng.permutation(D.n)]; m = ok & (yp != 0) & (ts != yp)
        hits += r[m].mean() >= real
    p = (hits + 1) / (NPERM + 1)
    print(f"  ALL   disagree {len(a)} trades {a.mean():+.2f} bp (t {t:.2f}, win {100 * (a > 0).mean():.1f}%) | agree {b.mean():+.2f} bp"
          f" | disagree > agree in {wins}/{len(yrs)} years | permutation p = {p:.3f}")
    return p, a.mean(), wins / max(len(yrs), 1)


if __name__ == "__main__":
    import dfr_zones as DZ, tb_pda as TB
    S = DZ.load(); TB.prep(S); nq = report("NQ (Databento)", L.Data(S), 1.0)
    es = None
    if os.path.exists(DZ.DATA + "databento/ES.npz"):
        DZ.SYMBOL = "ES"; E = DZ.load(); es = report("S&P 500 proxy (HistData) - never used", L.Data(E), 0.5)
    else: print("\nES proxy missing: python multi\\histdata_npz.py SPXUSD ES")
    ok = nq[0] <= 0.01 and nq[2] >= 2 / 3 and es is not None and es[0] <= 0.05 and es[1] > 0
    print("\nVERDICT: " + ("PASS - disagreement is real on two markets -> next: stop/size, Monte Carlo, paper" if ok else
                          "NOT CONFIRMED - see which part failed above"))
