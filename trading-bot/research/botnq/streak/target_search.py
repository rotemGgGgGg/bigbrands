"""Does B's entry carry a bigger target? Same entry (09:00-10:05 range, day direction, no Wednesday), every target / stop / adds, on 1-minute bars; then MFFU Rapid 150K accounts at every size.
Chosen on 23 Oct 2023 - 15 Dec 2025, judged on the year after it and on 2011 - Oct 2023 (price-scaled).   python target_search.py -> target_search.json"""
import json, os, sys, time, numpy as np, pandas as pd, oldyears as Y, factory as F; from multiprocessing import Pool
SPLIT = pd.Timestamp("2025-12-16"); R = F.FIRM["MFFU Rapid 150K"]; ZZ = {}
TG = (8, 10, 15, 20, 25, 30, 40, 60, 80); SL = (30, 40, 60, 80, 100, 150, 200, 300); AD = ((0, 0), (1, 20), (2, 20), (1, 40), (2, 40), (3, 20))
GRID = [(t, s, n, x) for t in TG for s in SL for n, x in AD if n * x < s]
def Z_(): return ZZ.setdefault("Z", Y.load("NQ"))
def desc(p): q = Y.stat(p); return {k: q[k] for k in ("n", "losers", "win", "longest", "avg", "mean", "t", "worst", "dd")}
def get(cfg, how): X = Y.trades(Z_(), how, None, cfg=cfg); return X[X.day >= Y.CUT] if how == "raw" else X[(X.day < Y.CUT) & (X.day >= "2011-01-03")]
def days(X, cfg, how, cost=0.):                                                            # factory day list: points, worst open loss, best open profit, (peak so far, open loss) path of the whole position
    t, sl, na, x = cfg; Z = Z_(); f = Y.scale(Z, how, None); M = Z["M"]; out = []
    for g, m, e, s, k, p, day, w in zip(X.di.values, X.minute.values.astype(int) + Y.O, X.ex.values.astype(int) + Y.O, X.side.values, X.adds.values.astype(int), X.pts.values, X.day.values, np.minimum(X.worst.values, sl + .75)):
        o, h, l = (M[c][g, m:e + 1].astype(float) for c in "ohl"); lv = o[0] if np.isfinite(o[0]) else np.nanmean(h); hi_, lo_ = ((h - lv), (lv - l)) if s > 0 else ((lv - l), (h - lv)); up = np.nan_to_num(hi_ / f[g] - Y.SLIP, nan=-1e9); dn = np.minimum(np.nan_to_num(lo_ / f[g] + Y.SLIP, nan=-1e9), w)
        if len(dn) > 1: dn[0] = min(dn[0], max(dn[0] if hi_[0] < lo_[0] else 0, 0))
        W = np.maximum.accumulate(dn); q1 = np.minimum((W // x).astype(int), k) if na else np.zeros(len(W), int); q0 = np.r_[0, q1[:-1]]; pk = np.r_[0, np.maximum.accumulate(np.maximum(np.minimum((q0 + 1) * (up + x * q0 / 2), (q0 + 1) * t), 0))[:-1]]; pd_ = (q1 + 1) * dn - x * q1 * (q1 + 1) / 2 + .67 * (q1 + 1)
        full = (k + 1) * w - x * k * (k + 1) / 2 + .67 * (k + 1); P = []; best = -1e9
        for a in sorted(set(np.floor(pk / 4)), reverse=True): z = pk // 4 == a; d = float(pd_[z].max()); P += [(float(pk[z].min()), d)] if d > best else []; best = max(best, d)
        p = float(p) - cost * (k + 1); top = float(max(pk.max(), p)); q = pd.Timestamp(day).toordinal(); r = (p, max(full, -p), top, P[::-1])
        if out and out[-1][0] == q: out[-1][1].append(r)
        else: out.append((q, [r]))
    return out
def one(cfg): r = {}; X = get(cfg, "raw"); r["sel"], r["last"], r["all"], r["old"] = desc(X[X.day < SPLIT].pts), desc(X[X.day >= SPLIT].pts), desc(X.pts), desc(get(cfg, "price").pts); return cfg, r
SIZES = (1, 2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 25, 30, 40, 60, 80)
def acct(cfg):
    n = cfg[2] + 1; X = get(cfg, "raw"); D = days(X, cfg, "raw"); cut = SPLIT.toordinal(); S = dict(sel=[d for d in D if d[0] < cut], last=[d for d in D if d[0] >= cut], all=D); es = [s for s in SIZES if s * n <= R["ecap"]]; fs = [s for s in SIZES if s * n <= R["fcap"]]; T = {}
    for nm, Q in S.items():
        E = {e: F.evals(R, Q, e) for e in es}; G = {(f, k): F.funds(R, Q, f, k) for f in fs for k in (0, 4500)}; st = range(0, max(1, len(Q) // 3), 6); T[nm] = {}
        for e in es:
            for (f, k), g in G.items(): c = F.path(R, Q, E[e], g, 0)[0]; z = [F.path(R, Q, E[e], g, s)[0]["permonth"] for s in st]; ok = [q[1] for q in E[e] if q[1] >= 0]; T[nm][f"{e}|{f}|{k}"] = dict(mo=float(np.mean(z)), lo=min(z), hi=max(z), bought=c["bought"], burned=c["failed"] + c["funded_lost"], payouts=c["payouts"], paid=c["paid"], net=c["net"], first=c["first"], passed=float(np.mean(ok)) if ok else None)
    return cfg, T
def rnd(a):                                                                               # the same days and number of trades, a random minute of the same hours, side = above / below the day's open
    cfg, seed = a; Z = Z_(); X = get(cfg, "raw"); r = np.random.default_rng(seed); di = X.di.values; m = r.integers(605, 780, len(di)); c = ZZ.setdefault("cf", pd.DataFrame(Z["M"]["c"]).ffill(axis=1).values); px = c[di, m + Y.O - 1]; s = np.where(px >= Z["op"][di], 1, -1); return float(Y.sim(Z, np.stack([di, s, m, px], 1).astype(float), np.ones(len(Z["days"])), *cfg, touch=False)[0].mean())
if __name__ == "__main__":
    t0 = time.time(); Z_()
    with Pool(8) as p:
        A = dict(p.map(one, GRID, 4)); print(f"{len(GRID)} combinations, {time.time()-t0:.0f}s"); sh = lambda c, r: print(f"  target {c[0]:2d} stop {c[1]:3d} adds {c[2]}x{c[3]:2d} | " + " | ".join(f"{k} n{r[k]['n']} L{r[k]['losers']} {r[k]['win']:.1%} streak {r[k]['avg']:.0f}/{r[k]['longest']} mean {r[k]['mean']:+.2f} t{r[k]['t']:+.1f}" for k in ("sel", "last", "old")) + f" | worst {r['all']['worst']:.0f} dd {r['all']['dd']:.0f}", flush=True)
        print("target ladder, stop 200, adds 2x20"); [sh((t, 200, 2, 20), A[t, 200, 2, 20]) for t in TG]; print("target ladder, stop 200, no adds"); [sh((t, 200, 0, 0), A[t, 200, 0, 0]) for t in TG]
        print("best t per target, chosen on sel"); best = [max((c for c in GRID if c[0] == t), key=lambda c: A[c]["sel"]["t"]) for t in TG]; [sh(c, A[c]) for c in best]
        print("target 20, all stops, adds 0 and 2x20"); [sh(c, A[c]) for c in GRID if c[0] == 20 and c[2:] in ((0, 0), (2, 20))]
        for t in TG: v = [c for c in GRID if c[0] == t]; print(f"  target {t}: {len(v)} combos, mean>0 on sel {sum(A[c]['sel']['mean']>0 for c in v)}, last {sum(A[c]['last']['mean']>0 for c in v)}, old {sum(A[c]['old']['mean']>0 for c in v)}; median mean sel {np.median([A[c]['sel']['mean'] for c in v]):+.2f} last {np.median([A[c]['last']['mean'] for c in v]):+.2f}")
        lad = [(t, 200, n, x) for t in (10, 20, 30, 40, 60) for n, x in ((0, 0), (2, 20))] + [(20, 100, 0, 0), (20, 60, 0, 0)]; Q = p.map(rnd, [(c, s) for c in lad for s in range(100)], 10); RN = {}
        print("against random entries (share of 100 random versions beaten)")
        for i, c in enumerate(lad): q = np.array(Q[i * 100:i * 100 + 100]); RN[str(c)] = [float(q.mean()), float((q < A[c]["all"]["mean"]).mean())]; print(f"  {c}: ours {A[c]['all']['mean']:+.2f} random {q.mean():+.2f} beats {RN[str(c)][1]:.0%}")
        json.dump(dict(grid={str(c): r for c, r in A.items()}, random=RN), open("target_search.json", "w"), indent=1); print(f"{time.time()-t0:.0f}s")
