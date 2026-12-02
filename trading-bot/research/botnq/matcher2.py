"""BOT NQ matcher v2 - a WIDE rule search with a luck check, against the author's 12 trades (trades_fixed.csv).

For every candidate rule: HITS = his trades it reproduces (right side, within 3 minutes of his window, within 12 points
of his entry). A rule that fires all day 'hits' by accident, so every rule gets a RANDOM TWIN: the same number of
signals per day, at random minutes, random side, price = that minute's close - 500 times. p = share of twins with at
least as many hits. A rule counts only if p is small. With ~400 rules, ~20 reach p < 0.05 by luck alone, so the
family is judged too: how many rules reach p < 0.01, against the ~4 luck gives.

Families (causal, clock-aligned bars of 1/2/3/5 minutes, as TradingView draws them):
  fvg  - first touch of a fresh FVG within W minutes, gap >= G points; 'cont' trades with the gap, 'fade' against it
  brk  - close beyond the last-N-minute high/low ('with'), or a wick through it closing back inside ('sweep' = against)
  disp - a displacement bar (range >= K x the average of the last 20 bars, close in its outer quarter); entry at the
         50% of that bar on the pullback within 10 minutes, with the move
  mom  - price moved >= X points in the last M minutes: enter at the close, with ('with') or against ('fade')
Each family runs on all hours ('all') and only inside his time windows ('win' = 06:45-07:15 and 09:25-10:25 New York).
    python botnq/matcher2.py
"""
import os, itertools, numpy as np, pandas as pd

H = os.path.dirname(os.path.abspath(__file__))
mins = lambda s: int(s[:2]) * 60 + int(s[3:])
WIN = [(mins("13:45"), mins("14:15")), (mins("16:25"), mins("17:25"))]       # Israel time = NY + 7
REPS = 500


