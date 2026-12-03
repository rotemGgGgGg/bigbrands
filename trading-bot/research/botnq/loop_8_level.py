"""Loop #8: what level is his entry price? For each trade, distance (pts) from epx to the nearest
  sw1  - 1m fractal swing high/low (2 bars each side) confirmed in the prior 60 min
  fvg1 - edge of a still-open 1m FVG (>=1pt) formed in the prior 60 min
  fvg5 - edge of a still-open 5m FVG formed in the prior 6 h
  lv30 - prior 30-min high / low
Baseline: the same distance for every 1m close in his +-10-min window (what a random price nearby would get).
Pct = share of baseline prices that sit FARTHER than his -> high pct = his price hugs that level unusually closely."""
import numpy as np, pandas as pd
from charts import load, agg
X = load(); T = pd.read_csv("trades_fixed.csv")
def levels(t):
    w = X[(X.index >= t - pd.Timedelta("60min")) & (X.index < t)]; h, l = w.h.values, w.l.values; out = {}
    out["sw1"] = [h[j] for j in range(2, len(w) - 2) if h[j] > max(h[j-2:j]) and h[j] >= max(h[j+1:j+3])] + \
                 [l[j] for j in range(2, len(w) - 2) if l[j] < min(l[j-2:j]) and l[j] <= min(l[j+1:j+3])]
    def gaps(B, M):
        hh, ll, g = B.h.values, B.l.values, []
        for k in range(2, len(B)):
            for a, z, d in ((hh[k-2], ll[k], 1), (hh[k], ll[k-2], -1)):
                if z - a < 1: continue
                after = M[(M.index >= B.index[k] + (B.index[1] - B.index[0])) & (M.index < t)]
                if (d == 1 and (after.l <= a).any()) or (d == -1 and (after.h >= z).any()): continue
                g += [a, z]
        return g
    out["fvg1"] = gaps(w, X); B5 = agg(X[(X.index >= t - pd.Timedelta("6h")) & (X.index < t)], "5min"); out["fvg5"] = gaps(B5, X)
    w30 = w.iloc[-30:]; out["lv30"] = [w30.h.max(), w30.l.min()]
    return out
R = []
for r in T.itertuples():
    t = pd.Timestamp(r.date) + pd.Timedelta(hours=int(r.t0[:2]) - 7, minutes=int(r.t0[3:]))
    L = levels(t); base = X[(X.index >= t - pd.Timedelta("10min")) & (X.index <= t + pd.Timedelta("10min"))].c.values
    row = dict(trade=f"{r.date[5:]} {r.side[0]} {r.t0}")
    for k, v in L.items():
        if not v: row[k] = np.nan; row[k + "_p"] = np.nan; continue
        v = np.array(v); dh = np.abs(v - r.epx).min(); db = np.array([np.abs(v - p).min() for p in base])
        row[k] = round(dh, 1); row[k + "_p"] = round((db > dh).mean(), 2)
    R.append(row)
D = pd.DataFrame(R); print(D.to_string(index=False))
for k in ("sw1", "fvg1", "fvg5", "lv30"):
    print(f"{k:5} median dist {D[k].median():5.1f} | within 3 pts {int((D[k] <= 3).sum())}/21 | median pct {D[k + '_p'].median():.2f} (0.5 = chance)")
