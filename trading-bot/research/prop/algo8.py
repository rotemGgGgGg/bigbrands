"""THE ALGO v8 - walk-forward: each year choose the best of the 128 books using ONLY the years before it, trade it that
year, chain the years. prop/RESULTS.md round 74.
    python prop\\algo8.py     (~20-40 min) -> prop\\algo8_results.txt
"""
import os, sys, itertools, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import algo5 as A5
from algo4 import dd
A3 = A5.A3
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
EXTRA = ["NB-NQ", "ASIA-VXN", "R31", "R40", "R44", "R54", "R58"]
SUBS = [s for k in range(len(EXTRA) + 1) for s in itertools.combinations(EXTRA, k)]
Y0, Y1 = 2016, 2026


def book(F, names, y):
    """book over the whole index with weights from 2012 .. y-1 only; scaled to 10 % on previous-60-day vol"""
    X = F[names]; w = 1 / X[(X.index.year >= 2012) & (X.index.year < y)].std()
    p = (X * w).sum(axis=1) / len(names); pv = p.rolling(60, min_periods=40).std().shift(1)
    return (p * (0.10 / np.sqrt(252)) / pv).replace([np.inf, -np.inf], np.nan).dropna()


def walk(F, subs):
    parts, picks = [], []
    for y in range(Y0, Y1 + 1):
        best, bs, br = None, -9e9, None
        for s in subs:
            r = book(F, A5.OLD + list(s), y); sp = A3.shp(r, 2012, y - 1)
            if sp > bs: best, bs, br = s, sp, r
        parts.append(br[br.index.year == y]); picks.append((y, best, bs))
    return pd.concat(parts), picks


if __name__ == "__main__":
    import dfr_zones
    S = dfr_zones.load(); D = A5.NI.prep(S)
    F1 = A3.frame(A5.legs(S, D, 1.0)); F2 = A3.frame(A5.legs(S, D, 2.0))
    say(f"THE ALGO v8 - walk-forward {Y0}-{Y1}: each year the best of {len(SUBS)} books chosen on 2012 .. the year before\n")
    W1, P1 = walk(F1, SUBS); O1, _ = walk(F1, [()]); W2, _ = walk(F2, SUBS); O2, _ = walk(F2, [()])
    say("CHOSEN EACH YEAR (from the past only):")
    for y, s, sp in P1: say(f"  {y}: OLD + {' + '.join(s) if s else '(nothing)'}   (Sharpe up to {y - 1}: {sp:+.2f})")
    row = lambda r: f"{A3.shp(r, Y0, Y1):+5.2f} | {A3.shp(r, Y0, 2022):+5.2f} | {A3.shp(r, 2023, Y1):+5.2f} | {100 * A5.ann(r):+5.1f} | {100 * dd(r):6.1f}%"
    say(f"\n                       Sharpe {Y0}-26 | {Y0}-22 | 2023-26 | %/yr | max DD")
    say(f"  OLD (walk-forward)    {row(O1)}"); say(f"  WALK-FORWARD BOOK     {row(W1)}")
    say(f"  costs x2: OLD {A3.shp(O2, Y0, Y1):+.2f} | walk-forward book {A3.shp(W2, Y0, Y1):+.2f}")
    c1 = A3.shp(W1, Y0, Y1) > A3.shp(O1, Y0, Y1); c2 = A3.shp(W1, 2023, Y1) > A3.shp(O1, 2023, Y1); c3 = dd(W1) >= dd(O1)
    c4 = A3.shp(W2, Y0, Y1) >= A3.shp(O2, Y0, Y1); ok = lambda z: "PASS" if z else "fail"
    say(f"\n{Y0}-26 {ok(c1)} | 2023-26 {ok(c2)} | drawdown {ok(c3)} | costs x2 {ok(c4)}")
    say("VERDICT round 74: " + ("walk-forward CONFIRMS the upgrade" if all((c1, c2, c3, c4)) else "walk-forward does NOT confirm"))
    say("\nYEAR BY YEAR (%): year | OLD | walk-forward book")
    for y in range(Y0, Y1 + 1): say(f"  {y} {100 * ((1 + O1[O1.index.year == y]).prod() - 1):+7.1f} {100 * ((1 + W1[W1.index.year == y]).prod() - 1):+7.1f}")
    open(os.path.join(H, "algo8_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
