"""Per-trade MMXM diagnosis, by the lesson's own definitions, on 1m / 2m / 5m (Israel time).
For each of his trades and each timeframe, looking back from his entry:
  MSS   = the last bar BODY close beyond the last confirmed swing (fractal, 2 bars each side) AGAINST his side,
          i.e. for a short: a body close below the last swing low -> minutes before entry and the level
  sweep = the leg that made that MSS started from an extreme that took a previous swing (stops taken first)
  disp  = the leg into the MSS left at least one FVG
  entry = where his price sits: inside a gap of that leg (which one: nearest to the MSS level or another),
          at the MSS level (retest), or nowhere special
    python botnq/mmxm_diag.py
"""
import os, numpy as np, pandas as pd
from charts import load, agg

H = os.path.dirname(os.path.abspath(__file__))


def diag(X, ent, d, epx, rule):
    B = agg(X[(X.index >= ent - pd.Timedelta("8h")) & (X.index < ent)], rule)
    B = B[B.index + pd.Timedelta(rule) <= ent]                       # closed bars only
    hh, ll = (B.h.values, B.l.values) if d == 1 else (-B.l.values, -B.h.values)
    oo, cc = (B.o.values, B.c.values) if d == 1 else (-B.o.values, -B.c.values)
    e = d * epx; n = len(B)
    for k in range(n - 1, 5, -1):                                    # newest structure break first
        sh = [j for j in range(2, k - 2) if hh[j] > max(hh[j - 2:j]) and hh[j] >= max(hh[j + 1:j + 3])]
        if not sh: continue
        j = sh[-1]
        if not (max(oo[k], cc[k]) > hh[j] and max(oo[k - 1], cc[k - 1]) <= hh[j]): continue
        lo_i = int(np.argmin(ll[j:k + 1])) + j
        sl = [i for i in range(2, lo_i - 1) if ll[i] < min(ll[i - 2:i]) and ll[i] <= min(ll[i + 1:i + 3])]
        swept = bool(sl) and ll[lo_i] < ll[sl[-1]]
        G = [(m, hh[m - 2], ll[m]) for m in range(lo_i + 2, k + 1) if ll[m] > hh[m - 2]]
        near = max([g for g in G if g[2] <= hh[j]], key=lambda g: g[2], default=None) or (min(G, key=lambda g: g[1]) if G else None)
        where = "-"
        if near and near[1] - 3 <= e <= near[2] + 3: where = "IN the lesson's gap"
        elif any(g[1] - 3 <= e <= g[2] + 3 for g in G): where = "in another gap of the leg"
        elif abs(e - hh[j]) <= 4: where = "at the MSS level"
        mins = int((ent - B.index[k]).total_seconds() // 60)
        return f"MSS {mins:3d}m before @{d * hh[j]:,.0f} | sweep {'Y' if swept else 'n'} | gaps {len(G)} | entry {where}"
    return "no MSS in 8h"


if __name__ == "__main__":
    X = load(); T = pd.read_csv(os.path.join(H, "trades_fixed.csv")).sort_values(["date", "t0"])
    for t in T.itertuples():
        ent = pd.Timestamp(t.date) + pd.Timedelta(hours=int(t.t0[:2]) - 7, minutes=int(t.t0[3:])); d = 1 if t.side == "long" else -1
        print(f"{t.date[8:]}.{t.date[5:7]} {t.t0} {t.side:5} {t.epx:,.0f}")
        for rule in ("1min", "2min", "5min"):
            print(f"   {rule:>4}: {diag(X, ent, d, t.epx, rule)}")
