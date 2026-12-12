"""Tick data for the pipeline: the NinjaTrader exports converted by tick_convert.py ($EDGE_DATA/ticks/MNQ *.Last.npz).
load_ticks("MNQ") stitches the contracts into one series: each day comes from the contract that traded the most that day
(so the roll happens on the day volume moves, like a trader would). Returns t (ns UTC), p, v, and b/a (bid/ask) or None.
    python pipe\\ticks.py     -> check: 1-minute bars rebuilt from the ticks vs the Databento NQ 1-minute closes
"""
import os, glob, numpy as np, pandas as pd
from data import DATA


def load_ticks(root="MNQ"):
    parts = []
    for f in sorted(glob.glob(os.path.join(DATA, "ticks", f"{root} *.Last.npz"))):
        z = np.load(f); d = pd.to_datetime(z["t"], utc=True).tz_convert("America/New_York")
        day = (d + pd.Timedelta(hours=6)).normalize().tz_localize(None)            # the session date (18:00 -> next day)
        parts.append(dict(name=os.path.basename(f), t=z["t"], p=z["p"], v=z["v"], b=z["b"] if "b" in z.files else None,
                          a=z["a"] if "a" in z.files else None, day=day.values))
    if not parts: raise SystemExit(f"no tick files in {os.path.join(DATA, 'ticks')}")
    vol = {}                                                                         # day -> (volume, part index)
    for i, P in enumerate(parts):
        s = pd.Series(P["v"]).groupby(P["day"]).sum()
        for d, x in s.items():
            if x > vol.get(d, (0, -1))[0]: vol[d] = (x, i)
    out = {k: [] for k in "tpvba"}; has_ba = all(P["b"] is not None for P in parts)
    for i, P in enumerate(parts):
        keep = np.isin(P["day"], np.array([d for d, (x, j) in vol.items() if j == i], dtype=P["day"].dtype))
        for k in "tpv": out[k].append(P[k][keep])
        if has_ba: out["b"].append(P["b"][keep]); out["a"].append(P["a"][keep])
    o = np.argsort(np.concatenate(out["t"]), kind="stable")
    r = {k: np.concatenate(out[k])[o] for k in "tpv"}
    r["b"] = np.concatenate(out["b"])[o] if has_ba else None; r["a"] = np.concatenate(out["a"])[o] if has_ba else None
    r["days"] = sorted(vol); r["from"] = {str(d.date()): parts[j]["name"] for d, (x, j) in sorted(vol.items())}
    return r


if __name__ == "__main__":
    T = load_ticks("MNQ")
    ny = pd.to_datetime(T["t"], utc=True).tz_convert("America/New_York").tz_localize(None)
    print(f"{len(T['t']):,} ticks, {len(T['days'])} sessions, {T['days'][0].date()} -> {T['days'][-1].date()}, bid/ask {'yes' if T['b'] is not None else 'no'}")
    rolls = [(d, f) for (d, f), (_, g) in zip(list(T["from"].items())[1:], list(T["from"].items())[:-1]) if f != g]
    print("rolls:", ", ".join(f"{d} -> {f}" for d, f in rolls))
    c1 = pd.Series(T["p"], index=ny).resample("1min", label="right", closed="left").last().dropna()
    z = np.load(DATA + "databento/NQ.npz")
    nq = pd.Series(z["c"], index=pd.to_datetime(z["t"] * 60, unit="s", utc=True).tz_convert("America/New_York").tz_localize(None))
    nq.index = nq.index + pd.Timedelta(minutes=1)    # Databento stamps the bar's start; the tick close of minute m is at m+1
    j = c1.index.intersection(nq.index)
    if len(j) == 0: raise SystemExit("no overlap with the Databento NQ file")
    dif = (c1[j] - nq[j]); dmed = dif.groupby(dif.index.date).median()
    print(f"overlap {len(j):,} minutes | tick close - NQ close: median {dif.median():+.2f} pts, |diff| median {(dif - dmed.reindex(dif.index.date).values).abs().median():.2f} pts after the daily offset")
    print("(MNQ and NQ trade the same index: the |diff| should be about a tick or two; the daily offset is the roll/basis)")
