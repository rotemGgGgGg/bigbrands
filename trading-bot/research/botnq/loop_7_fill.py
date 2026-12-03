"""Loop #7: where does his printed price actually trade? (1s bars, Israel time)
For each trade: was epx touched inside [t0-3min, t1+3min]? first touch time; and the 1-minute break price nearest in
time (prior-30-min high/low +-1 tick) - how far from epx. If epx is an AVERAGE of a scale-in, the first fill sits
worse than epx (above for longs, below for shorts) and the add sits further away."""
import pandas as pd
S = pd.read_csv("seconds_1s.csv"); S["t"] = pd.to_datetime(S.date + " " + S.il)
T = pd.read_csv("trades_fixed.csv")
for r in T.itertuples():
    d = 1 if r.side == "long" else -1
    a = pd.Timestamp(f"{r.date} {r.t0}") - pd.Timedelta("3min"); b = pd.Timestamp(f"{r.date} {r.t1}") + pd.Timedelta("4min")
    W = S[(S.t >= a) & (S.t < b)]
    if not len(W): print(r.date, r.side, r.t0, "no 1s data"); continue
    hit = W[(W.l <= r.epx) & (W.h >= r.epx)]
    ft = hit.t.iloc[0].strftime("%H:%M:%S") if len(hit) else "never"
    mn, mx = W.l.min(), W.h.max()
    # move after first touch: best favourable / worst adverse within 120 s
    if len(hit):
        A = S[(S.t >= hit.t.iloc[0]) & (S.t < hit.t.iloc[0] + pd.Timedelta("120s"))]
        fav = (A.h.max() - r.epx) if d == 1 else (r.epx - A.l.min()); adv = (r.epx - A.l.min()) if d == 1 else (A.h.max() - r.epx)
        mv = f"fav {fav:5.1f} adv {adv:5.1f}"
    else: mv = ""
    print(f"{r.date} {r.side:5} {r.t0}-{r.t1} @{r.epx:>7} | window {mn:.2f}-{mx:.2f} | first touch {ft} {mv} | {r.arrows}")
