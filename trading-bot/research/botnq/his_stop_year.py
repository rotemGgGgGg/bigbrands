"""The risk that his account implies, over the tick year: every target x stop on both entries, 45 MNQ, fees $1.90 a micro, 50 ms entry and stop fills.   python his_stop_year.py"""
import glob, os, numpy as np, pandas as pd; from multiprocessing import Pool; import his_split_year as Y
TG = (3, 5, 8, 10, 15, 20, 30); ST = (20, 30, 40, 50, 60)
def one(fn):
    F = np.load(fn); t = F["t"]; p = F["p"].astype(np.float32); out = []
    for d in pd.date_range(pd.to_datetime(t[0]).normalize(), pd.to_datetime(t[-1]).normalize(), freq="B"):
        a, z = np.searchsorted(t, [Y.ns(d, 0), Y.ns(d, 960)])
        if z - a < 50000: continue
        G = []
        for x, y, u in ((0, 360, 600), (540, 605, 780)):
            i, j, k = (int(np.searchsorted(t, Y.ns(d, q))) for q in (x, y, u))
            if j - i < 1000: continue
            for s, lv in ((1, p[i:j].max()), (-1, p[i:j].min())):
                w = (p[j:k] - lv) * s >= 0
                if w.any(): G.append((j + int(w.argmax()), s))
        P = {}
        for n, s in sorted(G):
            k0 = max(int(np.searchsorted(t, t[n] + 50_000_000, "right")) - 1, n); g = (p[k0:z] - p[k0]) * s; up = np.maximum.accumulate(g); dn = np.maximum.accumulate(-g); P[n] = (k0, g, np.searchsorted(up, [q + .25 for q in TG]), np.searchsorted(dn, ST))
        for ti, T in enumerate(TG):
            for si, S in enumerate(ST):
                busy = 0
                for n in sorted(P):
                    if t[n] <= busy: continue
                    k0, g, U, D = P[n]; u, q = U[ti], D[si]
                    if min(u, q) >= len(g): v, e = g[-1], len(g) - 1
                    elif u < q: v, e = T, u
                    else: e = max(int(np.searchsorted(t, t[k0 + q] + 50_000_000, "right")) - 1 - k0, q); e = min(e, len(g) - 1); v = g[e]
                    busy = t[k0 + e]; out.append((d, z - a, T, S, float(v) - .95))
    return out
if __name__ == "__main__":
    with Pool(2) as q: O = pd.DataFrame([x for r in q.imap_unordered(one, sorted(glob.glob(os.path.expanduser("~/edge-data/ticks/MNQ *.Last.npz"))), 1) for x in r], columns="day ticks T S pts".split())
    O = O[O.ticks == O.groupby("day").ticks.transform("max")]; h = O.day.sort_values().unique(); mid = h[len(h) // 2]
    L = [525.56, 290.56, 336.30, 217.78, 267.78]; m = np.mean(L); print(f"his account: average day ${m:.0f}, loss $3,515 = {3515.18/m:.1f} days; two trades a day -> ${m/2:.0f} a trade, break-even win rate {3515.18/(3515.18+m/2):.1%}")
    print("45 MNQ | target stop | trades win% needed% | pts a trade (t) | first half, second half | $/month")
    for (T, S), g in O.groupby(["T", "S"]):
        w = g.pts > 0; al, aw = -g.pts[~w].mean(), g.pts[w].mean(); print(f"  {T:3d} {S:3d} | {len(g)} {w.mean():.1%} {al/(al+aw):.1%} | {g.pts.mean():+.2f} ({g.pts.mean()/g.pts.std()*len(g)**.5:+.1f}) | {g.pts[g.day < mid].mean():+.2f} {g.pts[g.day >= mid].mean():+.2f} | {g.pts.sum()*90/12:+,.0f}")
