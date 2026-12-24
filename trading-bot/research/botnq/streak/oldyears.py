"""Version B on the years it was NOT chosen on: NQ and ES 1-minute bars 2011 - Oct 2023 (B was found on Oct 2023 - Dec 2026). Same rule, same bar rules as final.py, one position at a time.
Distances are scaled, because 10 points on NQ 2,500 is not 10 points on NQ 22,000: by price, by the average daily range, or not at all ("raw").
Slippage scales with the distances, the commission is the real 0.67 points.       python oldyears.py -> oldyears.json"""
import os, sys, json, pickle, numpy as np, pandas as pd
from multiprocessing import Pool
H = os.path.dirname(os.path.abspath(__file__)); DB = os.path.join(os.path.expanduser("~/edge-data"), "databento"); TMP = os.environ["BT_TMP"]; O = 360; END = 960; COMM, SLIP, STOPSLIP, TIMESLIP = .67, 1.25, .75, .25; CUT = pd.Timestamp("2023-10-23")
def load(sym):
    fn = os.path.join(TMP, f"old_{sym}.pkl")
    if os.path.exists(fn): return pickle.load(open(fn, "rb"))
    z = np.load(os.path.join(DB, sym + ".npz")); t = pd.to_datetime(z["t"] * 60, unit="s", utc=True).tz_convert("America/New_York").tz_localize(None); X = pd.DataFrame({k: z[k].astype(float) for k in "ohlc"}, index=t); X = X[~X.index.duplicated()].sort_index()
    ses = (X.index + pd.Timedelta("6h")).normalize(); col = np.asarray(((X.index - ses).total_seconds() // 60).astype(int)) + O; ok = col < 1380; n = pd.Series(1, index=ses).groupby(level=0).size(); days = pd.DatetimeIndex([d for d in n.index if n[d] >= 600 and d.weekday() < 5]); r = days.get_indexer(ses); ok &= r >= 0; M = {}
    for k in "ohlc": A = np.full((len(days), 1380), np.nan, np.float32); A[r[ok], col[ok]] = X[k].values[ok]; M[k] = A
    op = pd.DataFrame(M["o"][:, :60]).bfill(axis=1).values[:, 0]; rng = pd.Series(np.nanmax(M["h"], 1) - np.nanmin(M["l"], 1)); adr = rng.rolling(20).mean().shift(1).values; short = np.isnan(M["c"][:, O + 840:O + 955]).mean(1) > .5
    Z = dict(days=days, M=M, op=op, adr=adr, short=short); pickle.dump(Z, open(fn, "wb")); return Z
def signals(Z, a, b, u):
    M = Z["M"]; R, W = slice(a + O, b + O), slice(b + O, min(b + u, 930) + O); hi, lo = np.nanmax(M["h"][:, R], 1), np.nanmin(M["l"][:, R], 1); fine = np.isfinite(hi) & (np.isfinite(M["c"][:, R]).mean(1) > .5) & (hi > lo); out = []
    for s, lv, up in ((1, hi, M["h"][:, W]), (-1, -lo, -M["l"][:, W])): hit = np.nan_to_num(up, nan=-1e9) >= lv[:, None]; q = np.flatnonzero(hit.any(1) & fine); out.append(np.stack([q, np.full(len(q), s), hit[q].argmax(1) + b, lv[q] * s], 1))
    g = np.concatenate(out); return g[np.lexsort((g[:, 2], g[:, 0]))]
def first(M): return np.where(M.any(1), M.argmax(1), 10**6)
def sim(Z, g, f, t, sl, na, x, touch=True, slip=SLIP, comm=COMM):                         # -> points in scaled units over all contracts, exit minute, adds, worst open loss of the first contract
    M = Z["M"]; di, e, m, lv = g[:, 0].astype(int), g[:, 1], g[:, 2].astype(int), g[:, 3]; T_ = END - m.min(); ix = (m + O)[:, None] + np.arange(T_); bad = ix >= END + O; ix = np.minimum(ix, END + O - 1); n = len(g); r = np.arange(n); f = f[di]
    h, l, c, o = (np.where(bad, np.nan, M[k][di[:, None], ix]) for k in "hlco"); o0 = np.where(np.isfinite(o[:, 0]), o[:, 0], lv); px = (np.where(e > 0, np.maximum(lv, o0), np.minimum(lv, o0)) if touch else o0) + e * slip * f; P, s, F = px[:, None], e[:, None], f[:, None]
    up, dn = np.where(s > 0, h - P, P - l) / F, np.where(s > 0, P - l, h - P) / F; cl = (c - P) * s / F; near = np.where(e > 0, h[:, 0] - o0 < o0 - l[:, 0], o0 - l[:, 0] < h[:, 0] - o0)
    if touch: dn[:, 0] = np.where(near, dn[:, 0], -cl[:, 0])
    od = np.nan_to_num(-(o - P) * s / F, nan=-1e9); cl = pd.DataFrame(cl).ffill(axis=1).values; up, dn = np.nan_to_num(up, nan=-1e9), np.nan_to_num(dn, nan=-1e9); W = np.maximum.accumulate(dn, 1); col = np.arange(T_)[None]; last = END - 1 - m; tk = .25 / f; cm = comm / f; b = first(W >= sl)
    res, ex, ad, done = np.zeros(n), last.copy(), np.zeros(n, int), np.zeros(n, bool); at = None
    for q in range(na + 1):
        avg = -x * q / 2; hit = up >= (t + avg + tk)[:, None]; a = first(hit if at is None else hit & (col > at[:, None])); nx = first(W >= ((q + 1) * x + tk)[:, None]) if q < na else np.full(n, 10**6)
        win = ~done & (a <= last) & ((a < np.minimum(b, nx)) | ((a == 0) & (q == 0) & touch)); res[win] = ((q + 1) * (t - cm))[win]; ex[win] = a[win]; ad[win] = q; done |= win; stop = ~done & ~((nx <= last) & (nx <= b))
        hs = stop & (b <= last); end = np.where(hs, -np.maximum(sl, np.where(b > 0, od[r, np.minimum(b, T_ - 1)], 0)) - STOPSLIP, np.nan_to_num(cl[r, last]) - TIMESLIP); res[stop] = ((q + 1) * (end - avg - cm))[stop]; ex[hs] = b[hs]; ad[stop] = q; done |= stop; at = nx
    return res, m + ex, ad, np.maximum(W[r, np.minimum(ex, T_ - 1)], 0)
def scale(Z, how, ref):
    if how == "raw": return np.ones(len(Z["days"]))
    return Z["op"] / 22000. if how == "price" else Z["adr"] / ref
def trades(Z, how, ref, cfg=(10, 300, 2, 20), rg=(540, 605, 175), dow=2, dirn=1, **kw):
    f = scale(Z, how, ref); g = signals(Z, *rg); di = g[:, 0].astype(int); k = np.isfinite(f[di]) & (Z["days"].weekday.values[di] != dow)
    if dirn: k &= (g[:, 3] - Z["op"][di]) * g[:, 1] * dirn > 0
    g = g[k]; p, ex, ad, w = sim(Z, g, f, *cfg, **kw); keep = np.ones(len(g), bool); di = g[:, 0].astype(int)
    for i in range(1, len(g)):
        if di[i] == di[i - 1] and keep[i - 1] and g[i, 2] <= ex[i - 1]: keep[i] = False
    return pd.DataFrame(dict(di=di, day=Z["days"][di], side=g[:, 1], minute=g[:, 2], pts=p, ex=ex, adds=ad, worst=w))[keep].reset_index(drop=True)
def stat(p):
    p = np.asarray(p); w = p > 0; c = np.flatnonzero(np.r_[True, ~w, True]); q = np.r_[0, p.cumsum()]
    return dict(n=len(p), losers=int((~w).sum()), win=float(w.mean()), longest=int((np.diff(c) - 1).max()), avg=float(w.sum() / ((~w).sum() + 1)), mean=float(p.mean()), t=float(p.mean() / p.std() * len(p)**.5), worst=float(p.min()), dd=float((np.maximum.accumulate(q) - q).max()))
def show(n, r): print(f"{n:46s} n {r['n']:5d} losers {r['losers']:3d} win {r['win']:.2%} longest {r['longest']:4d} avg {r['avg']:4.0f} mean {r['mean']:+6.2f} t {r['t']:+.1f} worst {r['worst']:.0f} dd {r['dd']:.0f}", flush=True)
ZZ = {}
def rnd(a):                                                                               # same days, same number of trades; random minute of the same hours; side = above / below the day's open, as B's filter
    how, ref, seed = a; Z = ZZ.setdefault("NQ", load("NQ")); X = trades(Z, how, ref); X = X[X.day < CUT]; r = np.random.default_rng(seed); f = scale(Z, how, ref); di = X.di.values; m = r.integers(605, 780, len(di)); c = Z.setdefault("cf", pd.DataFrame(Z["M"]["c"]).ffill(axis=1).values); px = c[di, m + O - 1]; s = np.where(px >= Z["op"][di], 1, -1); p = sim(Z, np.stack([di, s, m, px], 1).astype(float), f, 10, 300, 2, 20, touch=False)[0]; q = stat(p); return q["win"], q["mean"], q["longest"]
if __name__ == "__main__":
    out = {}; Z = load("NQ"); E = load("ES"); d = Z["days"]; ref = float(np.nanmean(Z["adr"][d >= CUT])); re = float(np.nanmean(E["adr"][E["days"] >= CUT])); print("NQ days", len(d), d[0].date(), d[-1].date(), "mean ADR since Oct 2023", round(ref), "ES", round(re)); fe = {"adr": re}
    def add(n, X): out[n] = stat(X.pts); show(n, out[n])
    X = trades(Z, "raw", ref); add("NQ since Oct 2023 raw (check: known result)", X[X.day >= CUT])
    for how in ("price", "adr", "raw"):
        X = trades(Z, how, ref); add(f"NQ {how}: OLD years 2011 - Oct 2023", X[X.day < CUT]); add(f"NQ {how}: 2018 - Oct 2023", X[(X.day < CUT) & (X.day >= "2018-01-01")])
        if how != "raw": add(f"NQ {how}: since Oct 2023", X[X.day >= CUT])
        if how == "raw": continue
        for y, q in X.groupby(X.day.dt.year): add(f"   {how} {y}", q)
    X = trades(E, "adr", ref); add("ES adr: 2011 - Oct 2023", X[X.day < CUT]); add("ES adr: since Oct 2023", X[X.day >= CUT])
    print("--- each part of the rule, old years only")
    for how in ("price", "adr"):
        for n, kw in dict(chosen={}, no_filters=dict(dow=-1, dirn=0), only_direction=dict(dow=-1), direction_against=dict(dow=-1, dirn=-1), not_Monday=dict(dow=0), not_Tuesday=dict(dow=1), not_Thursday=dict(dow=3), not_Friday=dict(dow=4), range_0930_1005=dict(rg=(570, 605, 175)), range_0900_1000=dict(rg=(540, 600, 180)), range_0900_1015=dict(rg=(540, 615, 165)), range_0830_1005=dict(rg=(510, 605, 175)), range_0000_0600=dict(rg=(0, 360, 240)), no_adds=dict(cfg=(10, 300, 0, 0)), no_costs=dict(slip=0, comm=0)).items():
            X = trades(Z, how, ref, **kw); add(f"{how} {n}", X[X.day < CUT])
    with Pool(8) as p:
        for how in ("price", "adr"):
            R = np.array(p.map(rnd, [(how, ref, i) for i in range(200)], 5)); o = out[f"NQ {how}: OLD years 2011 - Oct 2023"]; out["random " + how] = dict(win=R[:, 0].mean(), mean=R[:, 1].mean(), longest=R[:, 2].mean(), beats_win=float((R[:, 0] < o["win"]).mean()), beats_mean=float((R[:, 1] < o["mean"]).mean())); print("random entries", how, {k: round(float(v), 4) for k, v in out["random " + how].items()})
    json.dump(out, open(os.path.join(H, "oldyears.json"), "w"), indent=1)
