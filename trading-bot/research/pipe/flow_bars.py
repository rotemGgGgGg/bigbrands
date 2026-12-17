"""FLOW BARS - the MNQ tick files that carry bid / ask -> 1-second bars with the REAL aggressor side, 08:00-16:00 New York.
A trade at or above the ask = a buyer hit; at or below the bid = a seller hit; inside the spread = the tick rule.
Per second: o h l c (trades), bid and ask at the last trade, buy volume, sell volume, trades, the biggest single trade
(mx) and its side (mxs). Files without bid / ask are
skipped (re-export them from NinjaTrader with bid / ask: see pipe/README). Each day comes from the contract that traded the
most that day. Memory: the side is computed first and bid / ask freed before the rest is loaded.
    python pipe\\flow_bars.py      -> $EDGE_DATA/ticks/MNQ_flow_1s.npz
    set FLOW_S0=5 & set FLOW_TAG=_0500 & python pipe\\flow_bars.py   -> the same from 05:00 (MNQ_flow_1s_0500.npz)
"""
import os, glob, numpy as np, pandas as pd
from data import DATA
from sec_bars import local_parts, S0, S1, NS
CH = 20_000_000


def valid_quotes(p, b, a):
    """Rows where the export carries a real quote. Some exports have bid / ask = 0 (or crossed / absurd) on many rows; a
    0 bid made every short 'enter at 0' and stop out at once, a 0 ask made every trade a 'buy', and the mid jumped."""
    return (b > 0) & (a > 0) & (a >= b) & (a - b <= 20 * 0.25) & (np.abs(p - (a + b) / 2) <= 20 * 0.25)


def side_of(z):
    p = z["p"]; a = z["a"]; b = z["b"]; ok = valid_quotes(p, b, a)
    buy = ok & (p >= a); sell = ok & (p <= b); del a, b
    s = np.zeros(len(p), np.int8); s[buy] = 1; s[sell & ~buy] = -1
    inside = s == 0                                              # tick rule inside the spread
    if inside.any():
        d = np.sign(np.diff(p, prepend=p[0])).astype(np.int8); d = pd.Series(d).replace(0, np.nan).ffill().fillna(0).values.astype(np.int8)
        s[inside] = d[inside]
    return s


