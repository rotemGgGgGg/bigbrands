"""Theory Board backtest: every pre-registered idea from Edge Lab's Theory Board (T01-T34), rules frozen.

Data: NQ 1-minute (Databento), sessions 18:00 -> 17:00 NY, trades only 09:30-15:45 NY.
Blue zone = previous session close at 17:00 +/- 0.15% (about 45 pt at NQ 30,000; scales with price).  Ladder = VWAP(D-1, 16:00) +/- k*S (k = 1..3), half 0.1*S.
Each idea has exactly 3 target variants fixed in advance. One trade per idea per day. Cost 1 NQ point per trade.
Selection: the variant with the best average R on 2011-2019 (at least 100 trades). 2020-2026 is judged once.
PASS = 2020-26 average R > 0, t >= 3.3 (corrected for ~100 tests), >= 100 trades, and for level ideas a placebo
(all levels moved by a random 150-600 pt) with p < 0.05.
Skipped: T04 (needs ES data), T16 (option levels exist only for May-Nov 2026).

    python allo/theories.py            (~10-20 minutes; prints a table and writes allo/theories_results.json)
"""
import os, json, numpy as np, pandas as pd
import indicators as ind

DATA = os.path.join(os.path.expanduser(os.environ.get("EDGE_DATA", "~/edge-data")), "")
COST, T2, HP, PASS_T = 1.0, 0.5, 0.0015, 3.3       # cost per trade, 2 ticks, blue half-height (0.15% = ~45 pt at 30k), t threshold
EOD = 375                                          # 15:45 as RTH minute index
LEVEL_IDEAS = {"T01", "T02", "T03", "T05", "T06", "T08", "T09", "T10", "T11", "T12", "T15", "T17", "T18"} | {f"T{k}" for k in range(19, 35)}


# ---------------------------------------------------------------------------------------------- data
def load():
    z = np.load(DATA + "databento/NQ.npz")
    t = pd.to_datetime(z["t"] * 60, unit="s", utc=True).tz_convert("America/New_York").tz_localize(None)
    df = pd.DataFrame({k: z[k] for k in "ohlcv"}, index=t)
    df["sess"] = (df.index + pd.Timedelta(hours=6)).normalize()
    vx = ind.vxn(); vxd = vx.index.values if len(vx) else np.array([], "datetime64[ns]"); vxc = vx.values if len(vx) else np.array([])
    S, prev = [], None
    for d, g in df.groupby("sess"):
        if len(g) < 600 or d.weekday() >= 5: continue
        r = g.reindex(pd.date_range(d - pd.Timedelta(hours=6), periods=1380, freq="1min"))
        r["c"] = r.c.ffill().bfill()
        for k in "ohl": r[k] = r[k].fillna(r.c)
        r["v"] = r.v.fillna(0)
        a = {k: r[k].values.astype(float) for k in "ohlcv"}
        tp = (a["h"] + a["l"] + a["c"]) / 3; v = a["v"][:1320]
        vw = (tp[:1320] * v).sum() / max(v.sum(), 1); sg = np.sqrt((v * (tp[:1320] - vw) ** 2).sum() / max(v.sum(), 1))
        rth = {k: a[k][930:1320] for k in "ohlcv"}
        blk = [(a["h"][x:y].max(), a["l"][x:y].min()) for x, y in ((480, 720), (720, 960), (960, 1200))]
        eq = [(x + y) / 2 for x, y in blk]
        cur = dict(d=d, close=g.c.iloc[-1], vw=vw, sg=sg, pdh=rth["h"].max(), pdl=rth["l"].min(), **rth,
                   onh=a["h"][:930].max(), onl=a["l"][:930].min(), eq=eq, blk=blk)
        if prev is not None and len(prev["hist"]) >= 3:
            k = np.searchsorted(vxd, np.datetime64(d), side="left") - 1
            cur.update(C=prev["close"], M=prev["vw"], S=1.10 * np.mean([x[1] for x in prev["hist"][-3:]]), PDH=prev["pdh"], PDL=prev["pdl"],
                       vxn=float(vxc[k]) if k >= 0 else np.nan)
            S.append(cur)
        cur["hist"] = (prev["hist"] if prev else []) + [(vw, sg)]; cur["hist"] = cur["hist"][-3:]
        prev = cur
    for s in S:
        o, h, l, c, v = s["o"], s["h"], s["l"], s["c"], s["v"]
        s.update(o5=o[::5], h5=h.reshape(78, 5).max(1), l5=l.reshape(78, 5).min(1), c5=c[4::5], v5=v.reshape(78, 5).sum(1))
    for i, s in enumerate(S):                                   # rolling inputs from earlier days only
        past = S[max(0, i - 20):i]
        s["fh_rng_q25"] = np.percentile([p["h"][:60].max() - p["l"][:60].min() for p in past], 25) if len(past) >= 10 else np.nan
        s["am10_q90"] = np.percentile([max(p["h"][30:].max() - p["c"][29], p["c"][29] - p["l"][30:].min()) / p["c"][29] for p in past], 90) if len(past) >= 10 else np.nan
        nbp = S[max(0, i - 14):i]
        s["nb_sig"] = np.mean([np.abs(p["c"] / p["o"][0] - 1) for p in nbp], 0) if len(nbp) == 14 else None
    return S


