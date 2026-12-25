"""Follow-up of new_bar_ticks.py: the target as a fixed PRICE (level + T), not fill + 3. If the fill is already past it, the limit closes at once, 1 tick worse than the fill. Stop 150 from the level.   python new_bar_ticks2.py"""
import os, sys, glob, numpy as np, pandas as pd; from multiprocessing import Pool; sys.path.insert(0, ".."); from new_bar_ticks import ns
DL = (0, .02, .05, .1, .25, 1.); TG = (3, 4, 6, 8, 10); S = 150
def one(a):
    fn, G = a; F = np.load(fn); t, p = F["t"], F["p"].astype(np.float32); out = []
    for d, z in G.groupby("day"):
        i, e = np.searchsorted(t, [ns(d, 0), ns(d, 960)])
        if e - i < 50000: continue
        for r in z.itertuples():
            a, b, u = ((540, 605, 780) if r.minute >= 605 else (0, 360, 600)); x, y, w = (int(np.searchsorted(t, ns(d, q))) for q in (a, b, u)); s = r.side; lv = p[x:y].max() if s > 0 else p[x:y].min(); h = (p[y:w] - lv) * s >= 0
            if not h.any(): continue
            n = y + int(h.argmax())
            for dl in DL:
                k = max(int(np.searchsorted(t, t[n] + int(dl * 1e9), "right")) - 1, n); g = (p[k:e] - lv) * s; en = float(g[0]); up, dn = np.maximum.accumulate(g), np.maximum.accumulate(-g); q = int(np.searchsorted(dn, S))
                for T in TG:
                    ut = int(np.searchsorted(up, T + .25))
                    if en >= T: v = -.25
                    elif min(ut, q) >= len(g): v = float(g[-1]) - en
                    elif ut < q: v = T - en
                    else: v = float(g[min(max(int(np.searchsorted(t, t[k + q] + 50_000_000, "right")) - 1 - k, q), len(g) - 1)]) - en
                    out.append((d, e - i, r.id, r.keep, dl, T, v - .95, en, (lv - r.level)))
    return out
if __name__ == "__main__":
    import new_bar as N
    Z, f, g, d, X = N.prep("raw"); G = pd.DataFrame(dict(day=d, side=g[:, 1].astype(int), minute=g[:, 2].astype(int), level=g[:, 3])); C = N.cuts(X, np.ones(len(X), bool)); a = min((c[2] for c in C if c[:2] == ("run_60", 1)), key=lambda v: abs(v - .159)); b = min((c[2] for c in C if c[:2] == ("prev_dir", 1)), key=lambda v: abs(v + .694)); G["keep"] = (X.run_60 >= a).values & (X.prev_dir >= b).values; G["id"] = range(len(G)); G = G[G.day >= "2025-12-14"]
    with Pool(2) as q: O = pd.DataFrame([x for r in q.imap_unordered(one, [(fn, G) for fn in sorted(glob.glob(os.path.expanduser("~/edge-data/ticks/MNQ *.Last.npz")))], 1) for x in r], columns="day ticks id keep delay T pts en off".split())
    O = O[O.ticks == O.groupby("day").ticks.transform("max")].drop_duplicates(["id", "delay", "T"]); u = O.drop_duplicates("id"); print("tick level minus bar level, points:", u.off.abs().quantile([.5, .8, .9, .95, 1]).round(2).to_dict(), "| over 5 points on days", sorted(set(u[u.off.abs() > 5].day.dt.date.astype(str))))
    print("fill past the level, points, by delay:", {dl: [round(float(v), 2) for v in z.en.quantile([.5, .9, .99])] for dl, z in O[O["T"] == 3].groupby("delay")})
    for T in TG:
        for dl in DL:
            A = O[(O["T"] == T) & (O.delay == dl)]; K = A[A.keep]; big = lambda q: int((q.pts < -20).sum()); print(f"target level+{T:2d} delay {dl:4.2f} | kept {len(K)} big losers {big(K)}, small {int((K.pts.between(-20, 0)).sum())}, pts {K.pts.mean():+.2f} | all {len(A)} big losers {big(A)}, small {int((A.pts.between(-20, 0)).sum())}, pts {A.pts.mean():+.2f} | kept at 14 MNQ ${K.pts.sum()*28/11.4:,.0f}/mo")
