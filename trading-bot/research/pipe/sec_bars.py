"""Ticks -> 1-second bars, 08:00-16:00 New York, one row per second of every session (forward-filled), so sub-minute
ideas run fast and in little memory. Reads the MNQ tick files one at a time; each day comes from the contract that traded
the most that day. Signed volume by the tick rule (an uptick = a buy, a downtick = a sell, unchanged = the last sign).
    python pipe\\sec_bars.py      -> $EDGE_DATA/ticks/MNQ_1s.npz  (day, o h l c, v, sv = signed volume, n = trades)
"""
import os, glob, numpy as np, pandas as pd
from data import DATA
S0, S1 = int(float(os.environ.get("FLOW_S0", 8)) * 3600), 16 * 3600; NS = S1 - S0   # 28,800 seconds a day (FLOW_S0=5 -> from 05:00)


CH = 20_000_000                                               # ticks per chunk: keeps memory to a few GB


def local_parts(t):
    """ns UTC -> (New York day as days since 1970, second of the day), via an hourly offset table (DST-safe)."""
    hr = t // 3_600_000_000_000; h0 = int(hr.min())
    hh = np.arange(h0, int(hr.max()) + 1)
    u = pd.DatetimeIndex(pd.to_datetime(hh * 3600, unit="s", utc=True))
    off = (u.tz_convert("America/New_York").tz_localize(None) - u.tz_localize(None)).total_seconds().values.astype(np.int64)
    loc = t // 10 ** 9 + off[hr - h0]
    return loc // 86400, loc % 86400


def main(root="MNQ"):
    files = sorted(glob.glob(os.path.join(DATA, "ticks", f"{root} *.Last.npz")))
    if not files: raise SystemExit("no tick files")
    best = {}                                                    # day -> (volume, file)
    for f in files:
        z = np.load(f); t = z["t"]; v = z["v"]; vol = {}
        for i in range(0, len(t), CH):
            day, sec = local_parts(t[i:i + CH]); m = (sec >= S0) & (sec < S1)
            for d, x in pd.Series(v[i:i + CH][m]).groupby(day[m]).sum().items(): vol[d] = vol.get(d, 0) + int(x)
        for d, x in vol.items():
            if x > best.get(d, (0, None))[0]: best[d] = (x, f)
        del z, t, v
    out = {}
    for f in files:
        want = {d for d, (x, g) in best.items() if g == f}
        if not want: continue
        z = np.load(f); t = z["t"]; p = z["p"]; v = z["v"]; lastp, lasts = p[0], 0.0
        for i in range(0, len(t), CH):
            pp = p[i:i + CH]; vv = v[i:i + CH].astype(np.int64); day, sec = local_parts(t[i:i + CH])
            dp = np.sign(np.diff(pp, prepend=lastp)); sg = pd.Series(dp).replace(0, np.nan)
            if np.isnan(sg.iloc[0]): sg.iloc[0] = lasts
            sg = sg.ffill().fillna(0).values; lastp, lasts = pp[-1], sg[-1]
            m = (sec >= S0) & (sec < S1) & np.isin(day, list(want))
            for d in np.unique(day[m]):
                q = m & (day == d); k = (sec[q] - S0).astype(np.int64); x = pp[q]; w = vv[q]
                A = out.setdefault(int(d), dict(o=np.full(NS, np.nan), h=np.full(NS, -np.inf), l=np.full(NS, np.inf), c=np.full(NS, np.nan),
                                               v=np.zeros(NS, np.int64), sv=np.zeros(NS, np.int64), n=np.zeros(NS, np.int64)))
                first = np.r_[True, k[1:] != k[:-1]]; last = np.r_[k[1:] != k[:-1], True]
                ko = k[first]; A["o"][ko] = np.where(np.isnan(A["o"][ko]), x[first], A["o"][ko])
                A["c"][k[last]] = x[last]
                np.maximum.at(A["h"], k, x); np.minimum.at(A["l"], k, x)
                A["v"] += np.bincount(k, w, NS).astype(np.int64); A["sv"] += np.bincount(k, sg[q] * w, NS).astype(np.int64); A["n"] += np.bincount(k, None, NS).astype(np.int64)
        print(f"{os.path.basename(f)}: {len(want)} days", flush=True)
        del z, t, p, v
    days = sorted(d for d in out if out[d]["n"].sum() >= 1000)
    res = {k: [] for k in ("o", "h", "l", "c", "v", "sv", "n")}
    for d in days:
        A = out[d]; c = pd.Series(A["c"]).ffill().bfill().values
        res["c"].append(c); res["o"].append(np.where(np.isnan(A["o"]), c, A["o"]))
        res["h"].append(np.where(np.isinf(A["h"]), c, A["h"])); res["l"].append(np.where(np.isinf(A["l"]), c, A["l"]))
        for k in ("v", "sv", "n"): res[k].append(A[k])
    res = {k: np.stack(x).astype(np.float32 if k in "ohlc" else np.int32) for k, x in res.items()}; res["day"] = np.array(days, np.int64)
    dst = os.path.join(DATA, "ticks", f"{root}_1s.npz"); np.savez_compressed(dst, **res)
    print(f"{len(days)} days, {pd.Timestamp(days[0], unit='D').date()} -> {pd.Timestamp(days[-1], unit='D').date()} | saved {dst} ({os.path.getsize(dst) / 1e6:,.0f} MB)")


if __name__ == "__main__":
    main()