# ---------------------------------------------------------------------------------------------- level context (shiftable for placebo)
def ctx(s, off=0.0):
    C = s["C"] + off; M = s["M"] + off; Sx = s["S"]; H = HP * s["C"]
    lad = [M + k * Sx for k in (-3, -2, -1, 1, 2, 3)]
    em = s["o"][0] * s["vxn"] / 100 * np.sqrt(1 / 365) if np.isfinite(s["vxn"]) else np.nan
    return dict(C=C, BL=C - H, BH=C + H, lad=lad, lh=0.1 * Sx, onh=s["onh"] + off, onl=s["onl"] + off, PDH=s["PDH"] + off, PDL=s["PDL"] + off,
                em=em, ivw=[s["o"][0] + off + m * em for m in (-2, -1.5, -1, -0.5, 0.5, 1, 1.5, 2)] if np.isfinite(em) else [], off=off)


# ---------------------------------------------------------------------------------------------- building blocks
def fvgs(s, a, b):
    h5, l5 = s["h5"], s["l5"]; out = []
    for i in range(max(a, 2), min(b, 75)):
        if h5[i - 2] < l5[i]: out.append((i, 1, h5[i - 2], l5[i]))
        elif l5[i - 2] > h5[i]: out.append((i, -1, h5[i], l5[i - 2]))
    return out


def fvg_order(i, d, lo, hi, exp=60, stop=None):
    e = hi if d == 1 else lo
    st = stop if stop is not None else (lo - T2 if d == 1 else hi + T2)
    return dict(m=5 * i + 5, d=d, e=e, st=st, lim=True, exp=exp)


def mkt(i5, d, st, s):
    return dict(m=5 * i5 + 5, d=d, e=s["c5"][i5], st=st, lim=False)


def touch(s, X, a=0, b=72):
    """First 5m bar in [a, b) that enters the blue zone from outside; direction = the side price came from (+1 from above -> long).
    If the day opens inside the zone, wait until price has closed outside it."""
    o5, h5, l5, c5 = s["o5"], s["h5"], s["l5"], s["c5"]
    side = 1 if o5[a] > X["BH"] else (-1 if o5[a] < X["BL"] else 0)
    for i in range(a, b):
        if side and l5[i] <= X["BH"] and h5[i] >= X["BL"]: return i, side
        if c5[i] > X["BH"]: side = 1
        elif c5[i] < X["BL"]: side = -1
    return None, 0


def ext(s, a, b, d):
    return s["l5"][a:b + 1].min() if d == 1 else s["h5"][a:b + 1].max()


def next_lad(X, e, d, k=1):
    c = sorted(x - X["lh"] for x in X["lad"] if x - X["lh"] > e) if d == 1 else sorted((x + X["lh"] for x in X["lad"] if x + X["lh"] < e), reverse=True)
    return ("px", c[k - 1]) if len(c) >= k else None


def away_close(s, X, i0, d, n=12):
    """After a touch: first 5m close back outside the zone on the side price came from."""
    for i in range(i0, min(i0 + n, 74)):
        if (d == 1 and s["c5"][i] > X["BH"]) or (d == -1 and s["c5"][i] < X["BL"]): return i
    return None


def gap_dir(s, X):
    op = s["o"][0]
    if abs(op - X["C"]) < 0.003 * op: return 0
    return 1 if op > X["BH"] else (-1 if op < X["BL"] else 0)


