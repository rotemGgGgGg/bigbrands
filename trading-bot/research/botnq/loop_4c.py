"""Loop #4c: where does his entry minute rank among the break minutes of his side within +-60 min?
Features per break minute: bar range, volume, 10-min run (his way), minutes since the last opposite-side break,
position in the current streak of consecutive break minutes, distance past the 30-min level."""
import numpy as np, pandas as pd
from charts import load
V = []
for f in ("nov_full_1m.csv", "recent_1m.csv"):
    D = pd.read_csv(f); h = D.ny.str[:2].astype(int)
    t = pd.to_datetime(D.date) + pd.to_timedelta(h, unit="h") + pd.to_timedelta(D.ny.str[3:].astype(int), unit="m")
    if "full" in f: t = t.where(h < 18, t - pd.Timedelta(days=1))
    V.append(D.assign(t=t).set_index("t")[["o", "h", "l", "c", "v"]])
X = pd.concat(V).sort_index(); X = X[~X.index.duplicated()]
T = pd.read_csv("trades_fixed.csv")
hi = X.h.rolling(30).max().shift(1); lo = X.l.rolling(30).min().shift(1)
up = X.h > hi; dn = X.l < lo
rows = []
for t in T.itertuples():
    ent = pd.Timestamp(t.date) + pd.Timedelta(hours=int(t.t0[:2]) - 7, minutes=int(t.t0[3:])); s = 1 if t.side == "long" else -1
    br, ob = (up, dn) if s == 1 else (dn, up)
    W = X[(X.index >= ent - pd.Timedelta("60min")) & (X.index <= ent + pd.Timedelta("60min"))]
    C = W[br.reindex(W.index).values]
    if not len(C): continue
    feats = []
    for m in C.index:
        i = X.index.get_loc(m)
        streak = 0
        while i - streak - 1 >= 0 and br.iloc[i - streak - 1]: streak += 1
        prev_ob = X.index[:i][ob.iloc[:i].values]; since = (m - prev_ob[-1]).total_seconds() / 60 if len(prev_ob) else 999
        lvl = hi.loc[m] if s == 1 else lo.loc[m]
        feats.append(dict(t=m, rng=X.h.loc[m] - X.l.loc[m], vol=X.v.loc[m], run10=s * (X.c.loc[m] - X.o.iloc[i - 10]),
                          streak=streak, since_opp=since, past=s * ((X.h.loc[m] if s == 1 else X.l.loc[m]) - lvl)))
    F = pd.DataFrame(feats); his = F.iloc[(F.t - ent).abs().argsort()[:1]]
    if abs((his.t.iloc[0] - ent).total_seconds()) > 180: continue
    r = {k: float((F[k] < his[k].iloc[0]).mean()) for k in ("rng", "vol", "run10", "streak", "since_opp", "past")}
    r["n"] = len(F); rows.append(r)
R = pd.DataFrame(rows)
print(f"{len(R)} of his trades have a break minute within 3 min; candidates per trade (median) {R.n.median():.0f}")
print("percentile of his minute among the candidates (0.5 = typical, near 1 = the biggest, near 0 = the smallest):")
print(R.drop(columns="n").describe().loc[["mean", "25%", "50%", "75%"]].round(2).to_string())
