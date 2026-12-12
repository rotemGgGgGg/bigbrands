"""Tick data for the pipeline: the NinjaTrader exports converted by tick_convert.py ($EDGE_DATA/ticks/MNQ *.Last.npz).
load_ticks("MNQ") stitches the contracts into one series: each day comes from the contract that traded the most that day
(so the roll happens on the day volume moves, like a trader would). Returns t (ns UTC), p, v, and b/a (bid/ask) or None.
    python pipe\\ticks.py     -> check, one contract at a time: 1-minute closes from the ticks vs the Databento NQ closes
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


def minute_closes(f, days=None):
    """1-minute closes (stamped at the minute's end, New York) from one converted file, one file at a time (low memory)."""
    z = np.load(f); t = z["t"]; p = z["p"]
    m = (t // 60_000_000_000 + 1)                          # the minute the tick's minute ends at, in minutes since 1970 UTC
    last = np.r_[m[1:] != m[:-1], True]
    s = pd.Series(p[last], index=pd.to_datetime(m[last] * 60, unit="s", utc=True).tz_convert("America/New_York").tz_localize(None))
    return s[~s.index.duplicated(keep="last")]


if __name__ == "__main__":
    # the check reads one contract at a time: all four together (550 M ticks) do not fit in memory
    z = np.load(DATA + "databento/NQ.npz")
    nq = pd.Series(z["c"], index=pd.to_datetime(z["t"] * 60, unit="s", utc=True).tz_convert("America/New_York").tz_localize(None))
    nq.index = nq.index + pd.Timedelta(minutes=1)    # Databento stamps the bar's start; the tick close of minute m is at m+1
    for f in sorted(glob.glob(os.path.join(DATA, "ticks", "MNQ *.Last.npz"))):
        c1 = minute_closes(f); j = c1.index.intersection(nq.index); zz = np.load(f)
        if len(j) == 0: print(f"{os.path.basename(f)}: no overlap with the Databento file"); continue
        dif = c1[j] - nq[j]; off = dif.groupby(dif.index.date).transform("median")
        print(f"{os.path.basename(f)}: {len(zz['t']):,} ticks, {c1.index[0]:%Y-%m-%d} -> {c1.index[-1]:%Y-%m-%d}, bid/ask {'yes' if 'b' in zz.files else 'no'} | "
              f"{len(j):,} minutes vs NQ: |diff| median {(dif - off).abs().median():.2f} pts, within 1 pt {((dif - off).abs() <= 1).mean():.0%}")
    print("(same index, so after each day's offset the closes should agree within a tick or two)")