def mss_1m(s, m0, d, look=10, within=60):
    """1-minute close beyond the high (long) / low (short) of the previous `look` minutes, after minute m0."""
    h, l, c = s["h"], s["l"], s["c"]
    for j in range(m0 + look, min(m0 + within, EOD - 5)):
        if d == 1 and c[j] > h[j - look:j].max(): return j
        if d == -1 and c[j] < l[j - look:j].min(): return j
    return None


# ---------------------------------------------------------------------------------------------- the ideas
# each returns a list of order dicts (time ordered) and 3 target specs: R multiple, ("px", price) (taken only if >= 3R), "eod"
def T01(s, X):
    out = []
    for i in range(1, 70):
        h5, l5, c5 = s["h5"], s["l5"], s["c5"]
        if h5[i] > X["BH"] and c5[i] < X["BH"] and c5[i - 1] < X["BH"]: d = -1
        elif l5[i] < X["BL"] and c5[i] > X["BL"] and c5[i - 1] > X["BL"]: d = 1
        else: continue
        for j, fd, lo, hi in fvgs(s, i + 1, i + 7):
            if fd == d: out.append(fvg_order(j, d, lo, hi)); break
        if out: break
    return out, [3, 5, "lad"]


def T02(s, X):
    i, d = touch(s, X)
    if i is None: return [], [3, 5, "lad"]
    prior = [f for f in fvgs(s, max(2, i - 12), i + 1) if f[1] == -d]
    if not prior: return [], [3, 5, "lad"]
    _, _, lo, hi = prior[-1]
    for k in range(i + 1, min(i + 13, 74)):
        if (d == 1 and s["c5"][k] > hi) or (d == -1 and s["c5"][k] < lo):
            return [dict(m=5 * k + 5, d=d, e=hi if d == 1 else lo, st=(lo - T2) if d == 1 else (hi + T2), lim=True, exp=60)], [3, 5, "lad"]
    return [], [3, 5, "lad"]


def T03(s, X):
    i, d = touch(s, X)
    if i is None: return [], ["ext", 4, 3]
    L = ext(s, i, i, d); best = L
    for f in fvgs(s, i + 1, 72):
        j, fd, lo, hi = f
        if fd != d: continue
        L = ext(s, i, j, d)
        P = s["h5"][i:j + 1].max() if d == 1 else s["l5"][i:j + 1].min()
        rng = abs(P - L)
        if rng < 0.002 * s["o"][0]: continue
        ce = (lo + hi) / 2; f62 = P - d * 0.62 * rng; f79 = P - d * 0.79 * rng
        if min(f62, f79) <= ce <= max(f62, f79):
            o = dict(m=5 * j + 5, d=d, e=ce, st=f79 - d * T2, lim=True, exp=60, ext=P + d * 0.27 * rng)
            return [o], ["ext", 4, 3]
    return [], ["ext", 4, 3]


def T05(s, X):
    for i in range(1, 12):
        h5, l5, c5 = s["h5"], s["l5"], s["c5"]
        if h5[i] > X["onh"] and c5[i] < X["onh"]: d = -1
        elif l5[i] < X["onl"] and c5[i] > X["onl"]: d = 1
        else: continue
        for j, fd, lo, hi in fvgs(s, i + 1, i + 7):
            if fd == d: return [fvg_order(j, d, lo, hi)], ["blue", 3, 5]
        return [], ["blue", 3, 5]
    return [], ["blue", 3, 5]


def T06(s, X):
    g = gap_dir(s, X)
    if not g: return [], ["bnear", "bmid", 3]
    d = -g
    for j, fd, lo, hi in fvgs(s, 1, 30):
        if fd == d: return [fvg_order(j, d, lo, hi)], ["bnear", "bmid", 3]
    return [], ["bnear", "bmid", 3]


def bpr(s, a, b, inside=None):
    F = fvgs(s, a, b)
    for x in range(len(F)):
        for y in range(x):
            j1, d1, lo1, hi1 = F[y]; j2, d2, lo2, hi2 = F[x]
            if d1 == d2 or j2 - j1 > 24: continue
            lo, hi = max(lo1, lo2), min(hi1, hi2)
            if lo >= hi: continue
            if inside and not (inside[0] <= lo and hi <= inside[1]): continue
            for k in range(j2 + 1, min(j2 + 13, 74)):
                if s["c5"][k] > hi: return [dict(m=5 * k + 5, d=1, e=hi, st=lo - T2, lim=True, exp=60)]
                if s["c5"][k] < lo: return [dict(m=5 * k + 5, d=-1, e=lo, st=hi + T2, lim=True, exp=60)]
    return []


