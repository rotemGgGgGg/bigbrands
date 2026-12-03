"""Loop #10: MMXM stage 1 as the SELECTOR (not the entry): did the break come right after price reacted from a
higher-timeframe FVG of the same direction? (short: price traded UP INTO a still-unfilled bearish 1H/4H/15m FVG in the
last L hours and the break is down, away from it; long mirrored). Compared on the break events of select_events_N30.csv:
his 11 taken breaks vs the others."""
import pandas as pd, numpy as np
from charts import load, open_gaps
X = load(); EV = pd.read_csv("select_events_N30.csv", parse_dates=["t"])
TFS = (("15min", "0h", 3), ("1h", "0h", 6), ("4h", "2h", 12))
def feat(t, s, rule, off, L):
    G = [g for g in open_gaps(X, rule, off, t - pd.Timedelta("1min"), X.c[X.index < t].iloc[-1], 400) if g[2] == -s]
    W = X[(X.index >= t - pd.Timedelta(hours=L)) & (X.index < t)]
    for a, z, d, tt in G:                      # bearish gap (d=-1) for a short: price touched a (its low edge) after it formed
        w = W[W.index >= tt + pd.Timedelta(rule)]
        if len(w) and ((s == -1 and (w.h >= a).any()) or (s == 1 and (w.l <= z).any())): return True
    return False
for rule, off, L in TFS:
    EV[rule] = [feat(r.t, r.side, rule, off, L) for r in EV.itertuples()]
EV["any_htf"] = EV["1h"] | EV["4h"]
k = int(EV.taken.sum())
for f in ("15min", "1h", "4h", "any_htf"):
    a = EV[EV.taken][f]; b = EV[~EV.taken][f]
    print(f"{f:8} his {a.mean():4.0%} ({int(a.sum())}/{k}) | others {b.mean():4.0%} ({int(b.sum())}/{len(b)})")
for f in ("1h", "4h", "any_htf"):
    m = EV[f] & EV.day_with & EV.wk_with; tp = int((m & EV.taken).sum())
    print(f"  {f} + day&week: keeps {int(m.sum())}, {tp}/{k} his, precision {tp / max(int(m.sum()), 1):.0%}")
EV.to_csv("loop_10_htf_events.csv", index=False)
