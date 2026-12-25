"""The same on real MNQ ticks, 16 Dec 2025 - 11 Dec 2026, 0.05 / 0.25 / 1 s delay at entry and exit, $1.90.   python ideas_ticks.py"""
import os, sys, glob, numpy as np, pandas as pd; from multiprocessing import Pool; sys.path.insert(0, ".."); from new_bar_ticks import ns
RU = [(S, e) for S in (100, 150, 200, 300) for e in (0, 4)]; DL = (.05, .25, 1.); W5 = 300 * 10**9
def one(fn):
    F = np.load(fn); t, p = F["t"], F["p"].astype(np.float32); out = []
    for d in pd.date_range(pd.to_datetime(t[0]).normalize(), pd.to_datetime(t[-1]).normalize(), freq="B"):
        i, e, o = np.searchsorted(t, [ns(d, 0), ns(d, 960), ns(d, -360)])
        if e - i < 50000 or t[o] > ns(d, -300): continue
        G = []
        for a, b, u in ((0, 360, 600), (540, 605, 780)):
            x, y, w = (int(np.searchsorted(t, ns(d, q))) for q in (a, b, u))
            if y - x < 1000: continue
            for s, lv in ((1, p[x:y].max()), (-1, p[x:y].min())):
                h = (p[y:w] - lv) * s >= 0
                if h.any(): G.append((y + int(h.argmax()), s, bool((lv - p[o]) * s > 0)))
        for dl in DL:
            late = lambda z: max(int(np.searchsorted(t, t[z] + int(dl * 1e9), "right")) - 1, z); C = {}
            for n, s, w in G: k = late(n); g = (p[k:e] - p[k]) * s; C[n] = k, g, np.maximum.accumulate(-g)
            for S, es in RU:
                for only in (0, 1):
                    busy = 0
                    for n, s, w in sorted(G):
                        if t[n] <= busy or (only and not w): continue
                        k, g, dn = C[n]; B = np.clip(np.searchsorted(t[k:e], np.arange((t[k] // W5 + 1) * W5, t[e - 1] + 1, W5)) - 1, 0, len(g) - 1); q = B[g[B] >= 1.2]; z = min(int(q[0]) if len(q) else len(g) - 1, int(np.searchsorted(dn, S)))
                        if es and len(B) > es - 1 and B[es - 1] < z: h = g[B[es - 1]:z] >= 1.5; z = B[es - 1] + int(h.argmax()) if h.any() else z
                        z = min(late(k + min(z, len(g) - 1)) - k, len(g) - 1); busy = t[k + z]; out.append((d, e - i, dl, S, es, only, float(g[z]) - .95, float(max(dn[z], 0)), float(max(g[:z + 1].max(), 0))))
    return out
if __name__ == "__main__":
    with Pool(2) as q: O = pd.DataFrame([x for r in q.imap_unordered(one, sorted(glob.glob(os.path.expanduser("~/edge-data/ticks/MNQ *.Last.npz"))), 1) for x in r], columns="day ticks delay S esc only pts adv top".split())
    O = O[O.ticks == O.groupby("day").ticks.transform("max")]; mid = np.sort(O.day.unique())[O.day.nunique() // 2]
    for (only, S, es, dl), A in O.groupby(["only", "S", "esc", "delay"]):
        if dl == .05: continue
        v = A.pts; c = np.r_[0, v.cumsum()]; print(f"{'WITH DAY' if only else 'all     '} stop {S} escape {es} delay {dl:4.2f} | {len(A)/11.9:.0f}/mo win {np.mean(v>0):.0%} avg {v.mean():+.2f} (t {v.mean()/v.std()*len(v)**.5:+.1f}) winner {v[v>0].mean():.0f} big losers {(v<-40).sum()/11.9:.1f}/mo dd {(np.maximum.accumulate(c)-c).max():.0f} | halves {v[A.day<mid].mean():+.1f} {v[A.day>=mid].mean():+.1f}")
