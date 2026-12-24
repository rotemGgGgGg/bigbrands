"""'Out at the first N-minute candle that closes in profit' on real MNQ ticks, 16 Dec 2025 - 11 Dec 2026, market fills after a delay, $1.90 a micro, one position at a time.   python bar_exit_ticks.py"""
import os, sys, glob, numpy as np, pandas as pd; from multiprocessing import Pool; sys.path.insert(0, ".."); from new_bar_ticks import ns
RU = [(tf, x, S) for tf in (5, 15) for x in (0, 10) for S in (60, 100, 150, 200, 300)]; DL = (.05, .25, 1.)
def one(fn):
    F = np.load(fn); t, p = F["t"], F["p"].astype(np.float32); out = []
    for d in pd.date_range(pd.to_datetime(t[0]).normalize(), pd.to_datetime(t[-1]).normalize(), freq="B"):
        i, e = np.searchsorted(t, [ns(d, 0), ns(d, 960)])
        if e - i < 50000: continue
        G = []
        for a, b, u in ((0, 360, 600), (540, 605, 780)):
            x, y, w = (int(np.searchsorted(t, ns(d, q))) for q in (a, b, u))
            if y - x < 1000: continue
            for s, lv in ((1, p[x:y].max()), (-1, p[x:y].min())):
                h = (p[y:w] - lv) * s >= 0
                if h.any(): G.append((y + int(h.argmax()), s))
        for dl in DL:
            C = {}
            for n, s in G: k = max(int(np.searchsorted(t, t[n] + int(dl * 1e9), "right")) - 1, n); g = (p[k:e] - p[k]) * s; C[n] = k, g, np.maximum.accumulate(-g)
            for tf, x, S in RU:
                w = tf * 60 * 10**9; busy = 0
                for n, s in sorted(G):
                    if t[n] <= busy: continue
                    k, g, dn = C[n]; B = np.clip(np.searchsorted(t[k:e], np.arange((t[k] // w + 1) * w, t[e - 1] + 1, w)) - 1, 0, len(g) - 1); ok = B[g[B] >= x + 1.2]; c = int(ok[0]) if len(ok) else len(g) - 1; q = int(np.searchsorted(dn, S)); z = min(c, q); z = min(max(int(np.searchsorted(t, t[k + z] + int(dl * 1e9), "right")) - 1 - k, z), len(g) - 1); busy = t[k + z]; out.append((d, e - i, dl, tf, x, S, s, float(g[z]) - .95, float(max(dn[z], 0)), float(max(g[:z + 1].max(), 0)), (t[k + z] - t[k]) / 6e10))
    return out
if __name__ == "__main__":
    with Pool(2) as q: O = pd.DataFrame([x for r in q.imap_unordered(one, sorted(glob.glob(os.path.expanduser("~/edge-data/ticks/MNQ *.Last.npz"))), 1) for x in r], columns="day ticks delay tf x S side pts adv top mins".split())
    O = O[O.ticks == O.groupby("day").ticks.transform("max")]; import factory as FA; R = FA.FIRM["MFFU Rapid 150K"]; mid = np.sort(O.day.unique())[128]
    for (tf, x, S, dl), A in O.groupby(["tf", "x", "S", "delay"]):
        v = A.pts; print(f"{tf:2d}m x{x:2d} stop {S} delay {dl:4.2f} | {len(A)} win {np.mean(v>0):.0%} avg {v.mean():+.2f} (t {v.mean()/v.std()*len(v)**.5:+.1f}) winner {v[v>0].mean():.0f} loser {v[v<=0].mean():.0f} | halves {v[A.day<mid].mean():+.1f} {v[A.day>=mid].mean():+.1f} | minutes in trade median {A.mins.median():.0f}")
    print("\naccounts, MFFU Rapid 150K, delay 0.25")
    for tf, x, S in ((5, 0, 100), (5, 0, 200), (5, 10, 200), (15, 0, 200)):
        A = O[(O.tf == tf) & (O.x == x) & (O.S == S) & (O.delay == .25)]; D = [(q.toordinal(), [(a, max(b, -a), max(a, c)) for a, b, c in zip(z.pts, z.adv, z.top)]) for q, z in A.groupby("day")]
        for n in (2, 4, 6, 8, 10): E, L = FA.evals(R, D, n), FA.funds(R, D, n, 0); c = FA.path(R, D, E, L, 0)[0]; print(f"  {tf}m x{x} stop {S} {n:2d} MNQ: ${A.pts.sum()*2*n/12:,.0f}/mo, bought {c['bought']} burned {c['failed']+c['funded_lost']} payouts {c['payouts']} net {c['net']:,.0f}")
