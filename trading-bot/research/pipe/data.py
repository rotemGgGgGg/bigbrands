"""Markets for the pipeline: 1-minute sessions (18:00 -> 17:00 New York, 1380 minutes, forward-filled), from the same
files the rest of the research uses. A market = instrument + contract it is traded with + costs.
  NQ   Databento NQ 1-min ($EDGE_DATA/databento/NQ.npz)   traded as MNQ: $2 a point
  GOLD HistData XAUUSD 1-min ($EDGE_DATA/duka/XAUUSD.npz)  traded as MGC: $10 per $1 (spot as a proxy until GC ticks)
  ES   Databento ES 1-min ($EDGE_DATA/databento/ES.npz)   traded as MES: $5 a point (the sister market for ml_lab3)
Costs per contract per round trip: slippage in points + commission in dollars."""
import os, numpy as np, pandas as pd
DATA = os.path.join(os.path.expanduser(os.environ.get("EDGE_DATA", "~/edge-data")), "")
MK = {"NQ": dict(path="databento/NQ.npz", pv=2.0, slip=0.5, comm=1.24, tick=0.25, contract="MNQ", ref=25000.0),
      "GOLD": dict(path="duka/XAUUSD.npz", pv=10.0, slip=0.3, comm=1.24, tick=0.1, contract="MGC", ref=4000.0),
      "ES": dict(path="databento/ES.npz", pv=5.0, slip=0.5, comm=1.24, tick=0.25, contract="MES", ref=6500.0)}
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
        r["v"] = r.v.fillna(0.0)
        S.append(dict(d=d, o=r.o.values.astype(float), h=r.h.values.astype(float), l=r.l.values.astype(float), c=r.c.values.astype(float), v=r.v.values.astype(float)))
    # AVP zones for each session from the session before (the decoding in dfr/dfr_zones.py): blue = the previous 17:00 close
    # +/- 0.15 %; ladder L1-L3 = the previous session's VWAP to 16:00 +/- k x S (S = 1.10 x the mean of the last 3 sessions'
    # volume-weighted std), each 0.2 x S tall
    sig = []
    for i, s in enumerate(S):
        tp = (s["h"][:1320] + s["l"][:1320] + s["c"][:1320]) / 3; vv = s["v"][:1320] if s["v"][:1320].sum() > 0 else np.ones(1320)
        vw = (tp * vv).sum() / vv.sum(); sg = np.sqrt((vv * (tp - vw) ** 2).sum() / vv.sum()); s["_vw"], s["_sg"] = vw, sg
        if i >= 3:
            p = S[i - 1]; C, M, Sx = p["c"][-1], p["_vw"], 1.10 * np.mean([S[j]["_sg"] for j in range(i - 3, i)])
            z = {"blue": (C * (1 - 0.0015), C * (1 + 0.0015))}
            for k in (1, 2, 3): z[f"L{k}+"] = (M + k * Sx - 0.1 * Sx, M + k * Sx + 0.1 * Sx); z[f"L{k}-"] = (M - k * Sx - 0.1 * Sx, M - k * Sx + 0.1 * Sx)
            s["avp"] = z; s["avpS"] = Sx
        # k = price level vs the Chrysos year: every setting in POINTS (stop_pts, min_stop, min_gap) is multiplied by k, so
        # an 80-point stop means the same % move in 2018 (NQ 7,000) as in 2026 (NQ 25,000)
        s["k"] = (S[i - 1]["c"][-1] if i else s["c"][0]) / MK[market]["ref"]
    _C[market] = S; return S
