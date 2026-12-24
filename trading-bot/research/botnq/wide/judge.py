"""ONE judgement of picks.json on the tick year with exact fills (tick_engine.py), and 500 random-entry versions of each: same days, side, stop size and exit,
entry at a random second of the same hours. GOOD = mean above zero after costs, t of 2 or more, beats 95 % of its random versions, and its neighbours are positive too.
    python judge.py -> judge.json"""
import os, json, time, numpy as np, base as B, tick_engine as T
from multiprocessing import Pool
P = json.load(open(os.path.join(B.H, "picks.json"))); T.swap(); R = np.array([r for r in B.rows(B.JUD0, B.JUD1) if r in T.DAY]); NV = 500
def one(q):
    p = P[q]; st = B.SETS[p["set"]]; a, b, u, k, w = st; sg = B.signals(a, b, u, k, w, R); F = B.filters(sg, a, b, w); keep = F[B.COMBO[p["f"]][0]] & F[B.COMBO[p["f"]][1]]; sg = sg[keep]; SL = B.stops(sg, w); j = B.EX[p["ex"]][1]; rng = np.random.default_rng(100 + q); x, days, Z = [], [], []; lo, hi = b * 60, min(b + u, 930) * 60
    for n, (di, e, m, lv, rg) in enumerate(sg):
        di, e = int(di), int(e); f = T.enter(di, e, int(m), lv, w)
        if f is None: continue
        s = e if w == "follow" else -e; sl = float(SL[n, j]); x.append(T.trade(di, f[0], f[1], s, sl, p["ex"])); days.append(di); t, qq, t0, _ = T.day(di); z = []
        for c in rng.integers(lo, hi, NV): ns = t0 + int(c) * 10**9; i = np.searchsorted(t, ns, "right") - 1; z.append(T.trade(di, ns, float(qq[i, 2] if s > 0 else qq[i, 1]), s, sl, p["ex"]))
        Z.append(z)
    x, days, Z = np.array(x), np.array(days), np.array(Z); v = Z.mean(0); by = np.array([x[days == d].sum() for d in np.unique(days)]); half = days <= np.median(R); g, jj, tm, md = B.EX[p["ex"]]
    ne = [B.EX.index((g2, j2, tm, md)) for g2 in range(max(g - 1, 0), min(g + 2, len(B.TG))) for j2 in ([k for k in (jj - 1, jj, jj + 1) if 0 <= k <= 5] if jj < 6 else [6, 7, 8, 9])]; X = B.outcomes(sg, w, SL)[:, ne].mean(0)
    pos, neg = x[x > 0], x[x <= 0]; r = dict(name=p["name"], sel=dict(n=p["n"], mean=p["mean"], t=p["t"]), n=len(x), win=float((x > 0).mean()), mean=float(x.mean()), usd=float(2 * x.mean()), t=float(x.mean() / x.std(ddof=1) * len(x)**.5), avg_win=float(pos.mean()) if len(pos) else 0, avg_loss=float(-neg.mean()) if len(neg) else 0, half1=float(x[half].mean()), half2=float(x[~half].mean()), worst=float(x.min()),
        dd=float((np.maximum.accumulate(np.r_[0, by.cumsum()]) - np.r_[0, by.cumsum()]).max()), random_mean=float(v.mean()), random_win=float((Z > 0).mean()), random_95=float(np.quantile(v, .95)), beats=float((x.mean() > v).mean()), neighbours_pos=float((X > 0).mean()), rand_w=float(Z[Z > 0].mean()), rand_l=float(-Z[Z <= 0].mean()))
    r["good"] = bool(r["mean"] > 0 and r["t"] >= 2 and r["beats"] >= .95 and r["neighbours_pos"] >= .8); return r
if __name__ == "__main__":
    t = time.time()
    with Pool(4) as p: O = p.map(one, range(len(P)), 1)
    json.dump(O, open(os.path.join(B.H, "judge.json"), "w"), indent=1); print(f"{time.time()-t:.0f}s, {len(R)} days")
    for r in sorted(O, key=lambda r: -r["mean"]): print(f"{'GOOD' if r['good'] else '-   '} n {r['n']:3d} win {r['win']:.0%} mean {r['mean']:+.2f} (chosen at {r['sel']['mean']:+.2f}) t {r['t']:+.2f} w/l {r['avg_win']:.1f}/{r['avg_loss']:.1f} halves {r['half1']:+.1f}/{r['half2']:+.1f} | random {r['random_mean']:+.2f}, beats {r['beats']:.1%} | neighbours + {r['neighbours_pos']:.0%} | {r['name']}")