def T07(s, X): return bpr(s, 1, 72), [4, "blue", 3]


def T08(s, X):
    for j, fd, lo, hi in fvgs(s, 6, 18):
        if (fd == 1 and X["BL"] > hi) or (fd == -1 and X["BH"] < lo):
            st = s["l5"][j - 2] - T2 if fd == 1 else s["h5"][j - 2] + T2
            return [fvg_order(j, fd, lo, hi, stop=st)], ["blue", 3, 5]
    return [], ["blue", 3, 5]


def T09(s, X):
    i, d = touch(s, X)
    if i is None: return [], [3, 5, "lad"]
    k = i
    while k > 0 and not ((d == 1 and s["c5"][k] > s["o5"][k]) or (d == -1 and s["c5"][k] < s["o5"][k])): k -= 1
    if k <= 0: return [], [3, 5, "lad"]
    lo, hi = s["l5"][k], s["h5"][k]
    for j in range(i + 1, min(i + 25, 74)):
        if (d == 1 and s["c5"][j] > hi) or (d == -1 and s["c5"][j] < lo):
            return [dict(m=5 * j + 5, d=d, e=hi if d == 1 else lo, st=(lo - T2) if d == 1 else (hi + T2), lim=True, exp=60)], [3, 5, "lad"]
    return [], [3, 5, "lad"]


def T10(s, X):
    c5, h5, l5 = s["c5"], s["h5"], s["l5"]; lh = X["lh"]
    for i in range(1, 70):
        for x in X["lad"]:
            lo, hi = x - lh, x + lh
            if c5[i - 1] < lo and c5[i] > hi: d = 1
            elif c5[i - 1] > hi and c5[i] < lo: d = -1
            else: continue
            for k in range(i + 1, min(i + 13, 74)):
                if (d == 1 and c5[k] < lo) or (d == -1 and c5[k] > hi): break
                if (d == 1 and l5[k] <= hi) or (d == -1 and h5[k] >= lo):
                    return [dict(m=5 * k, d=d, e=hi if d == 1 else lo, st=(lo - T2) if d == 1 else (hi + T2), lim=True, exp=5)], ["lad", "lad2", 3]
            return [], ["lad", "lad2", 3]
    return [], ["lad", "lad2", 3]


def T11(s, X):
    if not X["ivw"]: return [], ["open", 3, 5]
    up, dn = X["ivw"][5], X["ivw"][2]                       # +/- 1 sigma
    for i in range(1, 72):
        if s["h5"][i] > up and s["c5"][i] < up: return [mkt(i, -1, s["h5"][i] + T2, s)], ["open", 3, 5]
        if s["l5"][i] < dn and s["c5"][i] > dn: return [mkt(i, 1, s["l5"][i] - T2, s)], ["open", 3, 5]
    return [], ["open", 3, 5]


def T12(s, X):
    for i in range(1, 70):
        if s["l5"][i] < X["PDL"] and s["c5"][i] > X["PDL"]: d = 1
        elif s["h5"][i] > X["PDH"] and s["c5"][i] < X["PDH"]: d = -1
        else: continue
        for j, fd, lo, hi in fvgs(s, i + 1, i + 7):
            if fd == d: return [fvg_order(j, d, lo, hi)], ["blue", 3, 5]
        return [], ["blue", 3, 5]
    return [], ["blue", 3, 5]


def eq_at(s, m, off=0.0):
    a = 930 + m
    return (s["eq"][0] if a < 960 else s["eq"][1] if a < 1200 else s["eq"][2]) + off


def T13(s, X):
    for j, fd, lo, hi in fvgs(s, 1, 72):
        eq = eq_at(s, 5 * j + 5)
        if (fd == 1 and hi < eq) or (fd == -1 and lo > eq):
            return [fvg_order(j, fd, lo, hi)], ["blk", 4, 3]
    return [], ["blk", 4, 3]