def main(root="MNQ"):
    files = [f for f in sorted(glob.glob(os.path.join(DATA, "ticks", f"{root} *.Last.npz"))) if "b" in np.load(f).files]
    if not files: raise SystemExit("no tick file with bid / ask")
    best = {}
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
        z = np.load(f); sd = side_of(z); p = z["p"]; t = z["t"]; v = z["v"]; bq = z["b"].astype(float); aq = z["a"].astype(float)
        bad = ~valid_quotes(p, bq, aq); print(f"{os.path.basename(f)}: {bad.mean():.1%} of rows without a real quote (ignored for bid / ask)", flush=True)
        bq[bad] = np.nan; aq[bad] = np.nan
        # bogus prints: a trade more than 20 ticks from the last real mid (spread legs, bad ticks) would 'touch' every stop
        mid = pd.Series((bq + aq) / 2).ffill().bfill().values; dev = np.abs(p - mid)
        wild = dev > 20 * 0.25
        print(f"{os.path.basename(f)}: {wild.mean():.2%} of trades more than 20 ticks from the mid (dropped), largest gap {np.nanmax(dev):,.2f} pts", flush=True)
        keep = ~wild; p, t, v, sd, bq, aq = p[keep], t[keep], v[keep], sd[keep], bq[keep], aq[keep]
        for i in range(0, len(t), CH):
            day, sec = local_parts(t[i:i + CH]); m = (sec >= S0) & (sec < S1) & np.isin(day, list(want))
            pp, vv, ss, bb, aa = p[i:i + CH], v[i:i + CH].astype(np.int64), sd[i:i + CH], bq[i:i + CH], aq[i:i + CH]
            for d in np.unique(day[m]):
                q = m & (day == d); k = (sec[q] - S0).astype(np.int64); x = pp[q]; w = vv[q]; s_ = ss[q]
                A = out.setdefault(int(d), dict(o=np.full(NS, np.nan), h=np.full(NS, -np.inf), l=np.full(NS, np.inf), c=np.full(NS, np.nan),
                                               bid=np.full(NS, np.nan), ask=np.full(NS, np.nan), bv=np.zeros(NS, np.int64), sv=np.zeros(NS, np.int64), n=np.zeros(NS, np.int64),
                                               mx=np.zeros(NS, np.int64), mxs=np.zeros(NS, np.int64)))
                first = np.r_[True, k[1:] != k[:-1]]; last = np.r_[k[1:] != k[:-1], True]
                ko = k[first]; A["o"][ko] = np.where(np.isnan(A["o"][ko]), x[first], A["o"][ko])
                A["c"][k[last]] = x[last]
                bq_, aq_ = bb[q], aa[q]; okq = ~np.isnan(bq_)                       # the last REAL quote of each second
                if okq.any():
                    kq = k[okq]; lq = np.r_[kq[1:] != kq[:-1], True]; A["bid"][kq[lq]] = bq_[okq][lq]; A["ask"][kq[lq]] = aq_[okq][lq]
                np.maximum.at(A["h"], k, x); np.minimum.at(A["l"], k, x)
                A["bv"] += np.bincount(k, w * (s_ > 0), NS).astype(np.int64); A["sv"] += np.bincount(k, w * (s_ < 0), NS).astype(np.int64)
                A["n"] += np.bincount(k, None, NS).astype(np.int64)
                big = np.zeros(NS, np.int64); np.maximum.at(big, k, w)                  # the biggest single trade of the second
                newer = big > A["mx"]
                if newer.any():                                                        # and its side (+1 buyer, -1 seller)
                    sgn = np.zeros(NS, np.int64); o_ = np.lexsort((w, k)); kk, ww, sv_ = k[o_], w[o_], s_[o_]
                    lastk = np.r_[kk[1:] != kk[:-1], True]; sgn[kk[lastk]] = sv_[lastk]
                    A["mxs"][newer] = sgn[newer]; A["mx"][newer] = big[newer]
        print(f"{os.path.basename(f)}: {len(want)} days", flush=True)
        del z, sd, p, t, v, bq, aq
    days = sorted(d for d in out if out[d]["n"].sum() >= 1000); res = {k: [] for k in ("o", "h", "l", "c", "bid", "ask", "bv", "sv", "n", "mx", "mxs")}
    for d in days:
        A = out[d]; c = pd.Series(A["c"]).ffill().bfill().values
        res["c"].append(c); res["o"].append(np.where(np.isnan(A["o"]), c, A["o"]))
        res["h"].append(np.where(np.isinf(A["h"]), c, A["h"])); res["l"].append(np.where(np.isinf(A["l"]), c, A["l"]))
        for k in ("bid", "ask"): res[k].append(pd.Series(A[k]).ffill().bfill().values)
        for k in ("bv", "sv", "n", "mx", "mxs"): res[k].append(A[k])
    res = {k: np.stack(x).astype(np.float32 if k in ("o", "h", "l", "c", "bid", "ask") else np.int32) for k, x in res.items()}; res["day"] = np.array(days, np.int64)
    dst = os.path.join(DATA, "ticks", f"{root}_flow_1s{os.environ.get('FLOW_TAG', '')}.npz"); np.savez_compressed(dst, **res)
    print(f"{len(days)} days, {pd.Timestamp(days[0], unit='D').date()} -> {pd.Timestamp(days[-1], unit='D').date()} | buy share {res['bv'].sum() / max(1, res['bv'].sum() + res['sv'].sum()):.1%} | saved {dst}")


if __name__ == "__main__":
    main()
