"""BOT NQ - which range breaks does he take? (step 1 after the fingerprint)

Event = a minute that breaks the prior-N-minute high (up) or low (down), the first such minute after 5 quiet minutes,
inside his windows (05:30-07:30 and 09:25-12:35 New York), on his trade days. TAKEN = one of his trades on that side
within 3 minutes of it. For every event, features the lessons talk about:
  manip    - before an up-break, price first took a low (the prior hour's low was undercut in the last 60 min): the
             'engineered liquidity' leg of the MMXM. Mirror for down-breaks.
  first    - the first event of its window that day (either side)
  bar_x    - range of the break minute / average range of the last 20 minutes (displacement)
  gap      - the break minute leaves a 1-minute FVG in its direction
  day_with - the break goes the same way as the session so far (price vs the 18:00 open)
  wk_with  - the same way as the last 5 sessions (close vs the close 5 sessions earlier)
  run10    - points moved in the 10 minutes before (signed in the break direction)
Prints taken vs not-taken for each feature, then how well each single feature (and the best pair) picks his trades.
    python botnq/select.py
"""
import os, itertools, numpy as np, pandas as pd

H = os.path.dirname(os.path.abspath(__file__))
WIN = [(5 * 60 + 30, 7 * 60 + 30), (9 * 60 + 25, 12 * 60 + 35)]


def load():
    out = []
    for f in ("nov_full_1m.csv", "recent_1m.csv"):
        D = pd.read_csv(os.path.join(H, f)); h = D.ny.str[:2].astype(int)
        t = pd.to_datetime(D.date) + pd.to_timedelta(h, unit="h") + pd.to_timedelta(D.ny.str[3:].astype(int), unit="m")
        if "full" in f: t = t.where(h < 18, t - pd.Timedelta(days=1))
        out.append(D.assign(t=t, sess=D.date).set_index("t")[["o", "h", "l", "c", "sess"]])
    X = pd.concat(out).sort_index(); return X[~X.index.duplicated()]


def events(X, N, days):
    hi = X.h.rolling(N).max().shift(1); lo = X.l.rolling(N).min().shift(1)
    up = (X.h > hi).values; dn = (X.l < lo).values; idx = X.index; rows = []
    rng = (X.h - X.l); atr = rng.rolling(20).mean().shift(1).values
    sess_open = X.groupby("sess").o.transform("first").values
    closes = X.groupby("sess").c.last()
    for i in range(N + 60, len(X)):
        t = idx[i]; d = str(X.sess.iloc[i]); mm = t.hour * 60 + t.minute
        if d not in days or not any(a <= mm <= b for a, b in WIN) or t.hour >= 18: continue
        for side, br in ((1, up), (-1, dn)):
            if not br[i] or br[i - 5:i].any(): continue
            w60 = X.iloc[i - 60:i]; w120 = X.iloc[i - 120:i - 60]
            manip = (w60.l.min() < w120.l.min()) if side == 1 else (w60.h.max() > w120.h.max())
            gap = (X.l.iloc[i] > X.h.iloc[i - 2]) if side == 1 else (X.h.iloc[i] < X.l.iloc[i - 2])
            k = list(closes.index).index(d) if d in closes.index else -1
            wk = np.sign(closes.iloc[k - 1] - closes.iloc[k - 6]) if k >= 6 else 0
            rows.append(dict(t=t, sess=d, side=side, px=X.c.iloc[i], manip=bool(manip), gap=bool(gap),
                             bar_x=float(rng.iloc[i] / atr[i]) if atr[i] > 0 else np.nan,
                             day_with=bool(np.sign(X.c.iloc[i] - sess_open[i]) == side), wk_with=bool(wk == side),
                             run10=float(side * (X.c.iloc[i] - X.o.iloc[i - 10])), win=0 if mm < 8 * 60 else 1))
    E = pd.DataFrame(rows)
    E["first"] = ~E.duplicated(["sess", "win"])
    return E


def label(E, T):
    E["taken"] = False
    for t in T.itertuples():
        ny0 = pd.Timestamp(t.date) + pd.Timedelta(hours=int(t.t0[:2]) - 7, minutes=int(t.t0[3:]))
        ny1 = pd.Timestamp(t.date) + pd.Timedelta(hours=int(t.t1[:2]) - 7, minutes=int(t.t1[3:]))
        s = 1 if t.side == "long" else -1
        m = (E.sess == t.date) & (E.side == s) & (E.t >= ny0 - pd.Timedelta("3min")) & (E.t <= ny1 + pd.Timedelta("3min"))
        if m.any(): E.loc[E.index[m][0], "taken"] = True
    return E


if __name__ == "__main__":
    X = load(); T = pd.read_csv(os.path.join(H, "trades_fixed.csv")); days = set(T.date)
    for N in (30, 60):
        E = label(events(X, N, days), T); k = int(E.taken.sum())
        print(f"\n=== N = {N} min: {len(E)} break events in his windows on {len(days)} days; {k} of them are his trades "
              f"({k}/{len(T)} trades) ===")
        F = ["manip", "first", "gap", "day_with", "wk_with"]
        for f in F:
            a, b = E[E.taken][f].mean(), E[~E.taken][f].mean()
            print(f"  {f:9} taken {a:5.0%}  not taken {b:5.0%}")
        for f in ("bar_x", "run10"):
            print(f"  {f:9} taken median {E[E.taken][f].median():6.2f}  not taken {E[~E.taken][f].median():6.2f}")
        best = []
        for r in range(1, 4):
            for C in itertools.combinations(F, r):
                m = E[list(C)].all(axis=1); tp = int((m & E.taken).sum()); n = int(m.sum())
                if n: best.append((tp / k, tp / n, tp, n, " & ".join(C)))
        best.sort(key=lambda x: (-(2 * x[0] * x[1] / (x[0] + x[1] + 1e-9)), -x[2]))
        print("  best filters (catches his / of signals kept):")
        for rec, prec, tp, n, nm in best[:6]: print(f"    {nm:32} keeps {n:3d} signals, {tp}/{k} of his ({rec:.0%}), precision {prec:.0%}")
        E.to_csv(os.path.join(H, f"select_events_N{N}.csv"), index=False)
