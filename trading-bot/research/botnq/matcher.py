"""BOT NQ matcher: which simple entry rule reproduces the author's 12 published trades (trades_fixed.csv)?

Every candidate rule runs causally on the 1-minute bars of the trade days (nov_1m.csv, Israel time). Score:
  HIT   = a signal of the right side within [t0 - 3, t1 + 3] minutes at a price within 12 points of his entry
  EXTRA = signals on the same days that match none of his trades (he did not take them)
Rules, each on bar sizes 1 / 2 / 3 / 5 minutes (bars aligned to the clock, as on TradingView):
  fvg_cont  - a fresh FVG (3rd bar just closed) in the direction of the move; limit at its near edge; first touch
              within 20 minutes -> continuation entry (short into a bearish gap)
  fvg_fade  - the same touch, but traded AGAINST the gap (the gap holds as support after a sweep -> reversal)
  brk_N     - close beyond the high/low of the last N minutes (N = 15 / 30 / 60) -> with the break
  sweep_N   - a bar takes the last-N-minute high (low) and closes back inside -> against it (turtle soup)
Times are not restricted: if his trades cluster in time windows, the hit list shows it.
    python botnq/matcher.py
"""
import os, numpy as np, pandas as pd

H = os.path.dirname(os.path.abspath(__file__))
mins = lambda s: int(s[:2]) * 60 + int(s[3:])


def bars(x, tf):
    g = (x.index // tf) * tf
    b = x.groupby(g).agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"))
    b["end"] = b.index + tf - 1                                   # minute the bar closes (its info is known after it)
    return b


def sig_fvg(x, tf):
    """-> (touch minute, near edge, gap direction) for the first touch of each fresh gap within 20 minutes."""
    b = bars(x, tf); h, l, en = b.h.values, b.l.values, b.end.values
    out = []
    for k in range(2, len(b)):
        for d in (1, -1):
            if d == 1 and l[k] > h[k - 2]: edge = l[k]                 # bullish gap, near edge = its top
            elif d == -1 and h[k] < l[k - 2]: edge = h[k]              # bearish gap, near edge = its bottom
            else: continue
            m = x.loc[en[k] + 1: en[k] + 20]
            t = m[m.l <= edge] if d == 1 else m[m.h >= edge]
            if len(t): out.append((int(t.index[0]), edge, d))
    return out


def sig_brk(x, n, sweep):
    h, l, c, idx = x.h.values, x.l.values, x.c.values, x.index.values; out = []
    for i in range(n, len(x)):
        hi, lo = h[i - n:i].max(), l[i - n:i].min()
        if not sweep:
            if c[i] > hi and c[i - 1] <= hi: out.append((int(idx[i]), c[i], 1))
            if c[i] < lo and c[i - 1] >= lo: out.append((int(idx[i]), c[i], -1))
        else:
            if h[i] > hi and c[i] < hi: out.append((int(idx[i]), c[i], -1))
            if l[i] < lo and c[i] > lo: out.append((int(idx[i]), c[i], 1))
    return out


def score(S, T):
    hits, used = [], set()
    for t in T.itertuples():
        d = 1 if t.side == "long" else -1; a, b = mins(t.t0) - 3, mins(t.t1) + 3
        m = [s for s in S[t.date] if s[2] == d and a <= s[0] <= b and abs(s[1] - t.epx) <= 12]
        if m: hits.append(t.Index); used.add((t.date, m[0][0]))
    extra = sum(len(v) for v in S.values()) - len(used)
    return hits, extra


if __name__ == "__main__":
    D = pd.read_csv(os.path.join(H, "nov_1m.csv")); T = pd.read_csv(os.path.join(H, "trades_fixed.csv"))
    X = {d: D[D.date == d].set_index(D[D.date == d].il.map(mins)) for d in T.date.unique()}
    rules = {}
    for tf in (1, 2, 3, 5):
        rules[f"fvg_cont {tf}m"] = lambda x, tf=tf: [(m, p, d) for m, p, d in sig_fvg(x, tf)]
        rules[f"fvg_fade {tf}m"] = lambda x, tf=tf: [(m, p, -d) for m, p, d in sig_fvg(x, tf)]
    for n in (15, 30, 60):
        rules[f"brk_{n}"] = lambda x, n=n: sig_brk(x, n, False)
        rules[f"sweep_{n}"] = lambda x, n=n: sig_brk(x, n, True)
    print(f"{len(T)} trades on {len(X)} days. HIT = right side, +-3 min, +-12 pts.\n")
    print(" rule           hits  extra  | trades hit")
    for name, f in rules.items():
        S = {d: f(x) for d, x in X.items()}
        hits, extra = score(S, T)
        print(f" {name:14} {len(hits):3d}/{len(T)} {extra:6d}  | {', '.join(f'{T.date[i][8:]}.{T.date[i][5:7]} {T.t0[i]}' for i in hits)}")
