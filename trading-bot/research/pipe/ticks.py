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


TICK = 0.25
def replay(recs, root="MNQ", pv=2.0, comm=1.24):
    """Re-run trades on the ticks. recs: list of dict(d, a, end, side, e, stp, tgt) - session day, entry minute, exit
    minute, side, the minute model's entry, stop and target (absolute prices: the orders stay where the strategy put them).
    Fills: entry at the first trade at/after the entry minute - at the ask (long) / bid (short) where the file has them,
    else one tick worse than the trade; stop = a market order when a trade touches it, filled at that trade (bid/ask
    where known, so slippage is real); target = a limit, filled only when price trades THROUGH it (a tick beyond);
    time exit at the last trade before the exit minute. -> list of (dollars or None when no ticks that day)."""
    files = sorted(glob.glob(os.path.join(DATA, "ticks", f"{root} *.Last.npz")))
    def ns(d, m): return pd.Timestamp(d - pd.Timedelta(hours=6) + pd.Timedelta(minutes=int(m))).tz_localize("America/New_York").tz_convert("UTC").value
    W = [(ns(r["d"], r["a"]), ns(r["d"], r["end"])) for r in recs]
    best = {}                                                   # trade -> (ticks in its window, file)
    for fi, f in enumerate(files):
        tt = np.load(f)["t"]
        for k, (w0, w1) in enumerate(W):
            n = int(np.searchsorted(tt, w1) - np.searchsorted(tt, w0))
            if n > best.get(k, (0, -1))[0]: best[k] = (n, fi)
        del tt
    out = [None] * len(recs)
    for fi, f in enumerate(files):
        ks = [k for k, (n, j) in best.items() if j == fi and n > 0]
        if not ks: continue
        z = np.load(f); tt = z["t"]; R = {k: (int(np.searchsorted(tt, W[k][0])), int(np.searchsorted(tt, W[k][1]))) for k in ks}; del tt
        cols = {}
        for c in ("p", "b", "a"):
            if c not in z.files: continue
            arr = z[c]; cols[c] = {k: arr[i0:i1].copy() for k, (i0, i1) in R.items()}; del arr
        for k in ks:
            r = recs[k]; sd = r["side"]; p = cols["p"][k]
            if "b" in cols: sell, buy = cols["b"][k], cols["a"][k]
            else: sell, buy = p - TICK, p + TICK                         # no quotes: one tick worse than the trade
            e = buy[0] if sd == 1 else sell[0]
            q = p[1:]; xs = sell[1:] if sd == 1 else buy[1:]           # what closing the position would fill at
            hs = (q <= r["stp"]) if sd == 1 else (q >= r["stp"])
            i_s = int(np.argmax(hs)) if hs.any() else 10 ** 12
            if r["tgt"] is not None:
                ht = (q >= r["tgt"] + TICK) if sd == 1 else (q <= r["tgt"] - TICK)
                i_t = int(np.argmax(ht)) if ht.any() else 10 ** 12
            else: i_t = 10 ** 12
            if len(q) == 0: x = e
            elif i_s == i_t == 10 ** 12: x = xs[-1]
            elif i_s <= i_t: x = xs[i_s]
            else: x = r["tgt"]
            out[k] = float((x - e) * sd * pv - comm)
    return out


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
