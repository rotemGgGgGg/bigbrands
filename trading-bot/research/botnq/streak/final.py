"""The two chosen versions over the whole 38 months, ONE position at a time (a futures account nets, so the other side is skipped while a trade is open).
Ticks where they exist, 1-minute bars before. Neighbours of each version, and how surprising the surviving streak is.    python final.py -> final.json, final_trades.csv"""
import os, json, sys, numpy as np, pandas as pd, streak_search as S, tick_engine as T, judge as J; from multiprocessing import Pool; B = S.B
W = 1; V = {"A": (4, 200, 1, 20, "not Thursday", "1H structure with"), "B": (10, 400, 2, 20, "not Wednesday", "day direction with")}
FN = {n: i for i, n in enumerate(B.FN)}
def bar(sg, t, sl, na, x):                                                                # one trade on bars -> points over all units, exit minute, adds, worst open loss of the first unit
    up, dn, cl, od = (z[0] for z in S.path(sg[None])); m = int(sg[2]); last = B.END - 1 - m; k = 0; k_at = -1
    for i in range(last + 1):
        worst = dn[:i + 1].max(); avg = -x * k / 2
        if (i > k_at if k else True) and up[i] >= t + avg + .25 and (dn[i] < sl) and (i == 0 or k == na or dn[i] < (k + 1) * x + .25): return (k + 1) * (t - B.COMM), m + i, k, worst
        if dn[i] >= sl:
            while k < na and dn[i] >= (k + 1) * x + .25: k += 1
            return (k + 1) * (-max(sl, od[i] if i else 0) - B.STOPSLIP + x * k / 2 - B.COMM), m + i, k, worst
        while k < na and dn[i] >= (k + 1) * x + .25: k += 1; k_at = i
    return (k + 1) * (cl[last] - B.TIMESLIP + x * k / 2 - B.COMM), m + last, k, dn.max()
def tick(di, ns, px, s, t, sl, na, x):
    tt, q, t0, _ = T.day(di); i, j = np.searchsorted(tt, [ns, t0 + (B.END * 60 - 1) * 10**9], "right"); f = (np.asarray(q[i:j, 0]) - px) * s; dn = np.maximum.accumulate(-f); at = lambda v: int(np.searchsorted(dn, v)); b = at(sl); a0 = k = 0; mn = lambda n: int((tt[min(n, j - 1)] - t0) // (60 * 10**9))
    while True:
        avg = -x * k / 2; nx = at((k + 1) * x + .25) if k < na else 10**9; lim = min(b, nx, len(f)); w = np.flatnonzero(f[a0:lim] >= t + avg + .25)
        if len(w): n = a0 + int(w[0]); return (k + 1) * (t - B.COMM), mn(i + n), k, float(dn[n])
        if nx < b and nx < len(f): k += 1; a0 = nx; continue
        n = min(b, len(f) - 1); end = (T.market(di, int(tt[i + n]) + (T.LAT if b < len(f) else 0), s) - px) * s; return (k + 1) * (end - avg - B.COMM), mn(i + n), k, float(dn[n])
def run(cfg, window=W, one=True):
    t, sl, na, x, *fl = cfg; a, b, u = S.WN[window]; R = B.rows(B.SEL0, B.JUD1); sg = B.signals(a, b, u, 1, "follow", R); F = B.filters(sg, a, b, "follow"); k = np.ones(len(sg), bool)
    for f in fl: k &= F[FN[f]]
    sg = sg[k]; sg = sg[np.lexsort((sg[:, 2], sg[:, 0]))]; out, busy = [], (-1, -1)
    for g in sg:
        di, e, m = int(g[0]), int(g[1]), int(g[2])
        if one and busy[0] == di and m <= busy[1]: continue
        if di in T.DAY:
            h = T.enter(di, e, m, g[3], "follow")
            if h is None: continue
            r = tick(di, h[0], h[1], e, t, sl, na, x); src = "ticks"
        else: r = bar(g, t, sl, na, x); src = "bars"
        busy = (di, r[1]); out.append(dict(date=str(B.DAYS[di].date()), side="long" if e > 0 else "short", minute=S.hm(m), level=float(g[3]), pts=round(float(r[0]), 2), exit=S.hm(r[1]), adds=r[2], worst=round(float(r[3]), 2), src=src))
    return pd.DataFrame(out)
def desc(X):
    p = X.pts.values; r = S.summary(p); c = np.r_[0, p.cumsum()]; r.update(usd=2 * r["mean"], worst=float(p.min()), dd=float((np.maximum.accumulate(c) - c).max()), adds=float((X.adds > 0).mean()), open_loss=float(X.worst.max()), hit50=int((X.worst >= 50).sum()), hit100=int((X.worst >= 100).sum()),
        first=S.summary(X[X.date < "2025-12-16"].pts.values), last=S.summary(X[X.date >= "2025-12-16"].pts.values)); return r
def job(a): return desc(run(*a))
if __name__ == "__main__":
    sys.modules["__main__"].__dict__; NB = []
    for k, (t, sl, na, x, f1, f2) in V.items():
        NB += [(k, "chosen", ((t, sl, na, x, f1, f2),)), (k, "both sides allowed at once", ((t, sl, na, x, f1, f2), W, False)), (k, "no filters", ((t, sl, na, x),)), (k, "only " + f1, ((t, sl, na, x, f1),)), (k, "only " + f2, ((t, sl, na, x, f2),)), (k, "no adds", ((t, sl, 0, 0, f1, f2),)), (k, "stop 60, no adds", ((t, 60, 0, 0, f1, f2),))]
        NB += [(k, f"stop {z}", ((t, z, na, x, f1, f2),)) for z in (100, 150, 200, 300, 400) if z != sl] + [(k, f"target {z}", ((z, sl, na, x, f1, f2),)) for z in (3, 4, 5, 6, 8, 10, 12, 15) if z != t] + [(k, f"adds {n} x {y}", ((t, sl, n, y, f1, f2),)) for n, y in ((1, 10), (1, 20), (1, 30), (2, 10), (2, 20), (2, 30)) if (n, y) != (na, x)]
        NB += [(k, f"range {S.hm(S.WN[w][0])}-{S.hm(S.WN[w][1])}", ((t, sl, na, x, f1, f2), w)) for w in (0, 6, 7, 8)]
    with Pool(8, T.swap) as p: O = p.map(job, [n[2] for n in NB], 1)
    T.swap(); q = []
    for k, v in V.items(): X = run(v); X.insert(0, "version", k); q.append(X)
    pd.concat(q).to_csv(os.path.join(S.H, "final_trades.csv"), index=False); json.dump([dict(v=n[0], what=n[1], **o) for n, o in zip(NB, O)], open(os.path.join(S.H, "final.json"), "w"), indent=1)
    for n, r in zip(NB, O): print(f"{n[0]} {n[1]:27s} n {r['n']} losers {r['losers']} win {r['win']:.2%} longest {r['longest']} avg {r['avg']:.0f} mean {r['mean']:+.2f} ${r['usd']:+.1f} worst trade {r['worst']:.0f} dd {r['dd']:.0f} added {r['adds']:.0%} open loss max {r['open_loss']:.0f} (50+: {r['hit50']}, 100+: {r['hit100']}) | before {r['first']['losers']}/{r['first']['n']} {r['first']['mean']:+.2f} | tick year {r['last']['losers']}/{r['last']['n']} {r['last']['mean']:+.2f}")