def T14(s, X):
    if not np.isfinite(s["fh_rng_q25"]): return [], ["r3", "r5", "eod"]
    hi, lo = s["h"][:60].max(), s["l"][:60].min(); rng = hi - lo
    if rng > s["fh_rng_q25"]: return [], ["r3", "r5", "eod"]
    for i in range(12, 72):
        if s["c5"][i] > hi: o = mkt(i, 1, (hi + lo) / 2, s); o["rng"] = rng; return [o], ["r3", "r5", "eod"]
        if s["c5"][i] < lo: o = mkt(i, -1, (hi + lo) / 2, s); o["rng"] = rng; return [o], ["r3", "r5", "eod"]
    return [], ["r3", "r5", "eod"]


def nb_entries(s):
    if s["nb_sig"] is None: return []
    op = s["o"][0]; pc = s["pc"]; up = max(op, pc) * (1 + s["nb_sig"]); lo = min(op, pc) * (1 - s["nb_sig"]); dev = op * s["nb_sig"]
    out = []
    for t in range(30, EOD - 14, 30):
        px = s["c"][t - 1]
        if px > up[t - 1]: out.append((t, 1, px, dev[t - 1]))
        elif px < lo[t - 1]: out.append((t, -1, px, dev[t - 1]))
    return out


def T15(s, X):
    for t, d, px, dev in nb_entries(s):
        if (d == 1 and X["BH"] < px and px - X["BL"] <= dev) or (d == -1 and X["BL"] > px and X["BH"] - px <= dev):
            return [dict(m=t, d=d, e=px, st=(X["BL"] - T2) if d == 1 else (X["BH"] + T2), lim=False)], ["eod", 5, 3]
    return [], ["eod", 5, 3]


def T17(s, X):
    if not np.isfinite(s["am10_q90"]): return [], ["p10", 3, 5]
    p = s["c"][29]; up, dn = p * (1 + s["am10_q90"]) + X["off"], p * (1 - s["am10_q90"]) + X["off"]
    for i in range(6, 72):
        if s["h5"][i] > up and s["c5"][i] < up: o = mkt(i, -1, s["h5"][i] + T2, s); o["p10"] = p + X["off"]; return [o], ["p10", 3, 5]
        if s["l5"][i] < dn and s["c5"][i] > dn: o = mkt(i, 1, s["l5"][i] - T2, s); o["p10"] = p + X["off"]; return [o], ["p10", 3, 5]
    return [], ["p10", 3, 5]


def T18(s, X):
    g = gap_dir(s, X)
    if not g: return [], [4, 6, "eod"]
    if s["l"][:30].min() <= X["BH"] and s["h"][:30].max() >= X["BL"]: return [], [4, 6, "eod"]
    for j, fd, lo, hi in fvgs(s, 6, 72):
        if fd == g: return [fvg_order(j, g, lo, hi)], [4, 6, "eod"]
    return [], [4, 6, "eod"]


# ---- blue touch family
def T19(s, X):
    i, d = touch(s, X)
    if i is None: return [], [3, 4, "lad"]
    k = i
    while k > 0 and ((d == 1 and s["c5"][k] < s["o5"][k]) or (d == -1 and s["c5"][k] > s["o5"][k])): k -= 1
    lvl = s["o5"][k + 1] if k < i else s["o5"][i]
    for j in range(i + 1, min(i + 13, 74)):
        if (d == 1 and s["c5"][j] > lvl) or (d == -1 and s["c5"][j] < lvl):
            st = ext(s, i, j, d) - d * T2
            return [dict(m=5 * j + 5, d=d, e=lvl, st=st, lim=True, exp=30)], [3, 4, "lad"]
    return [], [3, 4, "lad"]


def T20(s, X, gap_only=False):
    i, d = touch(s, X)
    if i is None or (gap_only and gap_dir(s, X) != d): return [], [3, 5, "eod"]
    m0 = 5 * i; j = mss_1m(s, m0, d)
    if j is None: return [], [3, 5, "eod"]
    st = (s["l"][m0:j + 1].min() - T2) if d == 1 else (s["h"][m0:j + 1].max() + T2)
    return [dict(m=j + 1, d=d, e=s["c"][j], st=st, lim=False)], [3, 5, "eod"]