def bars(x, tf):
    g = (x.index // tf) * tf
    b = x.groupby(g).agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"))
    b["end"] = b.index + tf - 1
    return b


def fam_fvg(x, tf, W, G, mode):
    b = bars(x, tf); h, l, en = b.h.values, b.l.values, b.end.values; out = []
    for k in range(2, len(b)):
        for d in (1, -1):
            if d == 1 and l[k] - h[k - 2] >= max(G, 0.25): edge = l[k]
            elif d == -1 and l[k - 2] - h[k] >= max(G, 0.25): edge = h[k]
            else: continue
            m = x.loc[en[k] + 1: en[k] + W]
            t = m[m.l <= edge] if d == 1 else m[m.h >= edge]
            if len(t): out.append((int(t.index[0]), edge, d if mode == "cont" else -d))
    return out


def fam_brk(x, N, mode):
    h, l, c, idx = x.h.values, x.l.values, x.c.values, x.index.values; out = []
    for i in range(N, len(x)):
        hi, lo = h[i - N:i].max(), l[i - N:i].min()
        if mode == "with":
            if c[i] > hi and c[i - 1] <= hi: out.append((int(idx[i]), c[i], 1))
            if c[i] < lo and c[i - 1] >= lo: out.append((int(idx[i]), c[i], -1))
        else:
            if h[i] > hi and c[i] < hi: out.append((int(idx[i]), c[i], -1))
            if l[i] < lo and c[i] > lo: out.append((int(idx[i]), c[i], 1))
    return out


def fam_disp(x, tf, K):
    b = bars(x, tf); o, h, l, c, en = b.o.values, b.h.values, b.l.values, b.c.values, b.end.values
    r = h - l; out = []
    for k in range(20, len(b)):
        if r[k] < K * r[k - 20:k].mean() or r[k] <= 0: continue
        up = c[k] >= h[k] - 0.25 * r[k]; dn = c[k] <= l[k] + 0.25 * r[k]
        if not (up or dn): continue
        d = 1 if up else -1; mid = (h[k] + l[k]) / 2
        m = x.loc[en[k] + 1: en[k] + 10]
        t = m[m.l <= mid] if d == 1 else m[m.h >= mid]
        if len(t): out.append((int(t.index[0]), mid, d))
    return out


def fam_mom(x, X, M, mode):
    c, idx = x.c.values, x.index.values; out = []; last = -99
    for i in range(M, len(x)):
        mv = c[i] - c[i - M]
        if abs(mv) >= X and i - last > M:
            d = 1 if mv > 0 else -1; out.append((int(idx[i]), c[i], d if mode == "with" else -d)); last = i
    return out


def in_win(m): return any(a <= m <= b for a, b in WIN)


def hits_of(S, T):
    n = 0
    for t in T.itertuples():
        d = 1 if t.side == "long" else -1; a, b = mins(t.t0) - 3, mins(t.t1) + 3
        if any(s[2] == d and a <= s[0] <= b and abs(s[1] - t.epx) <= 12 for s in S.get(t.date, [])): n += 1
    return n


def twin_p(S, T, X, real, rng):
    cnt = {d: len(v) for d, v in S.items()}; ge = 0
    for _ in range(REPS):
        R = {}
        for d, n in cnt.items():
            if not n: continue
            mm = X[d].index.values; pick = rng.choice(len(mm), size=min(n, len(mm)), replace=False)
            R[d] = [(int(mm[j]), float(X[d].c.values[j]), int(rng.choice([-1, 1]))) for j in pick]
        ge += hits_of(R, T) >= real
    return ge / REPS


def rules():
    for tf, W, G, mode in itertools.product((1, 2, 3, 5), (10, 20, 40), (0, 3, 6), ("cont", "fade")):
        yield f"fvg {tf}m W{W} G{G} {mode}", (lambda x, a=(tf, W, G, mode): fam_fvg(x, *a))
    for N, mode in itertools.product((5, 10, 15, 30, 60), ("with", "sweep")):
        yield f"brk N{N} {mode}", (lambda x, a=(N, mode): fam_brk(x, *a))
    for tf, K in itertools.product((1, 2, 3, 5), (1.5, 2.0, 3.0)):
        yield f"disp {tf}m K{K}", (lambda x, a=(tf, K): fam_disp(x, *a))
    for X_, M, mode in itertools.product((30, 50, 80), (3, 5, 10), ("with", "fade")):
        yield f"mom {X_}pt/{M}m {mode}", (lambda x, a=(X_, M, mode): fam_mom(x, *a))


if __name__ == "__main__":
    D = pd.read_csv(os.path.join(H, "nov_1m.csv")); T = pd.read_csv(os.path.join(H, "trades_fixed.csv"))
    X = {d: D[D.date == d].set_index(D[D.date == d].il.map(mins)) for d in T.date.unique()}
    rng = np.random.default_rng(7); rows = []
    for name, f in rules():
        full = {d: f(x) for d, x in X.items()}
        for scope in ("all", "win"):
            S = full if scope == "all" else {d: [s for s in v if in_win(s[0])] for d, v in full.items()}
            n = sum(len(v) for v in S.values()); h = hits_of(S, T)
            p = twin_p(S, T, X if scope == "all" else {d: x[[in_win(m) for m in x.index]] for d, x in X.items()}, h, rng) if h else 1.0
            rows.append((name, scope, h, n, p))
    R = pd.DataFrame(rows, columns=["rule", "scope", "hits", "signals", "p"]).sort_values(["p", "hits"], ascending=[True, False])
    print(f"{len(R)} rule x scope combinations, his 12 trades. p = share of random twins with as many hits.\n")
    print(R.head(25).to_string(index=False))
    k1, k5 = int((R.p < 0.01).sum()), int((R.p < 0.05).sum())
    print(f"\nrules with p < 0.01: {k1} (luck alone ~{0.01 * len(R):.0f}) | p < 0.05: {k5} (luck alone ~{0.05 * len(R):.0f})")
    R.to_csv(os.path.join(H, "matcher2_results.csv"), index=False)
