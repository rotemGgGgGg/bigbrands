"""Time-candle matrix: does the direction of the candle at time A predict the candle at time B?

Every pair is tested at once (it is one matrix product, not trillions of loops):
  5-minute candles: 276 per session (18:00-17:00 NY) -> 37,950 pairs per mode
  1-minute candles: 1,380 per session                -> 951,510 pairs per mode
Modes:
  same  - A earlier today, B later today            (trade candle B in the direction candle A closed)
  prev  - A yesterday (any time), B today (any time)
Edge of a pair = mean over days of sign(A) x return(B) in NQ points (A flat -> no trade that day).
t on daily values. Cost 1 pt per trade (B is held for exactly one candle).

The honest test (a few hundred thousand pairs WILL produce 'great' pairs by luck):
  1. COUNT: pairs with |t| >= 4 in 2012-19 vs the same count when B is taken from a RANDOM other day (placebo).
     More real than placebo = structure exists. Equal = noise.
  2. HOLDOUT: the pairs strong in 2012-19, traded in 2020-26 in the same direction: % that keep the sign (luck = 50%),
     and their mean edge after 1 pt cost.
  3. The 15 strongest 2012-19 pairs with their 2020-26 result, in NY time, to look at on a chart.

    python dfr\\time_matrix.py            (5-minute and 1-minute, ~2-5 minutes)
"""
import sys, numpy as np, pandas as pd

COST, T_IN = 1.0, 4.0


def bars(S, k):
    """-> (days x bars) close-to-close returns in points of k-minute candles, and the session dates."""
    R = []
    for s in S:
        c = s["c"].astype(float)
        o0 = float(s["o"][0])
        cl = c[k - 1::k]                                   # close of each k-minute candle
        R.append(np.diff(np.r_[o0, cl]))
    return np.array(R), np.array([s["d"] for s in S])


def pair_stats(A, B):
    """A, B: (days x n) returns. -> mean edge, t and trade count of sign(A[:, i]) * B[:, j] for every i, j."""
    s = np.sign(A); w = np.abs(s)                          # w = 1 if A moved (a trade), 0 if flat
    n = w.T @ np.ones_like(B)                              # trades per pair
    m = (s.T @ B) / np.maximum(n, 1)                       # mean edge in points
    q = (w.T @ (B * B)) / np.maximum(n, 1)                 # mean of squares (sign^2 = w)
    sd = np.sqrt(np.maximum(q - m * m, 1e-12))
    return m, m / sd * np.sqrt(np.maximum(n - 1, 1)), n


def hm(k, i):
    m = 18 * 60 + k * i
    return f"{m // 60 % 24:02d}:{m % 60:02d}"


def analyse(R, D, k, mode, rng):
    IS = np.array([d.year <= 2019 for d in D]); OS = ~IS
    if mode == "same":
        A_is, B_is, A_os, B_os = R[IS], R[IS], R[OS], R[OS]
    else:                                                  # yesterday -> today (consecutive sessions only)
        A_is, B_is = R[:-1][IS[1:]], R[1:][IS[1:]]; A_os, B_os = R[:-1][OS[1:]], R[1:][OS[1:]]
    m, t, n = pair_stats(A_is, B_is)
    valid = np.triu(np.ones_like(m, bool), 1) if mode == "same" else np.ones_like(m, bool)
    real = int(((np.abs(t) >= T_IN) & valid).sum())
    plac = []
    for _ in range(3):                                     # placebo: B from a random other day
        _, tp, _ = pair_stats(A_is, B_is[rng.permutation(len(B_is))]); plac.append(int(((np.abs(tp) >= T_IN) & valid).sum()))
    mo, to, no = pair_stats(A_os, B_os)
    sel = (np.abs(t) >= T_IN) & valid
    keep = float((np.sign(mo[sel]) == np.sign(m[sel])).mean()) if sel.any() else np.nan
    net = float((np.sign(m[sel]) * mo[sel] - COST).mean()) if sel.any() else np.nan
    gross = float((np.sign(m[sel]) * mo[sel]).mean()) if sel.any() else np.nan
    print(f"\n{k}-minute candles, mode '{mode}': {int(valid.sum()):,} pairs")
    print(f"  1. pairs with |t| >= {T_IN:.0f} in 2012-19: REAL {real:,}  vs  PLACEBO {plac} (B from a random day)")
    print(f"  2. those {int(sel.sum()):,} pairs in 2020-26: same sign {100 * keep:.1f}% (luck = 50%), "
          f"edge {gross:+.2f} pt gross, {net:+.2f} pt after {COST:.0f} pt cost")
    top = np.argsort(-np.abs(np.where(valid, t, 0)), axis=None)[:15]
    print("  3. strongest 2012-19 pairs:   A -> B (NY)        2012-19 edge  t    |  2020-26 edge (same direction)  t")
    for f in top:
        i, j = np.unravel_index(f, t.shape); d = np.sign(m[i, j])
        print(f"     {('yday ' if mode == 'prev' else '') + hm(k, i):>11} -> {hm(k, j)}   {m[i, j]:+7.2f} pt {t[i, j]:+6.2f}  |  {d * mo[i, j]:+7.2f} pt {d * to[i, j]:+6.2f}")
    return real, plac, keep, net


if __name__ == "__main__":
    from dfr_zones import load
    S = load(); rng = np.random.default_rng(7)
    S = [s for s in S if s["d"].year >= 2012]
    out = []
    for k in (5, 1):
        R, D = bars(S, k)
        for mode in ("same", "prev"):
            out.append((k, mode, *analyse(R, D, k, mode, rng)))
    print("\nVERDICT")
    for k, mode, real, plac, keep, net in out:
        ok = real > 2 * max(plac) and keep > 0.6 and net > 0
        print(f"  {k}-min {mode:4}: real {real:,} vs placebo {max(plac):,}, holdout same sign {100 * keep:.0f}%, net {net:+.2f} pt -> "
              + ("SOMETHING - look at the pairs" if ok else "noise"))