def T21(s, X):
    i, d = touch(s, X)
    if i is None: return [], [3, 4, 5]
    out1 = away_close(s, X, i, d)
    if out1 is None: return [], [3, 4, 5]
    E1 = ext(s, i, out1, d)
    for k in range(out1 + 1, min(out1 + 25, 72)):
        if s["l5"][k] <= X["BH"] and s["h5"][k] >= X["BL"]:
            if (d == 1 and s["l5"][k] < E1) or (d == -1 and s["h5"][k] > E1): return [], [3, 4, 5]
            for j in range(k, min(k + 6, 74)):
                if (d == 1 and s["c5"][j] > s["o5"][j] and s["c5"][j] > s["h5"][j - 1]) or (d == -1 and s["c5"][j] < s["o5"][j] and s["c5"][j] < s["l5"][j - 1]):
                    return [mkt(j, d, E1 - d * T2, s)], [3, 4, 5]
            return [], [3, 4, 5]
    return [], [3, 4, 5]


def touch_fvg(s, X, a=0, b=72, stop_touch=True):
    i, d = touch(s, X, a, b)
    if i is None: return []
    for j, fd, lo, hi in fvgs(s, i + 1, i + 13):
        if fd == d:
            st = ext(s, i, j, d) - d * T2 if stop_touch else None
            return [fvg_order(j, d, lo, hi, stop=st)]
    return []


def T22(s, X): return touch_fvg(s, X, 6, 18), [3, 4, 5]
def T23(s, X): return bpr(s, 1, 72, inside=(X["BL"], X["BH"])), [3, 4, 5]
def T24(s, X): return T20(s, X, gap_only=True)[0], [3, "open", 5]


def T25(s, X):
    i, d = touch(s, X)
    if i is None: return [], [3, 4, 5]
    st = X["BL"] - T2 if d == 1 else X["BH"] + T2
    return [dict(m=5 * i, d=d, e=X["C"], st=st, lim=True, exp=120)], [3, 4, 5]


def T26(s, X):
    i, d = touch(s, X)
    if i is None: return [], [3, 5, "eod"]
    for j in range(i, 70):
        if (d == 1 and s["c5"][j] < X["BL"]) or (d == -1 and s["c5"][j] > X["BH"]):
            nd = -d; e = X["BL"] if nd == -1 else X["BH"]
            return [dict(m=5 * j + 5, d=nd, e=e, st=X["C"], lim=True, exp=60)], [3, 5, "eod"]
        if (d == 1 and s["c5"][j] > X["BH"]) or (d == -1 and s["c5"][j] < X["BL"]): break
    return [], [3, 5, "eod"]


def T27(s, X):
    i, d = touch(s, X)
    if i is None: return [], [3, 4, 5]
    o5, c5 = s["o5"], s["c5"]
    for j in range(max(i, 1), min(i + 7, 74)):
        if d == 1 and c5[j - 1] < o5[j - 1] and c5[j] > o5[j] and o5[j] <= c5[j - 1] and c5[j] >= o5[j - 1]:
            return [mkt(j, 1, min(s["l5"][j], s["l5"][j - 1]) - T2, s)], [3, 4, 5]
        if d == -1 and c5[j - 1] > o5[j - 1] and c5[j] < o5[j] and o5[j] >= c5[j - 1] and c5[j] <= o5[j - 1]:
            return [mkt(j, -1, max(s["h5"][j], s["h5"][j - 1]) + T2, s)], [3, 4, 5]
    return [], [3, 4, 5]


def T28(s, X):
    i, d = touch(s, X)
    if i is None: return [], [4, 6, "lad"]
    h, l, c = s["h"], s["l"], s["c"]; m0 = 5 * i
    for j in range(max(m0 - 10, 2), min(m0 + 30, EOD - 5)):
        if d == 1 and l[j - 2] > h[j]: lo, hi = h[j], l[j - 2]
        elif d == -1 and h[j - 2] < l[j]: lo, hi = h[j - 2], l[j]
        else: continue
        for k in range(j + 1, min(j + 30, EOD - 5)):
            if (d == 1 and c[k] > hi) or (d == -1 and c[k] < lo):
                return [dict(m=k + 1, d=d, e=hi if d == 1 else lo, st=(lo - T2) if d == 1 else (hi + T2), lim=True, exp=30)], [4, 6, "lad"]
    return [], [4, 6, "lad"]


