"""'Only with the day' (level above the 18:00 open for longs, below for shorts) + out at the first 5-minute close in profit: luck test, neighbours, accounts.   python ideas_best.py"""
import numpy as np, pandas as pd, ideas as I, new_bar as N; from multiprocessing import Pool
def keep(how): D = I.data(how); return (D[13].from_open.values > 0)
def one(c):                                                                               # filter first, then one position at a time
    out = []
    for how in ("raw", "price"):
        v, _, a, b = I.sim(how, c); D = I.data(how); g, m = D[11], keep(how); out.append((v, m, np.asarray(D[12]), g, a, b))
    return c, out
def solo(v, m, c, how):
    D = I.data(how); up, dn = D[0], D[1]; I_ = I.sim(how, c); return I_[1] & m
def acc(a): c, n = a; D = I.days(c, keep("raw")); cut = N.T.SPLIT.toordinal(); return c, n, I.acct(D, n), I.acct([x for x in D if x[0] >= cut], n)
if __name__ == "__main__":
    CC = [(S, 0, e, 0) for S in (60, 100, 150, 200, 300) for e in (0, 4, 16)]; rg = np.random.default_rng(1); print("with the day; (stop, -, escape at 0 after n candles, -)")
    for c in CC:
        v, ok, _, _ = I.sim("raw", c); o, ko, _, _ = I.sim("price", c); d = I.data("raw")[12]; tr = np.asarray(d < N.T.SPLIT); m = keep("raw") & ok; mo = keep("price") & ko; print("  ", c, f"{m.sum()/37.2:.0f}/mo", I.line(I.st(v[m & tr]), I.st(v[m & ~tr]), I.st(o[mo])))
    v, ok, _, _ = I.sim("raw", I.BASE); m = keep("raw")[ok]; x = v[ok]; r = np.array([(lambda q: (x[q].mean(), (x[q] < -40).sum()))(rg.permutation(len(x))[:m.sum()]) for _ in range(5000)]); print(f"\nagainst random filters of the same size (38 months): points {x[m].mean():+.2f}, random as good {np.mean(r[:,0] >= x[m].mean()):.1%}; big losers {(x[m]<-40).sum()}, random as few {np.mean(r[:,1] <= (x[m]<-40).sum()):.1%}; against the day {x[~m].mean():+.2f}")
    o, ko, _, _ = I.sim("price", I.BASE); d = np.r_[I.data("price")[12].year[ko & keep("price")], I.data("raw")[12].year[ok & keep("raw")]]; print("by year", pd.Series(np.r_[o[ko & keep("price")], x[m]]).groupby(d).mean().round(1).to_dict())
    with Pool(6) as p:
        print("accounts MFFU Rapid 150K, 38 months / next year alone")
        for c, n, w, l in p.map(acc, [(c, n) for c in ((100, 0, 0, 0), (200, 0, 0, 0), (200, 0, 4, 0), (300, 0, 0, 0)) for n in (2, 3, 4, 5, 6, 8, 10)]): print(f"   {c} {n:2d} MNQ | bought {w['b']} burned {w['f']} payouts {w['p']} net {w['net']:,.0f}, avg {w['mo']:,.0f}/mo | next year bought {l['b']} payouts {l['p']} net {l['net']:,.0f}")
