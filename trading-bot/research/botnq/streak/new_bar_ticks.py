"""The closest version to the new bot (+3 / stop 150, run_60 >= 0.159, prev_dir >= -0.694) on real MNQ ticks, Dec 2025 - 27 Nov 2026. Entry at the market after a delay, target needs a trade 1 tick beyond, stop at the market 50 ms later, $1.90 a micro.
Against all signals and against random filters of the same size.   python new_bar_ticks.py"""
import os, sys, glob, numpy as np, pandas as pd; from multiprocessing import Pool; sys.path.insert(0, ".."); DL = (0, .05, .25, 1.); ST = (60, 100, 150, 200)
def ns(d, m): return (d + pd.Timedelta(minutes=int(m))).tz_localize("America/New_York").value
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
                k = max(int(np.searchsorted(t, t[n] + int(dl * 1e9), "right")) - 1, n); g = (p[k:e] - p[k]) * s; up, dn = np.maximum.accumulate(g), np.maximum.accumulate(-g); ut = int(np.searchsorted(up, 3.25))
                for S in ST:
                    q = int(np.searchsorted(dn, S))
                    if min(ut, q) >= len(g): v, end = g[-1], len(g) - 1
                    elif ut < q: v, end = 3., ut
                    else: end = min(max(int(np.searchsorted(t, t[k + q] + 50_000_000, "right")) - 1 - k, q), len(g) - 1); v = g[end]
                    out.append((d, e - i, r.id, r.keep, dl, S, float(v) - .95, float(min(dn[end], S)), t[n], t[k + end], abs(lv - r.level)))
    return out
if __name__ == "__main__":
    import new_bar as N, factory as FA
    Z, f, g, d, X = N.prep("raw"); G = pd.DataFrame(dict(day=d, side=g[:, 1].astype(int), minute=g[:, 2].astype(int), level=g[:, 3], keep=(X.run_60 >= .159) & (X.prev_dir >= -.694))); C = N.cuts(X, np.ones(len(X), bool)); a = min((c[2] for c in C if c[:2] == ("run_60", 1)), key=lambda v: abs(v - .159)); b = min((c[2] for c in C if c[:2] == ("prev_dir", 1)), key=lambda v: abs(v + .694)); G["keep"] = (X.run_60 >= a).values & (X.prev_dir >= b).values; G["id"] = range(len(G)); G = G[G.day >= "2025-12-14"]
    with Pool(2) as q: O = pd.DataFrame([x for r in q.imap_unordered(one, [(fn, G) for fn in sorted(glob.glob(os.path.expanduser("~/edge-data/ticks/MNQ *.Last.npz")))], 1) for x in r], columns="day ticks id keep delay stop pts adv t0 t1 off".split())
    O = O[O.ticks == O.groupby("day").ticks.transform("max")].drop_duplicates(["id", "delay", "stop"]).sort_values(["day", "t0"]); mo = (O.day.max() - O.day.min()).days / 30.4; print(f"{O.day.min().date()} - {O.day.max().date()}, {mo:.1f} months, signals {O.id.nunique()} of {len(G)}, kept {O[O.keep].id.nunique()}, level on ticks differs from bars by more than 1 point: {(O.drop_duplicates('id').off > 1).sum()}")
    def solo(q):
        k, l = [], (None, 0)
        for x in q.itertuples(): ok = x.day != l[0] or x.t0 > l[1]; k.append(ok); l = (x.day, x.t1) if ok else l
        return q[np.array(k)]
    R = FA.FIRM["MFFU Rapid 150K"]; rg = np.random.default_rng(4)
    for S in ST:
        for dl in DL:
            A = O[(O.stop == S) & (O.delay == dl)]; K = solo(A[A.keep]); P = [A.pts.values[rg.permutation(len(A))[:int(A.keep.sum())]] for _ in range(3000)]; ls = np.mean([(q < 0).sum() <= (K.pts < 0).sum() for q in P]); n = int(4256 / (2 * (S + 2))) if S >= 100 else 32; D = [(q.toordinal(), [(v, max(w, -v), max(v, 3.)) for v, w in zip(z.pts, z.adv)]) for q, z in K.groupby("day")]; E, L = FA.evals(R, D, n), FA.funds(R, D, n, 0); c = FA.path(R, D, E, L, 0)[0]
            print(f"stop {S:3d} delay {dl:4.2f} | kept {len(K)} ({len(K)/mo:.0f}/mo) losers {(K.pts<0).sum()} pts {K.pts.mean():+.2f} | all signals {len(A)} losers {(A.pts<0).sum()} pts {A.pts.mean():+.2f} | random filters with as few losers {ls:.0%} | {n} MNQ ${K.pts.sum()*2*n/mo:,.0f}/mo, bought {c['bought']} burned {c['failed']+c['funded_lost']} payouts {c['payouts']} net {c['net']:,.0f}")
    z = O[(O.stop == 150) & (O.delay == .05) & O.keep & (O.pts < 0)]; print("losers at stop 150:", [(str(q.day.date()), round(q.pts, 1)) for q in z.itertuples()])