def T29(s, X):
    i, d = touch(s, X, 0, 18)
    if i is None: return [], ["eod", 5, 3]
    for t, nd, px, dev in nb_entries(s):
        if t > 5 * i + 5 and nd == d:
            return [dict(m=t, d=d, e=px, st=px - 0.25 * dev if d == 1 else px + 1.5 * dev, lim=False)], ["eod", 5, 3]
    return [], ["eod", 5, 3]


def touch_close(s, X):
    i, d = touch(s, X)
    if i is None: return None
    j = away_close(s, X, i, d)
    return None if j is None else mkt(j, d, (X["BL"] - T2) if d == 1 else (X["BH"] + T2), s)


def T30(s, X):
    if not any(X["BL"] <= x <= X["BH"] for x in X["lad"]): return [], [3, "lad", 4]
    o = touch_close(s, X); return ([o] if o else []), [3, "lad", 4]


def T31(s, X): return touch_fvg(s, X, 0, 12, stop_touch=False), [3, 4, 5]


def T32(s, X):
    i, d = touch(s, X)
    if i is None or i < 6: return [], [3, 4, 5]
    if s["v5"][i] < 2 * s["v5"][max(0, i - 20):i].mean(): return [], [3, 4, 5]
    j = i + 1
    if j >= 74: return [], [3, 4, 5]
    if (d == 1 and s["c5"][j] > s["o5"][j]) or (d == -1 and s["c5"][j] < s["o5"][j]):
        st = min(s["l5"][i], s["l5"][j]) - T2 if d == 1 else max(s["h5"][i], s["h5"][j]) + T2
        return [mkt(j, d, st, s)], [3, 4, 5]
    return [], [3, 4, 5]


def T33(s, X):
    o = touch_close(s, X)
    if not o: return [], ["eqx", 3, 4]
    eq = eq_at(s, o["m"], X["off"])
    if (o["d"] == 1 and X["C"] < eq) or (o["d"] == -1 and X["C"] > eq): o["eqx"] = eq; return [o], ["eqx", 3, 4]
    return [], ["eqx", 3, 4]


def T34(s, X):
    if not any(X["BL"] <= w <= X["BH"] for w in X["ivw"]): return [], [3, 4, 5]
    o = touch_close(s, X); return ([o] if o else []), [3, 4, 5]


IDEAS = {k: v for k, v in globals().items() if k.startswith("T") and k[1:].isdigit() and callable(v)}


# ---------------------------------------------------------------------------------------------- execution
def target_px(o, tg, s, X):
    e, d = o["e"], o["d"]
    if isinstance(tg, (int, float)): return e + d * tg * abs(e - o["st"]), False
    if tg == "eod": return None, False
    if tg in ("r3", "r5"): return e + d * (3 if tg == "r3" else 5) * o["rng"], False
    p = {"lad": lambda: next_lad(X, e, d, 1), "lad2": lambda: next_lad(X, e, d, 2),
         "blue": lambda: ("px", X["BL"] if d == 1 else X["BH"]), "bnear": lambda: ("px", X["BL"] if d == 1 else X["BH"]),
         "bmid": lambda: ("px", X["C"]), "open": lambda: ("px", s["o"][0] + X["off"]), "ext": lambda: ("px", o.get("ext")),
         "p10": lambda: ("px", o.get("p10")), "eqx": lambda: ("px", o.get("eqx")),
         "blk": lambda: ("px", s["blk"][0 if 930 + o["m"] < 960 else 1 if 930 + o["m"] < 1200 else 2][0 if d == 1 else 1] + X["off"])}[tg]()
    if p is None or p[1] is None: return "skip", True
    if tg in ("blue", "bnear") and (p[1] - e) * d <= 0: return "skip", True
    return p[1], True


