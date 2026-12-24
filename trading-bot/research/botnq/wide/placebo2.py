"""Second control for judge.json. The first one uses the same days as the trades, so a random entry before the touch already sits on a day that is known to reach the edge.
Here: a random day of the year, a random second of the same hours, the sides, stops and exit of the real trades. Also a naive tick-by-tick recount of the real trades.
    python placebo2.py -> placebo2.json"""
import os, json, sys, numpy as np, base as B, tick_engine as T
from multiprocessing import Pool
SRC = sys.argv[1] if len(sys.argv) > 1 else "picks.json"; P = json.load(open(os.path.join(B.H, "picks.json"))); T.swap(); R = np.array([r for r in B.rows(B.JUD0, B.JUD1) if r in T.DAY])
def naive(di, f, s, sl, ex):                                                               # plain loop over every tick in blocks, no second bars
    g, _, tm, md = B.EX[ex]; t, q, t0, _ = T.day(di); end = min(t0 + B.END * 60 * 10**9 - 10**9, f[0] + (B.TM[tm] * 60 * 10**9 or 10**18)); i, j = np.searchsorted(t, [f[0], end], "right"); y = (q[i:j, 0].astype(float) - f[1]) * s; out = []
    for tg in ([B.TG[g], 3 * B.TG[g]] if md else [B.TG[g]]):
        a, b = np.flatnonzero(y >= tg + .25), np.flatnonzero(y <= -sl); a, b = (a[0] if len(a) else 10**12), (b[0] if len(b) else 10**12)
        out.append(tg if a < b else (T.market(di, int(t[i + b]) + T.LAT, s) - f[1]) * s if b < a else (T.market(di, end, s) - f[1]) * s)
    return np.mean(out) - B.COMM
def one(q):
    p = P[q]; a, b, u, k, w = B.SETS[p["set"]]; sg = B.signals(a, b, u, k, w, R); F = B.filters(sg, a, b, w); sg = sg[F[B.COMBO[p["f"]][0]] & F[B.COMBO[p["f"]][1]]]; SL = B.stops(sg, w)[:, B.EX[p["ex"]][1]]; rng = np.random.default_rng(900 + q); lo, hi = b * 60, min(b + u, 930) * 60; x, y, Z = [], [], []
    for n, (di, e, m, lv, rg) in enumerate(sg):
        f = T.enter(int(di), int(e), int(m), lv, w)
        if f is None: continue
        s = int(e) if w == "follow" else -int(e); x.append(T.trade(int(di), f[0], f[1], s, float(SL[n]), p["ex"])); y.append(naive(int(di), f, s, float(SL[n]), p["ex"])); z = []
        for d, c in zip(rng.choice(R, 500), rng.integers(lo, hi, 500)): t, qq, t0, _ = T.day(int(d)); ns = t0 + int(c) * 10**9; i = max(np.searchsorted(t, ns, "right") - 1, 0); z.append(T.trade(int(d), ns, float(qq[i, 2] if s > 0 else qq[i, 1]), s, float(SL[n]), p["ex"]))
        Z.append(z)
    v = np.array(Z).mean(0); x, y = np.array(x), np.array(y); return dict(mean=float(x.mean()), naive=float(y.mean()), maxdiff=float(abs(x - y).max()), random2=float(v.mean()), beats2=float((x.mean() > v).mean()), win2=float((np.array(Z) > 0).mean()))
if __name__ == "__main__":
    with Pool(3) as p: O = p.map(one, range(len(P)), 1)
    json.dump(O, open(os.path.join(B.H, "placebo2.json"), "w"), indent=1); print("largest difference to the naive recount, any trade:", max(o["maxdiff"] for o in O))
    for p, o in sorted(zip(P, O), key=lambda z: -z[1]["mean"]): print(f"mean {o['mean']:+.2f} naive {o['naive']:+.2f} | random day {o['random2']:+.2f} beats {o['beats2']:.1%} | {p['name'][:70]}")
    print("pooled mean", np.mean([o["mean"] for o in O]).round(2), "random days", np.mean([o["random2"] for o in O]).round(2))
