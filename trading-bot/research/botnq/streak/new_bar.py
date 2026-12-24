"""How close can the two entries get to the NEW bot's claim: ~20 trades a month, 0 losers, ~$3,760 a month?   Every target / stop / adds x every single cut and pair of cuts on 20 measures known before entry.
Size: one full loss = $3,900 (the 150K account). Realistic bar fills (1.25 points entry slip) and MFFU's $1.90. Chosen on Oct 2023 - 15 Dec 2025; judged on the next year and on 2018 - Oct 2023 (price-scaled).
Placebo: the same search with the measures shuffled between trades.   python new_bar.py"""
import json, sys, time, numpy as np, pandas as pd, his_profile as H, target_search as T; from multiprocessing import Pool; Y, O = T.Y, T.Y.O
CF = [(t, s, n, x) for t in (3, 4, 6, 8, 10, 15, 20, 30) for s in (40, 60, 100, 150, 200, 300) for n, x in ((0, 0), (1, 20), (2, 20), (1, 40), (2, 40)) if n * x < s]; S = {}
full = lambda c: (c[2] + 1) * (c[1] + 1.7) - c[3] * c[2] * (c[2] + 1) / 2; size = lambda c: max(1, min(int(3900 / (2 * full(c))), 150 // (c[2] + 1)))
def feats(Z, g):
    M = Z["M"]; di = g[:, 0].astype(int); s, m, lv = g[:, 1], g[:, 2].astype(int) + O, g[:, 3]; C = pd.DataFrame(M["c"]).ffill(axis=1).bfill(axis=1).values; r = np.arange(len(g)); adr = Z["adr"][di]; op = Z["op"][di]; hi, lo = np.nanmax(M["h"], 1), np.nanmin(M["l"], 1); p = np.maximum(di - 1, 0); bot = g[:, 2] >= 605; a = np.where(bot, 540, 0) + O; b = np.where(bot, 605, 360) + O; cl = pd.Series(C[:, -1]); ma = cl.rolling(20).mean().values
    hh = np.array([np.nanmax(M["h"][d, x:y]) for d, x, y in zip(di, a, b)]); ll = np.array([np.nanmin(M["l"][d, x:y]) for d, x, y in zip(di, a, b)]); ag = np.array([k - x - (np.nanargmax(M["h"][d, x:y]) if q > 0 else np.nanargmin(M["l"][d, x:y])) for d, x, y, q, k in zip(di, a, b, s, m)]); used = np.array([np.nanmax(M["h"][d, :k]) - np.nanmin(M["l"][d, :k]) for d, k in zip(di, m)]); br = np.array([np.nanmean(M["h"][d, k - 15:k] - M["l"][d, k - 15:k]) for d, k in zip(di, m)]); mean = np.array([C[d, :k].mean() for d, k in zip(di, m)])
    f = {f"run_{k}": (lv - C[di, m - 1 - k]) * s / adr for k in (5, 15, 30, 60, 120)}; f.update(minute=g[:, 2], after=m - b, age=ag, width=(hh - ll) / adr, adr=adr / lv, from_open=(lv - op) * s / adr, from_prev=(lv - C[p, -1]) * s / adr, beyond=np.where(s > 0, lv - hi[p], lo[p] - lv) / adr, prev_range=(hi[p] - lo[p]) / adr, prev_dir=(C[p, -1] - Z["op"][p]) * s / adr, trend5=(C[p, -1] - C[np.maximum(di - 6, 0), -1]) * s / adr, trend20=(C[p, -1] - ma[p]) * s / adr, used=used / adr, bars=br / adr, over_mean=(lv - mean) * s / adr); return pd.DataFrame(f)
def prep(how):
    if how in S: return S[how]
    Z, f, g, bot, m = H.base(how); d = Z["days"][g[:, 0].astype(int)]; k = np.ones(len(d), bool) if how == "raw" else np.asarray(d >= "2018-01-01"); g, bot, d = g[k], bot[k], d[k]; X = feats(Z, g); X["long"] = g[:, 1]; X["bot"] = bot; X["dow"] = d.weekday.values; S[how] = Z, f, g, d, X; return S[how]
def cuts(X, tr):                                                                          # thresholds come from the choosing period only
    o = []
    for c in X.columns[:-3]:
        for q in (.15, .3, .45, .55, .7, .85): v = float(X[c][tr].quantile(q)); o += [(c, 1, v), (c, -1, v)]
    return o + [("long", 1, 0), ("long", -1, 0), ("bot", 1, .5), ("bot", -1, .5)] + [("dow", 0, i) for i in range(5)]
def mask(X, c): v = X[c[0]].values; return v != c[2] if c[1] == 0 else (v >= c[2] if c[1] > 0 else v <= c[2])
def pairs(X, tr):
    c = cuts(X, tr); m = np.array([mask(X, q) for q in c]); a = np.nan_to_num(m[:, tr]).astype(np.float32); n = a @ a.T; i, j = np.where(np.triu((n >= 15 * 25.8) & (n <= 32 * 25.8))); return c, m, i, j
def pts(cfg, how): Z, f, g, d, X = prep(how); k = (cfg, how, "p"); S.setdefault(k, Y.sim(Z, g, f, *cfg)); return S[k][0] - .28 * (cfg[2] + 1) / 1.0, S[k][1]
def search(a):
    cfg, seed = a; Z, f, g, d, X = prep("raw"); tr = np.asarray(d < T.SPLIT); p, ex = pts(cfg, "raw")
    if seed: X = X.iloc[np.random.default_rng(seed).permutation(len(X))].reset_index(drop=True)
    c, m, i, j = S.setdefault(("pairs", seed), None) or S.__setitem__(("pairs", seed), pairs(X, tr)) or S[("pairs", seed)]; w = lambda v, t: ((m[:, t] * v[t]).astype(np.float32) @ m[:, t].T.astype(np.float32))[i, j]; L = (p < 0).astype(float); one = np.ones(len(p)); k = 2 * size(cfg)
    nt, lt, st, nv, lv, sv = w(one, tr), w(L, tr), w(p, tr), w(one, ~tr), w(L, ~tr), w(p, ~tr); usd = st * k / 25.8; o = []
    for nm, sc in (("few losers", np.where(usd >= 1500, lt * 1e5 - usd, 1e12)), ("most money", np.where(lt <= 3, -usd, 1e12))):
        for q in np.argsort(sc)[:15]:
            if sc[q] < 1e11: o.append((nm, float(sc[q]), cfg, [c[i[q]], c[j[q]]], [float(z[q]) for z in (nt / 25.8, lt, usd, nv / 11.5, lv, sv * k / 11.5)]))
    return seed, o
def pick(R, nm, n=20):                                                                     # best n, at most 3 per target / stop
    o, u = [], {}
    for r in sorted((r for r in R if r[0] == nm), key=lambda r: r[1]):
        if u.get(r[2], 0) < 3: u[r[2]] = u.get(r[2], 0) + 1; o.append(r)
        if len(o) == n: break
    return o
def trades(cfg, two, how):
    Z, f, g, d, X = prep(how); p, ex = pts(cfg, how); k = mask(X, two[0]) & mask(X, two[1]); _, _, ad, w = S[(cfg, how, "p")]; o, last = [], (-1, -1)
    for i in np.flatnonzero(k):
        if g[i, 0] == last[0] and g[i, 2] <= last[1]: continue
        last = (g[i, 0], ex[i]); o.append(i)
    o = np.array(o); return pd.DataFrame(dict(di=g[o, 0].astype(int), day=d[o], side=g[o, 1], minute=g[o, 2], pts=p[o], ex=ex[o], adds=ad[o], worst=w[o]))
if __name__ == "__main__":
    t0 = time.time(); prep("raw"); NP = 8
    with Pool(6) as p: Q = p.map(search, [(c, s) for s in range(NP + 1) for c in CF], 12)
    by = {s: [r for z, o in Q if z == s for r in o] for s in range(NP + 1)}; print(f"{len(CF)} exits x {len(pairs(prep('raw')[4], np.asarray(prep('raw')[3] < T.SPLIT))[2])} filters, {time.time()-t0:.0f}s\nhis claim: 20 trades a month, 0 losers in 38 months, $3,760 a month"); out = []
    for nm in ("few losers", "most money"):
        B = pick(by[0], nm); V = np.array([r[4] for r in B]); PL = [np.array([r[4] for r in pick(by[s], nm)]) for s in range(1, NP + 1)]
        print(f"\n== {nm}: top 20, median | choosing: {np.median(V[:,0]):.0f}/mo, losers {np.median(V[:,1]):.0f}, ${np.median(V[:,2]):,.0f}/mo | unseen year: losers {np.median(V[:,4]):.0f}, ${np.median(V[:,5]):,.0f}/mo, positive {np.mean(V[:,5]>0):.0%}"); print("   shuffled measures: losers", [int(np.median(z[:, 1])) for z in PL], "choosing $", [int(np.median(z[:, 2])) for z in PL], "| unseen losers", [int(np.median(z[:, 4])) for z in PL], "$", [int(np.median(z[:, 5])) for z in PL])
        for r in B[:8]:
            z = trades(r[2], r[3], "price"); k = 2 * size(r[2]); mo = (z.day.max() - z.day.min()).days / 30.4; X = trades(r[2], r[3], "raw"); a, b = X[X.day < T.SPLIT], X[X.day >= T.SPLIT]; print(f"  t{r[2][0]} s{r[2][1]} adds {r[2][2]}x{r[2][3]} {size(r[2])} MNQ | {[(q[0], q[1], round(q[2], 3)) for q in r[3]]} | choosing {len(a)/25.8:.0f}/mo L{int((a.pts<0).sum())} ${a.pts.sum()*k/25.8:,.0f} | unseen {len(b)/11.5:.0f}/mo L{int((b.pts<0).sum())} ${b.pts.sum()*k/11.5:,.0f} | 2018-23 L{int((z.pts<0).sum())} of {len(z)} ${z.pts.sum()*k/mo:,.0f}"); out.append(dict(goal=nm, cfg=r[2], cuts=r[3], choosing=r[4][:3], unseen=r[4][3:]))
    json.dump(out, open("new_bar.json", "w"), indent=1, default=float); print(f"{time.time()-t0:.0f}s")