def execute(s, X, o, tg, info=None):
    h, l, c = s["h"], s["l"], s["c"]; d, e, st = o["d"], o["e"], o["st"]
    R = abs(e - st)
    if R <= 0 or (st - e) * d >= 0: return None
    tp, need3 = target_px(o, tg, s, X)
    if tp == "skip": return None
    if tp is not None and need3 and (tp - e) * d < 3 * R: return None
    if tp is not None and (tp - e) * d <= 0: return None
    m = o["m"]
    if m >= EOD: return None
    if o["lim"]:
        f = None
        for j in range(m, min(m + o["exp"], EOD)):
            if (d == 1 and l[j] <= e) or (d == -1 and h[j] >= e): f = j; break
        if f is None: return None
        if info is not None: info.update(fill=f, tp=tp, exit=f)
        if (d == 1 and l[f] <= st) or (d == -1 and h[f] >= st): return -1.0 - COST / R
        start = f + 1
    else: start = m
    if info is not None: info.update(fill=start if not o["lim"] else info["fill"], tp=tp)
    for j in range(start, EOD):
        if info is not None: info["exit"] = j
        if (d == 1 and l[j] <= st) or (d == -1 and h[j] >= st): return -1.0 - COST / R
        if tp is not None and ((d == 1 and h[j] >= tp) or (d == -1 and l[j] <= tp)): return (tp - e) * d / R - COST / R
    return (c[EOD - 1] - e) * d / R - COST / R


def run_idea(S, name, off_fn=None):
    f = IDEAS[name]; res = {0: [], 1: [], 2: []}
    for s in S:
        X = ctx(s, off_fn() if off_fn else 0.0)
        orders, tgs = f(s, X)
        for v, tg in enumerate(tgs):
            for o in orders:
                r = execute(s, X, o, tg)
                if r is not None: res[v].append((s["d"].year, r)); break
    return res, tgs


def st(rows, a, b):
    r = np.array([x for y, x in rows if a <= y <= b])
    if len(r) < 2: return dict(n=len(r), win=np.nan, avg=np.nan, t=np.nan)
    return dict(n=len(r), win=float((r > 0).mean() * 100), avg=float(r.mean()), t=float(r.mean() / r.std(ddof=1) * np.sqrt(len(r))))


if __name__ == "__main__":
    S = load()
    for k in range(1, len(S)): S[k]["pc"] = S[k - 1]["c"][-1]
    S = S[20:]
    print(f"{len(S)} days {S[0]['d'].date()} .. {S[-1]['d'].date()}\n", flush=True)
    print(" idea  target  |   2011-19:  n   win%   avgR     t  |   2020-26:  n   win%   avgR     t  | verdict")
    out = {}; rng = np.random.default_rng(3)
    for name in sorted(IDEAS):
        res, tgs = run_idea(S, name)
        ins = [st(res[v], 2011, 2019) for v in range(3)]
        ok = [v for v in range(3) if ins[v]["n"] >= 100 and np.isfinite(ins[v]["avg"])]
        if not ok:
            print(f" {name}  {'-':6}  | not enough trades (best {max(x['n'] for x in ins)} in 2011-19)", flush=True)
            out[name] = dict(verdict="few trades", n_is=max(x["n"] for x in ins)); continue
        v = max(ok, key=lambda k: ins[k]["avg"]); a = ins[v]; b = st(res[v], 2020, 2026)
        passed = b["n"] >= 100 and b["avg"] > 0 and b["t"] >= PASS_T; p = None
        if passed and name in LEVEL_IDEAS:
            oos = [s for s in S if s["d"].year >= 2020]; pl = []
            for _ in range(20):
                rr, _ = run_idea(oos, name, lambda: rng.choice([-1, 1]) * rng.uniform(150, 600))
                x = [r for _, r in rr[v]]; pl.append(np.mean(x) if x else np.nan)
            pl = np.array(pl); p = float((np.sum(pl >= b["avg"]) + 1) / (np.sum(np.isfinite(pl)) + 1)); passed = p < 0.05
        verdict = "PASS" if passed else "fail"
        print(f" {name}  {str(tgs[v]):6}  | {a['n']:5d} {a['win']:5.1f} {a['avg']:+.3f} {a['t']:6.2f}  | {b['n']:5d} {b['win']:5.1f} {b['avg']:+.3f} {b['t']:6.2f}  | {verdict}"
              + (f" (placebo p {p:.2f})" if p is not None else ""), flush=True)
        out[name] = dict(verdict=verdict, target=str(tgs[v]), is_=a, oos=b, placebo_p=p,
                         variants=[dict(target=str(t), is_=ins[k], oos=st(res[k], 2020, 2026)) for k, t in enumerate(tgs)])
    json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "theories_results.json"), "w"), indent=1, default=float)
    print(f"\nPASS: {[k for k, x in out.items() if x['verdict'] == 'PASS'] or 'none'}   (T04 and T16 skipped: no data)")
    print("Results saved to allo/theories_results.json - paste the table back.")
