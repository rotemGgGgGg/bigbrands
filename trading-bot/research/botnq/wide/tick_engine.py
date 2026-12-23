"""Exact fills on the tick year. MNQ itself gives the ranges. Follow: market order 50 ms after the touch, at the ask / bid. Fade: limit at the edge, filled when a trade
goes one tick beyond. Target: a trade one tick beyond. Stop: market 50 ms after the stop price trades. Time exit: market. Path: ticks to the end of the entry second, then seconds."""
import os, json, numpy as np, pandas as pd, base as B
T = B.TMP; J = json.load(open(os.path.join(T, "wide_1s_days.json"))); IX = json.load(open(os.path.join(T, "wide_tick_index.json"))); SB = np.load(os.path.join(T, "wide_1s.npy"), mmap_mode="r")
TT = np.memmap(os.path.join(T, "wide_t.bin"), np.int64, "r"); QQ = np.memmap(os.path.join(T, "wide_q.bin"), np.float32, "r").reshape(-1, 3); DAY = {int(B.DAYS.get_loc(pd.Timestamp(d))): (k, d) for k, d in enumerate(J["days"]) if pd.Timestamp(d) in B.DAYS and d in IX}; LAT = 50_000_000; SECS = {}


def swap():
    """minutes of the tick year from MNQ itself, so ranges and touches are on the traded contract"""
    for di, (k, d) in DAY.items():
        s = np.asarray(SB[k]).reshape(-1, 60, 8)
        with np.errstate(all="ignore"): h, l = np.nanmax(s[:, :, 1], 1), np.nanmin(s[:, :, 2], 1)
        c = pd.DataFrame(s[:, :, 3]).ffill(axis=1).values[:, -1]; o = pd.DataFrame(s[:, :, 0]).bfill(axis=1).values[:, 0]; m = min(1380, len(h))
        for key, v in zip("ohlc", (o, h, l, c)): B.N[key][di] = np.nan; B.N[key][di, :m] = v[:m]


def day(di):
    k, d = DAY[di]; a, b = IX[d]; t0 = pd.Timestamp(d).tz_localize("America/New_York").value
    if di not in SECS:
        s = np.asarray(SB[k, B.O * 60:(B.O + B.END) * 60, :4]); SECS[di] = (np.nan_to_num(s[:, 1], nan=-1e9), np.nan_to_num(s[:, 2], nan=1e9))
    return TT[a:b], QQ[a:b], t0, SECS[di]


def enter(di, e, m, lv, w):
    """-> (time ns, price, touch time) of the real fill, or None"""
    t, q, t0, _ = day(di); i, j = np.searchsorted(t, [t0 + m * 60 * 10**9, t0 + (m + 1) * 60 * 10**9]); x = (q[i:j, 0] - lv) * e >= (.25 if w == "fade" else 0)
    if not x.any(): return None
    i += int(x.argmax())
    if w == "fade": return int(t[i]), float(lv), int(t[i])
    n = np.searchsorted(t, t[i] + LAT, "right") - 1; return int(t[i] + LAT), float(q[n, 2] if e > 0 else q[n, 1]), int(t[i])


def market(di, ns, s):                                                                    # price of closing a position of side s at time ns
    t, q, *_ = day(di); n = min(np.searchsorted(t, ns, "right") - 1, len(t) - 1); return float(q[n, 1] if s > 0 else q[n, 2])


def leg(di, ns, px, s, sl, tg, tm):
    """points of one contract before commission, one target"""
    t, q, t0, (hi, lo) = day(di); end = t0 + B.END * 60 * 10**9; stop = min(end - 10**9, ns + tm * 60 * 10**9) if tm else end - 10**9; k = int((ns - t0) // 10**9); K = int((stop - t0) // 10**9)
    i, j = np.searchsorted(t, [ns, t0 + (k + 1) * 10**9], "right"); f = (q[i:j, 0] - px) * s; a, b = f >= tg + .25, f <= -sl
    if a.any() or b.any():
        x, y = (a.argmax() if a.any() else 10**9), (b.argmax() if b.any() else 10**9); return tg if x < y else (market(di, int(t[i + y]) + LAT, s) - px) * s
    U, D = (hi[k + 1:K] - px, px - lo[k + 1:K]) if s > 0 else (px - lo[k + 1:K], hi[k + 1:K] - px); a, b = U >= tg + .25, D >= sl; x, y = (int(a.argmax()) if a.any() else 10**9), (int(b.argmax()) if b.any() else 10**9)
    if x == y == 10**9: return (market(di, stop, s) - px) * s
    if x < y: return tg
    c = t0 + (k + 1 + y) * 10**9; i, j = np.searchsorted(t, [c, c + 10**9]); f = (q[i:j, 0] - px) * s; g = np.flatnonzero(f <= -sl); z = np.flatnonzero(f >= tg + .25)      # same second: the ticks decide
    if x == y and len(z) and (not len(g) or z[0] < g[0]): return tg
    return (market(di, int(t[i + g[0]]) + LAT, s) - px) * s if len(g) else -sl - B.STOPSLIP


def trade(di, ns, px, s, sl, ex):
    a, _, tm, md = B.EX[ex]; r = leg(di, ns, px, s, sl, B.TG[a], B.TM[tm])
    return (r if not md else (r + leg(di, ns, px, s, sl, 3 * B.TG[a], B.TM[tm])) / 2) - B.COMM
