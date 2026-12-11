"""Markets for the pipeline: 1-minute sessions (18:00 -> 17:00 New York, 1380 minutes, forward-filled), from the same
files the rest of the research uses. A market = instrument + contract it is traded with + costs.
  NQ   Databento NQ 1-min ($EDGE_DATA/databento/NQ.npz)   traded as MNQ: $2 a point
  GOLD HistData XAUUSD 1-min ($EDGE_DATA/duka/XAUUSD.npz)  traded as MGC: $10 per $1 (spot as a proxy until GC ticks)
Costs per contract per round trip: slippage in points + commission in dollars."""
import os, numpy as np, pandas as pd
DATA = os.path.join(os.path.expanduser(os.environ.get("EDGE_DATA", "~/edge-data")), "")
MK = {"NQ": dict(path="databento/NQ.npz", pv=2.0, slip=0.5, comm=1.24, tick=0.25, contract="MNQ"),
      "GOLD": dict(path="duka/XAUUSD.npz", pv=10.0, slip=0.3, comm=1.24, tick=0.1, contract="MGC")}
N = 1380
_C = {}


def hm(s):
    """'09:30' -> session minute (18:00 = 0)."""
    h, m = map(int, s.split(":")); return (h * 60 + m - 18 * 60) % 1440


def load(market, since="2025-06-01"):
    if market in _C: return _C[market]
    z = np.load(DATA + MK[market]["path"])
    t = pd.to_datetime(z["t"] * 60, unit="s", utc=True).tz_convert("America/New_York").tz_localize(None)
    df = pd.DataFrame({k: z[k] for k in "ohlc"}, index=t)
    df["v"] = z["v"] if "v" in z.files else 1.0
    df = df[df.index >= pd.Timestamp(since)]
    sess = (df.index + pd.Timedelta(hours=6)).normalize(); S = []
    for d, g in df.groupby(sess):
        if len(g) < 600 or d.weekday() >= 5: continue
        r = g.reindex(pd.date_range(d - pd.Timedelta(hours=6), periods=N, freq="1min"))
        r["c"] = r.c.ffill().bfill()
        for k in "ohl": r[k] = r[k].fillna(r.c)
        S.append(dict(d=d, o=r.o.values.astype(float), h=r.h.values.astype(float), l=r.l.values.astype(float), c=r.c.values.astype(float)))
    _C[market] = S; return S
