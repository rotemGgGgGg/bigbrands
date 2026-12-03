"""Loop #9b: 2m bars, close entry, every fresh 30/60-min break in his windows, + day / week / ES co-break filters."""
import pandas as pd
from charts import load, agg
import bot_rule as br
X1 = load(); T = pd.read_csv("trades_fixed.csv"); days = sorted(T.date.unique()); Xd = br.day_frames(X1, days)

# --- 9b: the best ceiling (2m, close, every fresh break in his windows) + day / week / ES co-break filters
import numpy as np
from loop_6_smt import E_, EH30, EL30
X = agg(X1, "2min"); E2 = E_
def filt(day, S, f):
    out = []
    d0 = pd.Timestamp(day); so = X1[X1.index >= d0 - pd.Timedelta("6h")].o.iloc[0]
    sess = sorted(set(X1.index.normalize())); i = sess.index(d0); c5 = X1[X1.index < sess[max(0, i - 5)]].c.iloc[-1]
    for il, px, s in S:
        t = d0 + pd.Timedelta(minutes=il - 7 * 60)
        ok = True
        if "day" in f: ok &= np.sign(px - so) == s
        if "wk" in f: ok &= np.sign(px - c5) == s
        if "es" in f:
            eb = EH30 if s == 1 else EL30
            ok &= bool(eb[(eb.index >= t - pd.Timedelta("2min")) & (eb.index <= t + pd.Timedelta("3min"))].any())
        if ok: out.append((il, px, s))
    return out
for N in (30, 60):
    P = dict(windows=((330, 450), (565, 755)), bias_tf=None, N=N // 2, pick=0, max_win=99, entry="close")
    S0 = {d: br.signals(X, d, P) for d in days}
    for f in ((), ("day",), ("day", "wk"), ("es",), ("day", "wk", "es")):
        S = {d: filt(d, v, f) for d, v in S0.items()}; h, n, p = br.score(S, T, Xd, reps=200)
        print(f"9b 2m N{N} close windows filters {'+'.join(f) or 'none':12}: hits {h}/21 | {n / len(days):.1f}/day | p {p:.3f}")
